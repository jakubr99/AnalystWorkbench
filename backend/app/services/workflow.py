"""Przepływ statusów: storka (praca analityczna do przekazania do realizacji, ADR-13) i element biblioteki.

Każde przejście ma minimalną rolę: decyzje weryfikacji (zatwierdzenie, odesłanie do poprawy) może podjąć
kontrybutor (np. PO, architekt), pozostałe — analityk. Zatwierdzenie wymaga spełnienia Definition of Ready.
"""

from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    LIBRARY_STATUSES,
    OPEN_QUESTION_STATUSES,
    STORY_STATUSES,
    Artifact,
    ArtifactStatus,
    ArtifactType,
    Membership,
    Origin,
    Role,
    StoryQuestion,
    User,
)
from app.models.enums import STATUS_LABEL_PL
from app.services import audit

S = ArtifactStatus
A, C = Role.analyst, Role.contributor

STORY_TRANSITIONS: dict[ArtifactStatus, dict[ArtifactStatus, Role]] = {
    S.draft: {S.in_analysis: A, S.on_hold: A, S.cancelled: A},
    S.in_analysis: {S.in_review: A, S.draft: A, S.on_hold: A, S.cancelled: A},
    S.in_review: {S.approved: C, S.changes_requested: C, S.in_analysis: A},
    S.changes_requested: {S.in_analysis: A, S.in_review: A, S.cancelled: A},
    S.approved: {S.handed_over: A, S.in_analysis: A, S.on_hold: A},
    S.handed_over: {S.in_analysis: A},
    S.on_hold: {S.in_analysis: A, S.cancelled: A},
    S.cancelled: {S.draft: A},
}
LIBRARY_TRANSITIONS: dict[ArtifactStatus, dict[ArtifactStatus, Role]] = {
    S.draft: {S.active: A, S.archived: A},
    S.active: {S.draft: A, S.archived: A},
    S.archived: {S.active: A},
}


def allowed_statuses(type_: ArtifactType) -> tuple[ArtifactStatus, ...]:
    return STORY_STATUSES if type_ == ArtifactType.story else LIBRARY_STATUSES


def default_status(type_: ArtifactType) -> ArtifactStatus:
    return S.draft if type_ == ArtifactType.story else S.active


def _transitions(artifact: Artifact) -> dict[ArtifactStatus, Role]:
    table = STORY_TRANSITIONS if artifact.type == ArtifactType.story else LIBRARY_TRANSITIONS
    return table.get(artifact.status, {})


def readiness_problems(session: Session, artifact: Artifact) -> list[str]:
    """Definition of Ready — co blokuje zatwierdzenie storki."""
    problems = []
    open_questions = session.scalar(
        select(func.count())
        .select_from(StoryQuestion)
        .where(StoryQuestion.artifact_id == artifact.id, StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
    )
    if open_questions:
        problems.append(
            f"ma {open_questions} niezamknięte pytania do biznesu"
            if open_questions > 1
            else "ma niezamknięte pytanie do biznesu"
        )
    if artifact.review_required:
        problems.append("wymaga aktualizacji po zmianie elementu, od którego zależy")
    return problems


# Przejścia, które wymagają kompletnej storki: zgodność z szablonem (iteracja 9) blokuje przekazanie do weryfikacji
# i zatwierdzenie; zatwierdzenie wymaga też Definition of Ready (pytania, aktualność).
GATED = (S.in_review, S.approved)


def gate_reason(session: Session, artifact: Artifact, target: ArtifactStatus) -> str | None:
    """Dlaczego storki nie można przenieść do `target` — zdanie po polsku albo None."""
    if artifact.type != ArtifactType.story:
        return None
    from app.services.artifacts import current_version  # import tu: artifacts importuje workflow
    from app.services.story_assist import content_problems

    parts = []
    if target == S.approved:
        problems = readiness_problems(session, artifact)
        if problems:
            parts.append("Storka " + " i ".join(problems) + ".")
    content = content_problems(session, artifact, current_version(session, artifact))
    if content:
        parts.append("Uzupełnij storkę: " + "; ".join(content) + ".")
    return " ".join(parts) or None


@dataclass
class StatusOption:
    status: ArtifactStatus
    label: str
    allowed: bool
    reason: str | None


def options(session: Session, artifact: Artifact, membership: Membership) -> list[StatusOption]:
    """Możliwe następne statusy z perspektywy użytkownika — z powodem, jeśli przejście jest zablokowane."""
    result = []
    for target, role in _transitions(artifact).items():
        reason = None
        if membership.role.level < role.level:
            reason = "wymaga roli co najmniej „" + ("kontrybutor" if role == C else "analityk") + "”"
        elif target in GATED:
            reason = gate_reason(session, artifact, target)
        result.append(StatusOption(target, STATUS_LABEL_PL[target.value], reason is None, reason))
    return result


def change_status(
    session: Session,
    artifact: Artifact,
    membership: Membership,
    actor: User,
    target: ArtifactStatus,
    comment: str | None,
) -> Artifact:
    transitions = _transitions(artifact)
    if target not in transitions:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Nie można zmienić statusu z „{STATUS_LABEL_PL[artifact.status.value]}” "
            f"na „{STATUS_LABEL_PL[target.value]}”.",
        )
    if membership.role.level < transitions[target].level:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ta zmiana statusu wymaga wyższej roli.")
    if target in GATED and (reason := gate_reason(session, artifact, target)):
        verb = "zatwierdzić" if target == S.approved else "przekazać do weryfikacji"
        raise HTTPException(status.HTTP_409_CONFLICT, f"Nie można {verb}: " + reason[:1].lower() + reason[1:])
    before = artifact.status
    artifact.status = target
    label_before, label_after = STATUS_LABEL_PL[before.value], STATUS_LABEL_PL[target.value]
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        action="artifact.status_changed",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Zmieniono status {artifact.key}: {label_before} → {label_after}"
        + (f" — „{comment}”" if comment else ""),
        data={
            "changes": [{"field": "status", "label": "status", "before": label_before, "after": label_after}],
            "from": before.value,
            "to": target.value,
            "note": comment,
        },
    )
    return artifact


def on_content_changed(session: Session, artifact: Artifact, *, actor: User | None, origin: Origin) -> None:
    """ADR-36: zatwierdzona storka ze zmienioną treścią wraca do weryfikacji — zatwierdzenie dotyczyło innej treści.

    Przejście systemowe (nie z tabeli przejść ręcznych): wywołuje je `artifacts.update_artifact` po nowej wersji.

    Storka przekazana do realizacji zostaje w swoim statusie (zmiana idzie do Jiry przez kolejkę integracji).
    """
    if artifact.type != ArtifactType.story or artifact.status != ArtifactStatus.approved:
        return
    before = STATUS_LABEL_PL[artifact.status.value]
    artifact.status = ArtifactStatus.in_review
    after = STATUS_LABEL_PL[artifact.status.value]
    audit.record(
        session,
        workspace_id=artifact.workspace_id,
        actor=actor,
        actor_type=origin,
        action="artifact.status_changed",
        entity_type="artifact",
        entity_id=artifact.id,
        summary=f"Zmieniono status {artifact.key}: {before} → {after} — zmieniono treść zatwierdzonej storki "
        f"(wersja {artifact.current_version}), zatwierdzenie trzeba powtórzyć",
        data={
            "changes": [{"field": "status", "label": "status", "before": before, "after": after}],
            "from": ArtifactStatus.approved.value,
            "to": ArtifactStatus.in_review.value,
            "reason": "content_changed",
        },
    )
