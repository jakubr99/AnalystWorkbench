"""Skrzynka propozycji (ADR-19): zapis wyniku ekstrakcji i decyzje analityka.

Nic z propozycji AI nie trafia do modelu wymagań bez akceptacji człowieka. Akceptacja przechodzi przez zwykłe
serwisy — `create_artifact` / `update_artifact` (wersje, propagacja aktualności, audyt) i `create_question` —
a wersja artefaktu dostaje `origin = ai` i odnośnik do propozycji (pochodzenie).
"""

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.context import ExtractionContext
from app.ai.validate import ValidationResult, normalize
from app.db import utcnow
from app.models import (
    AiOperation,
    Artifact,
    ArtifactType,
    ArtifactVersion,
    Origin,
    ProcessStep,
    Proposal,
    ProposalKind,
    ProposalOrigin,
    ProposalStatus,
    Source,
    SourceFragment,
    User,
)
from app.models.enums import PROPOSAL_KIND_LABEL_PL
from app.services import artifacts as artifacts_svc
from app.services import audit, questions
from app.services.graph import _analyze, _similar
from app.services.integrations import html_to_text, text_to_html
from app.services.masking import Masker

DEDUP_TYPES = (ArtifactType.story, ArtifactType.rule, ArtifactType.term, ArtifactType.nfr, ArtifactType.decision)
TYPE_LABEL = {
    "story": "storka",
    "rule": "reguła",
    "term": "pojęcie",
    "nfr": "wymaganie niefunkcjonalne",
    "decision": "decyzja",
}


# ---------------------------------------------------------------- zapis wyniku ekstrakcji


def save_proposals(
    session: Session,
    op: AiOperation,
    source: Source,
    ctx: ExtractionContext,
    result: ValidationResult,
    masker: Masker,
) -> list[Proposal]:
    """Propozycje po walidacji: odmaskowane, bez duplikatów w obrębie operacji, z podpowiedzią „podobny do…”."""
    fragment_ids = dict(
        session.execute(
            select(SourceFragment.seq, SourceFragment.id).where(SourceFragment.source_id == source.id)
        ).all()
    )
    existing = [a for a in ctx.artifacts.values() if a.type in DEDUP_TYPES]
    existing_words = {a.id: _analyze(a.title)[0] for a in existing}
    seen: set[tuple[str, str]] = set()
    saved: list[Proposal] = []
    for checked in result.accepted:
        p = checked.proposal
        fingerprint = (p.kind + (p.artifact_type or ""), normalize(p.title))
        if fingerprint in seen:
            result.dropped.append({"ref": p.ref, "title": p.title[:200], "reason": "duplikat w tym samym wyniku"})
            continue
        seen.add(fingerprint)
        payload: dict[str, Any] = masker.unmask(
            {
                "title": p.title,
                "body": p.body,
                "rationale": p.rationale,
            }
        )
        if checked.merged is not None:
            payload["acceptance_criteria"] = masker.unmask(checked.merged)  # aktualizacja: pełna lista po zmianie
        elif p.kind == "update_artifact":
            payload["acceptance_criteria"] = []  # kryteria celu bez zmian
        else:
            payload["acceptance_criteria"] = masker.unmask([c.text for c in checked.criteria])
        payload["finding_status"] = p.status
        payload["criteria_evidence"] = [
            {"text": masker.unmask(c.text), "seq": c.seq, "quote": masker.unmask(c.quote), "replaces": c.replaces}
            for c in checked.criteria
        ]
        if checked.removed:
            payload["criteria_removed"] = [
                {"text": c.text, "seq": c.seq, "quote": masker.unmask(c.quote)} for c in checked.removed
            ]
        if checked.criteria_dropped:
            payload["criteria_dropped"] = masker.unmask(checked.criteria_dropped)
        if checked.warnings:
            payload["warnings"] = masker.unmask(checked.warnings)
        if checked.converted_from:
            payload["converted_from"] = checked.converted_from
        if p.existing_hint:
            payload["existing_hint"] = masker.unmask(p.existing_hint)
        if p.question is not None:
            payload["question"] = masker.unmask(p.question.model_dump())
        target = ctx.artifacts.get((p.target_key or "").strip()) if p.kind == "update_artifact" else None
        if p.kind == "new_artifact" and ArtifactType(p.artifact_type) in DEDUP_TYPES:
            words = _analyze(f"{p.title}")[0]
            for a in existing:
                if a.type.value == p.artifact_type and words and _similar(words, existing_words[a.id]):
                    payload["similar_to"] = {"id": str(a.id), "key": a.key, "title": a.title}
                    break
        step = ctx.steps.get(checked.step_code) if checked.step_code else None
        # Krok wskazany przez model; przy aktualizacji bez kroku — krok celu.
        step_id = step.id if step else (target.step_id if target else None)
        proposal = Proposal(
            operation_id=op.id,
            workspace_id=op.workspace_id,
            project_id=op.project_id,
            source_id=source.id,
            ref=p.ref,
            kind=ProposalKind(p.kind),
            artifact_type=ArtifactType(p.artifact_type) if p.artifact_type else None,
            target_artifact_id=target.id if target else None,
            target_version=target.current_version if target else None,
            story_ref=(p.story_ref or None) if p.kind == "new_question" else None,
            step_id=step_id,
            payload=payload,
            citations=[
                {"fragment_id": str(fragment_ids.get(seq)), "seq": seq, "quote": masker.unmask(quote)}
                for seq, quote in checked.citations
            ],
            confidence=p.confidence,
        )
        session.add(proposal)
        saved.append(proposal)
    session.flush()
    return saved


