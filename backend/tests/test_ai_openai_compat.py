"""Adapter API zgodnego z OpenAI (ADR-19): Gemini, Groq, OpenRouter… — sieć zastąpiona fałszywymi odpowiedziami."""

import json

import httpx
import pytest

from app.ai.provider import AiError, AiRequest, AiUsage, cost_of, get_provider
from app.ai.providers.openai_compat import OpenAiCompatProvider
from app.config import Settings, get_settings

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"
OK_CONTENT = {"proposals": [], "not_extracted": [], "assumptions": []}


def _settings(**kw) -> Settings:
    base = {"ai_provider": "openai", "ai_api_key": "test-key", "ai_base_url": GEMINI, "ai_model": "gemini-flash"}
    return Settings(**(base | kw))


def _provider(handler, waits: list | None = None, **kw) -> OpenAiCompatProvider:
    sleep = waits.append if waits is not None else (lambda s: None)
    return OpenAiCompatProvider(_settings(**kw), transport=httpx.MockTransport(handler), sleep=sleep)


def _request() -> AiRequest:
    schema = {"$comment": "opis", "type": "object", "properties": {"a": {"$comment": "x", "type": "string"}}}
    return AiRequest("ba-transcript-extract", "abc", "large", "SKILL", "ŹRÓDŁO", schema, 1000)


def _ok(text: str | None = None, finish: str = "stop", **message) -> dict:
    return {
        "model": "gemini-flash",
        "choices": [
            {
                "message": {"role": "assistant", "content": text or json.dumps(OK_CONTENT), **message},
                "finish_reason": finish,
            }
        ],
        "usage": {"prompt_tokens": 1200, "completion_tokens": 300, "prompt_tokens_details": {"cached_tokens": 200}},
    }


def test_buduje_zapytanie_ze_schematem_i_czyta_zuzycie():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"], seen["headers"], seen["body"] = str(request.url), request.headers, json.loads(request.content)
        return httpx.Response(200, json=_ok())

    response = _provider(handler).complete(_request())
    assert seen["url"] == GEMINI + "chat/completions"
    assert seen["headers"]["authorization"] == "Bearer test-key"
    body = seen["body"]
    assert body["model"] == "gemini-flash" and body["max_tokens"] == 1000
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    fmt = body["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["name"] == "ba-transcript-extract"
    assert "$comment" not in json.dumps(fmt["json_schema"]["schema"])  # Gemini odrzuca nieznane słowa kluczowe
    assert response.content == OK_CONTENT and response.model == "gemini-flash"
    assert (response.usage.input_tokens, response.usage.output_tokens, response.usage.cache_read_tokens) == (
        1000,
        300,
        200,
    )


def test_tryb_json_object_wstawia_schemat_do_promptu_i_zdejmuje_blok_kodu():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=_ok("```json\n" + json.dumps(OK_CONTENT) + "\n```"))

    response = _provider(handler, ai_json_mode="json_object").complete(_request())
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert "Zwróć wyłącznie jeden obiekt JSON" in seen["body"]["messages"][0]["content"]
    assert response.content == OK_CONTENT


def test_tokeny_rozumowania_gemini_z_total_tokens():
    body = _ok() | {"usage": {"prompt_tokens": 8000, "completion_tokens": 900, "total_tokens": 21200}}
    response = _provider(lambda r: httpx.Response(200, json=body)).complete(_request())
    assert (response.usage.input_tokens, response.usage.output_tokens) == (8000, 13200)


def test_niepoprawny_json_to_pusta_tresc_do_ponowienia():
    response = _provider(lambda r: httpx.Response(200, json=_ok("to nie JSON"))).complete(_request())
    assert response.content is None and response.raw_text == "to nie JSON"


def test_limit_minutowy_ponawia_po_czasie_z_odpowiedzi():
    calls, waits = [], []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"retry-after": "7"}, json={"error": {"message": "rate"}})
        if len(calls) == 2:
            body = [{"error": {"code": 429, "details": [{"retryDelay": "3s"}], "message": "per minute"}}]
            return httpx.Response(429, json=body)
        return httpx.Response(200, json=_ok())

    response = _provider(handler, waits).complete(_request())
    assert response.content == OK_CONTENT and waits == [7.0, 3.0]


def test_limit_dzienny_bez_czekania_i_komunikat_po_polsku():
    waits = []
    daily = {"error": {"message": "Quota exceeded for metric: GenerateRequestsPerDayPerProjectPerModel-FreeTier"}}
    with pytest.raises(AiError, match="dzienny limit"):
        _provider(lambda r: httpx.Response(429, json=daily), waits).complete(_request())
    assert waits == []


