"""Operacje AI na projekcie, bez storki (iteracja 17, ADR-33): podpowiedź kroku i treść elementu biblioteki.

- **Zaproponuj kroki** (uwaga 132, Z17-3): propozycje z integracji bez kroku. Najpierw **skrypt** — wspólne słowa
  tytułu i opisu zgłoszenia z nazwą kroku i tytułami storek kroku (ADR-15). Model (mały) tylko dla reszty, **jednym
  zapytaniem dla całej paczki**. Podpowiedź trafia do treści propozycji (`payload.step_suggestion`) i nigdy nie
  przypisuje kroku sama — analityk zatwierdza ją przy akceptacji albo wybiera inny krok.
- **Zaproponuj treść** (uwaga 94): kandydat do biblioteki (powtarzający się warunek) → tytuł, treść, parametry
  reguły albo pojęcia. Wynik w podsumowaniu operacji wypełnia formularz; nic nie zapisuje się samo.

Wspólne z asystentem storki (`story_ai.py`): dzienny limit, pamięć wyników po odcisku wejścia, operacja w tle,
jedno ponowienie przy wyniku niezgodnym ze schematem, wpis w dzienniku audytu.
"""

import hashlib
import json
import logging
import re
import uuid
from typing import Any

from fastapi import HTTPException, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import routing
from app.ai.provider import AiError, AiRequest, AiUsage, estimate_tokens
from app.ai.skills import SkillNotFound, load_skill
from app.db import utcnow
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    Artifact,
    ArtifactStatus,
    ArtifactType,
    Origin,
    Process,
    ProcessStep,
    Project,
    Proposal,
    ProposalKind,
    ProposalOrigin,
    ProposalStatus,
    User,
)
from app.models.enums import AI_OPERATION_KIND_LABEL_PL, count_pl
from app.services import ai_usage, audit
from app.services.content import sanitize_html
from app.services.graph import ReuseCandidate, _analyze
from app.services.masking import Masker

log = logging.getLogger(__name__)

SKILL_OF = {
    AiOperationKind.step_suggest: "ba-step-suggest",
    AiOperationKind.library_draft: "ba-library-draft",
    AiOperationKind.coach_summary: "ba-ai-coach",  # ADR-40, porady liczy services/ai_coach.py
}
ACTION_OF = {
    AiOperationKind.step_suggest: "steps",
    AiOperationKind.library_draft: "library",
    AiOperationKind.coach_summary: "coach",
}
ACTIVE = (AiOperationStatus.queued, AiOperationStatus.running)
MAX_OUTPUT_TOKENS = 2000
MAX_ITEMS = 30  # zgłoszeń w jednym zapytaniu
STORIES_PER_STEP = 8
SCRIPT_MIN_SCORE = 2  # nazwa kroku liczy się podwójnie: jedno wspólne słowo z nazwą wystarcza
LIBRARY_TYPES = ("rule", "term")
_LEGAL_CLAIM = re.compile(r"(?i:(?<!\w)art\.\s*\d|§\s*\d|dz\.\s*u\.)")


# ---------------------------------------------------------------- kroki projektu


def project_steps(session: Session, project: Project) -> list[dict]:
    """Kroki aktywnych procesów projektu z kodem dla modelu (kod kroku, a przy kilku procesach — z numerem procesu)
    i tytułami storek kroku — wspólne dla skryptu i modelu."""
    processes = list(
        session.scalars(
            select(Process).where(Process.project_id == project.id, Process.archived.is_(False)).order_by(Process.name)
        )
    )
    rows = []
    for n, proc in enumerate(processes, 1):
        for step in session.scalars(
            select(ProcessStep).where(ProcessStep.process_id == proc.id).order_by(ProcessStep.position)
        ):
            titles = list(
                session.scalars(
                    select(Artifact.title)
                    .where(
                        Artifact.step_id == step.id,
                        Artifact.type == ArtifactType.story,
                        Artifact.status.not_in([ArtifactStatus.cancelled, ArtifactStatus.archived]),
                    )
                    .order_by(Artifact.key)
                    .limit(STORIES_PER_STEP)
                )
            )
            rows.append({"step": step, "process": proc.name, "n": n, "stories": titles})
    codes = [r["step"].code for r in rows]
    for r in rows:
        r["code"] = r["step"].code if codes.count(r["step"].code) == 1 else f"{r['n']}.{r['step'].code}"
        r["label"] = f"{r['step'].code} {r['step'].name}"
    return rows


