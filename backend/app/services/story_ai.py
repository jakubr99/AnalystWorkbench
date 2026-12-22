"""Asystent AI w edytorze storki (iteracja 10, ADR-25): oceń storkę, uzupełnij kryteria, zredaguj ze szkicu.

Potok (ADR-15: skrypt → model → skrypt):
[1] bramka i pamięć (skrypt: sens zapytania, odcisk wejścia, dzienny limit) → [2] kontekst storki → [3] maskowanie
→ [4] model (jedno zapytanie, operacja w tle — ADR-20) → [5] walidacja i odmaskowanie → [6] propozycje do szkicu.

Propozycje zapisują się w tabeli `proposals` jako `draft_change` (wspólny współczynnik akceptacji), ale przyjęcie
zmienia **szkic w przeglądarce**, nie bazę. Nowa wersja storki powstaje dopiero przy „Zapisz” — przez zwykłe
`update_artifact` — i dostaje odnośnik do operacji AI (pochodzenie). Ocenę 0–100 liczy skrypt, nie model.
"""

import hashlib
import json
import logging
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Literal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import routing
from app.ai.context import StoryContext, story_context
from app.ai.provider import AiError, AiRequest, AiUsage, cost_of, estimate_tokens
from app.ai.skills import SkillNotFound, load_skill
from app.db import utcnow
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    Artifact,
    ArtifactType,
    ArtifactVersion,
    Membership,
    Origin,
    Project,
    Proposal,
    ProposalKind,
    ProposalStatus,
    StoryTemplate,
    User,
)
from app.models.enums import AI_OPERATION_KIND_LABEL_PL, STORY_AI_KINDS
from app.services import ai_usage, audit
from app.services import story_ai_extra as followup
from app.services.content import sanitize_html
from app.services.masking import Masker
from app.services.story_assist import _AMBIGUOUS, _KEY, _NEGATIVE, _STORY_FORM, _words, to_text

log = logging.getLogger(__name__)

ACTIONS: dict[str, AiOperationKind] = {
    "quality": AiOperationKind.story_quality,
    "criteria": AiOperationKind.story_criteria,
    "draft": AiOperationKind.story_draft,
    # Iteracja 17 (ADR-33): „pytania” i „compliance” to dwa tryby tej samej operacji (Draft.mode).
    "rule_update": AiOperationKind.story_rule_update,
    "questions": AiOperationKind.story_questions,
    "compliance": AiOperationKind.story_questions,
    "scenarios": AiOperationKind.story_test_scenarios,
}
QUESTION_MODE_OF_ACTION = {"questions": "gaps", "compliance": "compliance"}
SKILL_OF = {
    AiOperationKind.story_quality: "ba-story-quality",
    AiOperationKind.story_criteria: "ba-story-assist",
    AiOperationKind.story_draft: "ba-story-assist",
    AiOperationKind.story_rule_update: "ba-story-update",
    AiOperationKind.story_questions: "ba-gap-discovery",
    AiOperationKind.story_test_scenarios: "ba-test-scenarios",
}
NEW_KINDS = (AiOperationKind.story_rule_update, AiOperationKind.story_questions, AiOperationKind.story_test_scenarios)


def action_of(op: AiOperation) -> str:
    """Nazwa akcji z operacji: tryb pytań jest w wejściu (`mode`)."""
    if op.kind == AiOperationKind.story_questions:
        return "compliance" if (op.input or {}).get("mode") == "compliance" else "questions"
    return next(a for a, k in ACTIONS.items() if k == op.kind)


ACTIVE = (AiOperationStatus.queued, AiOperationStatus.running)
SCRIPT_PROVIDER = "skrypt"
TIMEZONE = ZoneInfo("Europe/Warsaw")
MAX_OUTPUT_TOKENS = 4000
MAX_NEW_CRITERIA = 5
MIN_WORDS = 5

# Wagi i statusy z `skills/ba-story-quality/SKILL.md` (sekcja „Ocena”).
WEIGHTS = {"krytyczna": 25, "wysoka": 15, "średnia": 8, "niska": 3}
SEVERITY = {
    "Q01": "średnia",
    "Q03": "krytyczna",
    "Q04": "wysoka",
    "Q05": "wysoka",
    "Q06": "wysoka",
    "Q07": "średnia",
    "Q08": "niska",
    "Q09": "średnia",
    "Q10": "niska",
    "Q11": "średnia",
    "Q12": "średnia",
}
MODEL_CHECKS = {"Q04", "Q07", "Q08", "Q09", "Q11", "Q12"}  # tylko to, czego skrypt nie umie
MAX_CRITERIA_Q06 = 6
QUALITY_STATUS = (
    (85, "gotowa", "Gotowa"),
    (70, "drobne_poprawki", "Drobne poprawki"),
    (50, "wymaga_pracy", "Wymaga pracy"),
    (0, "do_przepisania", "Do przepisania"),
)
_GHERKIN = re.compile(r"(?<!\w)(zakładając|gdy|wtedy)(?!\w)", re.IGNORECASE)
_SYSTEM_ROLE = re.compile(r"(?<!\w)jako\s+system(?!\w)", re.IGNORECASE)
_MASK_TOKEN = re.compile(r"\[(?:PESEL|NRB|DOWOD|EMAIL|TELEFON|OSOBA|DANE)-\d+\]")
TODO = "{do uzupełnienia}"
_PERSON_NAME = re.compile(r"^[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:[ -][A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)+$")


