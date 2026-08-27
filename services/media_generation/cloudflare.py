"""Cloudflare Workers AI image adapter.

It is deliberately server-only and writes the returned image to Veyro's local
media result store before a completed job is reported.  A successful upstream
response is never converted into a placeholder artifact.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path

import requests

from .models import GeneratedArtifact, ProviderCapabilities, ProviderSubmission
from .providers import MediaProvider
from services.model_router import ProviderCooldown


class CloudflareMediaError(RuntimeError):
    def __init__(self, code="provider_unavailable", retryable=True, status_code=0):
        self.code = code
        self.retryable = retryable
        self.status_code = int(status_code or 0)
        super().__init__(code)


class CloudflareImageProvider(MediaProvider):
    identifier = "cloudflare"
    capabilities = ProviderCapabilities(image_generation=True, async_generation=False)

    def __init__(self, account_id=None, token=None, timeout_seconds=None, media_root=None, cooldown=None):
        self.account_id = account_id or os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
        self.token = token or os.getenv("CLOUDFLARE_AI_TOKEN") or os.getenv("CLOUDFLARE_API_TOKEN", "")
        self.timeout_seconds = int(timeout_seconds or os.getenv("CLOUDFLARE_IMAGE_TIMEOUT_SECONDS", "25"))
        self.media_root = Path(media_root or os.getenv("VEYRO_MEDIA_ROOT", "generated_media"))
        self.cooldown = cooldown or ProviderCooldown(
            os.getenv("VEYRO_PROVIDER_FAILURE_THRESHOLD", 2),
            os.getenv("VEYRO_PROVIDER_COOLDOWN_SECONDS", 30),
        )

    @property
    def configured(self):
        return bool(self.account_id.strip() and self.token.strip())

    def submit(self, request, job_id):
        return self.submit_with_model(
            request, job_id,
            os.getenv("IMAGE_GENERATION_MODEL", "@cf/black-forest-labs/flux-1-schnell"),
        )

    def submit_with_model(self, request, job_id, model):
        if not self.configured:
            raise CloudflareMediaError("provider_not_configured", retryable=False)
        if not self.cooldown.is_available(self.identifier, model):
            raise CloudflareMediaError("provider_unavailable")
        payload = {"prompt": request.prompt}
        if request.negative_prompt:
            payload["negative_prompt"] = request.negative_prompt
        if request.width and request.height:
            payload.update({"width": request.width, "height": request.height})
        if request.seed is not None:
            payload["seed"] = request.seed
        if request.output_count is not None:
            payload["num_outputs"] = request.output_count
        try:
            response = requests.post(
                f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/ai/run/{model}",
                headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
                json=payload,
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as error:
            self.cooldown.record_transient_failure(self.identifier, model)
            raise CloudflareMediaError("provider_unavailable") from None
        if response.status_code == 429 or response.status_code >= 500:
            self.cooldown.record_transient_failure(self.identifier, model)
            raise CloudflareMediaError("provider_unavailable", status_code=response.status_code)
        if response.status_code in {401, 403}:
            raise CloudflareMediaError("provider_not_configured", retryable=False, status_code=response.status_code)
        if response.status_code != 200:
            raise CloudflareMediaError("invalid_generation_request", retryable=False, status_code=response.status_code)
        image_bytes, mime_type = self._image_result(response)
        self.cooldown.record_success(self.identifier, model)
        suffix = ".jpg" if mime_type == "image/jpeg" else ".webp" if mime_type == "image/webp" else ".png"
        self.media_root.mkdir(parents=True, exist_ok=True)
        target = self.media_root / f"{job_id}{suffix}"
        target.write_bytes(image_bytes)
        return ProviderSubmission(
            status="completed", provider_job_id=job_id, progress=100,
            artifacts=(GeneratedArtifact("image", mime_type, str(target), byte_size=len(image_bytes)),),
        )

    @staticmethod
    def _image_result(response):
        mime_type = (response.headers.get("content-type") or "").split(";", 1)[0].lower()
        if mime_type.startswith("image/") and response.content:
            return response.content, mime_type
        try:
            payload = response.json()
            result = payload.get("result") if isinstance(payload, dict) else None
            encoded = result.get("image") if isinstance(result, dict) else None
            if isinstance(encoded, str):
                return base64.b64decode(encoded, validate=True), "image/png"
        except (ValueError, TypeError):
            pass
        raise CloudflareMediaError("malformed_provider_response", status_code=response.status_code)
