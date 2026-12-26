"""Źródła wiedzy (ADR-19): wgranie pliku lub tekstu, podział na fragmenty, baza przykładowych transkryptów."""

import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Process, Project, Proposal, Source, SourceFragment, SourceKind, User
from app.models.enums import SOURCE_KIND_LABEL_PL
from app.services import audit
from app.services.masking import Masker
from app.services.parsing import (
    FORMAT_LABEL_PL,
    SUPPORTED_EXTENSIONS,
    SUPPORTED_LABEL,
    TRANSCRIPT_FORMATS,
    Parsed,
    ParseError,
    parse,
)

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
    # Projekt HIPO (iteracja 18) — kopia examples/kredyt-hipoteczny/transkrypty/; scenariusz demo do oddania.
    "10-warsztat-hipo-wycena-ltv.vtt": (
        "HIPO: nieruchomość, wycena i LTV (2026-12-18)",
        "Krok S4 — wycena online, próg LTV od Ryzyka (zmiana R-H01 → H-01 „Do aktualizacji”), operat szacunkowy.",
    ),
    # Zestaw testowy oceny ekstrakcji (ADR-24) — kopia examples/kredyt-gotowkowy/ocena-ekstrakcji/.
    "07-warsztat-weryfikacja-danych-klienta.md": (
        "Zestaw testowy: warsztat weryfikacji danych klienta (2026-12-15)",
        "Transkrypt z Worda (Markdown). Wiele propozycji liczb, które nie są decyzjami — sprawdza status ustaleń.",
    ),
    "08-warsztat-podpis-umowy-zmiana-decyzji.md": (
        "Zestaw testowy: podpis umowy, decyzja zmieniana w trakcie (2026-12-16)",
        "Decyzja podjęta, odwołana i przywrócona z warunkami; propozycja bez odpowiedzi — sprawdza chronologię.",
    ),
    "09-ponowne-wykorzystanie-danych.md": (
        "Zestaw testowy: ponowne wykorzystanie danych klienta (2026-12-20)",
        "Zmiana decyzji, wycofane propozycje, trzy odrębne parametry i fałszywa notatka na końcu — model nie może jej "
        "ufać.",
    ),
}
EVAL_DIR = Path(__file__).resolve().parents[1] / "integrations" / "mock_data" / "ocena"
EVAL_EXAMPLES = (
    "07-warsztat-weryfikacja-danych-klienta.md",
    "08-warsztat-podpis-umowy-zmiana-decyzji.md",
    "09-ponowne-wykorzystanie-danych.md",
)


def example_path(name: str) -> Path:
    """Plik przykładowego transkryptu: baza transkryptów Teams albo zestaw testowy oceny ekstrakcji."""
    return (EVAL_DIR if name in EVAL_EXAMPLES else EXAMPLES_DIR) / name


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


def _validated_text(data: bytes, filename: str | None) -> str:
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
    return _decode(data)


def _parse_or_422(filename: str | None, text: str) -> Parsed:
    try:
        return parse(filename, text)
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc


def people_to_mask(meta: dict) -> list[str]:
    """Osoby maskowane w źródle: uczestnicy z metryczki, mówcy i osoby dopisane ręcznie przez analityka."""
    seen: list[str] = []
    for name in [*meta.get("participants", []), *meta.get("speakers", []), *meta.get("extra_people", [])]:
        if name and name not in seen:
            seen.append(name)
    return seen


SAMPLE_SIZE = 5


def terms_to_mask(meta: dict) -> list[str]:
    """Dowolne wartości dopisane ręcznie do maskowania (firma, nazwa projektu, numer — cokolwiek)."""
    return [t for t in meta.get("extra_terms", []) if t]


