"""AI Coach (ADR-40, moduł M10 w wersji pośredniej): porady dla lidera zespołu w panelu „Zużycie AI”.

Najpierw skrypt (ADR-15): reguły nad dziennikiem operacji AI projektu i decyzjami o propozycjach liczą wskaźniki
i wybierają porady — bez modelu, bez zużycia limitu. Model (mały) tylko na żądanie, przyciskiem „Podsumuj z AI”:
jedno zapytanie, które z gotowych porad i liczb pisze krótkie podsumowanie z trzema krokami. Model nie dostaje
treści storek ani źródeł — tylko liczby, rodzaje operacji i klucze storek (te ostatnie tylko dla członka przestrzeni).
Podsumowanie niczego nie zmienia w projekcie; wynik jest w podsumowaniu operacji (`result_summary`).
"""

import hashlib
import json
from collections import Counter, defaultdict
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.provider import AiError
from app.db import utcnow
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    Artifact,
    Project,
    Proposal,
    ProposalStatus,
    User,
)
from app.models.enums import AI_OPERATION_KIND_LABEL_PL, count_pl

SCRIPT_PROVIDER = "skrypt"
MIN_DECIDED = 3  # tyle rozstrzygniętych propozycji, zanim akceptacja coś mówi
LOW_ACCEPTANCE = 0.5
HIGH_EDITED = 0.5
REPEAT_MIN = 3  # ta sama operacja na tym samym elemencie
FAILED_MIN = 2
FAILED_SHARE = 0.2
LIMIT_NEAR = 0.8
PENDING_MANY = 10
DOMINANT_SHARE = 0.5
DOMINANT_MIN_REQUESTS = 5
MAX_SUMMARY = 700
MAX_ACTION = 220
MAX_ACTIONS = 3

# Rada przy rodzaju operacji, który zużywa większość zapytań — co zespół może zrobić inaczej.
DOMINANT_ADVICE = {
    "extract_from_source": "Wgrywaj transkrypty po spotkaniu w całości zamiast w kawałkach — jedna ekstrakcja to "
    "jedno zapytanie do dużego modelu, a skrzynka i tak łączy powtórzenia.",
    "story_quality": "Oceniaj storkę po większej zmianie treści — ocena bez zmian korzysta z pamięci wyników, a "
    "podpowiedzi na żywo w edytorze nie zużywają limitu.",
    "story_criteria": "Przed uzupełnieniem kryteriów przez AI dopisz szkic w szablonie — model ma wtedy mniej do "
    "zgadywania i mniej poprawek.",
    "story_draft": "Szkic storki z AI warto robić raz, a dopracowywać ręcznie z podpowiedziami szablonu.",
}
_SEVERITY_ORDER = {"warn": 0, "info": 1, "ok": 2}


def _tip(code: str, severity: str, title: str, detail: str, kind: str | None = None) -> dict[str, Any]:
    return {"code": code, "severity": severity, "title": title, "detail": detail, "kind": kind}


def _pct(v: float) -> str:
    return f"{round(v * 100)}%"


def _label(kind: str) -> str:
    return AI_OPERATION_KIND_LABEL_PL[kind]