# ---------------------------------------------------------------- wejście


@dataclass
class Draft:
    """Szkic z edytora — model dostaje treść, której analityk mógł jeszcze nie zapisać."""

    title: str = ""
    body: str | None = None
    criteria: list[str] = field(default_factory=list)
    template: StoryTemplate | None = None
    step_id: uuid.UUID | None = None
    sketch: str | None = None
    extra_people: list[str] = field(default_factory=list)
    mode: str | None = None  # tryb pytań: gaps | compliance (ADR-33)
    changes: list[dict] = field(default_factory=list)  # „Dostosuj do zmiany”: zmienione elementy z chwili zlecenia

    def as_input(self) -> dict[str, Any]:
        extra_fields = {"mode": self.mode} if self.mode else {}
        if self.changes:
            extra_fields["changes"] = self.changes
        return {
            **extra_fields,
            "title": self.title,
            "body": self.body,
            "criteria": self.criteria,
            "template_id": str(self.template.id) if self.template else None,
            "step_id": str(self.step_id) if self.step_id else None,
            "sketch": self.sketch,
            "extra_people": self.extra_people,
        }


def draft_from_input(session: Session, data: dict[str, Any]) -> Draft:
    template = session.get(StoryTemplate, uuid.UUID(data["template_id"])) if data.get("template_id") else None
    return Draft(
        title=data.get("title") or "",
        body=data.get("body"),
        criteria=[c for c in data.get("criteria") or [] if c and c.strip()],
        template=template,
        step_id=uuid.UUID(data["step_id"]) if data.get("step_id") else None,
        sketch=data.get("sketch"),
        extra_people=data.get("extra_people") or [],
        mode=data.get("mode"),
        changes=data.get("changes") or [],
    )


def enrich(session: Session, kind: AiOperationKind, artifact: Artifact | None, draft: Draft) -> Draft:
    """Wejście z bazy, którego nie ma w szkicu: zmiany elementów, od których zależy storka (uwaga 88)."""
    if kind == AiOperationKind.story_rule_update and artifact is not None:
        draft.changes = followup.changes_for(session, artifact)
    return draft


# ---------------------------------------------------------------- dzienny limit (O-4) — liczy `ai_usage` (ADR-26)

day_start = ai_usage.day_start
usage_today = ai_usage.usage_today


# ---------------------------------------------------------------- ocena skryptem (Q01, Q02, Q03, Q05, Q06, Q10)


def _finding(check: str, quote: str, comment: str, by: str = "skrypt", severity: str | None = None) -> dict:
    return {"check": check, "severity": severity or SEVERITY[check], "quote": quote, "comment": comment, "by": by}


def script_findings(draft: Draft) -> list[dict]:
    text_ = to_text(draft.body)
    crit = draft.criteria
    found: list[dict] = []
    if text_ and not _STORY_FORM.search(text_):
        found.append(_finding("Q01", "brak", "Brak formy „Jako… chcę… aby…” — nie widać roli, potrzeby i wartości."))
    ac_hit = next(((c, m) for c in crit for rx, _ in _AMBIGUOUS if (m := rx.search(c))), None)
    if ac_hit:
        found.append(
            _finding(
                "Q02",
                ac_hit[0],
                f"„{ac_hit[1].group(0)}” w kryterium nie daje się sprawdzić — podaj wartość mierzalną.",
                severity="wysoka",
            )
        )
    elif body_hit := next((m for rx, _ in _AMBIGUOUS if (m := rx.search(text_))), None):
        found.append(_finding("Q02", body_hit.group(0), "Sformułowanie niejednoznaczne w opisie.", severity="średnia"))
    if not crit:
        found.append(_finding("Q03", "brak", "Storka nie ma kryteriów akceptacji."))
    elif not any(_NEGATIVE.search(c) for c in crit):
        found.append(
            _finding("Q05", "brak", "Brak scenariusza negatywnego — co, gdy dane są błędne albo coś zawiedzie?")
        )
    if len(crit) > MAX_CRITERIA_Q06:
        found.append(_finding("Q06", "brak", f"{len(crit)} kryteriów akceptacji — storka jest prawdopodobnie za duża."))
    if m := _SYSTEM_ROLE.search(text_):
        found.append(_finding("Q10", m.group(0), "Rola systemowa zamiast interesariusza."))
    return found


def score(findings: list[dict]) -> tuple[int, str, str]:
    """Ocena 0–100 według wag skilla: każde sprawdzenie najwyżej raz; Q04 na tym samym fragmencie co Q02 — pomijane."""
    by_check: dict[str, dict] = {}
    q02 = {f["quote"] for f in findings if f["check"] == "Q02"}
    for f in findings:
        if f["check"] == "Q04" and f["quote"] in q02:
            continue
        prev = by_check.get(f["check"])
        if prev is None or WEIGHTS[f["severity"]] > WEIGHTS[prev["severity"]]:
            by_check[f["check"]] = f
    value = max(0, 100 - sum(WEIGHTS[f["severity"]] for f in by_check.values()))
    code, label = next((c, lbl) for lo, c, lbl in QUALITY_STATUS if value >= lo)
    return value, code, label


