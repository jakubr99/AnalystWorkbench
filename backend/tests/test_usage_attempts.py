"""Zużycie AI: próby nieudane, zapasowe i przerwane liczą się na właściwym modelu."""

import httpx
import pytest

from app.ai.provider import AiError, AiRequest, AiUsage
from app.ai.providers.openai_compat import OpenAiCompatProvider
from app.config import Settings
from app.models import AiOperation
from app.services import ai_usage

REQUEST = AiRequest("s", "1", "large", "system " * 100, "źródło " * 100, {}, 100)
OVERLOADED = httpx.Response(503, json={"error": {"message": "overloaded"}})


def _provider(handler):
    settings = Settings(
        ai_provider="openai", ai_api_key="k", ai_model="glowny", ai_fallback_model="zapasowy", ai_free_plan=True
    )
    return OpenAiCompatProvider(settings, transport=httpx.MockTransport(handler), sleep=lambda s: None)


def _record(provider):
    op = AiOperation(model="glowny", provider="openai")
    ai_usage.record_usage(op, AiUsage(), provider)
    return op, {c["model"]: c for c in op.model_calls}


def _ok(finish="stop"):
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": "{}"}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 50, "total_tokens": 950},
        },
    )


def test_failed_attempts_are_counted_per_model_with_estimated_input():
    provider = _provider(lambda request: OVERLOADED)
    with pytest.raises(AiError):
        provider.complete(REQUEST)
    op, calls = _record(provider)
    assert op.requests == 4 and op.input_tokens == 0
    assert [(c["requests"], c["unreported"]) for c in (calls["glowny"], calls["zapasowy"])] == [(2, 2), (2, 2)]
    assert calls["zapasowy"]["unreported_input_tokens"] > 0


def test_fallback_success_keeps_primary_attempts_and_uses_known_input_for_estimate():
    responses = [OVERLOADED, OVERLOADED, _ok()]
    provider = _provider(lambda request: responses.pop(0))
    provider.complete(REQUEST)
    op, calls = _record(provider)
    assert op.input_tokens == 900
    assert calls["glowny"] == {"model": "glowny", "requests": 2, "unreported": 2, "unreported_input_tokens": 1800}
    assert calls["zapasowy"]["requests"] == 1 and calls["zapasowy"]["unreported"] == 0


def test_timeout_counts_but_connection_error_does_not():
    def raising(exc):
        def handler(request):
            raise exc("x", request=request)

        return handler

    for exc, expected in ((httpx.ReadTimeout, 1), (httpx.ConnectError, 0)):
        provider = _provider(raising(exc))
        with pytest.raises(AiError):
            provider.complete(REQUEST)
        assert provider.requests_made == expected == len(provider.calls)


def test_truncated_response_keeps_reported_tokens():
    provider = _provider(lambda request: _ok("length"))
    with pytest.raises(AiError):
        provider.complete(REQUEST)
    op, _ = _record(provider)
    assert (op.input_tokens, op.output_tokens) == (900, 50)


def test_interrupted_operation_counts_one_request():
    op = AiOperation(model="glowny", provider="openai", requests=0, estimated_input_tokens=8000)
    ai_usage.record_interrupted(op)
    assert op.requests == 1 and op.model_calls[0]["unreported_input_tokens"] == 8000
