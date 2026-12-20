"""Kontekst dla modelu z grafu wymagań — skrypt (ADR-15). Storki: klucz, tytuł, krok i obecne kryteria akceptacji
(żeby aktualizacja mogła wskazać zmienione kryterium zamiast przepisywać storkę, ADR-24); bez opisu.

Ten sam obiekt służy walidacji wyniku: kody kroków, klucze artefaktów i storek, które model może wskazać.
"""

import uuid
from dataclasses import dataclass, field

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models import (
    OPEN_QUESTION_STATUSES,
    Artifact,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Process,
    ProcessStep,
    Project,
    Source,
    StoryQuestion,
)
from app.models.enums import QUESTION_ADDRESSEES
from app.services.parsing import clock

LIBRARY_TYPES = (ArtifactType.rule, ArtifactType.term, ArtifactType.nfr, ArtifactType.decision)
FRAGMENT_ID = "F-{:03d}"


@dataclass
class ExtractionContext:
    project: Project
    process: Process | None
    steps: dict[str, ProcessStep] = field(default_factory=dict)  # kod → krok
    artifacts: dict[str, Artifact] = field(default_factory=dict)  # klucz → artefakt (storki i biblioteka)
    criteria: dict[str, list[str]] = field(default_factory=dict)  # klucz storki → obecne kryteria akceptacji
    text: str = ""

    def step_code(self, step_id: uuid.UUID | None) -> str | None:
        for code, step in self.steps.items():
            if step.id == step_id:
                return code
        return None


def build_context(session: Session, source: Source) -> ExtractionContext:
    project = session.get(Project, source.project_id)
    process = session.get(Process, source.process_id) if source.process_id else None
    if process is None:
        process = session.scalars(
            select(Process)
            .where(Process.project_id == project.id, Process.archived.is_(False))
            .order_by(Process.created_at)
        ).first()
    ctx = ExtractionContext(project=project, process=process)
    lines = [f"Projekt: {project.name} ({project.key})"]
    if process:
        ctx.steps = {s.code: s for s in process.steps}
        lines.append(f"Proces: {process.name}")
        lines.append("Kroki procesu:")
        lines += [f"- {s.code} {s.name}" for s in process.steps]
    closed = (ArtifactStatus.cancelled, ArtifactStatus.archived)
    stories = session.scalars(
        select(Artifact)
        .where(Artifact.project_id == project.id, Artifact.type == ArtifactType.story, Artifact.status.not_in(closed))
        .order_by(Artifact.key)
    ).all()
    lines.append("Storki (klucz · krok · tytuł; pod spodem obecne kryteria akceptacji):")
    for a in stories:
        ctx.artifacts[a.key] = a
        lines.append(f"- {a.key} · {ctx.step_code(a.step_id) or '—'} · {a.title}")
        version = session.scalar(
            select(ArtifactVersion).where(
                ArtifactVersion.artifact_id == a.id, ArtifactVersion.version == a.current_version
            )
        )
        criteria = [str(c) for c in ((version.attributes or {}) if version else {}).get("acceptance_criteria") or []]
        ctx.criteria[a.key] = criteria
        lines += [f"    • {c}" for c in criteria]
    library = session.scalars(
        select(Artifact)
        .where(
            or_(
                Artifact.project_id == project.id,
                and_(Artifact.workspace_id == project.workspace_id, Artifact.project_id.is_(None)),
            ),
            Artifact.type.in_(LIBRARY_TYPES),
            Artifact.status != ArtifactStatus.archived,
        )
        .order_by(Artifact.type, Artifact.key)
    ).all()
    lines.append("Biblioteka (klucz · typ · tytuł):")
    for a in library:
        ctx.artifacts[a.key] = a
        lines.append(f"- {a.key} · {a.type.value} · {a.title}")
    questions = session.execute(
        select(Artifact.key, StoryQuestion.number, StoryQuestion.text)
        .join(Artifact, Artifact.id == StoryQuestion.artifact_id)
        .where(Artifact.project_id == project.id, StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
        .order_by(Artifact.key, StoryQuestion.number)
    ).all()
    lines.append("Otwarte pytania do biznesu (storka #numer: treść):")
    lines += [f"- {key} #{n}: {text}" for key, n, text in questions] or ["- brak"]
    lines.append(f"Adresaci pytań (słownik): {', '.join(QUESTION_ADDRESSEES)}")
    ctx.text = "\n".join(lines)
    return ctx


def fragments_block(source: Source, masked: list[tuple[int, str | None, int | None, str]]) -> str:
    """Zamaskowane fragmenty jako blok danych: `F-001 [00:00:04] [OSOBA-1]: tekst`."""
    rows = []
    for seq, speaker, start_ms, text in masked:
        head = FRAGMENT_ID.format(seq)
        if start_ms is not None:
            head += f" [{clock(start_ms)}]"
        if speaker:
            head += f" {speaker}"
        rows.append(f"{head}: {text}")
    meta = f"Źródło: {source.kind.value}, „{source.title}”"
    return f"{meta}\n<zrodlo>\n" + "\n".join(rows) + "\n</zrodlo>"


def user_message(ctx: ExtractionContext, source_block: str) -> str:
    return (
        "<kontekst_projektu>\n"
        + ctx.text
        + "\n</kontekst_projektu>\n\n"
        + source_block
        + "\n\nWykonaj ekstrakcję zgodnie ze skillem. Cytuj fragmenty po identyfikatorach F-xxx."
    )