# ---------------------------------------------------------------- przygotowanie zapytania


@dataclass
class Prepared:
    kind: AiOperationKind
    request: AiRequest
    masker: Masker
    ctx: StoryContext
    script: list[dict]
    input_hash: str
    gherkin: bool
    sections: list[str]
    existing_questions: list[str] = field(default_factory=list)


def _people(session: Session, workspace_id: uuid.UUID, extra: list[str]) -> list[str]:
    names = session.scalars(
        select(User.display_name)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.workspace_id == workspace_id)
    ).all()
    # Z katalogu tylko nazwy w formie „Imię Nazwisko” (nie „Analityk A — kanał cyfrowy”): maskowanie samego imienia
    # zamieniłoby inaczej zwykłe słowa w treści. Osoby dopisane ręcznie — bez filtra.
    real = [n for n in names if n and _PERSON_NAME.match(n.strip())]
    return [n for n in dict.fromkeys([*real, *extra]) if n and len(n.split()) >= 2]


def gate(kind: AiOperationKind, draft: Draft) -> None:
    """O-2: zapytanie, które z góry da słaby wynik, nie idzie do modelu — komunikat po polsku zamiast zapytania."""
    text_ = " ".join([draft.title, to_text(draft.body), *draft.criteria])
    if kind == AiOperationKind.story_draft:
        if len(_words(draft.sketch or "")) < MIN_WORDS:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Wklej szkic storki (notatkę w punktach albo mail) — co najmniej kilka słów.",
            )
        return
    if len(_words(text_)) < MIN_WORDS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Storka jest prawie pusta — najpierw opisz, czego dotyczy (tytuł i „Jako… chcę… aby…”). "
            "Bez tego model zgadywałby treść.",
        )


def _story_block(draft: Draft, key: str | None, gherkin: bool, sections: list[str]) -> str:
    lines = [f"Klucz: {key or 'nowa storka'}"]
    if draft.template:
        lines.append(f"Szablon: {draft.template.name}")
    if sections:
        lines.append("Sekcje szablonu: " + "; ".join(sections))
    lines.append(f"Format kryteriów zespołu: {'gherkin' if gherkin else 'punkty'}")
    lines.append(f"Tytuł: {draft.title or '—'}")
    lines.append("Treść:")
    lines.append(to_text(draft.body) or "—")
    lines.append("Kryteria akceptacji:")
    lines += [f"{i}. {c}" for i, c in enumerate(draft.criteria, 1)] or ["— brak —"]
    return "\n".join(lines)


