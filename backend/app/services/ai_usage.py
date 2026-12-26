"""Zużycie AI (iteracja 11, ADR-26): dzienne limity zapytań per model, zapasowy dostawca i panel „Zużycie AI”.

Wszystko liczy skrypt z tabel `ai_operations` i `proposals` (bez nowych tabel). Doba limitu zaczyna się o
`AWB_AI_DAILY_RESET_HOUR` czasu polskiego (ADR-25). Limity:

- `AWB_AI_DAILY_REQUEST_LIMITS` — dla każdego modelu osobno (dostawca, także zapasowy, liczy limit per model);
- `AWB_AI_DAILY_REQUEST_LIMIT` — górna granica wszystkich zapytań do **głównego** dostawcy.
"""

from collections import Counter
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import routing
from app.ai.provider import AiUsage, cost_of
from app.config import get_settings
from app.db import utcnow
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    AiProviderSlot,
    Artifact,
    ArtifactVersion,
    Project,
    Proposal,
    ProposalKind,
    ProposalStatus,
    Source,
    User,
)
from app.models.enums import AI_OPERATION_KIND_LABEL_PL, AI_PROVIDER_SLOT_LABEL_PL, AI_TIER_LABEL_PL, STORY_AI_KINDS

TIMEZONE = ZoneInfo("Europe/Warsaw")
ACTIVE = (AiOperationStatus.queued, AiOperationStatus.running)
SCRIPT_PROVIDER = "skrypt"  # ocena storki bez kryteriów — wynik skryptu, bez zapytania (ADR-25)
TOP_OPERATIONS = 10


def day_start(now: datetime | None = None) -> datetime:
    """Początek „doby limitu”: ostatnia godzina resetu czasu polskiego (domyślnie 9:00 — północ w Kalifornii)."""
    local = (now or utcnow()).astimezone(TIMEZONE)
    start = local.replace(hour=get_settings().ai_daily_reset_hour, minute=0, second=0, microsecond=0)
    if local < start:
        start -= timedelta(days=1)
    return start


def _requests(st: AiOperationStatus, requests: int | None, provider: str | None) -> int:
    """Zapytania operacji: zakończona — policzone przez adapter; w kolejce lub w toku — rezerwacja jednego."""
    if st in ACTIVE:
        return 0 if provider == SCRIPT_PROVIDER else 1
    return requests or 0


def record_usage(op: AiOperation, usage: AiUsage, provider) -> AiUsage:
    """Zapisuje zapytania i tokeny operacji; zwraca zużycie zgłoszone przez dostawcę (podstawa kosztu).

    Próby bez zużycia (503, brak odpowiedzi) dostawca też nalicza — trzymamy je osobno jako szacunek i nie mieszamy
    z tokenami zgłoszonymi. Szacunek: wejście udanej próby tej samej operacji, a bez niej znaki / 4."""
    op.requests = getattr(provider, "requests_made", 0) if provider is not None else 0
    calls = getattr(provider, "calls", None) or []
    reported = [c.usage for c in calls if c.usage is not None]
    if reported:  # obejmuje też odpowiedzi odrzucone (odmowa, przycięcie), których potok nie dodał
        usage = AiUsage(
            input_tokens=sum(u.input_tokens for u in reported),
            output_tokens=sum(u.output_tokens for u in reported),
            cache_read_tokens=sum(u.cache_read_tokens for u in reported),
            cache_write_tokens=sum(u.cache_write_tokens for u in reported),
        )
    known = max((u.input_tokens + u.cache_read_tokens for u in reported), default=0)
    rows: dict[str, dict[str, Any]] = {}
    for c in calls:
        row = rows.setdefault(c.model, {"model": c.model, "requests": 0, "unreported": 0, "unreported_input_tokens": 0})
        row["requests"] += 1
        if c.usage is None and c.estimated_input_tokens:  # odrzucone przed przetworzeniem (4xx) nie mają tokenów
            row["unreported"] += 1
            row["unreported_input_tokens"] += known or c.estimated_input_tokens
    op.model_calls = list(rows.values()) or None
    answered = next((c.model for c in reversed(calls) if c.usage is not None), None)
    if answered:  # także przy odrzuconej odpowiedzi: tokeny i koszt należą do modelu, który odpowiedział
        op.model = answered
    op.input_tokens = usage.input_tokens
    op.output_tokens = usage.output_tokens
    op.cache_read_tokens = usage.cache_read_tokens
    op.cache_write_tokens = usage.cache_write_tokens
    return usage


