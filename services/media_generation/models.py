"""Neutral types shared by routes, persistence, and media providers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


# These are Veyro's only public media-generation request types. Narration is
# an internal component of video_with_voice, never a standalone product mode.
GENERATION_TYPES = frozenset({"image", "video", "video_with_voice"})
TERMINAL_STATUSES = frozenset({"completed", "failed", "cancelled"})


@dataclass(frozen=True)
class ProviderCapabilities:
    image_generation: bool = False
    video_generation: bool = False
    video_audio_generation: bool = False
    video_native_audio: bool = False
    video_reference_image: bool = False
    async_generation: bool = False
    cancellation: bool = False


@dataclass(frozen=True)
class MediaGenerationRequest:
    generation_type: str
    prompt: str = ""
    negative_prompt: str | None = None
    aspect_ratio: str | None = None
    width: int | None = None
    height: int | None = None
    quality: str | None = None
    seed: int | None = None
    output_count: int | None = None
    duration_seconds: int | None = None
    reference_artifact_id: str | None = None
    narration_text: str | None = None
    narration_language: str | None = None
    narration_profile: str | None = None
    narration_speed: float | None = None
    extra: Mapping[str, Any] = field(default_factory=dict)

    def safe_config(self) -> dict[str, Any]:
        """The stored request deliberately excludes unrecognised client data."""
        return {
            key: value
            for key, value in {
                "prompt": self.prompt,
                "negative_prompt": self.negative_prompt,
                "aspect_ratio": self.aspect_ratio,
                "width": self.width,
                "height": self.height,
                "quality": self.quality,
                "seed": self.seed,
                "output_count": self.output_count,
                "duration_seconds": self.duration_seconds,
                "reference_artifact_id": self.reference_artifact_id,
                "narration_text": self.narration_text,
                "narration_language": self.narration_language,
                "narration_profile": self.narration_profile,
                "narration_speed": self.narration_speed,
            }.items()
            if value is not None and value != ""
        }


@dataclass(frozen=True)
class GeneratedArtifact:
    artifact_type: str
    mime_type: str
    storage_key: str
    byte_size: int | None = None
    width: int | None = None
    height: int | None = None
    duration_seconds: float | None = None


@dataclass(frozen=True)
class ProviderSubmission:
    status: str = "submitted"
    provider_job_id: str | None = None
    progress: int | None = None
    artifacts: tuple[GeneratedArtifact, ...] = ()