def decision_log_out(session: Session, source: Source, result: ValidationResult, masker: Masker) -> list[dict]:
    """Przebieg ustaleń do podsumowania operacji: odmaskowany, z mówcą i czasem fragmentu (ADR-24)."""
    rows = {
        seq: (speaker, start_ms)
        for seq, speaker, start_ms in session.execute(
            select(SourceFragment.seq, SourceFragment.speaker, SourceFragment.start_ms).where(
                SourceFragment.source_id == source.id
            )
        ).all()
    }
    out = []
    for e in result.decision_log:
        speaker, start_ms = rows.get(e["seq"], (None, None))
        out.append({**masker.unmask(e), "speaker": speaker, "start_ms": start_ms})
    return out


# ---------------------------------------------------------------- decyzje


def _decided(proposal: Proposal, actor: User, status_: ProposalStatus, note: str | None = None) -> None:
    proposal.status = status_
    proposal.decided_by = actor.id
    proposal.decided_at = utcnow()
    proposal.decision_note = note


def _require_pending(proposal: Proposal) -> None:
    if proposal.kind == ProposalKind.draft_change:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Propozycję asystenta rozpatrujesz w edytorze storki (ADR-25)."
        )
    if proposal.status != ProposalStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ta propozycja ma już decyzję — odśwież skrzynkę propozycji.")


def _source_title(session: Session, proposal: Proposal) -> str:
    return session.scalar(select(Source.title).where(Source.id == proposal.source_id)) or "źródło usunięte"


def _record(session: Session, proposal: Proposal, actor: User, action: str, summary: str, **data) -> None:
    audit.record(
        session,
        workspace_id=proposal.workspace_id,
        actor=actor,
        action=action,
        entity_type="proposal",
        entity_id=proposal.id,
        summary=summary,
        data={
            "project_id": str(proposal.project_id),
            "origin": proposal.origin.value,
            **({"operation_id": str(proposal.operation_id)} if proposal.operation_id else {}),
            **data,
        },
    )


def _resolve_story(session: Session, proposal: Proposal, story_id: uuid.UUID | None) -> Artifact:
    """Storka dla pytania: wskazana przy akceptacji, istniejąca z `story_ref` albo z zaakceptowanej propozycji."""
    if story_id is not None:
        story = session.get(Artifact, story_id)
        if story is None or story.project_id != proposal.project_id or story.type != ArtifactType.story:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wybierz storkę z tego projektu.")
        return story
    ref = proposal.story_ref
    if not ref:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż storkę, do której dodać pytanie.")
    sibling = session.scalar(
        select(Proposal).where(Proposal.operation_id == proposal.operation_id, Proposal.ref == ref)
    )
    if sibling is not None:
        if sibling.result_artifact_id is None:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Pytanie dotyczy proponowanej storki „{sibling.payload.get('title', ref)}” — najpierw ją "
                "zaakceptuj albo wskaż inną storkę.",
            )
        return session.get(Artifact, sibling.result_artifact_id)
    story = session.scalar(
        select(Artifact).where(
            Artifact.project_id == proposal.project_id, Artifact.key == ref, Artifact.type == ArtifactType.story
        )
    )
    if story is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wskaż storkę, do której dodać pytanie.")
    return story