def prepare(
    session: Session, project: Project, artifact: Artifact | None, kind: AiOperationKind, draft: Draft
) -> Prepared:
    try:
        skill = load_skill(SKILL_OF[kind])
    except SkillNotFound as exc:
        raise AiError(str(exc)) from exc
    masker = Masker(people=_people(session, project.workspace_id, draft.extra_people))
    full = " ".join([draft.title, to_text(draft.body), *draft.criteria, draft.sketch or ""])
    keys = list(dict.fromkeys(_KEY.findall(full)))
    ctx = story_context(session, project=project, artifact=artifact, step_id=draft.step_id, mentioned_keys=keys)
    template_criteria = draft.template.criteria if draft.template else []
    gherkin = any(_GHERKIN.search(c) for c in [*template_criteria, *draft.criteria])
    sections = list(draft.template.required_sections) if draft.template else []
    script = script_findings(draft) if kind == AiOperationKind.story_quality else []
    if kind in NEW_KINDS:
        followup.require_input(kind.value, draft, artifact)
    existing = followup.story_questions(session, artifact) if kind == AiOperationKind.story_questions else []
    for c in draft.changes:  # zmienione elementy mogą być źródłem kryterium (`source_refs`)
        changed = session.scalar(select(Artifact).where(Artifact.workspace_id == project.workspace_id,
                                                        Artifact.key == c["key"]))  # fmt: skip
        if changed is not None:
            ctx.library.setdefault(changed.key, changed)

    parts = []
    if kind in (AiOperationKind.story_criteria, AiOperationKind.story_draft):
        parts.append(f"Tryb: {'criteria' if kind == AiOperationKind.story_criteria else 'draft'}")
    parts.append("<kontekst_projektu>\n" + masker.mask(ctx.text) + "\n</kontekst_projektu>")
    parts.append(
        "<storka>\n" + masker.mask(_story_block(draft, artifact.key if artifact else None, gherkin, sections))
        + "\n</storka>"
    )  # fmt: skip
    if draft.changes:
        parts.append("<zmiany>\n" + masker.mask(followup.changes_block(draft.changes)) + "\n</zmiany>")
    if kind in NEW_KINDS:
        parts += [masker.mask(x) for x in followup.instruction(kind.value, draft, existing)]
    elif kind == AiOperationKind.story_quality:
        checked = "; ".join(f"{f['check']} ({f['severity']}): {f['comment']}" for f in script) or "brak uwag"
        parts.append("Już sprawdzone przez skrypt (nie zgłaszaj tych kodów: Q01, Q02, Q03, Q05, Q06, Q10): " + checked)
        parts.append("Oceń storkę w trybie aplikacji (jedna storka) i zaproponuj poprawki jako zmiany „było → jest”.")
    elif kind == AiOperationKind.story_criteria:
        parts.append("Zaproponuj brakujące kryteria akceptacji tej storki (najwyżej 5).")
    else:
        parts.append("<szkic>\n" + (masker.mask(draft.sketch) or "") + "\n</szkic>")
        parts.append("Zredaguj storkę ze szkicu. Pola, o których szkic milczy, zostaw jako null.")
    user = "\n\n".join(parts)
    meta = {
        "mode": kind.value,
        "title": masker.mask(draft.title),
        "text": masker.mask(to_text(draft.body)),
        "body": masker.mask(draft.body or ""),
        "criteria": [masker.mask(c) for c in draft.criteria],
        "sketch": masker.mask(draft.sketch or ""),
        "library": [
            {"key": k, "type": a.type.value, "title": a.title, "body": ctx.library_bodies.get(k, "")}
            for k, a in ctx.library.items()
        ],
        "sections": sections,
        "gherkin": gherkin,
        "question_mode": draft.mode,
        "changes": masker.mask_all(draft.changes),
        "existing_questions": [masker.mask(q) for q in existing],
        "step": f"{ctx.step.code} {ctx.step.name}" if ctx.step else None,
        "key": artifact.key if artifact else None,
    }
    request = AiRequest(
        skill=skill.name,
        skill_version=skill.version,
        tier=routing.tier_for(kind),
        system=skill.system_prompt(),
        user=user,
        output_schema=skill.schema,
        max_tokens=MAX_OUTPUT_TOKENS,
        meta=meta,
    )
    # Odcisk z wejścia przed maskowaniem: szkice różniące się tylko danymi osobowymi dają ten sam tekst zamaskowany
    # (znaczniki numerowane po kolei), a nie mogą dzielić wyniku — odmaskowany wynik zawierałby cudze dane.
    raw = json.dumps(draft.as_input(), ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(f"{kind.value}\n{skill.version}\n{user}\n{raw}".encode()).hexdigest()
    return Prepared(kind, request, masker, ctx, script, digest, gherkin, sections, existing)


def preview(session: Session, project: Project, artifact: Artifact | None, kind: AiOperationKind, draft: Draft):
    """„Jak widzi model” — zamaskowane wejście bez zapytania."""
    gate(kind, draft)
    enrich(session, kind, artifact, draft)
    p = prepare(session, project, artifact, kind, draft)
    return {
        "skill": p.request.skill,
        "user_message": p.request.user,
        "replacements": p.masker.replacements,
        "estimated_input_tokens": estimate_tokens(p.request.system + p.request.user),
    }


# ---------------------------------------------------------------- uruchomienie (żądanie HTTP)


def _quality_summary(findings: list[dict], **extra) -> dict:
    value, code, label = score(findings)
    return {"score": value, "status": code, "status_label": label, "findings": findings, **extra}


def request_action(
    session: Session,
    *,
    project: Project,
    artifact: Artifact | None,
    kind: AiOperationKind,
    draft: Draft,
    actor: User,
    force: bool = False,
    provider_slot: str = "primary",
) -> tuple[AiOperation, bool]:
    """Bramka → pamięć wyników → (wynik skryptu albo) operacja w kolejce. Zwraca operację i znacznik „z pamięci”."""
    gate(kind, draft)
    enrich(session, kind, artifact, draft)
    try:
        prepared = prepare(session, project, artifact, kind, draft)
    except AiError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    same = (
        select(AiOperation)
        .where(
            AiOperation.project_id == project.id,
            AiOperation.kind == kind,
            AiOperation.input_hash == prepared.input_hash,
        )
        .order_by(AiOperation.created_at.desc())
    )
    running = session.scalars(same.where(AiOperation.status.in_(ACTIVE))).first()
    if running is not None:
        return running, False
    if not force:
        # Pamięć tylko dla własnych wyników bez decyzji: rozstrzygniętych propozycji nie da się przyjąć ponownie.
        decided = select(Proposal.id).where(
            Proposal.operation_id == AiOperation.id, Proposal.status != ProposalStatus.pending
        )
        cached = session.scalars(
            same.where(
                AiOperation.status == AiOperationStatus.succeeded,
                AiOperation.requested_by == actor.id,
                ~decided.exists(),
            )
        ).first()
        if cached is not None:
            return cached, True

    label = AI_OPERATION_KIND_LABEL_PL[kind.value]
    what = f"storki {artifact.key}" if artifact else "nowej storki"
    op = AiOperation(
        workspace_id=project.workspace_id,
        project_id=project.id,
        kind=kind,
        requested_by=actor.id,
        artifact_id=artifact.id if artifact else None,
        skill=prepared.request.skill,
        skill_version=prepared.request.skill_version,
        input=draft.as_input(),
        input_hash=prepared.input_hash,
        estimated_input_tokens=estimate_tokens(prepared.request.system + prepared.request.user),
    )
    # O-2: storka bez kryteriów — ocena ze skryptu od razu (Q03 i tak obniża wynik o 25), bez zapytania.
    if kind == AiOperationKind.story_quality and any(f["check"] == "Q03" for f in prepared.script):
        op.status = AiOperationStatus.succeeded
        op.provider = SCRIPT_PROVIDER
        op.model = SCRIPT_PROVIDER
        op.started_at = op.finished_at = utcnow()
        op.result_summary = _quality_summary(
            prepared.script,
            script_score=score(prepared.script)[0],
            script_only=True,
            notice="Model nie był potrzebny: storka nie ma kryteriów akceptacji. Dodaj je (albo użyj "
            "„Uzupełnij kryteria”) i oceń ponownie.",
            proposed=0,
            dropped=0,
        )
        session.add(op)
        session.flush()
        audit.record(
            session,
            workspace_id=project.workspace_id,
            actor=actor,
            action="ai_operation.finished",
            entity_type="ai_operation",
            entity_id=op.id,
            summary=f"Ocena {what} skryptem: {op.result_summary['score']}/100 (bez zapytania do modelu)",
            data={"project_id": str(project.id), "artifact_id": str(artifact.id) if artifact else None},
        )
        return op, False

    ai_usage.ensure_quota(session, kind, provider_slot, project)
    op.tier = prepared.request.tier
    op.provider_slot = provider_slot
    project_settings = routing.for_project(project)
    op.provider = routing.settings_for(provider_slot, project_settings).ai_provider
    op.model = routing.model_for(kind, provider_slot, project_settings)
    session.add(op)
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="ai_operation.queued",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Uruchomiono asystenta AI ({label}) dla {what}"
        + (" u zapasowego dostawcy AI (za zgodą analityka)" if provider_slot == "secondary" else ""),
        data={
            "project_id": str(project.id),
            "artifact_id": str(artifact.id) if artifact else None,
            "model": op.model,
            "provider_slot": provider_slot,
        },
    )
    return op, False