def _item_text(p: Proposal) -> str:
    return f"{p.payload.get('title') or ''} {(p.payload.get('body') or '')[:600]}"


def script_step(p: Proposal, steps: list[dict]) -> dict | None:
    """Krok ze wspólnych słów (skrypt, ADR-15): nazwa kroku ×2, tytuły storek kroku ×1; wynik jednoznaczny."""
    words = _analyze(_item_text(p))[0]
    if not words:
        return None
    scored = []
    for s in steps:
        name = words & _analyze(s["step"].name)[0]
        stories = words & frozenset().union(*[_analyze(t)[0] for t in s["stories"]]) if s["stories"] else frozenset()
        scored.append((2 * len(name) + len(stories - name), s, name | stories))
    scored.sort(key=lambda x: -x[0])
    if not scored or scored[0][0] < SCRIPT_MIN_SCORE or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    best, s, shared = scored[0]
    # Słowa ze zgłoszenia w oryginalnej formie (rdzenie ze skryptu są nieczytelne dla analityka).
    found = dict.fromkeys(w.lower() for w in re.findall(r"\w+", _item_text(p)) if _analyze(w)[0] & shared)
    return {
        "step_id": str(s["step"].id),
        "step": s["label"],
        "by": "skrypt",
        "confidence": min(0.9, 0.4 + 0.1 * best),
        "rationale": f"Zgłoszenie mówi o: {', '.join(list(found)[:6])} — tak jak krok {s['label']}"
        + (f", proces {s['process']}" if len({x["process"] for x in steps}) > 1 else "")
        + ").",
    }


def pending_without_step(session: Session, project: Project, *, include_suggested: bool) -> list[Proposal]:
    rows = session.scalars(
        select(Proposal)
        .where(
            Proposal.project_id == project.id,
            Proposal.origin == ProposalOrigin.integration,
            Proposal.kind == ProposalKind.new_artifact,
            Proposal.status == ProposalStatus.pending,
            Proposal.step_id.is_(None),
        )
        .order_by(Proposal.created_at, Proposal.ref)
    ).all()
    return [
        p for p in rows if not p.payload.get("missing") and (include_suggested or not p.payload.get("step_suggestion"))
    ]


def _set_suggestion(p: Proposal, suggestion: dict | None) -> None:
    payload = dict(p.payload)
    if suggestion is None:
        payload.pop("step_suggestion", None)
    else:
        payload["step_suggestion"] = suggestion
    p.payload = payload  # nowy słownik — JSONB bez śledzenia zmian w miejscu


# ---------------------------------------------------------------- przygotowanie zapytań


class Prepared:
    def __init__(self, kind: AiOperationKind, request: AiRequest, masker: Masker, input_hash: str, refs: list[str]):
        self.kind, self.request, self.masker, self.input_hash, self.refs = kind, request, masker, input_hash, refs


def _people(session: Session, project: Project) -> list[str]:
    from app.services.story_ai import _people as story_people

    return story_people(session, project.workspace_id, [])


def _request(kind: AiOperationKind, user: str, meta: dict) -> AiRequest:
    try:
        skill = load_skill(SKILL_OF[kind])
    except SkillNotFound as exc:
        raise AiError(str(exc)) from exc
    return AiRequest(
        skill=skill.name,
        skill_version=skill.version,
        tier=routing.tier_for(kind),
        system=skill.system_prompt(),
        user=user,
        output_schema=skill.schema,
        max_tokens=MAX_OUTPUT_TOKENS,
        meta=meta,
    )


def _digest(kind: AiOperationKind, request: AiRequest, raw: Any) -> str:
    body = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(f"{kind.value}\n{request.skill_version}\n{request.user}\n{body}".encode()).hexdigest()


