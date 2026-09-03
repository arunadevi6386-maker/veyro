"""Validation, job orchestration, and persistence for media generation."""

from __future__ import annotations

import time

from flask import g, has_request_context

from database import (
    add_media_artifact,
    create_media_generation_job,
    get_media_generation_job,
    list_media_artifacts,
    media_artifact_belongs_to_user,
    update_media_generation_job,
)
from services.admin_repository import record_ai_event

from .models import GENERATION_TYPES, GeneratedArtifact, MediaGenerationRequest
from .registry import MediaProviderRegistry
from .cloudflare import CloudflareMediaError

MAX_PROMPT_CHARS = 4_000
MAX_NARRATION_TEXT_CHARS = 8_000
MAX_MEDIA_REQUEST_BYTES = 32 * 1024
VALID_ASPECT_RATIOS = frozenset({"1:1", "16:9", "9:16", "4:3", "3:4"})
VALID_QUALITIES = frozenset({"draft", "standard", "high"})
ALLOWED_REQUEST_FIELDS = frozenset({
    "type", "prompt", "negative_prompt", "aspect_ratio", "width", "height",
    "quality", "seed", "output_count", "duration_seconds", "reference_artifact_id",
    "narration_text", "narration_language", "narration_profile", "narration_speed",
    "conversation_id",
})


class MediaGenerationError(ValueError):
    def __init__(self, code, message, status=400):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _optional_string(data, key, limit=200):
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or len(value.strip()) > limit:
        raise MediaGenerationError("invalid_generation_request", f"Invalid {key}.")
    return value.strip() or None


def _optional_int(data, key, minimum, maximum):
    value = data.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise MediaGenerationError("invalid_generation_request", f"Invalid {key}.")
    return value


def parse_generation_request(data) -> MediaGenerationRequest:
    if not isinstance(data, dict):
        raise MediaGenerationError("invalid_generation_request", "A JSON object is required.")
    if set(data) - ALLOWED_REQUEST_FIELDS:
        raise MediaGenerationError("invalid_generation_request", "Unsupported media generation option.")
    generation_type = data.get("type")
    if generation_type not in GENERATION_TYPES:
        raise MediaGenerationError("unsupported_generation_type", "Unsupported generation type.")
    prompt = _optional_string(data, "prompt", MAX_PROMPT_CHARS) or ""
    if generation_type in {"image", "video", "video_with_voice"} and not prompt:
        raise MediaGenerationError("invalid_generation_request", "A prompt is required.")
    aspect_ratio = _optional_string(data, "aspect_ratio", 10)
    if aspect_ratio and aspect_ratio not in VALID_ASPECT_RATIOS:
        raise MediaGenerationError("invalid_generation_request", "Invalid aspect_ratio.")
    quality = _optional_string(data, "quality", 20)
    if quality and quality not in VALID_QUALITIES:
        raise MediaGenerationError("invalid_generation_request", "Invalid quality.")
    narration_speed = data.get("narration_speed")
    if narration_speed is not None:
        if (
            isinstance(narration_speed, bool)
            or not isinstance(narration_speed, (int, float))
            or not 0.5 <= float(narration_speed) <= 2.0
        ):
            raise MediaGenerationError("invalid_generation_request", "Invalid narration_speed.")
        narration_speed = float(narration_speed)
    width = _optional_int(data, "width", 64, 4096)
    height = _optional_int(data, "height", 64, 4096)
    if (width is None) != (height is None):
        raise MediaGenerationError("invalid_generation_request", "width and height must be supplied together.")
    narration_keys = {
        "narration_text", "narration_language", "narration_profile", "narration_speed",
    }
    if generation_type != "video_with_voice" and any(key in data for key in narration_keys):
        raise MediaGenerationError(
            "invalid_generation_request",
            "Narration options are only available for video_with_voice.",
        )
    return MediaGenerationRequest(
        generation_type=generation_type, prompt=prompt,
        negative_prompt=_optional_string(data, "negative_prompt", 1_000),
        aspect_ratio=aspect_ratio, width=width, height=height, quality=quality,
        seed=_optional_int(data, "seed", 0, 2_147_483_647),
        output_count=_optional_int(data, "output_count", 1, 4),
        duration_seconds=_optional_int(data, "duration_seconds", 1, 120),
        reference_artifact_id=_optional_string(data, "reference_artifact_id", 64),
        narration_text=_optional_string(data, "narration_text", MAX_NARRATION_TEXT_CHARS),
        narration_language=_optional_string(data, "narration_language", 20),
        narration_profile=_optional_string(data, "narration_profile", 100),
        narration_speed=narration_speed,
    )


