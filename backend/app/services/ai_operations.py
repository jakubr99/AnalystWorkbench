"""Operacje AI (ADR-20): kolejka w bazie i potok ekstrakcji skrypt → model → skrypt (ADR-15).

Potok: [1] fragmenty źródła → [2] maskowanie → [3] kontekst z grafu → [4] model (skill przez `AiProvider`)
→ [5] walidacja i odmaskowanie → [6] deduplikacja → [7] zapis propozycji i wyniku operacji.
Wykonuje go wątek roboczy (`app/ai/worker.py`) we własnej sesji — to nie jest żądanie HTTP, więc zasada „jedna
transakcja na żądanie” go nie dotyczy. Testy wołają `run_next_operation(session)` bezpośrednio.
"""

import json
import logging
import statistics
from dataclasses import dataclass
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import routing
from app.ai.context import build_context, fragments_block, user_message
from app.ai.evaluate import evaluate, expected_for
from app.ai.evaluate import summary as evaluation_summary
from app.ai.provider import AiError, AiRequest, AiUsage, cost_of, estimate_tokens
from app.ai.skills import SkillNotFound, load_skill
from app.ai.validate import check, parse_output
from app.config import get_settings
from app.db import utcnow
from app.models import AiOperation, AiOperationKind, AiOperationStatus, Origin, Project, Source, User
from app.models.enums import PROJECT_AI_KINDS, STORY_AI_KINDS
from app.services import ai_usage, audit
from app.services.proposals import decision_log_out, save_proposals
from app.services.sources import masked_fragments, masker_for

log = logging.getLogger(__name__)
EXTRACT_SKILL = "ba-transcript-extract"
EXPECTED_OUTPUT_TOKENS = 4000  # do szacunku kosztu przed uruchomieniem
ACTIVE = (AiOperationStatus.queued, AiOperationStatus.running)


@dataclass
class Prepared:
    request: AiRequest
    masked: dict[int, str]
    estimated_tokens: int


def prepare_extraction(session: Session, source: Source) -> tuple[Prepared, object, object]:
    """Wejście dla modelu: prompt systemowy ze skilla + kontekst + zamaskowane fragmenty."""
    settings = get_settings()
    try:
        skill = load_skill(EXTRACT_SKILL)
    except SkillNotFound as exc:
        raise AiError(str(exc)) from exc
    masker = masker_for(source)
    rows = masked_fragments(source, masker)
    ctx = build_context(session, source)
    request = AiRequest(
        skill=skill.name,
        skill_version=skill.version,
        tier=routing.tier_for(AiOperationKind.extract_from_source),
        system=skill.system_prompt(),
        user=user_message(ctx, fragments_block(source, rows)),
        output_schema=skill.schema,
        max_tokens=settings.ai_max_output_tokens,
        meta={"content_sha256": source.content_sha256, "fragments": {seq: text for seq, _, _, text in rows}},
    )
    # Szacunek liczy cały prompt: instrukcje skilla, schemat wyniku (dostawca też go liczy) i treść z kontekstem.
    prompt = request.system + request.user + json.dumps(request.output_schema, ensure_ascii=False)
    prepared = Prepared(request, {seq: text for seq, _, _, text in rows}, estimate_tokens(prompt))
    return prepared, masker, ctx


CALIBRATION_WINDOW = 20


def _calibration(session: Session, model: str | None) -> tuple[list[float], list[int]]:
    """Historia zakończonych operacji modelu: stosunek rzeczywistych tokenów wejścia do szacunku i tokeny wyjścia."""
    if not model:
        return [], []
    ops = session.scalars(
        select(AiOperation)
        .where(
            AiOperation.model == model,
            AiOperation.status == AiOperationStatus.succeeded,
            AiOperation.input_tokens > 0,
            AiOperation.estimated_input_tokens > 0,
        )
        .order_by(AiOperation.finished_at.desc())
        .limit(CALIBRATION_WINDOW)
    ).all()
    ratios = [(op.input_tokens + (op.cache_read_tokens or 0)) / op.estimated_input_tokens for op in ops]
    return ratios, [op.output_tokens or 0 for op in ops]


