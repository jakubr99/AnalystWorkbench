"""Adapter Anthropic Messages API przez `httpx` (bez SDK — wzór dla kolejnych dostawców, ADR-19).

- Prompt systemowy (treść skilla) oznaczony do cache — przy kolejnych ekstrakcjach płacimy za niego mniej.
- Wynik wymuszony schematem JSON skilla (`output_config.format`, structured outputs).
- Tokeny z pola `usage` odpowiedzi; koszt liczy aplikacja z tabeli cen (`AWB_AI_PRICES`).
- Odmowa modelu (`stop_reason = refusal`) i przycięcie (`max_tokens`) to błąd operacji z komunikatem po polsku.
"""

import json
import time

import httpx

from app.ai.provider import AiError, AiRequest, AiResponse, AiUsage, ModelCall, Tier, estimate_tokens, tier_model
from app.config import Settings

FALLBACK_BETA = "server-side-fallback-2026-07-01"
DEFAULT_BASE_URL = "https://api.anthropic.com"


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        if not settings.ai_api_key:
            raise AiError("Brak klucza API (AWB_AI_API_KEY) — ustaw go albo przełącz AI w tryb symulacji.")
        self.settings = settings
        self.transport = transport
        self.requests_made = 0
        self.calls: list[ModelCall] = []

    def model_for(self, tier: Tier) -> str:
        return tier_model(self.settings, tier)

    def build_body(self, request: AiRequest) -> dict:
        body: dict = {
            "model": self.model_for(request.tier),
            "max_tokens": request.max_tokens,
            "system": [{"type": "text", "text": request.system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": request.user}],
            "output_config": {
                "effort": self.settings.ai_effort,
                "format": {"type": "json_schema", "schema": request.output_schema},
            },
        }
        if self.settings.ai_refusal_fallback:
            body["fallbacks"] = "default"
        return body

    def headers(self) -> dict[str, str]:
        headers = {
            "x-api-key": self.settings.ai_api_key or "",
            "anthropic-version": self.settings.ai_api_version,
            "content-type": "application/json",
        }
        if self.settings.ai_refusal_fallback:
            headers["anthropic-beta"] = FALLBACK_BETA
        return headers

    def complete(self, request: AiRequest) -> AiResponse:
        body = self.build_body(request)
        started = time.monotonic()
        try:
            with httpx.Client(
                base_url=self.settings.ai_base_url or DEFAULT_BASE_URL,
                timeout=self.settings.ai_timeout_s,
                transport=self.transport,
            ) as client:
                sent = {k: body[k] for k in ("system", "messages")}
                call = ModelCall(
                    body["model"], estimated_input_tokens=estimate_tokens(json.dumps(sent, ensure_ascii=False))
                )
                self.requests_made += 1
                self.calls.append(call)
                try:
                    resp = client.post("/v1/messages", headers=self.headers(), json=body)
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    self.requests_made -= 1  # nic nie dotarło do dostawcy
                    self.calls.pop()
                    raise
        except httpx.TimeoutException as exc:
            raise AiError("Model nie odpowiedział w wyznaczonym czasie — spróbuj ponownie później.") from exc
        except httpx.HTTPError as exc:
            raise AiError("Brak połączenia z dostawcą AI — sprawdź sieć lub adres AWB_AI_BASE_URL.") from exc
        latency = int((time.monotonic() - started) * 1000)
        if resp.status_code >= 400:
            if resp.status_code < 500:
                call.estimated_input_tokens = 0
            raise AiError(_http_error(resp))
        data = resp.json()
        u = data.get("usage") or {}
        usage = AiUsage(
            input_tokens=u.get("input_tokens") or 0,
            output_tokens=u.get("output_tokens") or 0,
            cache_read_tokens=u.get("cache_read_input_tokens") or 0,
            cache_write_tokens=u.get("cache_creation_input_tokens") or 0,
        )
        call.usage = usage
        call.model = data.get("model") or body["model"]
        stop = data.get("stop_reason")
        if stop == "refusal":
            raise AiError("Model odmówił przetworzenia tego źródła. Sprawdź treść albo podziel źródło na części.")
        if stop == "max_tokens":
            raise AiError("Wynik modelu został przycięty (limit tokenów wyjścia) — podziel źródło na mniejsze części.")
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        try:
            content = json.loads(text)
        except json.JSONDecodeError:
            content = None
        return AiResponse(
            content=content, raw_text=text, usage=usage, model=data.get("model") or body["model"], latency_ms=latency
        )


def _http_error(resp: httpx.Response) -> str:
    code = resp.status_code
    if code == 401:
        return "Dostawca AI odrzucił klucz API (401) — sprawdź AWB_AI_API_KEY."
    if code == 403:
        return "Klucz API nie ma uprawnień do tego modelu (403)."
    if code == 404:
        return "Dostawca AI nie zna modelu lub adresu (404) — sprawdź AWB_AI_MODEL_* i AWB_AI_BASE_URL."
    if code == 429:
        return "Przekroczono limit zapytań u dostawcy AI (429) — spróbuj ponownie za chwilę."
    if code == 400:
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except ValueError:
            detail = ""
        return "Dostawca AI odrzucił zapytanie (400)" + (f": {detail[:300]}" if detail else ".")
    if code >= 500:
        return f"Dostawca AI jest chwilowo niedostępny ({code}) — spróbuj ponownie później."
    return f"Nieoczekiwana odpowiedź dostawcy AI ({code})."