def prepare_steps(session: Session, project: Project, proposals: list[Proposal]) -> Prepared:
    steps = project_steps(session, project)
    masker = Masker(people=_people(session, project))
    step_lines = []
    for s in steps:
        line = f"- {s['code']} · {s['step'].name}" + (f" (proces: {s['process']})" if len(steps) > 1 else "")
        if s["stories"]:
            line += " — storki: " + "; ".join(s["stories"])
        step_lines.append(line)
    items = [
        {"ref": p.ref, "title": p.payload.get("title") or "", "body": (p.payload.get("body") or "")[:600]}
        for p in proposals
    ]
    item_lines = [f"- {i['ref']}: {i['title']}" + (f" — {i['body']}" if i["body"] else "") for i in items]
    user = (
        f"Projekt: {project.name}\n\n<kroki>\n"
        + masker.mask("\n".join(step_lines) or "- brak")
        + "\n</kroki>\n\n<zgloszenia>\n"
        + masker.mask("\n".join(item_lines))
        + "\n</zgloszenia>\n\nDla każdego zgłoszenia zaproponuj krok procesu (kod z listy albo null)."
    )
    meta = {
        "mode": "step_suggest",
        "steps": [{"code": s["code"], "name": s["step"].name, "stories": s["stories"]} for s in steps],
        "items": masker.mask_all(items),
    }
    request = _request(AiOperationKind.step_suggest, user, meta)
    raw = {"proposals": sorted(str(p.id) for p in proposals)}
    digest = _digest(AiOperationKind.step_suggest, request, raw)
    return Prepared(AiOperationKind.step_suggest, request, masker, digest, [p.ref for p in proposals])


def candidate_input(candidate: ReuseCandidate, artifact_type: str) -> dict:
    return {
        "fingerprint": candidate.fingerprint,
        "artifact_type": artifact_type,
        "kind": candidate.kind,
        "text": candidate.text,
        "fragments": [{"key": o.story.key, "text": o.text} for o in candidate.occurrences],
        "value_conflict": list(candidate.value_conflict),
    }


def prepare_library(session: Session, project: Project, data: dict) -> Prepared:
    masker = Masker(people=_people(session, project))
    library = session.execute(
        select(Artifact.key, Artifact.title).where(
            Artifact.workspace_id == project.workspace_id,
            Artifact.type == ArtifactType(data["artifact_type"]),
            Artifact.status != ArtifactStatus.archived,
            (Artifact.project_id == project.id) | Artifact.project_id.is_(None),
        )
    ).all()
    fragments = "\n".join(f"- {f['key']}: {f['text']}" for f in data["fragments"])
    lib_lines = "\n".join(f"- {k} {t}" for k, t in library[:40]) or "- brak"
    conflict = (
        "\nRóżne wartości w podobnych fragmentach (skrypt): " + ", ".join(data["value_conflict"])
        if data["value_conflict"]
        else ""
    )
    user = (
        f"Typ: {data['artifact_type']}\n\n<kontekst_projektu>\nProjekt: {project.name}\n"
        "Istniejące elementy tego typu:\n"
        + masker.mask(lib_lines)
        + "\n</kontekst_projektu>\n\n<fragmenty>\n"
        + masker.mask(fragments)
        + conflict
        + "\n</fragmenty>\n\nZaproponuj jeden element biblioteki, który zastąpi powtórzenia."
    )
    meta = {
        "mode": "library_draft",
        "artifact_type": data["artifact_type"],
        "fragments": masker.mask_all(data["fragments"]),
        "value_conflict": data["value_conflict"],
    }
    request = _request(AiOperationKind.library_draft, user, meta)
    return Prepared(
        AiOperationKind.library_draft, request, masker, _digest(AiOperationKind.library_draft, request, data), []
    )


def prepare_coach(project: Project, raw: dict) -> Prepared:
    """AI Coach (ADR-40): wejście to porady i liczby skryptu — bez treści storek i źródeł, więc bez maskowania."""
    from app.services import ai_coach

    meta = {"mode": "coach_summary", "tips": raw["tips"], "numbers": raw["numbers"]}
    request = _request(AiOperationKind.coach_summary, ai_coach.prompt(project, raw), meta)
    digest = _digest(AiOperationKind.coach_summary, request, raw)
    return Prepared(AiOperationKind.coach_summary, request, Masker(people=[]), digest, [])


# ---------------------------------------------------------------- zlecenie (żądanie HTTP)


def _find_reusable(session: Session, project: Project, kind: AiOperationKind, digest: str, actor: User):
    same = (
        select(AiOperation)
        .where(AiOperation.project_id == project.id, AiOperation.kind == kind, AiOperation.input_hash == digest)
        .order_by(AiOperation.created_at.desc())
    )
    running = session.scalars(same.where(AiOperation.status.in_(ACTIVE))).first()
    if running is not None:
        return running, False
    cached = session.scalars(
        same.where(AiOperation.status == AiOperationStatus.succeeded, AiOperation.requested_by == actor.id)
    ).first()
    return cached, cached is not None


