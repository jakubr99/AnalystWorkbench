"""Adapter API zgodnego z OpenAI (Chat Completions) przez `httpx` — jeden kod dla wielu dostawców (ADR-19).

Działa z każdą usługą, która udostępnia `POST {base_url}/chat/completions`: Google Gemini (darmowy plan
Google AI Studio, adres `https://generativelanguage.googleapis.com/v1beta/openai/`), Groq, OpenRouter,
OpenAI, Azure OpenAI i lokalne serwery modeli (Ollama, vLLM). Dostawcę wybiera sama konfiguracja:
`AWB_AI_PROVIDER=openai`, `AWB_AI_BASE_URL`, `AWB_AI_API_KEY`, `AWB_AI_MODEL`.

- Wynik wymuszony schematem skilla (`response_format: json_schema`) albo samym trybem JSON (`json_object`,
  schemat w prompcie) — dla dostawców, którzy schematu nie obsługują (`AWB_AI_JSON_MODE`).
- Limit zapytań (429) i chwilowa niedostępność (5xx): kilka ponowień z czekaniem wg `Retry-After`
  (`AWB_AI_RETRIES`, `AWB_AI_RETRY_MAX_WAIT_S`); potem błąd operacji z komunikatem po polsku.
- Tokeny z pola `usage`; tokeny z cache dostawcy (`prompt_tokens_details.cached_tokens`) liczone osobno.
"""

import json
import logging
import re
import time
from collections.abc import Callable

import httpx

from app.ai.provider import (
    AiError,
    AiRequest,
    AiResponse,
    AiUsage,
    ModelCall,
    Tier,
    estimate_tokens,
    tier_model,
)
from app.config import Settings