class MediaGenerationService:
    def __init__(self, registry=None):
        self.registry = registry or MediaProviderRegistry()

    def capabilities(self):
        return self.registry.public_capabilities()

    def generate(self, owner_user_id, request_data, conversation_id=None):
        request = parse_generation_request(request_data)
        if request.reference_artifact_id and not media_artifact_belongs_to_user(
            request.reference_artifact_id, owner_user_id,
        ):
            raise MediaGenerationError("generation_forbidden", "Forbidden.", 403)
        plan = self.registry.plan_for(request.generation_type)
        if plan is None:
            # Validation already succeeded, so retain an accepted request as a
            # terminal job. The composer can safely return to chat while the
            # result surface explains that this environment has no provider.
            job = create_media_generation_job(
                owner_user_id, conversation_id, request.generation_type,
                request.safe_config(), "disabled", None, "disabled",
            )
            update_media_generation_job(
                job["job_id"], status="failed",
                error_code="media_provider_not_configured",
            )
            return self.get_status(job["job_id"], owner_user_id)
        job = create_media_generation_job(
            owner_user_id, conversation_id, request.generation_type,
            request.safe_config(), self._plan_provider_id(plan),
            self.registry.model_for(request.generation_type), plan.kind,
        )
        started = time.monotonic()
        try:
            if plan.kind in {"single", "native_audio"}:
                submission = self._submit(plan, request, job["job_id"])
            else:
                # Composition remains an explicit future boundary. A real queue can
                # submit its child jobs here without altering the route contract.
                submission = self.registry.composer.compose(
                    request, job["job_id"], plan.video_provider, plan.video_audio_provider,
                )
            self._apply_submission(job["job_id"], submission)
            self._record(plan, request, "success", started)
        except MediaGenerationError:
            raise
        except CloudflareMediaError as error:
            update_media_generation_job(job["job_id"], status="failed", error_code=error.code)
            self._record(plan, request, "failure", started, error.code)
            return self.get_status(job["job_id"], owner_user_id)
        except Exception as error:
            update_media_generation_job(job["job_id"], status="failed", error_code="generation_failed")
            self._record(plan, request, "failure", started, type(error).__name__)
            return self.get_status(job["job_id"], owner_user_id)
        return self.get_status(job["job_id"], owner_user_id)

    def get_status(self, job_id, owner_user_id):
        job = get_media_generation_job(job_id)
        if job is None:
            raise MediaGenerationError("generation_not_found", "Generation job not found.", 404)
        if job["user_id"] != int(owner_user_id):
            raise MediaGenerationError("generation_forbidden", "Forbidden.", 403)
        job["artifacts"] = list_media_artifacts(job_id)
        job["cancellation_supported"] = self._job_cancellation_supported(job)
        return job

    def cancel(self, job_id, owner_user_id):
        job = self.get_status(job_id, owner_user_id)
        if job["status"] in {"completed", "failed", "cancelled"}:
            return job
        provider = self.registry._providers.get(job["provider"], self.registry._providers["disabled"])
        if not job["cancellation_supported"]:
            raise MediaGenerationError("generation_cancel_not_supported", "Generation cancellation is not supported.", 409)
        if not provider.cancel(job.get("provider_job_id")):
            raise MediaGenerationError("generation_cancel_not_supported", "Generation cancellation is not supported.", 409)
        update_media_generation_job(job_id, status="cancelled", progress=job.get("progress"))
        return self.get_status(job_id, owner_user_id)

    @staticmethod
    def _plan_provider_id(plan):
        if plan.provider:
            return plan.provider.identifier
        return f"{plan.video_provider.identifier}+{plan.video_audio_provider.identifier}"

    def _submit(self, plan, request, job_id):
        provider = plan.provider
        submit_with_model = getattr(provider, "submit_with_model", None)
        if not callable(submit_with_model):
            return provider.submit(request, job_id)
        last_error = None
        for model in self.registry.models_for(request.generation_type):
            try:
                return submit_with_model(request, job_id, model)
            except CloudflareMediaError as error:
                last_error = error
                if not error.retryable:
                    raise
        raise last_error or CloudflareMediaError()

    def _job_cancellation_supported(self, job):
        provider = self.registry._providers.get(job.get("provider"))
        return bool(provider and provider.capabilities.cancellation)

    @staticmethod
    def _apply_submission(job_id, submission):
        status = submission.status if submission.status in {"submitted", "processing", "completed"} else "submitted"
        update_media_generation_job(job_id, status=status, provider_job_id=submission.provider_job_id, progress=submission.progress)
        for artifact in submission.artifacts:
            add_media_artifact(job_id, artifact)
        if submission.artifacts and status != "completed":
            update_media_generation_job(job_id, status="completed", progress=100)

    def _record(self, plan, request, status, started, error_category=None):
        record_ai_event(
            getattr(g, "request_id", None) if has_request_context() else None,
            MediaGenerationService._plan_provider_id(plan),
            self.registry.model_for(request.generation_type) or "configured",
            f"media_{request.generation_type}"[:40], status, False,
            round((time.monotonic() - started) * 1000), error_category,
        )