def estimate(session: Session, source: Source, provider_slot: str = "primary") -> dict:
    """Szacunek przed uruchomieniem. Bez historii: znaki ÷ 4 i typowe wyjście; z historią tego modelu — korekta
    o medianę stosunku rzeczywistość/szacunek i zakres wyjścia z poprzednich operacji (z rozumowaniem)."""
    project_settings = routing.for_project(session.get(Project, source.project_id))  # ADR-34: tryb projektu
    settings = routing.settings_for(provider_slot, project_settings)  # zapasowy bez konfiguracji → AiError
    prepared, _, _ = prepare_extraction(session, source)
    base = prepared.estimated_tokens
    tier = prepared.request.tier
    model = routing.model_for(AiOperationKind.extract_from_source, provider_slot, project_settings)
    simulated = settings.ai_provider == "simulated"
    ratios, outputs = ([], []) if simulated else _calibration(session, model)
    if ratios:
        ratio = statistics.median(ratios)
        tokens = round(base * ratio)
        input_range = (round(base * min(ratios)), round(base * max(ratios)))
        out = round(statistics.median(outputs))
        output_range = (min(outputs), max(outputs))
    else:
        tokens = base
        input_range = (round(base * 0.8), round(base * 1.5))  # polski tekst bywa „droższy” niż 4 znaki na token
        out = EXPECTED_OUTPUT_TOKENS
        output_range = (EXPECTED_OUTPUT_TOKENS // 2, settings.ai_max_output_tokens)
    cost = None
    if simulated:
        cost = 0.0
    elif model:
        cost = cost_of(model, AiUsage(input_tokens=tokens, output_tokens=out), settings)
    # Jedno zapytanie; drugie, gdy wynik nie przejdzie walidacji schematu (jedno ponowienie w potoku).
    requests = (0, 0) if simulated else (1, 2)
    return {
        "estimated_input_tokens": tokens,
        "input_tokens_range": input_range,
        "estimated_output_tokens": out,
        "output_tokens_range": output_range,
        "requests_range": requests,
        "calibrated_from": len(ratios),
        "base_input_tokens": base,
        "estimated_cost": cost,
        "provider": settings.ai_provider,
        "model": model,
        "tier": tier,
        "provider_slot": provider_slot,
        "too_long": tokens > settings.ai_max_input_tokens,
        "needs_confirmation": settings.ai_provider != "simulated"
        and not settings.ai_free_plan
        and tokens > settings.ai_confirm_above_tokens,
        "max_input_tokens": settings.ai_max_input_tokens,
    }


def enqueue_extraction(
    session: Session, source: Source, *, actor: User, confirm: bool, provider_slot: str = "primary"
) -> AiOperation:
    if source.archived:
        raise HTTPException(status.HTTP_409_CONFLICT, "Źródło jest wycofane — nie można uruchomić ekstrakcji.")
    running = session.scalar(
        select(AiOperation.id).where(AiOperation.source_id == source.id, AiOperation.status.in_(ACTIVE))
    )
    if running:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ekstrakcja tego źródła już trwa — poczekaj na wynik.")
    # Dzienny limit: model ekstrakcji i wszystkie zapytania głównego dostawcy (ADR-25, ADR-26).
    ai_usage.ensure_quota(
        session, AiOperationKind.extract_from_source, provider_slot, session.get(Project, source.project_id)
    )
    try:
        info = estimate(session, source, provider_slot)
    except AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    if info["too_long"]:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Źródło jest za długie na jedną ekstrakcję (ok. {info['estimated_input_tokens']:,} tokenów, limit "
            f"{info['max_input_tokens']:,}). Podziel je na części.".replace(",", " "),
        )
    if info["needs_confirmation"] and not confirm:
        cost = f"{info['estimated_cost']:.2f} USD" if info["estimated_cost"] is not None else "nieznany"
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ekstrakcja zużyje ok. {info['estimated_input_tokens']:,} tokenów (koszt ok. {cost}). "
            "Potwierdź uruchomienie.".replace(",", " "),
        )
    op = AiOperation(
        workspace_id=source.workspace_id,
        project_id=source.project_id,
        kind=AiOperationKind.extract_from_source,
        status=AiOperationStatus.queued,
        requested_by=actor.id,
        source_id=source.id,
        skill=EXTRACT_SKILL,
        estimated_input_tokens=info["base_input_tokens"],  # szacunek bez korekty — podstawa kalibracji
        provider=info["provider"],
        model=info["model"],
        tier=info["tier"],
        provider_slot=provider_slot,
    )
    session.add(op)
    session.flush()
    audit.record(
        session,
        workspace_id=source.workspace_id,
        actor=actor,
        action="ai_operation.queued",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Uruchomiono ekstrakcję ze źródła „{source.title}”"
        + (" u zapasowego dostawcy AI (za zgodą analityka)" if provider_slot == "secondary" else ""),
        data={
            "project_id": str(source.project_id),
            "source_id": str(source.id),
            "model": op.model,
            "provider_slot": provider_slot,
        },
    )
    return op


# ---------------------------------------------------------------- wykonanie


