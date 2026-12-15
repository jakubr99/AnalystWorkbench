"""Źródła wiedzy (ADR-19): wgranie pliku lub tekstu, podział na fragmenty, baza przykładowych transkryptów."""

import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Process, Project, Source, SourceFragment, SourceKind, User
from app.models.enums import SOURCE_KIND_LABEL_PL
from app.services import audit
from app.services.masking import Masker
from app.services.parsing import SUPPORTED_EXTENSIONS, SUPPORTED_LABEL, ParseError, parse

MAX_BYTES = 2 * 1024 * 1024  # Z8-3: jak grafiki (ADR-14)
# Baza przykładowych transkryptów — kopia examples/kredyt-gotowkowy/transkrypty/ (jest w obrazie Docker, Z8-8).
EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "integrations" / "mock_data" / "teams"
EXAMPLES = {
    "01-warsztat-produkt-kanal-cyfrowy.vtt": (
        "Warsztat z Produktem: kanał cyfrowy (2026-12-02)",
        "Kroki S1, S2, S5 — przerwany wniosek, limit kwoty, oferta. Zawiera dane osobowe klienta do zamaskowania.",
    ),
    "02-warsztat-ryzyko-scoring.srt": (
        "Warsztat z Ryzykiem: scoring i decyzja (2026-12-04)",
        "Kroki S3, S4 — dane do oceny zdolności, niedostępny BIK, dwa progi scoringu.",
    ),
    "03-konsultacja-compliance-prawny.txt": (
        "Konsultacja z Compliance i Prawnym (2026-12-05)",
        "Zgody, oświadczenia, dokumenty przed umową, odstąpienie od umowy.",
    ),
    "04-warsztat-it-core-umowa.vtt": (
        "Warsztat techniczny: umowa, wypłata, system centralny (2026-12-08)",
        "Kroki S6, S7 — podpis, wypłata, kolejka do systemu centralnego.",
    ),
    "05-komitet-produktowy-decyzje.txt": (
        "Komitet produktowy — decyzje (2026-12-11)",
        "Decyzja o limicie 60 000 zł (zmiana R-01) i o nowych klientach.",
    ),
    "06-refinement-zespol-deweloperski.vtt": (
        "Refinement zespołu deweloperskiego (2026-12-12)",
        "Nietestowalne kryteria, rozbieżność z Jirą, rozmowy poboczne do pominięcia.",
    ),
}
_MEDIA = {".vtt": "text/vtt", ".srt": "application/x-subrip", ".txt": "text/plain", ".md": "text/markdown"}


@dataclass
class ExampleFile:
    name: str
    title: str
    description: str
    loaded_source_id: uuid.UUID | None = None


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1250"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT, "Nie udało się odczytać pliku — zapisz go jako tekst w kodowaniu UTF-8."
    )


def _check_process(session: Session, project: Project, process_id: uuid.UUID | None) -> None:
    if process_id is None:
        return
    process = session.get(Process, process_id)
    if process is None or process.project_id != project.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Wybrany proces nie należy do tego projektu.")