def test_po_wyczerpaniu_ponowien_blad_limitu():
    waits = []
    with pytest.raises(AiError, match="spróbuj ponownie za minutę"):
        _provider(lambda r: httpx.Response(429, json={"error": {"message": "x"}}), waits, ai_retries=2).complete(
            _request()
        )
    assert waits == [5.0, 10.0]


def test_zbyt_dlugie_czekanie_nie_blokuje_watku():
    waits = []
    resp = httpx.Response(429, headers={"retry-after": "3600"}, json={"error": {"message": "x"}})
    with pytest.raises(AiError, match="429"):
        _provider(lambda r: resp, waits).complete(_request())
    assert waits == []


@pytest.mark.parametrize(
    ("code", "body", "fragment"),
    [
        (401, {"error": {"message": "x"}}, "klucz API"),
        (400, [{"error": {"message": "API key not valid. Please pass a valid API key."}}], "klucz API"),
        (404, {"error": {"message": "model not found"}}, "AWB_AI_MODEL"),
        (413, {"error": {"message": "Request too large"}}, "limit tokenów"),
        (400, {"error": {"message": "Invalid JSON schema"}}, "Invalid JSON schema"),
        (503, {"error": {"message": "overloaded"}}, "przeciążony"),
    ],
)
def test_bledy_po_polsku(code, body, fragment):
    with pytest.raises(AiError, match=fragment):
        _provider(lambda r: httpx.Response(code, json=body), ai_retries=0).complete(_request())


def test_odmowa_i_przyciecie():
    with pytest.raises(AiError, match="odmówił"):
        _provider(lambda r: httpx.Response(200, json=_ok(refusal="nie"))).complete(_request())
    with pytest.raises(AiError, match="przycięty"):
        _provider(lambda r: httpx.Response(200, json=_ok(finish="length"))).complete(_request())


def test_brak_klucza():
    with pytest.raises(AiError, match="AWB_AI_API_KEY"):
        OpenAiCompatProvider(_settings(ai_api_key=None))


def test_jeden_model_dla_wszystkich_poziomow_i_wybor_adaptera():
    provider = get_provider(_settings())
    assert provider.name == "openai" and {provider.model_for(t) for t in ("small", "medium", "large")} == {
        "gemini-flash"
    }
    assert get_provider(_settings(ai_model=None)).model_for("large") == "claude-opus-5-5"


def test_darmowy_plan_koszt_zero():
    usage = AiUsage(input_tokens=1_000_000, output_tokens=100_000)
    assert cost_of("gemini-flash", usage, _settings()) is None  # brak ceny w cenniku
    assert cost_of("gemini-flash", usage, _settings(ai_free_plan=True)) == 0.0


def test_kontrakt_adaptera():
    """Ten sam kontrakt co symulacja i Anthropic (test_iteration8.test_kontrakt_dostawcow)."""
    provider = _provider(lambda r: httpx.Response(200, json=_ok()))
    assert provider.name and provider.model_for("large")
    response = provider.complete(_request())
    assert isinstance(response.content, dict) and response.usage is not None


def test_status_i_szacunek_przy_darmowym_planie(as_user, monkeypatch):
    from app.db import SessionLocal
    from app.seed.kredyt import seed

    with SessionLocal.begin() as s:
        seed(s)
    analyst = as_user("analityk.a@bank.example.com")
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    project = analyst.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    source = analyst.post(f"/projects/{project['id']}/sources/examples/02-warsztat-ryzyko-scoring.srt", 201).json()
    settings = get_settings()
    for key, value in _settings(ai_free_plan=True, ai_confirm_above_tokens=100).model_dump().items():
        if key.startswith("ai_"):
            monkeypatch.setattr(settings, key, value)
    monkeypatch.setattr(
        settings, "integrations_mode", "off"
    )  # ADR-34: inaczej AI w symulacji
    estimate = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert estimate["provider"] == "openai" and estimate["model"] == "gemini-flash"
    assert estimate["estimated_cost"] == 0 and not estimate["needs_confirmation"]
    status = analyst.get("/ai/status", 200).json()
    assert status["mode_label"] == "AI: API zgodne z OpenAI · gemini-flash (darmowy plan)"
    assert status["models"] == {"small": "gemini-flash", "medium": "gemini-flash", "large": "gemini-flash"}


def test_glebokosc_rozumowania_tylko_gdy_ustawiona():
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_ok())

    _provider(handler).complete(_request())
    _provider(handler, ai_reasoning_effort="low").complete(_request())
    assert "reasoning_effort" not in bodies[0] and bodies[1]["reasoning_effort"] == "low"