# ---------------------------------------------------------------- wynik modelu


class FindingIn(BaseModel):
    check: str
    quote: str = "brak"
    comment: str = ""


class FixIn(BaseModel):
    target: Literal["criterion", "body", "title"]
    index: int | None = None
    before: str | None = None
    after: str = Field(min_length=1)
    check: str | None = None
    rationale: str = ""


class QualityOut(BaseModel):
    findings: list[FindingIn] = []
    fixes: list[FixIn] = []
    open_points: list[str] = []


class CriterionIn(BaseModel):
    text: str = Field(min_length=3)
    kind: str = "pozytywny"
    status: str = "assumption"
    source_refs: list[str] = []
    confidence: float = 0.5
    rationale: str = ""


class SectionIn(BaseModel):
    name: str
    text: str | None = None


class AssistOut(BaseModel):
    title: str | None = None
    role: str | None = None
    goal: str | None = None
    benefit: str | None = None
    sections: list[SectionIn] = []
    criteria: list[CriterionIn] = []
    missing: list[str] = []


def _parse(kind: AiOperationKind, content: dict | None):
    fallback = QualityOut if kind == AiOperationKind.story_quality else AssistOut
    model = followup.OUTPUT_MODELS.get(kind.value) or fallback
    if content is None:
        return None, "odpowiedź nie jest poprawnym JSON"
    try:
        return model.model_validate(content), None
    except ValidationError as exc:
        return None, "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5])


def _norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().strip(".").lower())


@dataclass
class Outcome:
    changes: list[dict] = field(default_factory=list)  # payloady propozycji (bez odmaskowania)
    summary: dict[str, Any] = field(default_factory=dict)
    dropped: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _criterion_change(c: CriterionIn, p: Prepared, out: Outcome) -> dict | None:
    refs = [r for r in dict.fromkeys(c.source_refs) if r in p.ctx.library]
    unknown = [r for r in c.source_refs if r not in p.ctx.library]
    status_ = c.status if c.status in ("confirmed", "assumption", "open") else "assumption"
    confidence = max(0.0, min(1.0, c.confidence))
    warnings = []
    if unknown:
        warnings.append(f"Pominięto odwołania spoza kontekstu: {', '.join(unknown)}.")
        confidence = max(0.0, confidence - 0.2)
    if status_ == "confirmed" and not refs:
        status_ = "assumption"  # bez źródła to założenie, nawet jeśli brzmi wiarygodnie (sekcja 7 planu)
        warnings.append("Model nie wskazał źródła — oznaczone jako założenie do potwierdzenia z biznesem.")
    return {
        "field": "criterion",
        "op": "add",
        "index": None,
        "before": None,
        "after": c.text.strip(),
        "title": f"Nowe kryterium: {c.text.strip()[:120]}",
        "finding_status": status_,
        "source_refs": refs,
        "kind_label": c.kind,
        "rationale": c.rationale,
        "warnings": warnings,
        "confidence": confidence,
    }


def _add_criteria(items: list[CriterionIn], draft: Draft, p: Prepared, out: Outcome, limit: int | None) -> None:
    seen = {_norm(c) for c in draft.criteria}
    for c in items:
        if _norm(c.text) in seen:
            out.dropped.append({"title": c.text[:200], "reason": "takie kryterium już jest"})
            continue
        if limit is not None and sum(1 for ch in out.changes if ch["field"] == "criterion") >= limit:
            out.dropped.append({"title": c.text[:200], "reason": f"ponad limit {limit} nowych kryteriów"})
            continue
        seen.add(_norm(c.text))
        change = _criterion_change(c, p, out)
        if change:
            out.changes.append(change)


