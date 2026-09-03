"""Central readiness and eligibility policy for experimental Veyro models.

This module intentionally stores only bounded operational metadata.  It never
stores prompts, responses, upstream bodies, credentials, or provider URLs.
"""

from __future__ import annotations

import base64
import io
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone

from PIL import Image, ImageDraw

from services.nvidia_models import (
    NVIDIA_TARGET_MODELS,
    nvidia_lightning_think_live_verified,
    nvidia_live_verified_capabilities,
)

UNCONFIGURED = "UNCONFIGURED"
DISABLED = "DISABLED"
UNVERIFIED = "UNVERIFIED"
HEALTHY = "HEALTHY"
DEGRADED = "DEGRADED"
UNHEALTHY = "UNHEALTHY"
COOLDOWN = "COOLDOWN"
LICENSE_REQUIRED = "LICENSE_REQUIRED"
USABLE_STATES = frozenset({HEALTHY, DEGRADED})
SMOKE_TEST_COOLDOWN_SECONDS = 30


@dataclass(frozen=True)
class RegisteredModel:
    key: str
    provider: str
    model_id: str
    task_classes: tuple[str, ...]
    roles: tuple[str, ...]
    initial_health: str
    initial_failure_class: str | None = None
    requires_license: bool = False
    capabilities: tuple[str, ...] = ()


