"""Bounded NVIDIA embeddings client, separate from text completions."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from services.nvidia_provider import _transport_error_category
from services.provider_errors import (
    ProviderResponseFormatError,
    ProviderUnavailableError,
    raise_normalized_provider_error,
)


NVIDIA_EMBEDDINGS_URL = "https://integrate.api.nvidia.com/v1/embeddings"
NVIDIA_EMBEDDING_MODEL_ID = "nvidia/nemotron-3-embed-1b"
MAX_EMBEDDING_INPUTS = 16
MAX_EMBEDDING_INPUT_CHARS = 16_000


@dataclass(frozen=True)
class ProviderEmbeddingResult:
    provider: str
    model: str
    vectors: tuple[tuple[float, ...], ...]
    input_type: str


class NvidiaEmbeddingProvider:
    def __init__(self, api_key, timeout_seconds=(5, 25), base_url=NVIDIA_EMBEDDINGS_URL):
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.base_url = base_url

    @property
    def configured(self):
        return bool(self.api_key and str(self.api_key).strip())

    def embed(self, inputs, input_type, model=NVIDIA_EMBEDDING_MODEL_ID):
        if not self.configured:
            raise ProviderUnavailableError("nvidia", "embedding")
        if input_type not in {"query", "passage"}:
            raise ValueError("input_type must be query or passage.")
        if isinstance(inputs, str):
            inputs = [inputs]
        if not isinstance(inputs, (list, tuple)) or not 1 <= len(inputs) <= MAX_EMBEDDING_INPUTS:
            raise ValueError("Embedding input batch is outside Veyro's safe range.")
        values = []
        for value in inputs:
            if not isinstance(value, str) or not value.strip() or len(value) > MAX_EMBEDDING_INPUT_CHARS:
                raise ValueError("Embedding input is invalid or too large.")
            values.append(value)
        try:
            response = requests.post(
                self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", "Accept": "application/json"},
                json={"model": model, "input": values, "input_type": input_type, "encoding_format": "float", "truncate": "NONE"},
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as error:
            raise ProviderUnavailableError("nvidia", "embedding", transport_error_category=_transport_error_category(error)) from None
        if response.status_code != 200:
            raise_normalized_provider_error("nvidia", "embedding", response)
        try:
            data = response.json().get("data")
            if not isinstance(data, list) or len(data) != len(values):
                raise ValueError
            ordered = sorted(data, key=lambda item: item["index"])
            vectors = tuple(tuple(float(number) for number in item["embedding"]) for item in ordered)
            if not all(vector for vector in vectors):
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError):
            raise ProviderResponseFormatError("nvidia", "embedding", response.status_code) from None
        return ProviderEmbeddingResult("nvidia", model, vectors, input_type)