def test_przeciazenie_dluzszy_odstep_i_model_zapasowy():
    models, waits = [], []

    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        models.append(model)
        if model == "gemini-flash":
            return httpx.Response(503, json={"error": {"message": "The model is overloaded."}})
        return httpx.Response(200, json=_ok() | {"model": model})

    response = _provider(handler, waits, ai_fallback_model="gemini-flash-lite").complete(_request())
    assert models == ["gemini-flash"] * 3 + ["gemini-flash-lite"]
    assert waits == [15.0, 30.0] and response.model == "gemini-flash-lite"


def test_bez_modelu_zapasowego_blad_przeciazenia():
    with pytest.raises(AiError, match="AWB_AI_FALLBACK_MODEL"):
        _provider(lambda r: httpx.Response(503, json={"error": {"message": "x"}}), ai_retries=0).complete(_request())


def test_porzucona_operacja_od_razu_bledem_a_zywa_pominieta(as_user):
    """Restart (nowe wdrożenie) zostawia operację „w toku” bez wykonawcy — sprzątanie przy starcie oznacza ją od razu,
    a operację, której wiersz blokuje żywy wątek roboczy, pomija bez względu na czas oczekiwania na model."""
    from datetime import timedelta

    from app.db import SessionLocal, utcnow
    from app.models import AiOperation, AiOperationStatus
    from app.seed.kredyt import seed
    from app.services import ai_operations

    with SessionLocal.begin() as s:
        seed(s)
    analyst = as_user("analityk.a@bank.example.com")
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    project = analyst.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    ids = []
    for text in ("Notatka pierwsza.", "Notatka druga."):
        src = analyst.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
        ids.append(analyst.post(f"/sources/{src['id']}/extract", 202, json={}).json()["id"])
    with SessionLocal.begin() as s:
        for op_id in ids:
            row = s.get(AiOperation, op_id)
            row.status, row.started_at = AiOperationStatus.running, utcnow() - timedelta(minutes=5)
    live = SessionLocal()
    live.begin()
    live.get(AiOperation, ids[0], with_for_update=True)  # żywy wykonawca trzyma blokadę
    try:
        with SessionLocal.begin() as s:
            assert ai_operations.fail_stale(s) == 1
    finally:
        live.rollback()
        live.close()
    with SessionLocal() as s:
        assert s.get(AiOperation, ids[0]).status == AiOperationStatus.running
        assert s.get(AiOperation, ids[1]).status == AiOperationStatus.failed


def test_szacunek_kalibrowany_historia_modelu(as_user, monkeypatch):
    """Bez historii: znaki ÷ 4 i szeroki zakres; po operacjach modelu — korekta o medianę rzeczywistość/szacunek
    i zakres wyjścia (z rozumowaniem) z poprzednich operacji; 1–2 zapytania do dostawcy."""
    from app.db import SessionLocal, utcnow
    from app.models import AiOperation, AiOperationKind, AiOperationStatus
    from app.seed.kredyt import seed

    with SessionLocal.begin() as s:
        seed(s)
    analyst = as_user("analityk.a@bank.example.com")
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    project = analyst.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    source = analyst.post(f"/projects/{project['id']}/sources/text", 201, json={"text": SAMPLE_TEXT}).json()
    settings = get_settings()
    for key, value in _settings(ai_free_plan=True).model_dump().items():
        if key.startswith("ai_"):
            monkeypatch.setattr(settings, key, value)
    monkeypatch.setattr(
        settings, "integrations_mode", "off"
    )  # ADR-34: inaczej AI w symulacji
    first = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert first["calibrated_from"] == 0 and first["requests_range"] == [1, 2]
    lo, hi = first["input_tokens_range"]
    assert lo < first["estimated_input_tokens"] < hi
    with SessionLocal.begin() as s:
        for actual_in, out in ((2000, 9000), (2400, 13000), (2200, 11000)):
            s.add(
                AiOperation(
                    workspace_id=ws["id"],
                    project_id=project["id"],
                    kind=AiOperationKind.extract_from_source,
                    status=AiOperationStatus.succeeded,
                    source_id=source["id"],
                    skill="ba-transcript-extract",
                    provider="openai",
                    model="gemini-flash",
                    estimated_input_tokens=1000,
                    input_tokens=actual_in,
                    output_tokens=out,
                    finished_at=utcnow(),
                )
            )
    second = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert second["calibrated_from"] == 3
    assert second["estimated_input_tokens"] == round(first["estimated_input_tokens"] * 2.2)
    assert second["estimated_output_tokens"] == 11000 and second["output_tokens_range"] == [9000, 13000]


SAMPLE_TEXT = "Notatka ze spotkania o weryfikacji dochodu klienta. " * 20
