"""Mock-only NVIDIA provider and readiness tests; no live API calls."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from services import ai
from services.nvidia_models import (
    NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID,
    REGISTERED,
    nvidia_model_catalog,
)
from services.nvidia_provider import (
    DEFAULT_NVIDIA_REASONING_BUDGET,
    MAX_NVIDIA_REASONING_BUDGET,
    NvidiaChatProvider,
    NvidiaReasoningOptions,
)
from services.provider_errors import (
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderRateLimitError,
    ProviderResponseFormatError,
    ProviderUnavailableError,
)
from services.model_router import ModelCandidate, ProviderCooldown, TEXT_GENERAL


def _response(status_code=200, payload=None, headers=None):
    response = MagicMock(status_code=status_code, headers=headers or {})
    response.json.return_value = payload if payload is not None else {
        "choices": [{"message": {"content": "NVIDIA_OK"}}]
    }
    return response


@patch("services.nvidia_provider.requests.post")
def test_nvidia_text_completion_uses_authorization_timeout_and_safe_payload(post):
    post.return_value = _response()
    provider = NvidiaChatProvider("unit-test-key", ai.NVIDIA_TIMEOUT_SECONDS)
    reply = provider.complete(
        {"model": "configured-model", "messages": [{"role": "user", "content": "hi"}], "stream": False},
        "text_general",
    )

    assert reply.final_text == "NVIDIA_OK"
    assert reply.provider == "nvidia"
    kwargs = post.call_args.kwargs
    assert kwargs["timeout"] == (5, 25)
    assert kwargs["headers"]["Authorization"].startswith("Bearer ")
    assert kwargs["headers"]["Authorization"] != "Bearer "
    assert kwargs["json"]["model"] == "configured-model"
    assert "chat_template_kwargs" not in kwargs["json"]
    assert "reasoning_budget" not in kwargs["json"]


def test_nvidia_timeout_policy_has_bounded_connect_and_read_values():
    assert ai.NVIDIA_CONNECT_TIMEOUT_SECONDS == 5
    assert ai.NVIDIA_READ_TIMEOUT_SECONDS == 25
    assert ai.NVIDIA_TIMEOUT_SECONDS == (5, 25)
    assert ai.NVIDIA_READ_TIMEOUT_SECONDS < ai.GUNICORN_WORKER_TIMEOUT_SECONDS


@patch("services.nvidia_provider.requests.post")
def test_nvidia_think_request_uses_typed_option_and_bounded_budget(post):
    post.return_value = _response()
    reply = NvidiaChatProvider("unit-test-key", 12).complete(
        {"model": "configured-model", "messages": [], "max_tokens": 1024, "stream": False},
        "text_reasoning",
        reasoning=NvidiaReasoningOptions(enabled=True),
    )

    assert reply.final_text == "NVIDIA_OK"
    payload = post.call_args.kwargs["json"]
    assert payload["chat_template_kwargs"] == {"enable_thinking": True}
    assert payload["reasoning_budget"] == DEFAULT_NVIDIA_REASONING_BUDGET
    assert payload["reasoning_budget"] <= MAX_NVIDIA_REASONING_BUDGET


@pytest.mark.parametrize("budget", [0, -1, MAX_NVIDIA_REASONING_BUDGET + 1, True, "512"])
def test_nvidia_think_budget_rejects_invalid_values_without_requests(budget):
    with patch("services.nvidia_provider.requests.post") as post, pytest.raises(ValueError):
        NvidiaChatProvider("unit-test-key", 12).complete(
            {"model": "configured-model", "messages": [], "max_tokens": 1024},
            "text_reasoning",
            reasoning=NvidiaReasoningOptions(enabled=True, budget=budget),
        )
    post.assert_not_called()


def test_nvidia_think_budget_must_leave_room_for_the_final_answer():
    with pytest.raises(ValueError, match="max_tokens"):
        NvidiaReasoningOptions(enabled=True, budget=512).resolved_budget(512)
    with pytest.raises(ValueError, match="requires Think mode"):
        NvidiaReasoningOptions(enabled=False, budget=512).resolved_budget(1024)


@patch("services.nvidia_provider.requests.post")
def test_nvidia_reasoning_content_is_discarded_and_final_content_is_returned(post):
    private_trace = "private reasoning that must never be returned"
    post.return_value = _response(payload={
        "choices": [{"message": {"content": "Final answer", "reasoning_content": private_trace}}]
    })

    reply = NvidiaChatProvider("unit-test-key", 12).complete(
        {"model": "configured-model", "messages": [], "max_tokens": 1024},
        "text_reasoning",
        reasoning=NvidiaReasoningOptions(enabled=True),
    )

    assert reply.final_text == "Final answer"
    assert reply.reasoning_present is True
    assert private_trace not in reply.final_text


@patch("services.nvidia_provider.requests.post")
def test_nvidia_vision_payload_is_sent_without_route_specific_http_logic(post):
    post.return_value = _response(payload={"choices": [{"message": {"content": "a cat"}}]})
    with patch.object(ai, "NVIDIA_API_KEY", "unit-test-key"):
        assert ai.nvidia_vision_many(
            "What is shown?",
            [{"image_base64": "abc", "mime_type": "image/jpeg"}],
            "configured-vision-model",
        ) == "a cat"

    payload = post.call_args.kwargs["json"]
    assert payload["model"] == "configured-vision-model"
    assert payload["messages"][1]["content"][1]["type"] == "image_url"


@pytest.mark.parametrize("status", [401, 403, 500, 503])
@patch("services.nvidia_provider.requests.post")
def test_nvidia_auth_and_server_errors_are_safe_and_fallback_compatible(post, status):
    post.return_value = _response(status_code=status)
    expected_error = ProviderAuthenticationError if status in {401, 403} else ProviderUnavailableError
    with pytest.raises(expected_error) as error:
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")
    assert error.value.status_code == status
    assert "unit-test-key" not in str(error.value)


@patch("services.nvidia_provider.requests.post")
def test_nvidia_429_has_bounded_retry_after(post):
    post.return_value = _response(status_code=429, headers={"Retry-After": "5"})
    with pytest.raises(ProviderRateLimitError) as error:
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")
    assert error.value.retry_after == 5

    post.return_value = _response(status_code=429, headers={"Retry-After": "600"})
    with pytest.raises(ProviderRateLimitError) as error:
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")
    assert error.value.retry_after is None


@patch("services.nvidia_provider.requests.post")
def test_nvidia_invalid_request_does_not_become_retryable(post):
    post.return_value = _response(status_code=400)
    with pytest.raises(ProviderInvalidRequestError):
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")


@pytest.mark.parametrize(
    ("failure", "category"),
    (
        (requests.exceptions.ConnectTimeout("Authorization: secret"), "CONNECT_TIMEOUT"),
        (requests.exceptions.ReadTimeout("Authorization: secret"), "READ_TIMEOUT"),
        (requests.exceptions.ConnectionError("Authorization: secret"), "CONNECTION_ERROR"),
        (requests.exceptions.SSLError("Authorization: secret"), "SSL_ERROR"),
        (requests.exceptions.ProxyError("Authorization: secret"), "PROXY_ERROR"),
        (requests.exceptions.TooManyRedirects("Authorization: secret"), "TOO_MANY_REDIRECTS"),
        (requests.exceptions.HTTPError("Authorization: secret"), "HTTP_TRANSPORT_ERROR"),
        (requests.RequestException("Authorization: secret"), "REQUEST_EXCEPTION_OTHER"),
    ),
)
@patch("services.nvidia_provider.requests.post")
def test_nvidia_transport_failures_are_safe_and_classified(post, failure, category):
    post.side_effect = failure
    with pytest.raises(ProviderUnavailableError) as error:
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")
    assert error.value.transport_error_category == category
    assert "unit-test-key" not in str(error.value)
    assert "Authorization:" not in str(error.value)


def test_nvidia_transport_failure_log_uses_only_the_safe_category():
    error = ProviderUnavailableError(
        "nvidia",
        "text_general",
        transport_error_category="READ_TIMEOUT",
    )
    with patch("builtins.print") as print_mock:
        ai._log_provider_failure("nvidia", "text_general", 503, error)

    logged = " ".join(
        str(value)
        for call in print_mock.call_args_list
        for value in call.args
    )
    assert "transport_error_category=READ_TIMEOUT" in logged
    assert "Authorization:" not in logged
    assert "unit-test-key" not in logged


def test_nvidia_transport_category_survives_the_final_router_unavailable_error():
    class _NvidiaOnlyRouter:
        cooldown = ProviderCooldown()

        def route(self, task):
            return (
                ModelCandidate(
                    "nvidia", "configured-model", task,
                    "test", "test", True, True, True,
                ),
            )

    transport_error = ProviderUnavailableError(
        "nvidia",
        TEXT_GENERAL,
        transport_error_category="PROXY_ERROR",
    )
    with patch.object(ai, "_MODEL_ROUTER", _NvidiaOnlyRouter()), patch(
        "services.ai.nvidia_text", side_effect=transport_error,
    ), pytest.raises(ProviderUnavailableError) as caught:
        ai.complete_text([], request_class=TEXT_GENERAL)

    assert caught.value.transport_error_category == "PROXY_ERROR"


@patch("services.nvidia_provider.requests.post")
def test_nvidia_malformed_or_missing_content_is_safe(post):
    post.return_value = _response(payload={"choices": []})
    with pytest.raises(ProviderResponseFormatError):
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")

    post.return_value = _response()
    post.return_value.json.side_effect = ValueError("bad json")
    with pytest.raises(ProviderResponseFormatError):
        NvidiaChatProvider("unit-test-key", 12).complete({}, "text_general")


def test_nvidia_is_unavailable_without_a_key_and_does_not_make_a_request():
    with patch("services.nvidia_provider.requests.post") as post:
        with pytest.raises(ProviderUnavailableError):
            NvidiaChatProvider(None, 12).complete({}, "text_general")
    post.assert_not_called()


def test_nvidia_target_catalog_is_registered_but_not_routable():
    catalog = nvidia_model_catalog({
        "NVIDIA_NEMOTRON_35_LIGHTNING_MODEL": NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID
    })
    lightning = next(item for item in catalog if item["key"] == "nvidia_nemotron_35_lightning")
    assert lightning["model_id_configured"] is True
    assert lightning["capabilities"] == ["text", "chat", "reasoning"]
    assert lightning["readiness"] == REGISTERED
    assert lightning["live_verified"] is False
    assert lightning["reasoning_live_verified"] is True
    assert lightning["user_routing_eligible"] is False


def test_lightning_model_id_rejects_an_unverified_override():
    catalog = nvidia_model_catalog({"NVIDIA_NEMOTRON_35_LIGHTNING_MODEL": "other-model"})
    lightning = next(item for item in catalog if item["key"] == "nvidia_nemotron_35_lightning")
    assert lightning["model_id_configured"] is False


def test_nvidia_text_dispatch_uses_provider_boundary_and_final_safety():
    with patch.object(ai, "NVIDIA_API_KEY", "unit-test-key"), patch(
        "services.nvidia_provider.NvidiaChatProvider.complete",
        return_value=ai.normalized_text_result("nvidia", "configured-model", "NVIDIA_OK", "text_reasoning"),
    ) as complete:
        assert ai.nvidia_text(
            [{"role": "user", "content": "hi"}], 0.2, 16, "configured-model", "text_reasoning"
        ).final_text == "NVIDIA_OK"
    payload, stage = complete.call_args.args
    assert payload["model"] == "configured-model"
    assert stage == "text_reasoning"
    assert complete.call_args.kwargs["reasoning"] == NvidiaReasoningOptions(enabled=True)


def test_nvidia_normal_text_dispatch_does_not_enable_think_mode():
    with patch.object(ai, "NVIDIA_API_KEY", "unit-test-key"), patch(
        "services.nvidia_provider.NvidiaChatProvider.complete",
        return_value=ai.normalized_text_result("nvidia", "configured-model", "NVIDIA_OK", "text_general"),
    ) as complete:
        assert ai.nvidia_text(
            [{"role": "user", "content": "hi"}], 0.2, 1024, "configured-model", "text_general"
        ).final_text == "NVIDIA_OK"
    assert complete.call_args.kwargs["reasoning"] == NvidiaReasoningOptions(enabled=False)