def record_interrupted(op: AiOperation) -> None:
    """Operacja przerwana (restart): licznik prób przepadł z procesem. Liczymy co najmniej jedną — zapytanie
    zwykle już wyszło, a dostawca je naliczył."""
    if op.provider == SCRIPT_PROVIDER or not op.model or op.requests:
        return
    op.requests = 1
    op.model_calls = [
        {"model": op.model, "requests": 1, "unreported": 1,
         "unreported_input_tokens": op.estimated_input_tokens or 0}
    ]  # fmt: skip


def _per_model(model: str | None, requests: int, model_calls: list | None) -> list[dict[str, Any]]:
    if model_calls:
        return model_calls
    return [{"model": model, "requests": requests, "unreported": 0, "unreported_input_tokens": 0}]


def _counter(used: int, limit: int | None) -> dict[str, Any]:
    return {
        "used": used,
        "limit": limit,
        "remaining": None if limit is None else max(0, limit - used),
        "blocked": limit is not None and used >= limit,
    }


def _subject(op: AiOperation, sources: dict, keys: dict) -> str:
    """Czego dotyczyła operacja: źródło, element (storka lub biblioteka), nowa storka w kreatorze albo projekt."""
    if op.source_id:
        return sources.get(op.source_id, "usunięte źródło")
    if op.artifact_id:
        return keys.get(op.artifact_id, "usunięty element")
    return "nowa storka" if op.kind in STORY_AI_KINDS else "projekt"


def usage_today(session: Session, project: Project | None = None) -> dict[str, Any]:
    """Licznik nad przyciskami AI: wszystkie zapytania głównego dostawcy, podział na modele, trasy rodzajów operacji
    i stan zapasowego dostawcy. Z projektem — trasy według trybu projektu (ADR-34: projekt w symulacji ma AI
    w symulacji, bez limitów)."""
    base = get_settings()
    settings = routing.for_project(project, base)
    start = day_start()
    ops = session.execute(
        select(AiOperation.model, AiOperation.provider_slot, AiOperation.status, AiOperation.requests,
               AiOperation.provider, AiOperation.model_calls, AiOperation.kind).where(AiOperation.created_at >= start)
    ).all()  # fmt: skip
    primary_used = 0
    per_model: dict[tuple[str, str], int] = {}
    per_kind: dict[str, int] = {}  # zapytania danego rodzaju operacji — model ma wspólny licznik wielu rodzajów
    for model, slot, st, requests, provider, model_calls, kind in ops:
        if (provider == "simulated") != (settings.ai_provider == "simulated"):
            continue  # ADR-34: licznik projektu w symulacji liczy symulację, prawdziwego dostawcy — jego zapytania
        n = _requests(st, requests, provider)
        per_kind[kind.value] = per_kind.get(kind.value, 0) + n
        if slot == AiProviderSlot.primary:
            primary_used += n
        for call in _per_model(model, n, None if st in ACTIVE else model_calls):
            if call["requests"] and call["model"]:
                key = (routing.normalize_model(call["model"]), slot.value)
                per_model[key] = per_model.get(key, 0) + call["requests"]
    limits = {routing.normalize_model(k): v for k, v in settings.ai_daily_request_limits.items()}

    def model_used(model: str | None) -> int:
        m = routing.normalize_model(model)
        return sum(n for (name, _), n in per_model.items() if name == m)

    total = _counter(primary_used, settings.ai_daily_request_limit)
    by_model = []
    for (name, slot), _used in sorted(per_model.items()):
        by_model.append({"model": name, "provider_slot": slot, **_counter(model_used(name), limits.get(name))})
    seen = {m["model"] for m in by_model}
    secondary_model = (
        routing.normalize_model(routing.model_for(AiOperationKind.extract_from_source, "secondary", settings))
        if routing.secondary_configured(settings)
        else None
    )
    by_model += [
        {"model": m, "provider_slot": "secondary" if m == secondary_model else "primary", **_counter(0, lim)}
        for m, lim in limits.items()
        if m not in seen
    ]

    routes = []
    for kind in AiOperationKind:
        tier = routing.tier_for(kind, settings)
        model = routing.model_for(kind, "primary", settings)
        own = _counter(model_used(model), limits.get(routing.normalize_model(model)))
        routes.append(
            {
                "kind": kind.value,
                "kind_label": AI_OPERATION_KIND_LABEL_PL[kind.value],
                "tier": tier,
                "tier_label": AI_TIER_LABEL_PL[tier],
                "model": model,
                "kind_used": per_kind.get(kind.value, 0),
                "used": own["used"],
                "limit": own["limit"],
                "blocked": total["blocked"] or own["blocked"],
            }
        )
    secondary = None
    if routing.secondary_configured(settings):
        model = routing.model_for(AiOperationKind.extract_from_source, "secondary", settings)
        own = _counter(model_used(model), limits.get(routing.normalize_model(model)))
        secondary = {
            "label": routing.secondary_label(settings),
            "provider": settings.ai_secondary_provider,
            "model": model,
            "free_plan": settings.ai_secondary_free_plan,
            **own,
        }
    resets = start + timedelta(days=1)
    return {
        **total,
        "resets_at": resets,
        "resets_at_label": resets.strftime("%H:%M"),
        "provider": settings.ai_provider,
        "free_plan": settings.ai_free_plan,
        "by_model": by_model,
        "routes": routes,
        "secondary": secondary,
    }