def validate_quality(res: QualityOut, draft: Draft, p: Prepared) -> Outcome:
    out = Outcome()
    masked_crit = p.request.meta["criteria"]
    masked_full = _norm(" ".join([p.request.meta["title"], p.request.meta["text"], *masked_crit]))
    ai_findings = []
    for f in res.findings:
        if f.check not in MODEL_CHECKS:
            out.dropped.append({"title": f"{f.check}: {f.comment[:150]}", "reason": "ten kod sprawdza skrypt"})
            continue
        if _norm(f.quote) not in ("brak", "") and _norm(f.quote) not in masked_full:
            out.dropped.append({"title": f"{f.check}: {f.quote[:150]}", "reason": "cytat nie występuje w storce"})
            continue
        if any(x["check"] == f.check for x in ai_findings):
            continue  # każde sprawdzenie najwyżej raz
        ai_findings.append(_finding(f.check, f.quote, f.comment, by="AI"))
    for fx in res.fixes:
        if fx.target == "criterion" and fx.index is None:
            _add_criteria([CriterionIn(text=fx.after, kind="pozytywny", status="assumption", rationale=fx.rationale,
                                       confidence=0.6)], draft, p, out, None)  # fmt: skip
            continue
        if fx.target == "criterion":
            idx = fx.index - 1 if fx.index and 0 < fx.index <= len(masked_crit) else None
            if idx is None or (fx.before and _norm(fx.before) != _norm(masked_crit[idx])):
                idx = next((i for i, c in enumerate(masked_crit) if fx.before and _norm(c) == _norm(fx.before)), None)
            if idx is None:
                out.dropped.append({"title": fx.after[:200], "reason": "nie znaleziono poprawianego kryterium"})
                continue
            before = masked_crit[idx]
        elif fx.target == "body":
            if not fx.before or fx.before not in p.request.meta["body"]:
                out.dropped.append({"title": fx.after[:200], "reason": "poprawiany fragment nie występuje w treści"})
                continue
            idx, before = None, fx.before
        else:
            idx, before = None, p.request.meta["title"]
        if _norm(before) == _norm(fx.after):
            continue
        label = {"criterion": f"Kryterium {idx + 1 if idx is not None else ''}", "body": "Treść", "title": "Tytuł"}
        out.changes.append(
            {
                "field": fx.target,
                "op": "replace",
                "index": idx,
                "before": before,
                "after": fx.after.strip(),
                "title": f"{label[fx.target].strip()}: {fx.after.strip()[:120]}",
                "finding_status": None,
                "source_refs": [],
                "kind_label": None,
                "check": fx.check,
                "rationale": fx.rationale,
                "warnings": [],
                "confidence": 0.7,
            }
        )
    findings = [*p.script, *ai_findings]
    out.summary = _quality_summary(
        findings, script_score=score(p.script)[0], open_points=res.open_points, script_only=False
    )
    return out


def _body_html(res: AssistOut, sections: list[str]) -> str:
    def esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    role, goal, benefit = (esc(v.strip()) if v and v.strip() else None for v in (res.role, res.goal, res.benefit))
    parts = [f"<p>Jako {role or '{rola}'} chcę {goal or '{cel}'}, aby {benefit or '{korzyść}'}.</p>"]
    given = {s.name.strip().lower(): s.text for s in res.sections}
    names = sections or [s.name for s in res.sections]
    for name in names:
        text_ = given.get(name.strip().lower())
        parts.append(f"<h2>{esc(name)}</h2><p>{esc(text_.strip()) if text_ and text_.strip() else TODO}</p>")
    return "".join(parts)


def validate_assist(res: AssistOut, draft: Draft, p: Prepared) -> Outcome:
    out = Outcome()
    if p.kind == AiOperationKind.story_criteria:
        _add_criteria(res.criteria, draft, p, out, MAX_NEW_CRITERIA)
        out.summary = {}
        return out
    title = (res.title or "").strip()[:200]
    if title and _norm(title) != _norm(p.request.meta["title"]):
        out.changes.append(
            {"field": "title", "op": "replace", "index": None, "before": p.request.meta["title"] or None,
             "after": title, "title": f"Tytuł: {title}", "finding_status": None, "source_refs": [],
             "kind_label": None, "rationale": "Tytuł ze szkicu.", "warnings": [], "confidence": 0.7}
        )  # fmt: skip
    body = sanitize_html(_body_html(res, p.sections))
    out.changes.append(
        {"field": "body", "op": "replace_all", "index": None, "before": p.request.meta["body"] or None,
         "after": body, "title": "Treść storki ze szkicu", "finding_status": None, "source_refs": [],
         "kind_label": None, "rationale": "Pola, o których szkic milczy, zostały jako „{do uzupełnienia}”.",
         "warnings": [], "confidence": 0.7}
    )  # fmt: skip
    _add_criteria(res.criteria, draft, p, out, None)
    out.summary = {"missing": res.missing}
    return out


# ---------------------------------------------------------------- wykonanie (wątek roboczy)


def _fail(session: Session, op: AiOperation, message: str) -> None:
    op.status = AiOperationStatus.failed
    op.error = message
    op.finished_at = utcnow()
    audit.record(
        session,
        workspace_id=op.workspace_id,
        actor=None,
        actor_type=Origin.ai,
        action="ai_operation.failed",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Asystent AI ({AI_OPERATION_KIND_LABEL_PL[op.kind.value]}) nie powiódł się: {message}",
        data={"project_id": str(op.project_id), "artifact_id": str(op.artifact_id) if op.artifact_id else None},
    )


