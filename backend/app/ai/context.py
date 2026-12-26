"""Kontekst dla modelu z grafu wymagań — skrypt (ADR-15). Storki: klucz, tytuł, krok i obecne kryteria akceptacji
(żeby aktualizacja mogła wskazać zmienione kryterium zamiast przepisywać storkę, ADR-24); bez opisu. Biblioteka:
klucz, typ, tytuł i skrót treści (żeby model rozpoznał istniejące wymaganie, o którym mówi rozmowa — pakiet A).

Ten sam obiekt służy walidacji wyniku: kody kroków, klucze artefaktów i storek, które model może wskazać.
"""

import html
import re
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
    Relation,
    Source,
    StoryQuestion,
)
from app.models.enums import QUESTION_ADDRESSEES
from app.services.parsing import clock

LIBRARY_TYPES = (ArtifactType.rule, ArtifactType.term, ArtifactType.nfr, ArtifactType.decision)
FRAGMENT_ID = "F-{:03d}"
LIBRARY_BODY_LIMIT = 200  # znaków skrótu treści elementu biblioteki w kontekście ekstrakcji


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
    lines.append("Biblioteka (klucz · typ · tytuł — skrót treści):")
    for a in library:
        ctx.artifacts[a.key] = a
        body = _plain(
            session.scalar(
                select(ArtifactVersion.body).where(
                    ArtifactVersion.artifact_id == a.id, ArtifactVersion.version == a.current_version
                )
            ),
            LIBRARY_BODY_LIMIT,
        )
        lines.append(f"- {a.key} · {a.type.value} · {a.title}" + (f" — {body}" if body else ""))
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


def fragments_block(source: Source, masked: list[tuple[int, str | None, int | None, str]], masker=None) -> str:
    """Zamaskowane fragmenty jako blok danych: `F-001 [00:00:04] [OSOBA-1]: tekst`.

    Tytuł źródła też jest maskowany (tym samym maskownikiem co treść): bywa pierwszym wierszem wklejonego tekstu.
    """
    rows = []
    for seq, speaker, start_ms, text in masked:
        head = FRAGMENT_ID.format(seq)
        if start_ms is not None:
            head += f" [{clock(start_ms)}]"
        if speaker:
            head += f" {speaker}"
        rows.append(f"{head}: {text}")
    title = masker.mask(source.title) if masker is not None else source.title
    meta = f"Źródło: {source.kind.value}, „{title}”"
    return f"{meta}\n<zrodlo>\n" + "\n".join(rows) + "\n</zrodlo>"


def user_message(ctx: ExtractionContext, source_block: str) -> str:
    return (
        "<kontekst_projektu>\n"
        + ctx.text
        + "\n</kontekst_projektu>\n\n"
        + source_block
        + "\n\nWykonaj ekstrakcję zgodnie ze skillem. Cytuj fragmenty po identyfikatorach F-xxx."
    )


# ---------------------------------------------------------------- asystent w edytorze storki (ADR-25)

STORY_LIBRARY_LIMIT = 12
SIBLINGS_LIMIT = 12


@dataclass
class StoryContext:
    """Kontekst jednej storki dla modelu: krótki (O-6), bez nazwisk — właściciel jako rola."""

    project: Project
    step: ProcessStep | None
    library: dict[str, Artifact] = field(default_factory=dict)  # klucz → reguła, pojęcie, NFR, decyzja
    library_bodies: dict[str, str] = field(default_factory=dict)
    siblings: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    text: str = ""


def story_context(
    session: Session,
    *,
    project: Project,
    artifact: Artifact | None,
    step_id: uuid.UUID | None,
    mentioned_keys: list[str],
) -> StoryContext:
    """Krok storki, powiązane i wymienione elementy biblioteki w całości, tytuły storek z kroku, otwarte pytania."""

    step = session.get(ProcessStep, step_id) if step_id else None
    ctx = StoryContext(project=project, step=step)
    library: list[Artifact] = []
    if artifact is not None:
        linked = session.scalars(
            select(Artifact)
            .join(Relation, or_(Relation.target_id == Artifact.id, Relation.source_id == Artifact.id))
            .where(
                or_(Relation.source_id == artifact.id, Relation.target_id == artifact.id),
                Artifact.id != artifact.id,
                Artifact.type.in_(LIBRARY_TYPES),
                Artifact.status != ArtifactStatus.archived,
            )
            .order_by(Artifact.key)
        ).all()
        library += list(dict.fromkeys(linked))
    if mentioned_keys:
        library += session.scalars(
            select(Artifact)
            .where(
                Artifact.workspace_id == project.workspace_id,
                Artifact.key.in_(mentioned_keys),
                Artifact.type.in_(LIBRARY_TYPES),
                Artifact.status != ArtifactStatus.archived,
                or_(Artifact.project_id == project.id, Artifact.project_id.is_(None)),
            )
            .order_by(Artifact.key)
        ).all()
    for a in library[:STORY_LIBRARY_LIMIT]:
        if a.key in ctx.library:
            continue
        ctx.library[a.key] = a
        body = session.scalar(
            select(ArtifactVersion.body).where(
                ArtifactVersion.artifact_id == a.id, ArtifactVersion.version == a.current_version
            )
        )
        ctx.library_bodies[a.key] = _plain(body)
    if step is not None:
        closed = (ArtifactStatus.cancelled, ArtifactStatus.archived)
        ctx.siblings = [
            f"{k} {t}"
            for k, t in session.execute(
                select(Artifact.key, Artifact.title)
                .where(
                    Artifact.step_id == step.id,
                    Artifact.type == ArtifactType.story,
                    Artifact.status.not_in(closed),
                    *([Artifact.id != artifact.id] if artifact is not None else []),
                )
                .order_by(Artifact.key)
                .limit(SIBLINGS_LIMIT)
            ).all()
        ]
        ctx.questions = [
            f"{k} #{n}: {t}"
            for k, n, t in session.execute(
                select(Artifact.key, StoryQuestion.number, StoryQuestion.text)
                .join(Artifact, Artifact.id == StoryQuestion.artifact_id)
                .where(Artifact.step_id == step.id, StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
                .order_by(Artifact.key, StoryQuestion.number)
            ).all()
        ]
    lines = [f"Projekt: {project.name}"]
    lines.append(f"Krok procesu: {step.code} {step.name}" if step else "Krok procesu: nieprzypisany")
    lines.append("Powiązane i wymienione elementy biblioteki (klucz · typ · tytuł — treść):")
    lines += [
        f"- {k} · {a.type.value} · {a.title}" + (f" — {ctx.library_bodies[k]}" if ctx.library_bodies[k] else "")
        for k, a in ctx.library.items()
    ] or ["- brak"]
    lines.append("Inne storki w tym kroku (klucz tytuł):")
    lines += [f"- {s}" for s in ctx.siblings] or ["- brak"]
    lines.append("Otwarte pytania do biznesu w tym kroku:")
    lines += [f"- {q}" for q in ctx.questions] or ["- brak"]
    ctx.text = "\n".join(lines)
    return ctx


def _plain(body: str | None, limit: int = 400) -> str:
    if not body:
        return ""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"