def ensure_quota(
    session: Session, kind: AiOperationKind, slot: str = "primary", project: Project | None = None
) -> None:
    """Bramka przed kolejką: wyczerpany limit modelu blokuje tylko ten model; głównego — proponuje zapasowego."""
    info = usage_today(session, project)
    secondary = info["secondary"]
    if slot == AiProviderSlot.secondary.value:
        if secondary is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Zapasowy dostawca AI nie jest skonfigurowany.")
        if secondary["blocked"]:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Limit zapasowego dostawcy AI ({secondary['label']}) na dziś też wyczerpany "
                f"({secondary['used']} z {secondary['limit']} zapytań). Wróci o {info['resets_at_label']}.",
            )
        return
    route = next(r for r in info["routes"] if r["kind"] == kind.value)
    if not route["blocked"]:
        return
    if info["blocked"]:
        message = (
            f"Limit darmowego AI na dziś wyczerpany ({info['used']} z {info['limit']} zapytań). "
            f"Wróci o {info['resets_at_label']}."
        )
    else:
        message = (
            f"Limit modelu {route['model']} na dziś wyczerpany ({route['used']} z {route['limit']} zapytań). "
            f"Wróci o {info['resets_at_label']}."
        )
    if secondary and not secondary["blocked"]:
        message += f" Możesz użyć zapasowego dostawcy ({secondary['label']}) — dane trafią do innej firmy."
    else:
        message += " Podpowiedzi skryptu w panelu działają dalej."
    raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, message)


# ---------------------------------------------------------------- panel „Zużycie AI” (lider zespołu)


def _list_cost(op: AiOperation) -> float | None:
    """Koszt „gdyby był płatny” — cena katalogowa z konfiguracji, także przy darmowym planie (szacunek)."""
    if op.provider in ("simulated", SCRIPT_PROVIDER) or not op.model:
        return 0.0 if op.provider == SCRIPT_PROVIDER else None
    usage = AiUsage(
        input_tokens=op.input_tokens or 0,
        output_tokens=op.output_tokens or 0,
        cache_read_tokens=op.cache_read_tokens or 0,
        cache_write_tokens=op.cache_write_tokens or 0,
    )
    return cost_of(routing.normalize_model(op.model), usage, list_price=True)