def _usage(op: AiOperation, usage: AiUsage, latency: int, provider) -> None:
    op.input_tokens = usage.input_tokens
    op.output_tokens = usage.output_tokens
    op.cache_read_tokens = usage.cache_read_tokens
    op.cache_write_tokens = usage.cache_write_tokens
    op.latency_ms = latency
    op.requests = getattr(provider, "requests_made", 0) if provider is not None else 0
    settings = routing.settings_for(op.provider_slot.value)
    op.cost = 0.0 if op.provider == "simulated" else (cost_of(op.model, usage, settings) if op.model else None)


def run(session: Session, op: AiOperation) -> AiOperation:
    """Potok dla operacji „w toku”: model → walidacja → propozycje `draft_change`. Błąd → „błąd” po polsku."""
    project = session.get(Project, op.project_id)
    artifact = session.get(Artifact, op.artifact_id) if op.artifact_id else None
    usage, latency, retries, provider = AiUsage(), 0, 0, None
    try:
        draft = draft_from_input(session, op.input or {})
        prepared = prepare(session, project, artifact, op.kind, draft)
        if op.tier:  # poziom ustalony przy zleceniu — zmiana konfiguracji nie przenosi operacji z kolejki (ADR-26)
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
            if op.kind == AiOperationKind.story_quality:
                outcome = validate_quality(res, draft, prepared)
            elif op.kind == AiOperationKind.story_rule_update:
                outcome = followup.validate_update(res, draft, prepared)
            elif op.kind == AiOperationKind.story_questions:
                outcome = followup.validate_questions(res, draft, prepared, prepared.existing_questions)
            elif op.kind == AiOperationKind.story_test_scenarios:
                outcome = followup.validate_scenarios(res, draft, prepared, artifact.key if artifact else None)
            else:
                outcome = validate_assist(res, draft, prepared)
            saved = _save(session, op, artifact, outcome, prepared.masker)
    except AiError as exc:
        log.warning("Asystent AI %s zakończony błędem: %s", op.id, exc)
        _usage(op, usage, latency, provider)
        _fail(session, op, str(exc))
        return op
    except Exception:  # noqa: BLE001 — operacja w tle nie może zawiesić wątku roboczego
        log.exception("Asystent AI %s zakończony wyjątkiem", op.id)
        _usage(op, usage, latency, provider)
        _fail(session, op, "Nieoczekiwany błąd asystenta AI — spróbuj ponownie; szczegóły w logu aplikacji.")
        return op
    _usage(op, usage, latency, provider)
    leftover = sorted({t for ch in saved for t in _MASK_TOKEN.findall(ch.payload.get("after") or "")})
    if leftover:
        outcome.warnings.append(
            "Model użył znaczników, których nie było we wejściu: " + ", ".join(leftover) + " — sprawdź treść."
        )
    op.status = AiOperationStatus.succeeded
    op.finished_at = utcnow()
    op.result_summary = prepared.masker.unmask(
        {
            **outcome.summary,
            "proposed": len(saved),
            "dropped": len(outcome.dropped),
            "dropped_items": outcome.dropped,
            "retries": retries,
            "warnings": outcome.warnings,
        }
    )
    what = f"storki {artifact.key}" if artifact else "nowej storki"
    detail = f", ocena {op.result_summary['score']}/100" if "score" in op.result_summary else ""
    if op.kind == AiOperationKind.story_test_scenarios:
        detail = f", {op.result_summary.get('scenario_count', 0)} scenariuszy testowych (raport, bez zmiany storki)"
    elif op.kind == AiOperationKind.story_rule_update:
        detail = ", werdykt: " + ("bez wpływu" if op.result_summary.get("verdict") == "no_impact" else "do zmiany")
    elif op.kind == AiOperationKind.story_questions:
        detail = " (pytania do skrzynki propozycji)"
    audit.record(
        session,
        workspace_id=op.workspace_id,
        actor=None,
        actor_type=Origin.ai,
        action="ai_operation.finished",
        entity_type="ai_operation",
        entity_id=op.id,
        summary=f"Asystent AI ({AI_OPERATION_KIND_LABEL_PL[op.kind.value]}) dla {what}: {len(saved)} propozycji"
        + detail
        + (f", {len(outcome.dropped)} odrzucone przez walidację" if outcome.dropped else "")
        + f" (model {op.model}, zapytań: {op.requests})",
        data={"project_id": str(op.project_id), "artifact_id": str(op.artifact_id) if op.artifact_id else None},
    )
    session.flush()
    return op