def claim_next(session: Session) -> AiOperation | None:
    """Pobiera najstarsze zadanie z kolejki (SKIP LOCKED — kilka instancji nie wykona go dwa razy)."""
    op = session.scalars(
        select(AiOperation)
        .where(AiOperation.status == AiOperationStatus.queued)
        .order_by(AiOperation.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    ).first()
    if op is not None:
        op.status = AiOperationStatus.running
        op.started_at = utcnow()
        session.flush()
    return op


def _add(total: AiUsage, part: AiUsage) -> None:
    total.input_tokens += part.input_tokens
    total.output_tokens += part.output_tokens
    total.cache_read_tokens += part.cache_read_tokens
    total.cache_write_tokens += part.cache_write_tokens


def _fail(session: Session, op: AiOperation, message: str) -> None:
    op.status = AiOperationStatus.failed
    op.error = message
    op.finished_at = utcnow()
    if op.kind in STORY_AI_KINDS or op.kind in PROJECT_AI_KINDS:
        from app.services.story_ai import _fail as story_fail

        story_fail(session, op, message)
        return
    source_title = session.scalar(select(Source.title).where(Source.id == op.source_id)) or "—"
    audit.record(
        session,
        workspace_id=op.workspace_id,
        actor=None,
        actor_type=Origin.ai,
        action="ai_operation.failed",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Ekstrakcja ze źródła „{source_title}” nie powiodła się: {message}",
        data={"project_id": str(op.project_id), "source_id": str(op.source_id)},
    )


def run_operation(session: Session, op: AiOperation) -> AiOperation:
    """Wykonuje potok dla operacji w stanie „w toku”. Błąd → „błąd” z komunikatem po polsku, bez propozycji."""
    if op.kind in STORY_AI_KINDS:
        from app.services import story_ai  # asystent w edytorze storki (ADR-25); lokalnie — unikamy importu cyklicznego

        return story_ai.run(session, op)
    if op.kind in PROJECT_AI_KINDS:
        from app.services import ai_actions  # podpowiedź kroku, treść elementu biblioteki (ADR-33)

        return ai_actions.run(session, op)
    settings = get_settings()
    source = session.get(Source, op.source_id) if op.source_id else None
    if source is None:
        _fail(session, op, "Źródło zostało usunięte.")
        return op
    usage = AiUsage()
    latency = 0
    retries = 0
    provider = None
    try:
        # Metadane operacji poza punktem zapisu — po błędzie modelu zostają w zapisie operacji.
        prepared, masker, ctx = prepare_extraction(session, source)
        if op.tier:  # poziom ustalony przy zleceniu (ADR-26)
            prepared.request.tier = op.tier.value
        provider = routing.provider_for(
            op.provider_slot.value, routing.for_project(session.get(Project, op.project_id))
        )
        op.skill_version = prepared.request.skill_version
        op.provider = provider.name
        op.model = provider.model_for(prepared.request.tier)
        op.estimated_input_tokens = prepared.estimated_tokens
        session.flush()
        log.info(
            "Operacja AI %s: start (%s, model %s, ok. %s tokenów wejścia)",
            op.id,
            provider.name,
            op.model,
            prepared.estimated_tokens,
        )
        with session.begin_nested():
            response = provider.complete(prepared.request)
            _add(usage, response.usage)
            latency += response.latency_ms
            out, error = parse_output(response.content)
            if error:
                retries = 1
                prepared.request.user += (
                    f"\n\nPoprzednia odpowiedź była niepoprawna ({error}). Zwróć wyłącznie JSON zgodny ze schematem."
                )
                response = provider.complete(prepared.request)
                _add(usage, response.usage)
                latency += response.latency_ms
                out, error = parse_output(response.content)
            op.model = response.model
            if error:
                raise AiError(f"Model zwrócił wynik niezgodny ze schematem także po ponowieniu ({error[:300]}).")
            # Źródło z zestawu testowego → ocena wyniku modelu przed walidacją (ADR-24); bez dodatkowych zapytań.
            expected = expected_for(source.content_sha256)
            evaluation = (
                evaluation_summary(evaluate(out.model_dump(), expected, existing_criteria=ctx.criteria))
                if expected
                else None
            )
            result = check(out, prepared.masked, ctx, max_criteria=settings.ai_max_story_criteria)
            saved = save_proposals(session, op, source, ctx, result, masker)
            decision_log = decision_log_out(session, source, result, masker)
    except AiError as exc:
        log.warning("Operacja AI %s zakończona błędem: %s", op.id, exc)
        _fill_usage(op, usage, latency, settings, provider)
        _fail(session, op, str(exc))
        return op
    except Exception:  # noqa: BLE001 — operacja w tle nie może zawiesić wątku roboczego
        log.exception("Operacja AI %s zakończona wyjątkiem", op.id)
        _fill_usage(op, usage, latency, settings, provider)
        _fail(session, op, "Nieoczekiwany błąd podczas ekstrakcji — spróbuj ponownie; szczegóły w logu aplikacji.")
        return op

    _fill_usage(op, usage, latency, settings, provider)
    log.info("Operacja AI %s: gotowe, %s propozycji, %s ms", op.id, len(saved), latency)
    op.status = AiOperationStatus.succeeded
    op.finished_at = utcnow()
    op.result_summary = {
        "proposed": len(saved),
        "dropped": len(result.dropped),
        "dropped_items": result.dropped,
        "retries": retries,
        "not_extracted": result.not_extracted,
        "assumptions": result.assumptions,
        "decision_log": decision_log,
        "decision_log_dropped": result.decision_log_dropped,
        "open_uncovered": masker.unmask(result.open_uncovered),
        "by_status": _by_status(saved),
        "criteria_dropped": sum(len(p.payload.get("criteria_dropped") or []) for p in saved),
        "converted": sum(1 for p in saved if p.payload.get("converted_from")),
    }
    if evaluation:
        op.result_summary["evaluation"] = evaluation
    by_kind: dict[str, int] = {}
    for p in saved:
        label = p.artifact_type.value if p.artifact_type and p.kind.value != "update_artifact" else p.kind.value
        by_kind[label] = by_kind.get(label, 0) + 1
    tokens = (op.input_tokens or 0) + (op.output_tokens or 0)
    audit.record(
        session,
        workspace_id=op.workspace_id,
        actor=None,
        actor_type=Origin.ai,
        action="ai_operation.finished",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Ekstrakcja ze źródła „{source.title}”: {len(saved)} propozycji"
        + (f", {len(result.dropped)} odrzucone przez walidację" if result.dropped else "")
        + f" (model {op.model}, {tokens:,} tokenów)".replace(",", " "),
        data={"project_id": str(op.project_id), "source_id": str(source.id), "by_kind": by_kind},
    )
    session.flush()
    return op


def _fill_usage(op: AiOperation, usage: AiUsage, latency: int, settings, provider=None) -> None:
    op.requests = getattr(provider, "requests_made", 0) if provider is not None else 0
    op.input_tokens = usage.input_tokens
    op.output_tokens = usage.output_tokens
    op.cache_read_tokens = usage.cache_read_tokens
    op.cache_write_tokens = usage.cache_write_tokens
    op.latency_ms = latency
    if op.provider == "simulated":
        op.cost = 0.0
    elif op.model:
        op.cost = cost_of(op.model, usage, routing.settings_for(op.provider_slot.value, settings))
        if op.cost is None:
            log.warning("Brak ceny dla modelu %s w AWB_AI_PRICES — koszt operacji pusty", op.model)


def _by_status(saved) -> dict[str, int]:
    counts: dict[str, int] = {}
    for p in saved:
        status = p.payload.get("finding_status") or "proposed"
        counts[status] = counts.get(status, 0) + 1
    return counts


def run_next_operation(session: Session) -> AiOperation | None:
    """Jedno zadanie z kolejki: pobranie i wykonanie w podanej sesji (testy, wątek roboczy)."""
    op = claim_next(session)
    if op is None:
        return None
    return run_operation(session, op)


def fail_stale(session: Session) -> int:
    """Operacje „w toku” porzucone przez restart aplikacji (np. nowe wdrożenie na Renderze) → „błąd”.

    Żywa operacja trzyma blokadę swojego wiersza przez cały potok (transakcja wątku roboczego), więc `SKIP LOCKED`
    pomija ją bez względu na to, jak długo czeka na model. Wiersz bez blokady w stanie „w toku” nie ma już
    wykonawcy — oznaczamy go od razu. Krótki margines chroni chwilę między pobraniem zadania a startem potoku.
    """
    limit = utcnow() - timedelta(seconds=30)
    stale = session.scalars(
        select(AiOperation)
        .where(AiOperation.status == AiOperationStatus.running, AiOperation.started_at < limit)
        .with_for_update(skip_locked=True)
    ).all()
    for op in stale:
        again = (
            "uruchom ekstrakcję ponownie"
            if op.kind == AiOperationKind.extract_from_source
            else "uruchom akcję AI ponownie"
        )
        _fail(session, op, f"Operacja została przerwana (np. restart aplikacji) — {again}.")
    return len(stale)