log = logging.getLogger(__name__)
DEFAULT_BASE_URL = "https://api.openai.com/v1"
RETRY_STATUSES = {429, 500, 502, 503, 504}
_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class OpenAiCompatProvider:
    name = "openai"

    def __init__(
        self,
        settings: Settings,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not settings.ai_api_key:
            raise AiError("Brak klucza API (AWB_AI_API_KEY) — ustaw go albo przełącz AI w tryb symulacji.")
        self.settings = settings
        self.transport = transport
        self.sleep = sleep
        # Liczba zapytań HTTP wysłanych przez ten obiekt (z ponowieniami i modelem zapasowym) — dzienny limit (ADR-25).
        self.requests_made = 0
        self.calls: list[ModelCall] = []

    def model_for(self, tier: Tier) -> str:
        return tier_model(self.settings, tier)

    def build_body(self, request: AiRequest) -> dict:
        system = request.system
        if self.settings.ai_json_mode == "json_schema":
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": re.sub(r"[^a-zA-Z0-9_-]", "_", request.skill)[:64],
                    "schema": _without_comments(request.output_schema),
                    "strict": False,
                },
            }
        else:
            response_format = {"type": "json_object"}
            system += (
                "\n\n# Format odpowiedzi\n\nZwróć wyłącznie jeden obiekt JSON zgodny z tym schematem "
                "(bez komentarzy i bez bloku kodu):\n\n" + json.dumps(request.output_schema, ensure_ascii=False)
            )
        body = {
            "model": self.model_for(request.tier),
            "max_tokens": request.max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": request.user}],
            "response_format": response_format,
        }
        if self.settings.ai_reasoning_effort:
            body["reasoning_effort"] = self.settings.ai_reasoning_effort
        return body

    def headers(self) -> dict[str, str]:
        return {"authorization": f"Bearer {self.settings.ai_api_key}", "content-type": "application/json"}

    def complete(self, request: AiRequest) -> AiResponse:
        body = self.build_body(request)
        base_url = (self.settings.ai_base_url or DEFAULT_BASE_URL).rstrip("/") + "/"
        started = time.monotonic()
        try:
            with httpx.Client(
                base_url=base_url, timeout=self.settings.ai_timeout_s, transport=self.transport
            ) as client:
                resp = self._post_with_retries(client, body)
                fallback = self.settings.ai_fallback_model
                if _worth_fallback(resp) and fallback and fallback != body["model"]:
                    log.warning(
                        "Dostawca AI: model %s niedostępny (HTTP %s) — próba z modelem zapasowym %s",
                        body["model"],
                        resp.status_code,
                        fallback,
                    )
                    body = {**body, "model": fallback}
                    resp = self._post_with_retries(client, body)
        except httpx.TimeoutException as exc:
            raise AiError("Model nie odpowiedział w wyznaczonym czasie — spróbuj ponownie później.") from exc
        except httpx.HTTPError as exc:
            raise AiError("Brak połączenia z dostawcą AI — sprawdź sieć lub adres AWB_AI_BASE_URL.") from exc
        latency = int((time.monotonic() - started) * 1000)
        if resp.status_code >= 400:
            log.warning("Dostawca AI: HTTP %s po %s ms: %s", resp.status_code, latency, resp.text[:500])
            raise AiError(_http_error(resp))
        try:
            data = resp.json()
            choice = data["choices"][0]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AiError("Dostawca AI zwrócił odpowiedź w nieoczekiwanym formacie (brak „choices”).") from exc
        u = data.get("usage") or {}
        cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        usage = AiUsage(
            input_tokens=max(0, (u.get("prompt_tokens") or 0) - cached),
            # Tokeny rozumowania: OpenAI wlicza je do completion_tokens, Gemini tylko do total_tokens — bierzemy większą
            # wartość, żeby zużycie zgadzało się z panelem dostawcy.
            output_tokens=max(
                u.get("completion_tokens") or 0, (u.get("total_tokens") or 0) - (u.get("prompt_tokens") or 0)
            ),
            cache_read_tokens=cached,
        )
        self.calls[-1].usage = usage
        self.calls[-1].model = data.get("model") or body["model"]  # ta sama nazwa co w operacji
        message = choice.get("message") or {}
        finish = choice.get("finish_reason")
        if message.get("refusal") or finish == "content_filter":
            raise AiError("Model odmówił przetworzenia tego źródła. Sprawdź treść albo podziel źródło na części.")
        if finish == "length":
            raise AiError("Wynik modelu został przycięty (limit tokenów wyjścia) — podziel źródło na mniejsze części.")
        text = message.get("content") or ""
        if isinstance(text, list):  # część dostawców zwraca treść jako listę bloków
            text = "".join(b.get("text", "") for b in text if isinstance(b, dict))
        log.info(
            "Dostawca AI: odpowiedź %s po %s ms, finish_reason=%s, tokeny=%s, znaków treści=%s",
            data.get("model") or body["model"],
            latency,
            finish,
            {k: v for k, v in u.items() if isinstance(v, int)},
            len(text) if isinstance(text, str) else "?",
        )
        return AiResponse(
            content=_parse_json(text),
            raw_text=text,
            usage=usage,
            model=data.get("model") or body["model"],
            latency_ms=latency,
        )

    def _post(self, client: httpx.Client, body: dict) -> httpx.Response:
        """Jedna próba. Liczymy ją przed wysłaniem: po przekroczeniu czasu dostawca i tak ją widzi i nalicza."""
        sent = {k: body[k] for k in ("messages", "response_format")}
        call = ModelCall(body["model"], estimated_input_tokens=estimate_tokens(json.dumps(sent, ensure_ascii=False)))
        self.requests_made += 1
        self.calls.append(call)
        try:
            resp = client.post("chat/completions", headers=self.headers(), json=body)
        except (httpx.ConnectError, httpx.ConnectTimeout):
            self.requests_made -= 1  # nic nie dotarło do dostawcy
            self.calls.pop()
            raise
        if 400 <= resp.status_code < 500:
            call.estimated_input_tokens = 0  # odrzucone przed przetworzeniem (klucz, limit, błąd zapytania)
        return resp

    def _post_with_retries(self, client: httpx.Client, body: dict) -> httpx.Response:
        attempt = 0
        while True:
            log.info("Dostawca AI: zapytanie do modelu %s (próba %s)", body["model"], attempt + 1)
            resp = self._post(client, body)
            # Darmowy plan (ADR-25): najwyżej jedno ponowienie — każde zjada dzienną pulę zapytań.
            retries = min(self.settings.ai_retries, 1) if self.settings.ai_free_plan else self.settings.ai_retries
            if resp.status_code not in RETRY_STATUSES or attempt >= retries:
                return resp
            wait = _retry_after(resp, attempt)
            if wait > self.settings.ai_retry_max_wait_s or (resp.status_code == 429 and _daily_quota(resp)):
                return resp  # dzienny limit albo zbyt długie czekanie — nie blokujemy wątku roboczego
            log.warning("Dostawca AI: HTTP %s — ponowienie za %.0f s", resp.status_code, wait)
            self.sleep(wait)
            attempt += 1