def _acceptance(proposals: list[Proposal]) -> dict[str, Any]:
    counts = {s.value: 0 for s in ProposalStatus}
    for p in proposals:
        counts[p.status.value] += 1
    accepted, edited, rejected = counts["accepted"], counts["edited"], counts["rejected"]
    decided = accepted + edited + rejected
    return {
        "total": len(proposals),
        "accepted": accepted,
        "edited": edited,
        "rejected": rejected,
        "pending": counts["pending"],
        "superseded": counts["superseded"],
        "acceptance_rate": round((accepted + edited) / decided, 3) if decided else None,
        "unchanged_rate": round(accepted / decided, 3) if decided else None,
    }


def _round(v: float | None) -> float | None:
    return None if v is None else round(v, 6)


def project_usage(session: Session, project: Project, days: int, *, show_subjects: bool = True) -> dict[str, Any]:
    """`days` = 0 — cały okres od założenia projektu (uwaga 9 z przeglądu 0.12.0). Okres nie sięga przed założenie
    projektu: gdy projekt jest młodszy niż wybrane 7/30/90 dni, „od” to data jego założenia (uwaga 0.12.1)."""
    since = project.created_at if days == 0 else max(utcnow() - timedelta(days=days), project.created_at)
    ops = session.scalars(
        select(AiOperation)
        .where(AiOperation.project_id == project.id, AiOperation.created_at >= since)
        .order_by(AiOperation.created_at.desc())
    ).all()
    op_ids = [op.id for op in ops]
    proposals = session.scalars(select(Proposal).where(Proposal.operation_id.in_(op_ids))).all() if op_ids else []
    list_costs = {op.id: _list_cost(op) for op in ops}
    priced = [c for c in list_costs.values() if c is not None]
    unpriced_models = sorted(
        {routing.normalize_model(op.model) for op in ops if list_costs[op.id] is None and op.model}
    )

    by_model: dict[tuple[str, str], dict[str, Any]] = {}

    def model_row(model: str | None, op: AiOperation) -> dict[str, Any]:
        key = (routing.normalize_model(model) or "—", op.provider_slot.value)
        return by_model.setdefault(
            key,
            {
                "model": key[0],
                "provider_slot": key[1],
                "provider_slot_label": AI_PROVIDER_SLOT_LABEL_PL[key[1]],
                "tiers": [],
                "operations": 0,
                "requests": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "unreported_requests": 0,
                "unreported_input_tokens": 0,
                "cost": 0.0,
                "list_cost": 0.0,
                "list_cost_known": True,
                "latency_ms_avg": None,
                "_lat": [],
            },
        )

    for op in ops:
        row = model_row(op.model, op)
        if op.tier and AI_TIER_LABEL_PL[op.tier.value] not in row["tiers"]:
            row["tiers"].append(AI_TIER_LABEL_PL[op.tier.value])
        row["operations"] += 1
        for call in _per_model(op.model, op.requests or 0, op.model_calls):  # próby na modelu, który je dostał
            called = model_row(call["model"], op)
            called["requests"] += call["requests"]
            called["unreported_requests"] += call["unreported"]
            called["unreported_input_tokens"] += call["unreported_input_tokens"]
        row["input_tokens"] += (op.input_tokens or 0) + (op.cache_read_tokens or 0)
        row["output_tokens"] += op.output_tokens or 0
        row["cost"] += op.cost or 0.0
        if list_costs[op.id] is None:
            row["list_cost_known"] = False
        else:
            row["list_cost"] += list_costs[op.id]
        if op.latency_ms:
            row["_lat"].append(op.latency_ms)
    models = []
    for row in sorted(by_model.values(), key=lambda r: (-r["requests"], r["model"])):
        lat = row.pop("_lat")
        row["latency_ms_avg"] = round(sum(lat) / len(lat)) if lat else None
        row["cost"], row["list_cost"] = _round(row["cost"]), _round(row["list_cost"])
        models.append(row)

    by_kind = []
    for kind in AiOperationKind:
        mine = [op for op in ops if op.kind == kind]
        if not mine:
            continue
        by_kind.append(
            {
                "kind": kind.value,
                "kind_label": AI_OPERATION_KIND_LABEL_PL[kind.value],
                # poziom zapisany przy operacjach (ADR-26); bez zapisu — z obecnej konfiguracji
                "tier": Counter(op.tier.value for op in mine if op.tier).most_common(1)[0][0]
                if any(op.tier for op in mine)
                else routing.tier_for(kind),
                "operations": len(mine),
                "succeeded": sum(1 for op in mine if op.status == AiOperationStatus.succeeded),
                "failed": sum(1 for op in mine if op.status == AiOperationStatus.failed),
                "script_only": sum(1 for op in mine if op.provider == SCRIPT_PROVIDER),
                "requests": sum(op.requests or 0 for op in mine),
            }
        )

    source_props = [p for p in proposals if p.kind != ProposalKind.draft_change]
    editor_props = [p for p in proposals if p.kind == ProposalKind.draft_change]
    # Artefakty z AI: powstałe lub zmienione po przyjęciu propozycji ze źródła oraz storki zapisane z pomocą asystenta.
    artifacts = {
        p.result_artifact_id or p.target_artifact_id
        for p in source_props
        if p.status in (ProposalStatus.accepted, ProposalStatus.edited)
        and (p.result_artifact_id or p.target_artifact_id)
    }
    if op_ids:
        artifacts |= set(
            session.scalars(
                select(ArtifactVersion.artifact_id).where(ArtifactVersion.ai_operation_id.in_(op_ids))
            ).all()
        )
    total_list_cost = sum(priced)
    totals = {
        "operations": len(ops),
        "requests": sum(op.requests or 0 for op in ops),
        "input_tokens": sum((op.input_tokens or 0) + (op.cache_read_tokens or 0) for op in ops),
        "output_tokens": sum(op.output_tokens or 0 for op in ops),
        "unreported_requests": sum(m["unreported_requests"] for m in models),
        "unreported_input_tokens": sum(m["unreported_input_tokens"] for m in models),
        "cost": _round(sum(op.cost or 0.0 for op in ops)),
        "list_cost": _round(total_list_cost),
        "list_cost_complete": not unpriced_models,
        "unpriced_models": unpriced_models,
        "ai_artifacts": len(artifacts),
        "list_cost_per_artifact": _round(total_list_cost / len(artifacts)) if artifacts and priced else None,
        "secondary_operations": sum(1 for op in ops if op.provider_slot == AiProviderSlot.secondary),
    }

    sources = {
        s.id: s.title
        for s in session.scalars(select(Source).where(Source.id.in_({op.source_id for op in ops if op.source_id})))
    } if ops else {}  # fmt: skip
    keys = {
        a.id: a.key
        for a in session.scalars(
            select(Artifact).where(Artifact.id.in_({op.artifact_id for op in ops if op.artifact_id}))
        )
    } if ops else {}  # fmt: skip
    users = {
        u.id: u.display_name
        for u in session.scalars(select(User).where(User.id.in_({op.requested_by for op in ops if op.requested_by})))
    } if ops else {}  # fmt: skip

    def weight(op: AiOperation) -> tuple[float, int]:
        return (list_costs[op.id] or 0.0, (op.input_tokens or 0) + (op.output_tokens or 0))

    top = [
        {
            "id": op.id,
            "kind": op.kind.value,
            "kind_label": AI_OPERATION_KIND_LABEL_PL[op.kind.value],
            "status": op.status.value,
            "model": op.model,
            "tier": op.tier.value if op.tier else None,
            "provider_slot": op.provider_slot.value,
            "subject": _subject(op, sources, keys) if show_subjects else None,
            "requested_by": users.get(op.requested_by),
            "requests": op.requests or 0,
            "tokens": (op.input_tokens or 0) + (op.cache_read_tokens or 0) + (op.output_tokens or 0),
            "cost": op.cost,
            "list_cost": list_costs[op.id],
            "created_at": op.created_at,
        }
        for op in sorted((op for op in ops if op.provider != SCRIPT_PROVIDER), key=weight, reverse=True)[
            :TOP_OPERATIONS
        ]
    ]
    settings = get_settings()
    return {
        "project_id": project.id,
        "days": days,
        "since": since,
        "free_plan": settings.ai_free_plan,
        "provider": settings.ai_provider,
        "today": usage_today(session),
        "totals": totals,
        "by_model": models,
        "by_kind": by_kind,
        "acceptance_sources": _acceptance(source_props),
        "acceptance_editor": _acceptance(editor_props),
        "top_operations": top,
    }