def _enqueue(
    session: Session,
    project: Project,
    prepared: Prepared,
    data: dict,
    *,
    actor: User,
    provider_slot: str,
    summary: str,
) -> AiOperation:
    ai_usage.ensure_quota(session, prepared.kind, provider_slot, project)
    project_settings = routing.for_project(project)
    op = AiOperation(
        workspace_id=project.workspace_id,
        project_id=project.id,
        kind=prepared.kind,
        requested_by=actor.id,
        skill=prepared.request.skill,
        skill_version=prepared.request.skill_version,
        input=data,
        input_hash=prepared.input_hash,
        estimated_input_tokens=estimate_tokens(prepared.request.system + prepared.request.user),
        tier=prepared.request.tier,
        provider_slot=provider_slot,
        provider=routing.settings_for(provider_slot, project_settings).ai_provider,
        model=routing.model_for(prepared.kind, provider_slot, project_settings),
    )
    session.add(op)
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="ai_operation.queued",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=summary + (" u zapasowego dostawcy AI (za zgodą analityka)" if provider_slot == "secondary" else ""),
        data={"project_id": str(project.id), "model": op.model, "provider_slot": provider_slot},
    )
    return op


def suggest_steps(
    session: Session,
    project: Project,
    *,
    actor: User,
    use_ai: bool = True,
    force: bool = False,
    provider_slot: str = "primary",
) -> dict:
    """Skrypt dla wszystkich propozycji bez kroku, potem (gdy coś zostało) jedna operacja AI dla reszty."""
    todo = pending_without_step(session, project, include_suggested=force)
    steps = project_steps(session, project)
    if not steps:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Projekt nie ma kroków procesu — najpierw dodaj proces z krokami."
        )
    by_script = 0
    rest: list[Proposal] = []
    for p in todo:
        suggestion = script_step(p, steps)
        if suggestion is not None:
            _set_suggestion(p, suggestion)
            by_script += 1
        else:
            rest.append(p)
    session.flush()
    if by_script:
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="proposal.step_suggested",
            entity_type="project",
            entity_id=project.id,
            summary=f"Podpowiedziano krok procesu skryptem dla {by_script} propozycji z integracji (bez modelu)",
            data={"project_id": str(project.id), "count": by_script, "by": "skrypt"},
        )
    op, cached = None, False
    if rest and use_ai:
        rest = rest[:MAX_ITEMS]
        try:
            prepared = prepare_steps(session, project, rest)
        except AiError as exc:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
        op, cached = (None, False) if force else _find_reusable(session, project, prepared.kind, prepared.input_hash,
                                                                actor)  # fmt: skip
        if op is not None and cached:
            applied = _apply_steps(session, project, op.result_summary.get("assignments", []), op.id)
            audit.record(
                session,
                workspace_id=project.workspace_id,
                actor=actor,
                action="proposal.step_suggested",
                entity_type="project",
                entity_id=project.id,
                summary=f"Podpowiedziano krok procesu z zapamiętanego wyniku AI dla {applied} propozycji z integracji",
                data={
                    "project_id": str(project.id),
                    "count": applied,
                    "by": "pamięć wyników",
                    "operation_id": str(op.id),
                },
            )
        elif op is None:
            op = _enqueue(
                session, project, prepared, {"proposal_ids": [str(p.id) for p in rest]}, actor=actor,
                provider_slot=provider_slot,
                summary=f"Uruchomiono podpowiedź kroku przez AI dla {len(rest)} propozycji z integracji",
            )  # fmt: skip
    return {"by_script": by_script, "for_ai": len(rest), "operation": op, "cached": cached}


def request_library_draft(
    session: Session,
    project: Project,
    candidate: ReuseCandidate,
    artifact_type: str,
    *,
    actor: User,
    force: bool = False,
    provider_slot: str = "primary",
) -> tuple[AiOperation, bool]:
    if artifact_type not in LIBRARY_TYPES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Treść AI proponuje tylko dla reguły albo pojęcia.")
    data = candidate_input(candidate, artifact_type)
    try:
        prepared = prepare_library(session, project, data)
    except AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    if not force:
        op, cached = _find_reusable(session, project, prepared.kind, prepared.input_hash, actor)
        if op is not None:
            return op, cached
    what = "reguły" if artifact_type == "rule" else "pojęcia"
    op = _enqueue(
        session, project, prepared, data, actor=actor, provider_slot=provider_slot,
        summary=f"Uruchomiono propozycję treści {what} przez AI z kandydata do biblioteki "
        f"({', '.join(dict.fromkeys(f['key'] for f in data['fragments']))})",
    )  # fmt: skip
    return op, False


# ---------------------------------------------------------------- wynik modelu