REGISTERED_MODELS = (
    RegisteredModel("cloudflare_glm_47_flash", "cloudflare", "@cf/zai-org/glm-4.7-flash", ("text_fast",), ("FAST_CHAT",), UNHEALTHY, "timeout"),
    RegisteredModel("cloudflare_gemma_4_26b", "cloudflare", "@cf/google/gemma-4-26b-a4b-it", ("text_general", "vision"), ("GENERAL_CHAT", "VISION", "OCR", "DOCUMENT_UNDERSTANDING", "UI_SCREENSHOT_ANALYSIS"), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("cloudflare_nemotron_3_120b", "cloudflare", "@cf/nvidia/nemotron-3-120b-a12b", ("text_reasoning",), ("HARD_REASONING",), UNVERIFIED),
    RegisteredModel("cloudflare_llama_vision", "cloudflare", "@cf/meta/llama-3.2-11b-vision-instruct", ("vision",), ("VISION", "VISION_FALLBACK"), LICENSE_REQUIRED, "license_required", True),
    RegisteredModel("cloudflare_flux_schnell", "cloudflare", "@cf/black-forest-labs/flux-1-schnell", ("image_generation",), ("FAST_IMAGE_GENERATION",), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("cloudflare_leonardo_phoenix", "cloudflare", "@cf/leonardo/phoenix-1.0", ("image_generation",), ("QUALITY_IMAGE_GENERATION",), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("cloudflare_leonardo_lucid", "cloudflare", "@cf/leonardo/lucid-origin", ("image_generation",), ("CREATIVE_IMAGE_GENERATION", "IMAGE_FALLBACK"), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("bluesminds_glm_51", "bluesminds", "z-ai/glm-5.1", ("text_general", "text_reasoning"), ("GENERAL_CHAT", "CODING", "REASONING"), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("bluesminds_deepseek_r1", "bluesminds", "deepseek-r1", ("text_reasoning",), ("HARD_REASONING",), UNHEALTHY, "provider_unavailable"),
    RegisteredModel("bluesminds_deepseek_v3", "bluesminds", "deepseek-v3", ("text_fast", "text_general"), ("GENERAL_CHAT", "CODING", "FAST_FALLBACK"), UNHEALTHY, "invalid_request"),
    RegisteredModel("nvidia_nemotron_35_lightning", "nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b", ("text_fast", "text_general", "text_reasoning"), ("FAST_CHAT", "GENERAL_CHAT", "REASONING", "THINKING"), UNVERIFIED),
)
_NVIDIA_TASKS_BY_CAPABILITY = {
    "text": ("text_fast", "text_general"), "reasoning": ("text_reasoning",),
    "vision": ("vision",), "image_generation": ("image_generation",),
    "video_understanding": ("video_understanding",), "video_generation": ("video_generation",),
    "embedding": ("embedding",), "translation": ("translation",),
    "asr": ("asr",), "document_parse": ("document_parse",),
}
_CAPABILITY_BY_TASK = {
    task: capability
    for capability, tasks in _NVIDIA_TASKS_BY_CAPABILITY.items() for task in tasks
}
REGISTERED_MODELS = tuple(item for item in REGISTERED_MODELS if item.provider != "nvidia") + tuple(
    RegisteredModel(
        definition.key, "nvidia", definition.hosted_model_id or "",
        tuple(task for capability in definition.capabilities for task in _NVIDIA_TASKS_BY_CAPABILITY.get(capability, ())),
        tuple(capability.upper() for capability in definition.capabilities),
        UNVERIFIED, capabilities=definition.capabilities,
    )
    for definition in NVIDIA_TARGET_MODELS if definition.hosted_model_id
)
MODELS_BY_KEY = {item.key: item for item in REGISTERED_MODELS}
MODELS_BY_PROVIDER_ID = {(item.provider, item.model_id): item for item in REGISTERED_MODELS}


def _flag(value):
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _provider_configured(provider, env):
    if provider == "cloudflare":
        return bool(str(env.get("CLOUDFLARE_ACCOUNT_ID", "")).strip() and str(env.get("CLOUDFLARE_AI_TOKEN") or env.get("CLOUDFLARE_API_TOKEN") or "").strip())
    if provider == "bluesminds":
        return bool(str(env.get("BLUESMINDS_API_KEY", "")).strip())
    if provider == "nvidia":
        return bool(str(env.get("NVIDIA_API_KEY", "")).strip())
    return False


def _provider_routing_enabled(provider, env):
    if provider == "cloudflare":
        return _flag(env.get("CLOUDFLARE_AI_ROUTING_ENABLED"))
    if provider == "bluesminds":
        return _flag(env.get("BLUESMINDS_ROUTING_ENABLED"))
    if provider == "nvidia":
        return _flag(env.get("NVIDIA_ROUTING_ENABLED"))
    return False


def _license_ready(definition, env):
    return not definition.requires_license or _flag(env.get("CLOUDFLARE_LLAMA_VISION_LICENSE_ACCEPTED"))


def _capabilities_for(definition):
    return definition.capabilities or tuple(
        dict.fromkeys(_CAPABILITY_BY_TASK[task] for task in definition.task_classes if task in _CAPABILITY_BY_TASK)
    )


def _timestamp_is_future(value):
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed > datetime.now(timezone.utc)
    except (TypeError, ValueError):
        # A malformed operational timestamp must never make a model routable.
        return True


def _runtime_health(definition, row, configured, license_ready, cooldown=None):
    if not configured:
        return UNCONFIGURED
    if not license_ready:
        return LICENSE_REQUIRED
    state = (row or {}).get("health_state") or definition.initial_health
    if _timestamp_is_future((row or {}).get("cooldown_until")):
        return COOLDOWN
    if cooldown is not None and not cooldown.is_available(definition.provider, definition.model_id):
        return COOLDOWN
    return state if state in {UNVERIFIED, HEALTHY, DEGRADED, UNHEALTHY, DISABLED} else UNVERIFIED


def nvidia_capability_status(model_key, capability, env=None, cooldown=None):
    """Readiness for one NVIDIA function; a model-level success is insufficient."""
    definition = MODELS_BY_KEY.get(model_key)
    if definition is None or definition.provider != "nvidia" or capability not in _capabilities_for(definition):
        return None
    source = os.environ if env is None else env
    from services.admin_repository import (
        get_ai_model_capability_readiness,
        get_ai_model_readiness,
    )
    capability_row = get_ai_model_capability_readiness(model_key, capability) or {}
    legacy_row = get_ai_model_readiness(model_key) or {}
    configured = _provider_configured("nvidia", source)
    routing_enabled = _provider_routing_enabled("nvidia", source)
    # Lightning's historical approvals predate this table. They remain a
    # narrow compatibility exception; every newly integrated capability needs
    # its own row.
    is_legacy_lightning = model_key == "nvidia_nemotron_35_lightning"
    row = capability_row if capability_row else legacy_row if is_legacy_lightning else {}
    health = _runtime_health(definition, row, configured, True, cooldown)
    static_verified = capability in nvidia_live_verified_capabilities(model_key)
    live_verified = bool(row.get("live_verified")) and (bool(capability_row) or static_verified)
    if capability == "reasoning" and is_legacy_lightning:
        live_verified = live_verified and nvidia_lightning_think_live_verified()
    user_routing_enabled = bool(row.get("user_routing_enabled"))
    return {
        "capability": capability, "configured": configured,
        "routing_enabled": routing_enabled, "live_verified": live_verified,
        "user_routing_enabled": user_routing_enabled, "health_state": health,
        "user_eligible": bool(configured and routing_enabled and live_verified and user_routing_enabled and health in USABLE_STATES),
        "last_failure_class": row.get("last_failure_class"),
    }


def model_status(model_key, env=None, cooldown=None):
    definition = MODELS_BY_KEY.get(model_key)
    if definition is None:
        return None
    source = os.environ if env is None else env
    # Keep the static provider module importable in isolated configuration
    # processes; database access happens only when status is actually read.
    from services.admin_repository import get_ai_model_readiness
    row = get_ai_model_readiness(model_key) or {}
    configured = _provider_configured(definition.provider, source)
    license_ready = _license_ready(definition, source)
    health_state = _runtime_health(definition, row, configured, license_ready, cooldown)
    live_verified = bool(row.get("live_verified", False))
    capabilities = _capabilities_for(definition)
    if definition.provider == "nvidia":
        capability_details = {
            capability: nvidia_capability_status(definition.key, capability, env=source, cooldown=cooldown)
            for capability in capabilities
        }
        capability_verification = {
            capability: bool(details and details["live_verified"])
            for capability, details in capability_details.items()
        }
    else:
        capability_details = {}
        capability_verification = {capability: live_verified for capability in capabilities}
    reasoning_live_verified = capability_verification.get("reasoning", live_verified)
    user_routing_enabled = bool(row.get("user_routing_enabled", False))
    eligible = bool(
        configured and _provider_routing_enabled(definition.provider, source)
        and live_verified and license_ready and user_routing_enabled
        and health_state in USABLE_STATES
    )
    return {
        "key": definition.key,
        "provider": definition.provider,
        "model_id": definition.model_id,
        "task_classes": list(definition.task_classes),
        "roles": list(definition.roles),
        "configured": configured,
        "routing_enabled": _provider_routing_enabled(definition.provider, source),
        "live_verified": live_verified,
        "live_verified_capabilities": sorted(
            name for name, verified in capability_verification.items() if verified
        ),
        "capability_verification": capability_verification,
        "user_routing_enabled_capabilities": sorted(
            capability for capability, details in capability_details.items()
            if details and details["user_routing_enabled"]
        ) if definition.provider == "nvidia" else sorted(capability_verification if user_routing_enabled else ()),
        "text_live_verified": live_verified,
        "reasoning_live_verified": reasoning_live_verified,
        "license_ready": license_ready,
        "health_state": health_state,
        "user_routing_enabled": user_routing_enabled,
        "user_eligible": eligible,
        "last_checked_at": row.get("last_checked_at"),
        "last_success_at": row.get("last_success_at"),
        "last_failure_at": row.get("last_failure_at"),
        "last_failure_class": row.get("last_failure_class") or definition.initial_failure_class,
        "cooldown_until": row.get("cooldown_until"),
        "requests": int(row.get("requests") or 0),
        "successes": int(row.get("successes") or 0),
        "retryable_failures": int(row.get("retryable_failures") or 0),
        "fallbacks": int(row.get("fallbacks") or 0),
        "approx_latency_ms": row.get("approx_latency_ms"),
    }


def registered_model_statuses(env=None, cooldown=None):
    return [model_status(item.key, env=env, cooldown=cooldown) for item in REGISTERED_MODELS]


def model_for(provider, model_id):
    return MODELS_BY_PROVIDER_ID.get((provider, model_id))


def model_is_user_eligible(provider, model_id, env=None, cooldown=None, task=None):
    definition = model_for(provider, model_id)
    if definition is None:
        return False
    capability = _CAPABILITY_BY_TASK.get(task)
    if provider == "nvidia" and capability:
        details = nvidia_capability_status(definition.key, capability, env=env, cooldown=cooldown)
        return bool(details and details["user_eligible"])
    status = model_status(definition.key, env=env, cooldown=cooldown)
    if not status["user_eligible"]:
        return False
    if capability and not status["capability_verification"].get(capability, False):
        return False
    return True


def enablement_reason(status):
    if not status["configured"]:
        return "Provider is not configured."
    if not status["license_ready"]:
        return "License/access required."
    if not status["routing_enabled"]:
        return "Provider routing is disabled."
    if not status["live_verified"]:
        return "Live verification required."
    if status["health_state"] not in USABLE_STATES:
        return "Provider is not healthy."
    return None


def set_user_routing(model_key, enabled, actor_user_id, env=None):
    status = model_status(model_key, env=env)
    if status is None:
        raise KeyError(model_key)
    if enabled:
        reason = enablement_reason(status)
        if reason:
            raise ValueError(reason)
    from services.admin_repository import update_ai_model_readiness
    update_ai_model_readiness(model_key, user_routing_enabled=bool(enabled), updated_by=actor_user_id)
    return model_status(model_key, env=env)


def set_nvidia_capability_routing(model_key, capability, enabled, actor_user_id, env=None):
    """Explicitly enable one independently verified NVIDIA capability."""
    status = nvidia_capability_status(model_key, capability, env=env)
    if status is None:
        raise KeyError(f"{model_key}:{capability}")
    if enabled:
        if not status["configured"]:
            raise ValueError("Provider is not configured.")
        if not status["routing_enabled"]:
            raise ValueError("Provider routing is disabled.")
        if not status["live_verified"]:
            raise ValueError("Capability live verification required.")
        if status["health_state"] not in USABLE_STATES:
            raise ValueError("Provider is not healthy.")
    from services.admin_repository import update_ai_model_capability_readiness
    update_ai_model_capability_readiness(
        model_key, capability, user_routing_enabled=bool(enabled), updated_by=actor_user_id,
    )
    return nvidia_capability_status(model_key, capability, env=env)


def _synthetic_ocr_image():
    image = Image.new("RGB", (360, 90), "white")
    ImageDraw.Draw(image).text((12, 32), "VEYRO OCR 4821", fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return base64.b64encode(output.getvalue()).decode("ascii")


def _failure_class(error):
    code = str(getattr(error, "code", ""))
    if code == "malformed_provider_response":
        return "malformed_response", False
    if code == "provider_not_configured":
        return "authentication_error", False
    if isinstance(error, TimeoutError):
        return "timeout", True
    status = int(getattr(error, "status_code", 0) or 0)
    if status == 429:
        return "rate_limited", True
    if status in {401, 403}:
        return "authentication_error", False
    if status >= 500:
        return "provider_unavailable", True
    if status == 400:
        return "invalid_request", False
    if isinstance(error, (ValueError, TypeError, KeyError)):
        return "malformed_response", False
    if status == 0:
        return "unknown_provider_error", True
    return "model_unavailable", False


def run_model_smoke_test(model_key, actor_user_id, env=None):
    """Run an approved, prompt-free-from-client health test and persist safe state."""
    definition = MODELS_BY_KEY.get(model_key)
    if definition is None:
        raise KeyError(model_key)
    source = os.environ if env is None else env
    from services.admin_repository import update_ai_model_readiness
    status = model_status(model_key, env=source)
    started = time.monotonic()
    if not status["configured"]:
        update_ai_model_readiness(model_key, health_state=UNCONFIGURED, last_failure_class="provider_unavailable", checked=True, updated_by=actor_user_id)
        return model_status(model_key, env=source)
    if not status["license_ready"]:
        update_ai_model_readiness(model_key, health_state=LICENSE_REQUIRED, last_failure_class="license_required", checked=True, updated_by=actor_user_id)
        return model_status(model_key, env=source)
    try:
        from services import ai
        if "vision" in definition.task_classes:
            reply = ai._run_vision_provider(definition.provider, definition.model_id, "What exact text is visible in this image?", [{"image_base64": _synthetic_ocr_image(), "mime_type": "image/png"}], "admin_model_smoke")
        elif "image_generation" in definition.task_classes:
            from services.media_generation.cloudflare import CloudflareImageProvider
            from services.media_generation.models import MediaGenerationRequest
            import tempfile
            from pathlib import Path
            with tempfile.TemporaryDirectory(prefix="veyro-model-smoke-") as root:
                provider = CloudflareImageProvider(media_root=root)
                request = MediaGenerationRequest(generation_type="image", prompt="A small blue cube on a plain white background")
                submission = provider.submit_with_model(request, "smoke", definition.model_id)
                if not submission.artifacts or not Path(submission.artifacts[0].storage_path).is_file():
                    raise ValueError("No image artifact returned.")
                reply = "image artifact accepted"
        else:
            reply = ai._run_text_provider(definition.provider, definition.model_id, [{"role": "user", "content": "Reply with exactly:\nVEYRO_OK"}], 0, 32, "admin_model_smoke")
        if "vision" in definition.task_classes:
            if not isinstance(reply, str) or "VEYRO OCR 4821" not in reply.upper():
                raise ValueError("Vision smoke test did not return the expected marker.")
        elif "image_generation" not in definition.task_classes:
            if not isinstance(reply, str) or reply.strip() != "VEYRO_OK":
                raise ValueError("Text smoke test did not return the expected marker.")
    except Exception as error:
        category, retryable = _failure_class(error)
        update_ai_model_readiness(
            model_key, health_state=UNHEALTHY, live_verified=False,
            last_failure_class=category, checked=True, failed=True,
            retryable_failure=retryable,
            cooldown_seconds=SMOKE_TEST_COOLDOWN_SECONDS if retryable else None,
            approx_latency_ms=round((time.monotonic() - started) * 1000),
            updated_by=actor_user_id,
        )
        return model_status(model_key, env=source)
    update_ai_model_readiness(
        model_key, health_state=HEALTHY, live_verified=True, checked=True,
        succeeded=True, clear_cooldown=True,
        approx_latency_ms=round((time.monotonic() - started) * 1000),
        updated_by=actor_user_id,
    )
    return model_status(model_key, env=source)