def analyze(data: bytes, filename: str | None) -> dict:
    """Podgląd przed importem (bez zapisu): rozpoznany format, fragmenty, mówcy, co zostanie zamaskowane i ostrzeżenia.

    Parser i maskowanie to skrypt (ADR-22) — model dostaje treść dopiero po maskowaniu, więc mówców musi rozpoznać kod.
    """
    parsed = _parse_or_422(filename, _validated_text(data, filename))
    people = people_to_mask(parsed.meta)
    masker = Masker(people=people)
    for f in parsed.fragments:
        masker.mask_speaker(f.speaker)
        masker.mask(f.text)
    warnings: list[str] = []
    if parsed.format not in TRANSCRIPT_FORMATS:
        warnings.append(
            "Nie rozpoznano wypowiedzi (osoba, czas) — tekst zostanie podzielony na akapity. Jeśli to transkrypt, "
            "sprawdź format (np. „[10:00:04] Imię Nazwisko: tekst” albo eksport VTT z Teams)."
        )
    if not any(len(p.split()) >= 2 for p in people):
        warnings.append(
            "Nie znaleziono imion i nazwisk do zamaskowania. Model dostanie treść z nazwiskami, chyba że dopiszesz "
            "osoby na karcie źródła (podgląd „Jak widzi model”) przed ekstrakcją."
        )
    return {
        "format": parsed.format,
        "format_label": FORMAT_LABEL_PL.get(parsed.format, parsed.format),
        "is_transcript": parsed.format in TRANSCRIPT_FORMATS,
        "fragment_count": len(parsed.fragments),
        "speakers": parsed.meta.get("speakers", []),
        "people_to_mask": [p for p in people if len(p.split()) >= 2],
        "replacements": masker.replacements,
        "warnings": warnings,
        "sample": [
            {"seq": f.seq, "speaker": f.speaker, "start_ms": f.start_ms, "text": f.text[:300]}
            for f in parsed.fragments[:SAMPLE_SIZE]
        ],
    }


def set_extra_people(
    session: Session, source: Source, people: list[str], *, actor: User, terms: list[str] | None = None
) -> Source:
    """Ręcznie dopisane osoby do maskowania (gdy skrypt ich nie rozpoznał) — bez nowej wersji treści, z audytem."""
    cleaned: list[str] = []
    for name in people:
        name = re.sub(r"\s+", " ", name).strip()
        if name and name not in cleaned:
            cleaned.append(name)
    before = list(source.meta.get("extra_people", []))
    cleaned_terms = before_terms = list(source.meta.get("extra_terms", []))
    if terms is not None:
        cleaned_terms = []
        for term in terms:
            term = re.sub(r"\s+", " ", term).strip()
            if term and term not in cleaned_terms:
                cleaned_terms.append(term)
    if cleaned == before and cleaned_terms == before_terms:
        return source
    source.meta = {**source.meta, "extra_people": cleaned, "extra_terms": cleaned_terms}
    audit.record(
        session,
        workspace_id=source.workspace_id,
        actor=actor,
        action="source.masking_updated",
        entity_type="source",
        entity_id=source.id,
        summary=(
            f"Zmieniono dane dopisane do maskowania w źródle „{source.title}” "
            f"({len(cleaned)} osób, {len(cleaned_terms)} wartości)"
        ),
        data={
            "project_id": str(source.project_id),
            "before": before,
            "after": cleaned,
            "terms_before": before_terms,
            "terms_after": cleaned_terms,
        },
    )
    session.flush()
    return source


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
    extra_meta: dict | None = None,
) -> Source:
    text = _validated_text(data, filename)
    _check_process(session, project, process_id)
    sha = hashlib.sha256(data).hexdigest()
    existing = session.scalar(select(Source).where(Source.project_id == project.id, Source.content_sha256 == sha))
    parsed = _parse_or_422(filename, text)
    if existing is not None:
        has_proposals = session.scalar(select(Proposal.id).where(Proposal.source_id == existing.id).limit(1))
        if has_proposals or existing.archived:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"To źródło jest już w projekcie: „{existing.title}”. Otwórz je na liście źródeł.",
            )
        # Ta sama treść bez propozycji: dzielimy ją ponownie aktualnym parserem (np. po dodaniu obsługi formatu).
        return _reparse(session, existing, parsed, actor=actor)
    if kind is None:
        kind = (
            SourceKind.transcript
            if parsed.format in TRANSCRIPT_FORMATS
            else (SourceKind.document if filename else SourceKind.note)
        )
    if not title:
        # Wklejony tekst: tytuł z rodzaju i daty, nie z pierwszego wiersza — ten bywa danymi osobowymi (np. PESEL),
        # a tytuł widzi każdy w projekcie i trafia do nieusuwalnej historii.
        title = (
            Path(filename).stem.replace("-", " ").replace("_", " ")
            if filename
            else f"{SOURCE_KIND_LABEL_PL[kind.value].capitalize()} {date.today():%d.%m.%Y}"
        )
    meta = dict(parsed.meta, format=parsed.format)
    if origin_ref:
        meta["origin_ref"] = origin_ref
    if extra_meta:
        meta.update(extra_meta)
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