def _save(
    session: Session, op: AiOperation, artifact: Artifact | None, outcome: Outcome, masker: Masker
) -> list[Proposal]:
    saved = []
    for n, change in enumerate(outcome.changes, 1):
        payload = masker.unmask(change)
        confidence = payload.pop("confidence", None)
        if op.kind == AiOperationKind.story_questions:
            # Pytania do biznesu trafiają do skrzynki propozycji jako `new_question` (Z17-5), nie do szkicu.
            p = Proposal(
                operation_id=op.id,
                workspace_id=op.workspace_id,
                project_id=op.project_id,
                ref=f"P-{n:02d}",
                kind=ProposalKind.new_question,
                artifact_type=None,
                target_artifact_id=artifact.id,
                target_version=artifact.current_version,
                story_ref=artifact.key,
                step_id=artifact.step_id,
                payload=followup.question_payload(payload, artifact.key),
                citations=[],
                confidence=confidence,
            )
            session.add(p)
            saved.append(p)
            continue
        p = Proposal(
            operation_id=op.id,
            workspace_id=op.workspace_id,
            project_id=op.project_id,
            ref=f"Z-{n:02d}",
            kind=ProposalKind.draft_change,
            artifact_type=ArtifactType.story,
            target_artifact_id=artifact.id if artifact else None,
            target_version=artifact.current_version if artifact else None,
            payload=payload,
            citations=[],
            confidence=confidence,
        )
        session.add(p)
        saved.append(p)
    session.flush()
    return saved


# ---------------------------------------------------------------- decyzje i zapis wersji


def decide(
    session: Session,
    proposal: Proposal,
    *,
    actor: User,
    decision: Literal["accepted", "edited", "rejected"],
    text: str | None = None,
    reason: str | None = None,
) -> Proposal:
    """Decyzja w edytorze: przyjęcie zmienia szkic w przeglądarce, baza zapisuje tylko decyzję (do akceptacji AI)."""
    if proposal.kind != ProposalKind.draft_change:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Tę propozycję rozpatrujesz w skrzynce propozycji.")
    if proposal.status != ProposalStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ta propozycja ma już decyzję.")
    if decision == "edited":
        if not (text or "").strip():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wpisz poprawioną treść propozycji.")
        proposal.payload = {**proposal.payload, "edited_after": text.strip()}
    proposal.status = ProposalStatus(decision)
    proposal.decided_by = actor.id
    proposal.decided_at = utcnow()
    proposal.decision_note = (reason or "").strip()[:500] or None
    verb = {"accepted": "Przyjęto do szkicu", "edited": "Przyjęto z poprawką do szkicu", "rejected": "Odrzucono"}
    where = ""
    if proposal.target_artifact_id:
        key = session.scalar(select(Artifact.key).where(Artifact.id == proposal.target_artifact_id))
        where = f" ({key})"
    audit.record(
        session,
        workspace_id=proposal.workspace_id,
        actor=actor,
        action=f"proposal.draft_{decision}",
        entity_type="proposal",
        entity_id=proposal.id,
        summary=f"{verb[decision]} propozycję asystenta AI{where}: {proposal.payload.get('title', '')[:160]}"
        + (f" — powód: {proposal.decision_note}" if decision == "rejected" and proposal.decision_note else ""),
        data={"project_id": str(proposal.project_id), "operation_id": str(proposal.operation_id)},
    )
    return proposal


ACCEPTED = (ProposalStatus.accepted, ProposalStatus.edited)


def assisted_note(
    session: Session, project_id: uuid.UUID, proposal_ids: list[uuid.UUID], artifact_id: uuid.UUID | None = None
) -> tuple[str, uuid.UUID]:
    """Opis wersji zapisanej z pomocą AI: „zmiana z pomocą AI (2 z 3 propozycji przyjęte)” i ostatnia operacja.

    Propozycje muszą dotyczyć tej storki (nowa storka — propozycje bez celu) i nie mogą być już użyte w innej."""
    props = session.scalars(select(Proposal).where(Proposal.id.in_(proposal_ids))).all()
    if len(props) != len(set(proposal_ids)) or any(
        p.project_id != project_id
        or p.kind != ProposalKind.draft_change
        or p.status not in ACCEPTED
        or p.target_artifact_id != artifact_id
        or (p.result_artifact_id is not None and p.result_artifact_id != artifact_id)
        for p in props
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Propozycje asystenta AI nie pasują do tej storki albo nie zostały przyjęte — odśwież edytor.",
        )
    op_ids = {p.operation_id for p in props}
    rows = session.execute(
        select(Proposal.status, func.count()).where(Proposal.operation_id.in_(op_ids)).group_by(Proposal.status)
    ).all()
    total = sum(n for _, n in rows)
    accepted = sum(n for s, n in rows if s in ACCEPTED)
    last = session.scalars(
        select(AiOperation.id).where(AiOperation.id.in_(op_ids)).order_by(AiOperation.created_at.desc())
    ).first()
    return f"zmiana z pomocą AI ({accepted} z {total} propozycji przyjęte)", last


def mark_saved(session: Session, artifact: Artifact, operation_id: uuid.UUID, proposal_ids: list[uuid.UUID]) -> None:
    """Pochodzenie: wersja wskazuje operację AI, propozycje — storkę, w której zostały użyte."""
    version = session.scalar(
        select(ArtifactVersion).where(
            ArtifactVersion.artifact_id == artifact.id, ArtifactVersion.version == artifact.current_version
        )
    )
    if version is not None:
        version.ai_operation_id = operation_id
    for p in session.scalars(select(Proposal).where(Proposal.id.in_(proposal_ids))):
        p.result_artifact_id = artifact.id
    session.flush()


def is_story_kind(kind: AiOperationKind) -> bool:
    return kind in STORY_AI_KINDS
