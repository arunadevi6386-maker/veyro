"""Provider contracts. Real adapters belong here, never in Flask routes."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .models import MediaGenerationRequest, ProviderCapabilities, ProviderSubmission


class MediaProvider(ABC):
    identifier = "unknown"
    capabilities = ProviderCapabilities()

    @abstractmethod
    def submit(self, request: MediaGenerationRequest, job_id: str) -> ProviderSubmission:
        raise NotImplementedError

    def cancel(self, provider_job_id: str | None) -> bool:
        return False


class DisabledMediaProvider(MediaProvider):
    """Safe default: no fake media and no network calls."""

    identifier = "disabled"
    capabilities = ProviderCapabilities()

    def submit(self, request: MediaGenerationRequest, job_id: str) -> ProviderSubmission:
        raise RuntimeError("disabled provider must not receive submissions")


class MediaComposer(ABC):
    """Future video+narration composition boundary; no composer is installed today."""

    available = False

    @abstractmethod
    def compose(
        self,
        request: MediaGenerationRequest,
        job_id: str,
        video_provider: MediaProvider,
        video_audio_provider: MediaProvider,
    ) -> ProviderSubmission:
        raise NotImplementedError