def create_source(
    session: Session,
    project: Project,
    *,
    actor: User,
    data: bytes,
    filename: str | None,
    title: str | None,
    kind: SourceKind | None,
    process_id: uuid.UUID | None,
    origin_ref: str | None = None,
) -> Source:
    if len(data) > MAX_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "Plik jest za duży — limit to 2 MB tekstu (kilkugodzinny transkrypt)."
        )
    if filename:
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"Format „{ext or filename}” nie jest jeszcze obsługiwany. Obsługiwane: {SUPPORTED_LABEL}. "
                "Dokument Word lub PDF zapisz jako tekst albo wklej jego treść.",
            )
    _check_process(session, project, process_id)
    text = _decode(data)
    sha = hashlib.sha256(data).hexdigest()
    existing = session.scalar(select(Source).where(Source.project_id == project.id, Source.content_sha256 == sha))
    if existing is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"To źródło jest już w projekcie: „{existing.title}”. Otwórz je na liście źródeł.",
        )
    try:
        parsed = parse(filename, text)
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    if kind is None:
        kind = (
            SourceKind.transcript
            if parsed.format in ("vtt", "srt", "teams", "speaker_lines")
            else (SourceKind.document if filename else SourceKind.note)
        )
    if not title:
        title = Path(filename).stem.replace("-", " ").replace("_", " ") if filename else _title_from(text)
    meta = dict(parsed.meta, format=parsed.format)
    if origin_ref:
        meta["origin_ref"] = origin_ref
    source = Source(
        workspace_id=project.workspace_id,
        project_id=project.id,
        process_id=process_id,
        kind=kind,
        title=title[:300],
        filename=filename,
        media_type=_MEDIA.get(Path(filename).suffix.lower(), "text/plain") if filename else "text/plain",
        content_sha256=sha,
        meta=meta,
        fragment_count=len(parsed.fragments),
        created_by=actor.id,
    )
    session.add(source)
    session.flush()
    for f in parsed.fragments:
        session.add(
            SourceFragment(
                source_id=source.id, seq=f.seq, speaker=f.speaker, start_ms=f.start_ms, end_ms=f.end_ms, text=f.text
            )
        )
    session.flush()
    audit.record(
        session,
        workspace_id=project.workspace_id,
        actor=actor,
        action="source.created",
        entity_type="source",
        entity_id=source.id,
        summary=f"Dodano źródło „{source.title}” ({SOURCE_KIND_LABEL_PL[kind.value]}, "
        f"{len(parsed.fragments)} fragmentów)",
        data={"project_id": str(project.id), "kind": kind.value, "fragments": len(parsed.fragments)},
    )
    return source


def _title_from(text: str) -> str:
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "Notatka")
    first = re.sub(r"^#+\s*", "", first)
    return first if len(first) <= 80 else first[:77] + "…"


def list_examples(session: Session, project: Project) -> list[ExampleFile]:
    loaded = dict(
        session.execute(
            select(Source.meta["origin_ref"].astext, Source.id).where(
                Source.project_id == project.id, Source.meta["origin_ref"].astext.like("examples/%")
            )
        ).all()
    )
    return [
        ExampleFile(name, title, desc, loaded.get(f"examples/{name}"))
        for name, (title, desc) in EXAMPLES.items()
        if (EXAMPLES_DIR / name).is_file()
    ]


def load_example(session: Session, project: Project, *, actor: User, name: str, process_id: uuid.UUID | None) -> Source:
    if name not in EXAMPLES or not (EXAMPLES_DIR / name).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiego przykładowego transkryptu.")
    data = (EXAMPLES_DIR / name).read_bytes()
    return create_source(
        session,
        project,
        actor=actor,
        data=data,
        filename=name,
        title=EXAMPLES[name][0],
        kind=SourceKind.transcript,
        process_id=process_id,
        origin_ref=f"examples/{name}",
    )


def masker_for(source: Source) -> Masker:
    people = list(source.meta.get("participants", [])) + list(source.meta.get("speakers", []))
    return Masker(people=people)


def masked_fragments(source: Source, masker: Masker | None = None) -> list[tuple[int, str | None, int | None, str]]:
    """Fragmenty tak, jak zobaczy je model: (seq, mówca, start_ms, tekst) po maskowaniu."""
    masker = masker or masker_for(source)
    return [(f.seq, masker.mask_speaker(f.speaker), f.start_ms, masker.mask(f.text)) for f in source.fragments]


def archive_source(session: Session, source: Source, *, actor: User) -> Source:
    if not source.archived:
        source.archived = True
        audit.record(
            session,
            workspace_id=source.workspace_id,
            actor=actor,
            action="source.archived",
            entity_type="source",
            entity_id=source.id,
            summary=f"Wycofano źródło „{source.title}”",
            data={"project_id": str(source.project_id)},
        )
    return source