class AssignmentIn(BaseModel):
    ref: str
    step: str | None = None
    confidence: float = 0.5
    rationale: str = ""


class StepsOut(BaseModel):
    assignments: list[AssignmentIn] = []


class ParameterIn(BaseModel):
    name: str
    value: str


class LibraryOut(BaseModel):
    title: str = Field(min_length=3)
    body: str = ""
    parameters: list[ParameterIn] = []
    conflicts: list[str] = []
    rationale: str = ""


def _coach_out():
    from app.services.ai_coach import CoachOut

    return CoachOut


OUTPUT = {AiOperationKind.step_suggest: StepsOut, AiOperationKind.library_draft: LibraryOut}


def _parse(kind: AiOperationKind, content: dict | None):
    if content is None:
        return None, "odpowiedź nie jest poprawnym JSON"
    try:
        model = _coach_out() if kind == AiOperationKind.coach_summary else OUTPUT[kind]
        return model.model_validate(content), None
    except ValidationError as exc:
        return None, "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5])


def _apply_steps(session: Session, project: Project, assignments: list[dict], op_id: uuid.UUID) -> int:
    """Podpowiedzi z wyniku operacji do propozycji, które nadal czekają bez kroku."""
    waiting = {p.ref: p for p in pending_without_step(session, project, include_suggested=True)}
    applied = 0
    for a in assignments:
        p = waiting.get(a["ref"])
        if p is None:
            continue  # bez kroku też zapisujemy: „AI nie dopasował” — kolejne wywołanie nie pyta o nie ponownie
        _set_suggestion(p, {**{k: a[k] for k in ("step_id", "step", "confidence", "rationale")}, "by": "AI",
                            "operation_id": str(op_id)})  # fmt: skip
        applied += 1 if a.get("step_id") else 0
    session.flush()
    return applied


def validate_steps(res: StepsOut, session: Session, project: Project, refs: list[str]) -> tuple[list[dict], list]:
    by_code = {s["code"].lower(): s for s in project_steps(session, project)}
    kept, dropped, seen = [], [], set()
    for a in res.assignments:
        if a.ref not in refs or a.ref in seen:
            dropped.append({"title": a.ref, "reason": "zgłoszenie spoza zapytania albo powtórzone"})
            continue
        seen.add(a.ref)
        if a.step is None:
            kept.append({"ref": a.ref, "step_id": None, "step": None, "confidence": 0.0,
                         "rationale": a.rationale or "Model nie dopasował kroku."})  # fmt: skip
            continue
        s = by_code.get(a.step.strip().lower())
        if s is None:
            dropped.append({"title": f"{a.ref} → {a.step}", "reason": "kroku nie ma w procesie"})
            continue
        kept.append({"ref": a.ref, "step_id": str(s["step"].id), "step": s["label"],
                     "confidence": max(0.0, min(1.0, a.confidence)), "rationale": a.rationale.strip()})  # fmt: skip
    return kept, dropped


def validate_library(res: LibraryOut, data: dict) -> tuple[dict, list[str]]:
    warnings = []
    conflicts = [c.strip() for c in res.conflicts if c.strip()]
    if data.get("value_conflict") and not conflicts:
        conflicts = [f"Skrypt wykrył różne wartości: {', '.join(data['value_conflict'])}"]
        warnings.append("Fragmenty podają różne wartości, a model ich nie zgłosił — sprawdź, która obowiązuje.")
    title, body = res.title.strip(), res.body.strip()
    if len(title) > 120:
        title = title[:119].rstrip() + "…"
        warnings.append("Tytuł skrócony do 120 znaków.")
    if len(body) > 600:
        body = body[:599].rstrip() + "…"
        warnings.append("Treść skrócona do 600 znaków.")
    if _LEGAL_CLAIM.search(f"{title} {body}"):
        warnings.append("Treść odwołuje się do konkretnego przepisu — potwierdź z Compliance/Prawnym, nie przesądzaj.")
    esc = body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    draft = {
        "artifact_type": data["artifact_type"],
        "title": title,
        "body": body,
        "body_html": sanitize_html("".join(f"<p>{x.strip()}</p>" for x in esc.split("\n") if x.strip())),
        "parameters": [p.model_dump() for p in res.parameters],
        "conflicts": conflicts,
        "rationale": res.rationale.strip(),
        "story_keys": list(dict.fromkeys(f["key"] for f in data["fragments"])),
        "fingerprint": data["fingerprint"],
    }
    return draft, warnings