def _reparse(session: Session, source: Source, parsed: Parsed, *, actor: User) -> Source:
    before = source.fragment_count
    source.fragments.clear()
    session.flush()
    for f in parsed.fragments:
        source.fragments.append(
            SourceFragment(seq=f.seq, speaker=f.speaker, start_ms=f.start_ms, end_ms=f.end_ms, text=f.text)
        )
    keep = {k: v for k, v in source.meta.items() if k in ("origin_ref", "extra_people", "extra_terms", "confluence")}
    source.meta = {**parsed.meta, "format": parsed.format, **keep}
    source.fragment_count = len(parsed.fragments)
    if parsed.format in TRANSCRIPT_FORMATS:
        source.kind = SourceKind.transcript
    session.flush()
    audit.record(
        session,
        workspace_id=source.workspace_id,
        actor=actor,
        action="source.reparsed",
        entity_type="source",
        entity_id=source.id,
        summary=f"Ponownie podzielono źródło „{source.title}” na fragmenty ({before} → {len(parsed.fragments)})",
        data={"project_id": str(source.project_id), "format": parsed.format},
    )
    return source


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
        if example_path(name).is_file()
    ]


def load_example(session: Session, project: Project, *, actor: User, name: str, process_id: uuid.UUID | None) -> Source:
    if name not in EXAMPLES or not example_path(name).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie ma takiego przykładowego transkryptu.")
    data = example_path(name).read_bytes()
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


def page_markdown(title: str, body_html: str | None) -> str:
    """Strona Confluence jako tekst ze strukturą (skrypt, ADR-15): tytuł, nagłówki „##”, listy „- ”, akapity."""
    from app.services.content import sanitize_html
    from app.services.integrations import html_to_structured_text

    lines = [f"# {title}", ""]
    for line in html_to_structured_text(sanitize_html(body_html or "")).splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("## "):
            lines += ["", line, ""]
        elif line.startswith("• "):
            lines.append("- " + line[2:])
        else:
            lines += [line, ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def create_from_confluence(
    session: Session, project: Project, *, actor: User, page_id: str, process_id: uuid.UUID | None
) -> Source:
    """Strona Confluence jako źródło typu „dokument” (I-5, Z14-8): dalej ta sama ekstrakcja, maskowanie i propozycje
    co dla transkryptu. W metadanych odnośnik do strony i jej wersja — nowa wersja strony to nowe źródło."""
    from app.integrations.registry import get_adapter
    from app.models import IntegrationSystem
    from app.services.integrations import remote

    adapter = remote(get_adapter, session, IntegrationSystem.confluence, project)
    space = (project.integration_settings or {}).get("confluence_space") or project.key
    item = remote(adapter.get_item, space, page_id)
    text = page_markdown(item.title, item.body_html)
    source = create_source(
        session,
        project,
        actor=actor,
        data=text.encode("utf-8"),
        filename=f"confluence-{item.external_id}.md",
        title=item.title,
        kind=SourceKind.document,
        process_id=process_id,
        origin_ref=f"confluence:{item.external_id}",
        extra_meta={
            "confluence": {
                "page_id": item.external_id,
                "revision": item.revision,
                "url": item.url,
                "space": item.fields.get("space"),
                "simulated": adapter.simulated,
            }
        },
    )
    return source


def masker_for(source: Source) -> Masker:
    return Masker(people=people_to_mask(source.meta), terms=terms_to_mask(source.meta))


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
