"""Configuration-driven provider selection and explicit capabilities."""

from __future__ import annotations

import os
from dataclasses import dataclass

from .models import ProviderCapabilities
from .providers import DisabledMediaProvider, MediaComposer, MediaProvider
from .cloudflare import CloudflareImageProvider
from services.model_readiness import model_is_user_eligible


def _enabled(value):
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class GenerationPlan:
    kind: str
    provider: MediaProvider | None = None
    video_provider: MediaProvider | None = None
    video_audio_provider: MediaProvider | None = None


class MediaProviderRegistry:
    def __init__(self, providers=None, composer: MediaComposer | None = None, env=None):
        source = os.environ if env is None else env
        self._env = source
        self._providers = {
            "disabled": DisabledMediaProvider(),
            "cloudflare": CloudflareImageProvider(
                account_id=source.get("CLOUDFLARE_ACCOUNT_ID", ""),
                token=source.get("CLOUDFLARE_AI_TOKEN") or source.get("CLOUDFLARE_API_TOKEN", ""),
            ),
        }
        self._providers.update(providers or {})
        self.composer = composer
        self.config = {
            "image_provider": str(source.get("IMAGE_GENERATION_PROVIDER", "disabled")).strip().lower() or "disabled",
            "video_provider": str(source.get("VIDEO_GENERATION_PROVIDER", "disabled")).strip().lower() or "disabled",
            "video_audio_provider": str(source.get("VIDEO_AUDIO_PROVIDER", "disabled")).strip().lower() or "disabled",
            "image_model": str(source.get("IMAGE_GENERATION_MODEL", "")).strip(),
            # Cloudflare models remain registered and directly smoke-testable,
            # but live credentials alone must not advertise unhealthy media.
            "cloudflare_routing_enabled": _enabled(source.get("CLOUDFLARE_AI_ROUTING_ENABLED")),
            "video_model": str(source.get("VIDEO_GENERATION_MODEL", "")).strip(),
            "video_audio_model": str(source.get("VIDEO_AUDIO_MODEL", "")).strip(),
            # Readiness only: these values are intentionally never exposed or used today.
            "inference_base_url": str(source.get("MEDIA_INFERENCE_BASE_URL", "")).strip(),
            "inference_api_key": str(source.get("MEDIA_INFERENCE_API_KEY", "")).strip(),
        }

    def provider_for(self, generation_type: str) -> MediaProvider:
        key = {
            "image": "image_provider",
            "video": "video_provider",
            "video_audio": "video_audio_provider",
        }.get(generation_type, "")
        return self._providers.get(self.config.get(key), self._providers["disabled"])

    def model_for(self, generation_type: str) -> str | None:
        if generation_type == "image" and self.config.get("image_provider") == "cloudflare":
            return self.config.get("image_model") or "@cf/black-forest-labs/flux-1-schnell"
        key = {
            "image": "image_model", "video": "video_model", "video_audio": "video_audio_model",
            "video_with_voice": "video_model",
        }.get(generation_type)
        return self.config.get(key) or None

    def models_for(self, generation_type: str) -> tuple[str, ...]:
        """Ordered, user-eligible candidates; no client-facing selector."""
        if generation_type != "image" or self.config.get("image_provider") != "cloudflare":
            model = self.model_for(generation_type)
            return (model,) if model else ()
        primary = self.model_for("image") or "@cf/black-forest-labs/flux-1-schnell"
        candidates = tuple(dict.fromkeys((
            primary,
            "@cf/leonardo/phoenix-1.0",
            "@cf/leonardo/lucid-origin",
        )))
        return tuple(
            model for model in candidates
            if model_is_user_eligible("cloudflare", model, env=self._env)
        )

    def plan_for(self, generation_type: str) -> GenerationPlan | None:
        if generation_type in {"image", "video"}:
            provider = self.provider_for(generation_type)
            capable = getattr(provider.capabilities, f"{generation_type}_generation")
            if generation_type == "image" and getattr(provider, "identifier", "") == "cloudflare":
                capable = (
                    capable
                    and bool(getattr(provider, "configured", False))
                    and self.config["cloudflare_routing_enabled"]
                    and bool(self.models_for("image"))
                )
            return GenerationPlan("single", provider=provider) if capable else None
        if generation_type != "video_with_voice":
            return None
        video = self.provider_for("video")
        if video.capabilities.video_generation and video.capabilities.video_native_audio:
            return GenerationPlan("native_audio", provider=video)
        video_audio = self.provider_for("video_audio")
        if (
            video.capabilities.video_generation
            and video_audio.capabilities.video_audio_generation
            and self.composer is not None
            and self.composer.available
        ):
            return GenerationPlan(
                "composed", video_provider=video, video_audio_provider=video_audio,
            )
        return None

    def public_capabilities(self) -> dict:
        image = self.plan_for("image") is not None
        video = self.plan_for("video") is not None
        video_voice = self.plan_for("video_with_voice")
        return {
            "image": image,
            "video": video,
            "video_with_voice": video_voice is not None,
            "supported_generation_types": [
                name for name, available in (
                    ("image", image), ("video", video),
                    ("video_with_voice", video_voice is not None),
                ) if available
            ],
            "supported_options": {
                "aspect_ratios": ["1:1", "16:9", "9:16", "4:3", "3:4"],
                "qualities": ["draft", "standard", "high"],
                "max_prompt_chars": 4000,
            },
        }