# ---------------------------------------------------------------- wykonanie (wątek roboczy)


def run(session: Session, op: AiOperation) -> AiOperation:
    from app.services.story_ai import _fail, _usage

    project = session.get(Project, op.project_id)
    usage, latency, retries, provider = AiUsage(), 0, 0, None
    try:
        data = op.input or {}
        if op.kind == AiOperationKind.step_suggest:
            ids = [uuid.UUID(x) for x in data.get("proposal_ids", [])]
            waiting = [p for p in pending_without_step(session, project, include_suggested=True) if p.id in ids]
            if not waiting:
                raise AiError("Propozycje bez kroku mają już decyzję — nie ma czego podpowiadać.")
            prepared = prepare_steps(session, project, waiting)
        elif op.kind == AiOperationKind.coach_summary:
            prepared = prepare_coach(project, data)
        else:
            prepared = prepare_library(session, project, data)
        if op.tier:
            prepared.request.tier = op.tier.value
        provider = routing.provider_for(op.provider_slot.value, routing.for_project(project))
        op.provider = provider.name
        op.model = provider.model_for(prepared.request.tier)
        op.skill_version = prepared.request.skill_version
        session.flush()
        with session.begin_nested():
            response = provider.complete(prepared.request)
            usage.input_tokens += response.usage.input_tokens
            usage.output_tokens += response.usage.output_tokens
            latency += response.latency_ms
            res, error = _parse(op.kind, response.content)
            if error:
                retries = 1
                prepared.request.user += f"\n\nPoprzednia odpowiedź była niepoprawna ({error}). Zwróć wyłącznie JSON."
                response = provider.complete(prepared.request)
                usage.input_tokens += response.usage.input_tokens
                usage.output_tokens += response.usage.output_tokens
                latency += response.latency_ms
                res, error = _parse(op.kind, response.content)
            op.model = response.model
            if error:
                raise AiError(f"Model zwrócił wynik niezgodny ze schematem także po ponowieniu ({error[:300]}).")
            if op.kind == AiOperationKind.step_suggest:
                kept, dropped = validate_steps(res, session, project, prepared.refs)
                kept = prepared.masker.unmask(kept)
                applied = _apply_steps(session, project, kept, op.id)
                summary = {"assignments": kept, "suggested": applied,
                           "without_step": sum(1 for a in kept if not a["step_id"]), "dropped_items": dropped,
                           "dropped": len(dropped), "warnings": []}  # fmt: skip
                detail = f"{applied} podpowiedzi kroku"
            elif op.kind == AiOperationKind.coach_summary:
                from app.services.ai_coach import validate as validate_coach

                coach, dropped, warnings = validate_coach(res, data)
                summary = {"coach": coach, "warnings": warnings, "dropped_items": dropped, "dropped": len(dropped)}
                detail = f"podsumowanie porad ({count_pl(len(coach['actions']), 'krok', 'kroki', 'kroków')})"
            else:
                draft, warnings = validate_library(res, data)
                draft = prepared.masker.unmask(draft)
                draft["body_html"] = sanitize_html(draft["body_html"])  # oczyszczenie po odmaskowaniu (zasada 6)
                summary = {"draft": draft, "warnings": warnings, "dropped": 0,
                           "dropped_items": []}  # fmt: skip
                detail = f"propozycja treści: {summary['draft']['title'][:120]}"
    except AiError as exc:
        log.warning("Operacja AI %s zakończona błędem: %s", op.id, exc)
        _usage(op, usage, latency, provider)
        _fail(session, op, str(exc))
        return op
    except Exception:  # noqa: BLE001 — operacja w tle nie może zawiesić wątku roboczego
        log.exception("Operacja AI %s zakończona wyjątkiem", op.id)
        _usage(op, usage, latency, provider)
        _fail(session, op, "Nieoczekiwany błąd operacji AI — spróbuj ponownie; szczegóły w logu aplikacji.")
        return op
    _usage(op, usage, latency, provider)
    op.status = AiOperationStatus.succeeded
    op.finished_at = utcnow()
    op.result_summary = {**summary, "retries": retries, "proposed": 0}
    audit.record(
        session,
        workspace_id=op.workspace_id,
        actor=None,
        actor_type=Origin.ai,
        action="ai_operation.finished",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"AI ({AI_OPERATION_KIND_LABEL_PL[op.kind.value]}): {detail} "
        f"(model {op.model}, zapytań: {op.requests})",
        data={"project_id": str(op.project_id)},
    )
    session.flush()
    return op