def tips(session: Session, project: Project, days: int, *, show_subjects: bool = True) -> dict[str, Any]:
    """Porady skryptu i liczby, z których powstały. `days` = 0 — od początku projektu (jak panel)."""
    from app.services.ai_usage import usage_today

    since = project.created_at if days == 0 else max(utcnow() - timedelta(days=days), project.created_at)
    ops = session.scalars(
        select(AiOperation).where(
            AiOperation.project_id == project.id,
            AiOperation.created_at >= since,
            AiOperation.kind != AiOperationKind.coach_summary,  # podsumowanie nie ocenia samego siebie
        )
    ).all()
    op_kind = {op.id: op.kind.value for op in ops}
    proposals = (
        session.execute(select(Proposal.operation_id, Proposal.status).where(Proposal.operation_id.in_(op_kind))).all()
        if op_kind
        else []
    )
    out: list[dict[str, Any]] = []

    if not ops:
        out.append(
            _tip(
                "C00",
                "info",
                "Brak operacji AI w tym okresie",
                "Porady pojawią się, gdy zespół zacznie korzystać z AI — ekstrakcji ze źródeł albo asystenta storki.",
            )
        )
        return {"since": since, "tips": out, "numbers": {"operations": 0, "requests": 0}}

    # C01, C02 — akceptacja i poprawki propozycji per rodzaj operacji
    per_kind: dict[str, Counter] = defaultdict(Counter)
    for op_id, st in proposals:
        per_kind[op_kind[op_id]][st.value] += 1
    acceptance: dict[str, float] = {}
    for kind, c in sorted(per_kind.items()):
        decided = c["accepted"] + c["edited"] + c["rejected"]
        if decided < MIN_DECIDED:
            continue
        rate = (c["accepted"] + c["edited"]) / decided
        acceptance[kind] = round(rate, 3)
        if rate < LOW_ACCEPTANCE:
            out.append(
                _tip(
                    "C01",
                    "warn",
                    f"Propozycje z operacji „{_label(kind)}” są często odrzucane",
                    f"Przyjęto {_pct(rate)} z {decided} rozstrzygniętych. Sprawdź, czego brakuje w wejściu (szablon "
                    "storki, słownik pojęć, jakość transkryptu) i czy odrzucenia mają wspólny powód.",
                    kind,
                )
            )
        elif c["edited"] / max(1, c["accepted"] + c["edited"]) >= HIGH_EDITED:
            out.append(
                _tip(
                    "C02",
                    "warn",
                    f"Propozycje z operacji „{_label(kind)}” zwykle wymagają poprawek",
                    f"{c['edited']} z {c['accepted'] + c['edited']} przyjętych poprawiono przed zapisem. Uzupełnij "
                    "słownik pojęć i szablon storki — model użyje ich nazw zamiast własnych.",
                    kind,
                )
            )
        else:
            out.append(
                _tip(
                    "C08",
                    "ok",
                    f"Propozycje z operacji „{_label(kind)}” się przydają",
                    f"Przyjęto {_pct(rate)} z {decided} rozstrzygniętych.",
                    kind,
                )
            )

    # C03 — ta sama operacja wielokrotnie na tym samym elemencie
    repeats = Counter((op.kind.value, op.artifact_id or op.source_id) for op in ops if op.artifact_id or op.source_id)
    repeated = [(k, n) for k, n in repeats.most_common() if n >= REPEAT_MIN]
    if repeated:
        (kind, target_id), n = repeated[0]
        what = "tego samego elementu"
        if show_subjects:
            key = session.scalar(select(Artifact.key).where(Artifact.id == target_id))
            what = f"storki {key}" if key else "tego samego źródła"
        more = f" (i {count_pl(len(repeated) - 1, 'podobny przypadek', 'podobne przypadki', 'podobnych przypadków')})"
        out.append(
            _tip(
                "C03",
                "warn",
                "Ta sama operacja uruchamiana wiele razy",
                f"„{_label(kind)}” dla {what}: {n} razy w tym okresie"
                + (more if len(repeated) > 1 else "")
                + ". Wynik bez zmian treści jest pamiętany — zmieniaj treść przed kolejnym uruchomieniem albo "
                "przyjmij część propozycji i popraw resztę ręcznie.",
                kind,
            )
        )

    # C04 — błędy operacji
    failed = [op for op in ops if op.status == AiOperationStatus.failed]
    if len(failed) >= FAILED_MIN and len(failed) / len(ops) >= FAILED_SHARE:
        top_kind = Counter(op.kind.value for op in failed).most_common(1)[0][0]
        out.append(
            _tip(
                "C04",
                "warn",
                "Dużo operacji AI kończy się błędem",
                f"{len(failed)} z {len(ops)} operacji ({_pct(len(failed) / len(ops))}), "
                f"najczęściej „{_label(top_kind)}”. "
                "Zwykle to przeciążenie albo limit darmowego modelu — uruchamiaj ciężkie operacje poza godzinami "
                "szczytu albo użyj zapasowego dostawcy.",
                top_kind,
            )
        )

    # C05 — rodzaj operacji, który zużywa większość zapytań
    req_by_kind = Counter()
    for op in ops:
        if op.provider != SCRIPT_PROVIDER:
            req_by_kind[op.kind.value] += op.requests or 0
    total_requests = sum(req_by_kind.values())
    if total_requests >= DOMINANT_MIN_REQUESTS:
        kind, n = req_by_kind.most_common(1)[0]
        if n / total_requests >= DOMINANT_SHARE and kind in DOMINANT_ADVICE:
            out.append(
                _tip(
                    "C05",
                    "info",
                    f"Najwięcej zapytań idzie na „{_label(kind)}”",
                    f"{n} z {total_requests} zapytań ({_pct(n / total_requests)}). {DOMINANT_ADVICE[kind]}",
                    kind,
                )
            )

    # C06 — limit dnia blisko wyczerpania (doba limitu, wszystkie projekty)
    today = usage_today(session, project)
    near = [m for m in today["by_model"] if m["limit"] and m["used"] / m["limit"] >= LIMIT_NEAR]
    if near:
        m = max(near, key=lambda x: x["used"] / x["limit"])
        out.append(
            _tip(
                "C06",
                "warn",
                f"Limit dnia modelu {m['model']} prawie wyczerpany",
                f"Wykorzystano {m['used']} z {m['limit']} zapytań; limit wróci o {today['resets_at_label']}. "
                "Ekstrakcje i inne operacje na tym modelu zaplanuj po odnowieniu albo użyj podpowiedzi skryptu.",
            )
        )

    # C07 — propozycje czekające na decyzję
    pending = sum(1 for _, st in proposals if st == ProposalStatus.pending)
    if pending >= PENDING_MANY:
        out.append(
            _tip(
                "C07",
                "info",
                "W skrzynce czeka dużo propozycji",
                f"{pending} propozycji AI bez decyzji. Rozstrzygnij je przed kolejną ekstrakcją — nowe ustalenia "
                "z kolejnego źródła łatwiej porównać z zatwierdzonymi.",
            )
        )

    # C09 — skrypt zamiast modelu
    script_only = sum(1 for op in ops if op.provider == SCRIPT_PROVIDER)
    if script_only:
        out.append(
            _tip(
                "C09",
                "ok",
                "Część pracy wykonał skrypt bez modelu",
                f"{count_pl(script_only, 'operacja', 'operacje', 'operacji')} bez zapytania do modelu (bramka "
                "skryptowa, pamięć wyników). To nie zużywa limitu.",
            )
        )

    out.sort(key=lambda t: (_SEVERITY_ORDER[t["severity"]], t["code"]))
    numbers = {
        "operations": len(ops),
        "requests": total_requests,
        "failed": len(failed),
        "script_only": script_only,
        "pending_proposals": pending,
        "acceptance_by_kind": {_label(k): v for k, v in acceptance.items()},
        "requests_by_kind": {_label(k): v for k, v in req_by_kind.items() if v},
    }
    return {"since": since, "tips": out, "numbers": numbers}