def _version(session: Session, artifact: Artifact, number: int | None) -> ArtifactVersion:
    """Wersja artefaktu o danym numerze (wersja, z której powstała propozycja); brak — bieżąca."""
    found = (
        session.scalar(
            select(ArtifactVersion).where(ArtifactVersion.artifact_id == artifact.id, ArtifactVersion.version == number)
        )
        if number
        else None
    )
    return found or artifacts_svc.current_version(session, artifact)


def _content(payload: dict[str, Any], override: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(payload)
    if override:
        merged.update({k: v for k, v in override.items() if v is not None})
    return merged


def _check_step(session: Session, proposal: Proposal, step_id: uuid.UUID | None) -> uuid.UUID | None:
    if step_id is None:
        return proposal.step_id
    step = session.get(ProcessStep, step_id)
    if step is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wybrany krok procesu nie istnieje.")
    return step_id


def accept(
    session: Session,
    proposal: Proposal,
    *,
    actor: User,
    payload: dict[str, Any] | None = None,
    step_id: uuid.UUID | None = None,
    story_id: uuid.UUID | None = None,
    key: str | None = None,
) -> Proposal:
    """Akceptacja (z poprawką, gdy podano `payload`). Zwraca propozycję z `result_artifact_id`.

    Nieaktualną aktualizację AI przenosi na bieżącą wersję (ADR-37).
    """
    if proposal.origin == ProposalOrigin.integration:
        from app.services import integration_proposals

        return integration_proposals.accept(session, proposal, actor=actor, payload=payload, step_id=step_id, key=key)
    _require_pending(proposal)
    edited = bool(payload)
    content = _content(proposal.payload, payload)
    source_title = _source_title(session, proposal)
    note = f"Z propozycji AI: {source_title}"[:500]
    step_id = _check_step(session, proposal, step_id)

    if proposal.kind == ProposalKind.new_artifact:
        type_ = proposal.artifact_type
        attributes = {}
        criteria = [c for c in content.get("acceptance_criteria") or [] if str(c).strip()]
        if type_ == ArtifactType.story and criteria:
            attributes["acceptance_criteria"] = criteria
        artifact = artifacts_svc.create_artifact(
            session,
            actor=actor,
            workspace_id=proposal.workspace_id,
            project_id=proposal.project_id,
            type=type_,
            key=(key or "").strip()
            or artifacts_svc.next_key(
                session, proposal.workspace_id, type_, owner=actor, project_id=proposal.project_id
            ),
            title=str(content.get("title") or "").strip()[:500] or "Bez tytułu",
            body=text_to_html(content.get("body")),
            attributes=attributes,
            step_id=step_id if type_ == ArtifactType.story else None,
            owner_id=actor.id,
            origin=Origin.ai,
            change_note=note,
            proposal_id=proposal.id,
        )
        proposal.result_artifact_id = artifact.id
        result_label = f"{artifact.key} {artifact.title}"
    elif proposal.kind == ProposalKind.update_artifact:
        target = session.get(Artifact, proposal.target_artifact_id) if proposal.target_artifact_id else None
        if target is None:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Aktualizowany artefakt już nie istnieje — odrzuć propozycję."
            )
        cur = artifacts_svc.current_version(session, target)
        rebased = target.current_version != proposal.target_version
        # Cel zmienił się po ekstrakcji (np. przyjęto inną propozycję do tej samej storki): przenosimy na aktualną
        # wersję tylko to, co ta propozycja zmienia względem wersji, z której powstała (przegląd 0.19.1, nr 15).
        base = _version(session, target, proposal.target_version) if rebased else cur
        base_criteria = [str(c) for c in (base.attributes or {}).get("acceptance_criteria") or []]
        cur_criteria = [str(c) for c in (cur.attributes or {}).get("acceptance_criteria") or []]
        changes: dict[str, Any] = {"change_note": note}
        title = str(content.get("title") or "").strip()[:500]
        if title and (not rebased or title != base.title):
            changes["title"] = title
        if content.get("body"):
            body = text_to_html(content["body"])
            if not rebased or html_to_text(body) != html_to_text(base.body):
                changes["body"] = body
        criteria = [str(c) for c in content.get("acceptance_criteria") or [] if str(c).strip()]
        # pusta lista też jest zmianą, gdy rozmowa wprost usunęła kryteria (ADR-24)
        if criteria or (proposal.payload or {}).get("criteria_removed"):
            if rebased:
                removed = {c for c in base_criteria if c not in criteria}
                added = [c for c in criteria if c not in base_criteria]
                criteria = [c for c in cur_criteria if c not in removed] + [c for c in added if c not in cur_criteria]
            changes["attributes"] = {**(cur.attributes or {}), "acceptance_criteria": criteria}
        if step_id and target.type == ArtifactType.story and step_id != target.step_id and edited:
            changes["step_id"] = step_id
        if rebased:
            changes["change_note"] = (
                f"{note} — przeniesiono z wersji {proposal.target_version} na wersję {target.current_version}"
            )[:500]
        artifacts_svc.update_artifact(session, target, changes, actor=actor, origin=Origin.ai, proposal_id=proposal.id)
        proposal.result_artifact_id = target.id
        result_label = f"{target.key} (wersja {target.current_version})"
    else:
        story = _resolve_story(session, proposal, story_id)
        q = content.get("question") or {}
        if payload and payload.get("question"):
            q = {**(proposal.payload.get("question") or {}), **payload["question"]}
        question = questions.create_question(
            session,
            story,
            actor=actor,
            text=str(q.get("text") or content.get("title")).strip(),
            addressees=list(q.get("addressees") or []),
            priority=q.get("priority") or "sredni",
        )
        proposal.result_artifact_id = story.id
        result_label = f"pytanie #{question.number} w {story.key}"

    _decided(proposal, actor, ProposalStatus.edited if edited else ProposalStatus.accepted)
    _record(
        session,
        proposal,
        actor,
        "proposal.edited" if edited else "proposal.accepted",
        f"{'Zaakceptowano z poprawką' if edited else 'Zaakceptowano'} propozycję AI "
        f"({PROPOSAL_KIND_LABEL_PL[proposal.kind.value]}) ze źródła „{source_title}”: {result_label}",
        result_artifact_id=str(proposal.result_artifact_id),
    )
    return proposal


