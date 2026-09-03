"""Offline contracts for NVIDIA capability-specific adapters and gates."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from services.nvidia_embeddings import NvidiaEmbeddingProvider
from services.nvidia_models import LOCAL_API_UNAVAILABLE, nvidia_model_catalog
from services.provider_adapters import (
    build_nvidia_document_parse_payload,
    build_nvidia_translation_payload,
)
from services.provider_errors import ProviderResponseFormatError, ProviderUnavailableError


def _response(status=200, payload=None):
    response = MagicMock(status_code=status, headers={})
    response.json.return_value = payload if payload is not None else {
        "data": [{"index": 0, "embedding": [0.25, -0.5]}]
    }
    return response


@patch("services.nvidia_embeddings.requests.post")
def test_embedding_uses_documented_bounded_request_and_numeric_result(post):
    post.return_value = _response()
    result = NvidiaEmbeddingProvider("test-key", (5, 25)).embed("hello", "query")
    assert result.vectors == ((0.25, -0.5),)
    kwargs = post.call_args.kwargs
    assert kwargs["timeout"] == (5, 25)
    assert kwargs["json"] == {
        "model": "nvidia/nemotron-3-embed-1b", "input": ["hello"], "input_type": "query",
        "encoding_format": "float", "truncate": "NONE",
    }
    assert "test-key" not in str(result)


@patch("services.nvidia_embeddings.requests.post")
def test_embedding_has_safe_error_and_response_contracts(post):
    post.side_effect = requests.exceptions.ReadTimeout("Authorization: secret")
    with pytest.raises(ProviderUnavailableError) as error:
        NvidiaEmbeddingProvider("test-key").embed("hello", "query")
    assert error.value.transport_error_category == "READ_TIMEOUT"
    assert "Authorization:" not in str(error.value)
    post.side_effect = None
    post.return_value = _response(payload={"data": [{"index": 0, "embedding": []}]})
    with pytest.raises(ProviderResponseFormatError):
        NvidiaEmbeddingProvider("test-key").embed("hello", "query")


@pytest.mark.parametrize("inputs,input_type", [([], "query"), (["x"] * 17, "query"), ("", "query"), ("x", "auto")])
def test_embedding_rejects_unbounded_or_ambiguous_input_without_network(inputs, input_type):
    with patch("services.nvidia_embeddings.requests.post") as post, pytest.raises(ValueError):
        NvidiaEmbeddingProvider("test-key").embed(inputs, input_type)
    post.assert_not_called()


def test_translation_payload_requires_explicit_languages_and_no_auto_detect():
    payload = build_nvidia_translation_payload("nvidia/riva-translate-4b-instruct-v2", "hello", "en", "fr")
    assert payload["temperature"] == 0
    assert "Source language: en" in payload["messages"][1]["content"]
    assert "auto-detect" in payload["messages"][0]["content"]
    with pytest.raises(ValueError):
        build_nvidia_translation_payload("model", "hello", "", "fr")


def test_parse_payload_accepts_only_small_supported_images():
    payload = build_nvidia_document_parse_payload("nvidia/nemotron-parse", "read", "YWJj", "image/png")
    assert payload["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    with pytest.raises(ValueError):
        build_nvidia_document_parse_payload("nvidia/nemotron-parse", "read", "YWJj", "application/pdf")


def test_catalog_preserves_per_capability_gating_and_marks_asr_unavailable():
    catalog = nvidia_model_catalog()
    lightning = next(item for item in catalog if item["key"] == "nvidia_nemotron_35_lightning")
    kimi = next(item for item in catalog if item["key"] == "nvidia_kimi_k3")
    asr = next(item for item in catalog if item["key"] == "nvidia_canary_1b_asr")
    assert lightning["live_verified_capabilities"] == ["reasoning", "text"]
    assert kimi["live_verified_capabilities"] == []
    assert asr["readiness"] == LOCAL_API_UNAVAILABLE
    assert asr["hosted_model_id"] is None