# ---------------------------------------------------------------- „Podsumuj z AI” (jedno zapytanie, mały model)


def summary_input(data: dict[str, Any], days: int) -> dict[str, Any]:
    return {"days": days, "tips": data["tips"], "numbers": data["numbers"]}


def input_hash(raw: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


def prompt(project: Project, raw: dict[str, Any]) -> str:
    lines = [f"- {t['code']} [{t['severity']}] {t['title']} — {t['detail']}" for t in raw["tips"]]
    period = "od początku projektu" if raw["days"] == 0 else f"ostatnie {raw['days']} dni"
    return (
        f"Projekt: {project.name}\n\n<okres>{period}</okres>\n\n<liczby>\n"
        + json.dumps(raw["numbers"], ensure_ascii=False, sort_keys=True)
        + "\n</liczby>\n\n<porady>\n"
        + "\n".join(lines)
        + "\n</porady>\n\nNapisz podsumowanie dla lidera zespołu i najwyżej 3 kroki."
    )


def latest_summary(session: Session, project: Project) -> AiOperation | None:
    return session.scalars(
        select(AiOperation)
        .where(AiOperation.project_id == project.id, AiOperation.kind == AiOperationKind.coach_summary)
        .order_by(AiOperation.created_at.desc())
    ).first()


def request_summary(
    session: Session, project: Project, days: int, *, actor: User, show_subjects: bool, force: bool, provider_slot: str
) -> tuple[AiOperation, bool]:
    from app.services import ai_actions

    data = tips(session, project, days, show_subjects=show_subjects)
    if data["numbers"]["operations"] == 0:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "W tym okresie nie ma operacji AI — nie ma czego podsumować."
        )
    raw = summary_input(data, days)
    try:
        prepared = ai_actions.prepare_coach(project, raw)
    except AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    if not force:
        op, cached = ai_actions._find_reusable(session, project, prepared.kind, prepared.input_hash, actor)
        if op is not None:
            return op, cached
    op = ai_actions._enqueue(
        session, project, prepared, raw, actor=actor, provider_slot=provider_slot,
        summary=f"Uruchomiono podsumowanie AI Coacha ({count_pl(len(raw['tips']), 'porada', 'porady', 'porad')})",
    )  # fmt: skip
    return op, False


class ActionIn(BaseModel):
    text: str
    based_on: str = ""


class CoachOut(BaseModel):
    summary: str = Field(min_length=10)
    actions: list[ActionIn] = []


def validate(res: CoachOut, raw: dict[str, Any]) -> tuple[dict[str, Any], list[dict], list[str]]:
    """Skrypt po modelu: kroki tylko na podstawie porad z wejścia, długości przycięte, najwyżej 3 kroki."""
    codes = {t["code"] for t in raw["tips"]}
    warnings: list[str] = []
    dropped: list[dict] = []
    summary = res.summary.strip()
    if len(summary) > MAX_SUMMARY:
        summary = summary[: MAX_SUMMARY - 1].rstrip() + "…"
        warnings.append("Podsumowanie skrócone.")
    actions = []
    for a in res.actions:
        text = a.text.strip()
        code = a.based_on.strip().upper()
        if not text:
            continue
        if code not in codes:
            dropped.append({"title": text[:120], "reason": "krok nie opiera się na żadnej poradzie skryptu"})
            continue
        if len(actions) >= MAX_ACTIONS:
            dropped.append({"title": text[:120], "reason": "więcej niż 3 kroki"})
            continue
        if len(text) > MAX_ACTION:
            text = text[: MAX_ACTION - 1].rstrip() + "…"
        actions.append({"text": text, "based_on": code})
    return {"summary": summary, "actions": actions}, dropped, warnings