def reject(session: Session, proposal: Proposal, *, actor: User, reason: str | None) -> Proposal:
    _require_pending(proposal)
    reason = (reason or "").strip() or None
    _decided(proposal, actor, ProposalStatus.rejected, reason)
    origin = "AI" if proposal.origin == ProposalOrigin.ai else f"z integracji ({_external(proposal)})"
    _record(
        session,
        proposal,
        actor,
        "proposal.rejected",
        f"Odrzucono propozycję {origin} „{proposal.payload.get('title', '')}”"
        + (f" — powód: {reason}" if reason else ""),
        reason=reason,
    )
    return proposal


def _external(proposal: Proposal) -> str:
    from app.services.integration_proposals import source_label

    return source_label(proposal)


def target_snapshot(session: Session, proposal: Proposal) -> dict[str, Any] | None:
    """Bieżąca treść celu aktualizacji — do widoku różnic w skrzynce."""
    if proposal.kind != ProposalKind.update_artifact or proposal.target_artifact_id is None:
        return None
    target = session.get(Artifact, proposal.target_artifact_id)
    if target is None:
        return None
    cur = artifacts_svc.current_version(session, target)
    return {
        "id": str(target.id),
        "key": target.key,
        "type": target.type.value,
        "title": cur.title,
        "body": html_to_text(cur.body),
        "acceptance_criteria": list((cur.attributes or {}).get("acceptance_criteria") or []),
        "version": target.current_version,
        "changed_since": target.current_version != proposal.target_version,
    }