def _without_comments(schema):
    """Schemat bez kluczy `$comment` — część dostawców (np. Gemini) odrzuca nieznane słowa kluczowe."""
    if isinstance(schema, dict):
        return {k: _without_comments(v) for k, v in schema.items() if k != "$comment"}
    if isinstance(schema, list):
        return [_without_comments(v) for v in schema]
    return schema


def _parse_json(text: str) -> dict | None:
    """JSON wyniku; toleruje blok kodu ```json … ```, który dodają niektóre modele w trybie bez schematu."""
    match = _FENCE.match(text)
    if match:
        text = match.group(1)
    try:
        content = json.loads(text)
    except json.JSONDecodeError:
        return None
    return content if isinstance(content, dict) else None


def _worth_fallback(resp: httpx.Response) -> bool:
    """Przeciążenie albo limit modelu (nie błąd klucza czy zapytania) — inny model może odpowiedzieć."""
    return resp.status_code in RETRY_STATUSES


def _retry_after(resp: httpx.Response, attempt: int) -> float:
    """Czas czekania: nagłówek `Retry-After` albo `retryDelay` w treści błędu Gemini, inaczej przy limicie
    zapytań 5 s, 10 s, 20 s…, a przy przeciążeniu (5xx) dłużej: 15 s, 30 s, 60 s…"""
    header = resp.headers.get("retry-after")
    if header:
        try:
            return max(0.0, float(header))
        except ValueError:
            pass
    match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', resp.text)
    if match:
        return float(match.group(1))
    return (15.0 if resp.status_code >= 500 else 5.0) * 2**attempt


def _daily_quota(resp: httpx.Response) -> bool:
    text = resp.text.lower()
    return "perday" in text or "per day" in text or "requests per day" in text or "tokens per day" in text


def _error_message(resp: httpx.Response) -> str:
    """Opis błędu z treści odpowiedzi — OpenAI: {"error": {...}}, Gemini czasem: [{"error": {...}}]."""
    try:
        data = resp.json()
    except ValueError:
        return ""
    if isinstance(data, list) and data:
        data = data[0]
    if isinstance(data, dict):
        error = data.get("error")
        if isinstance(error, dict):
            return str(error.get("message") or "")
        if isinstance(error, str):
            return error
    return ""


def _http_error(resp: httpx.Response) -> str:
    code = resp.status_code
    detail = _error_message(resp)
    if code == 401 or (code in (400, 403) and "api key" in detail.lower()):
        return f"Dostawca AI odrzucił klucz API ({code}) — sprawdź AWB_AI_API_KEY."
    if code == 403:
        return "Klucz API nie ma uprawnień do tego modelu (403)."
    if code == 404:
        return "Dostawca AI nie zna modelu lub adresu (404) — sprawdź AWB_AI_MODEL i AWB_AI_BASE_URL."
    if code == 413:
        return (
            "Zapytanie przekracza limit tokenów u dostawcy AI (413) — podziel źródło na części "
            "albo wybierz model z wyższym limitem."
        )
    if code == 429:
        if _daily_quota(resp):
            return "Wyczerpano dzienny limit zapytań u dostawcy AI (429) — spróbuj ponownie jutro."
        return "Przekroczono limit zapytań u dostawcy AI (429) — spróbuj ponownie za minutę."
    if code == 400:
        return "Dostawca AI odrzucił zapytanie (400)" + (f": {detail[:300]}" if detail else ".")
    if code >= 500:
        return (
            f"Model u dostawcy AI jest chwilowo przeciążony ({code}) — spróbuj ponownie za kilka minut "
            "albo wybierz inny model (AWB_AI_MODEL lub zapasowy AWB_AI_FALLBACK_MODEL)."
        )
    return f"Nieoczekiwana odpowiedź dostawcy AI ({code})."
