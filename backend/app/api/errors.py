"""Błędy walidacji wejścia po polsku, w języku użytkownika (nie komunikaty Pydantic ani wyrażenia regularne)."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

FIELD_LABEL = {
    "key": "Klucz",
    "name": "Nazwa",
    "slug": "Identyfikator",
    "title": "Tytuł",
    "code": "Kod",
    "email": "Adres e-mail",
    "owner_email": "Adres e-mail lidera",
    "display_name": "Nazwa wyświetlana",
    "text": "Treść",
    "body": "Treść",
    "role": "Rola",
}

# Wyjaśnienia dla pól z wzorcem: co wolno wpisać, bez cytowania wyrażenia regularnego.
PATTERN_HINT = {
    "key": (
        "Klucz może zawierać wielkie litery bez polskich znaków, cyfry i znak „_”, "
        "a zaczynać się musi od litery (np. KART, KREDYT_ONLINE)."
    ),
    "slug": (
        "Identyfikator może zawierać małe litery bez polskich znaków, cyfry i myślniki, "
        "a zaczynać się musi od litery lub cyfry (np. detal-kredyty)."
    ),
}


ARTIFACT_KEY_HINT = (
    "Klucz może zawierać tylko litery, cyfry oraz znaki „-”, „_” i „.” (bez spacji i ukośników), np. A-05."
)


def _field(loc: tuple) -> str:
    names = [p for p in loc if isinstance(p, str)]
    if names in ([], ["body"]):
        return ""
    return names[-1]


def message_for(err: dict) -> str:
    field = _field(tuple(err.get("loc", ())))
    label = FIELD_LABEL.get(field, "Dane" if not field else f"Pole „{field}”")
    ctx = err.get("ctx") or {}
    kind = err.get("type", "")
    if kind == "string_pattern_mismatch" and field == "key" and str(ctx.get("pattern", "")).startswith("^[A-Za-z0-9]"):
        return ARTIFACT_KEY_HINT  # klucz artefaktu (storka, reguła…), nie klucz projektu
    if kind == "string_pattern_mismatch" and field in PATTERN_HINT:
        return PATTERN_HINT[field]
    if kind == "string_pattern_mismatch":
        return f"{label}: wartość ma niedozwolony format."
    if kind == "string_too_short":
        n = ctx.get("min_length", 1)
        return f"Pole „{label}” jest wymagane." if n <= 1 else f"Pole „{label}” jest za krótkie (minimum znaków: {n})."
    if kind == "string_too_long":
        return f"Pole „{label}” jest za długie (maksimum znaków: {ctx.get('max_length')})."
    if kind == "missing":
        return f"Pole „{label}” jest wymagane."
    if "email" in kind or (kind == "value_error" and field in ("email", "owner_email")):
        return f"{label}: podaj poprawny adres e-mail."
    if kind.endswith("_parsing") or kind.endswith("_type") or kind == "enum":
        return f"{label}: niepoprawna wartość."
    if kind in ("greater_than_equal", "less_than_equal", "greater_than", "less_than"):
        return f"{label}: wartość spoza dozwolonego zakresu."
    return f"{label}: niepoprawna wartość."


GONE = "Element, którego dotyczy zmiana, został w międzyczasie usunięty. Odśwież stronę."
FOREIGN_KEY_VIOLATION = "23503"


def add_conflict_handlers(app: FastAPI) -> None:
    """Zapis równoległy z trwałym usunięciem (ADR-35): komunikat zamiast błędu 500. Inne naruszenia spójności to
    błąd w kodzie — nadal 500."""

    @app.exception_handler(IntegrityError)
    async def _integrity(_: Request, exc: IntegrityError) -> JSONResponse:
        if getattr(exc.orig, "sqlstate", None) != FOREIGN_KEY_VIOLATION:
            raise exc
        return JSONResponse(status_code=409, content={"detail": GONE})

    @app.exception_handler(StaleDataError)
    async def _stale(_: Request, exc: StaleDataError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": GONE})


def add_validation_handler(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        messages: list[str] = []
        for err in exc.errors():
            m = message_for(err)
            if m not in messages:
                messages.append(m)
        return JSONResponse(status_code=422, content={"detail": " ".join(messages)})
