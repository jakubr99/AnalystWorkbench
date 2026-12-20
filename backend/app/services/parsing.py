"""Parsowanie źródeł na fragmenty (mówca, czas, tekst) — skrypt, bez AI (ADR-15).

Obsługiwane: WebVTT (`<v Mówca>`), SRT („Mówca: tekst”), eksport TXT z Teams („Mówca   m:ss”, tekst w kolejnym
wierszu), wiersze z czasem „[10:00:04] Mówca (rola): tekst” (także Markdown z Worda/pandoc:
`**\\[10:00:04\\] Mówca:** tekst`, wypowiedzi łamane na wiele wierszy, sekcje czatu i notatek), tekst
z wierszami „Mówca: tekst”, zwykły tekst i Markdown (akapity). Nagłówek pliku (tytuł, data, „Uczestnicy: …”,
„Organizator: …”) trafia do metadanych — uczestnicy i mówcy zasilają maskowanie danych osobowych.
"""

import re
from dataclasses import dataclass, field

SUPPORTED_EXTENSIONS = (".vtt", ".srt", ".txt", ".md")
SUPPORTED_LABEL = "VTT, SRT, TXT, MD"

_TIME = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
_CUE = re.compile(rf"^({_TIME})\s+-->\s+({_TIME})")
_VOICE = re.compile(r"^<v\s+([^>]+)>(.*?)(?:</v>)?$")
_SPEAKER_LINE = re.compile(r"^([A-ZĄĆĘŁŃÓŚŹŻ][^:\n]{1,58}):\s+(.+)$")
_TEAMS_HEADER = re.compile(r"^(.{2,80}?)\s{2,}(\d{1,2}:\d{2}(?::\d{2})?)\s*$")
_PARTICIPANTS = re.compile(
    r"^(?:Uczestnicy|Obecni|Participants|Organizator|Organizatorka|Prowadzący|Prowadząca|Organizer)\s*:\s*(.+)$",
    re.IGNORECASE,
)
_PARTICIPANTS_HEADING = re.compile(
    r"^(?:Uczestnicy|Obecni|Participants)\s*:\s*$",
    re.IGNORECASE,
)
# „[10:00:04] Imię Nazwisko (rola): tekst” — po zdjęciu znaczników Markdown.
_TS_SPEAKER = re.compile(rf"^\[?({_TIME})\]?\s+([^:\[\]]{{1,80}}?)\s*:\s*(.*)$")
_ROLE = re.compile(r"^(.*?)\s*\(([^)]{1,60})\)\s*$")
_HEADER_KEY = re.compile(r"^[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż ]{2,30}:")
_HEADING = re.compile(r"^#{1,6}\s+(.*)$")
_RULE = re.compile(r"^(?:-{3,}|\*{3,}|_{3,})$")
_BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
_MD_ESCAPE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|\"'<>~])")
_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
_MAX_FRAGMENT = 4000
# Formaty rozpoznawane wypowiedziami (mówca i zwykle czas) — pozostałe to tekst dzielony na akapity.
TRANSCRIPT_FORMATS = ("vtt", "srt", "teams", "timestamped", "speaker_lines")
FORMAT_LABEL_PL = {
    "vtt": "Napisy WebVTT",
    "srt": "Napisy SRT",
    "teams": "Eksport transkryptu z Teams",
    "timestamped": "Wypowiedzi z czasem („[10:00:04] Osoba: tekst”)",
    "speaker_lines": "Wypowiedzi „Osoba: tekst”",
    "paragraphs": "Zwykły tekst (akapity)",
}


@dataclass
class Fragment:
    seq: int
    text: str
    speaker: str | None = None
    start_ms: int | None = None
    end_ms: int | None = None


@dataclass
class Parsed:
    format: str  # vtt | srt | teams | speaker_lines | paragraphs
    fragments: list[Fragment]
    meta: dict = field(default_factory=dict)


class ParseError(ValueError):
    """Plik, którego nie da się podzielić na fragmenty — komunikat po polsku dla użytkownika."""


def to_ms(value: str) -> int:
    """00:01:02.500 / 00:01:02,500 / 1:02 → milisekundy."""
    parts_frac = re.split(r"[.,]", value)
    main = parts_frac[0]
    frac = parts_frac[1] if len(parts_frac) > 1 else "0"
    parts = [int(p) for p in main.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    h, m, s = parts
    return ((h * 60 + m) * 60 + s) * 1000 + int(frac.ljust(3, "0")[:3])


def clock(ms: int | None) -> str:
    if ms is None:
        return ""
    s = ms // 1000
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def unmarkdown(content: str) -> str:
    """Zdejmuje znaczniki Markdown, które psują rozpoznanie wypowiedzi: ucieczki pandoc (`\\[`), twarde łamania
    wiersza (`\\` na końcu), pogrubienie i kursywę (`**`, `__`). Treść słów zostaje bez zmian."""
    out = []
    for line in content.splitlines():
        line = re.sub(r"\\\s*$", "", line)
        line = _MD_ESCAPE.sub(r"\1", line)
        line = line.replace("**", "").replace("__", "")
        out.append(line)
    return "\n".join(out)


def detect_format(filename: str | None, content: str) -> str:
    name = (filename or "").lower()
    if name.endswith(".vtt") or content.lstrip().startswith("WEBVTT"):
        return "vtt"
    if name.endswith(".srt") or re.search(r"^\d+\s*\n" + _TIME + r"\s+-->", content, re.MULTILINE):
        return "srt"
    lines = [ln.rstrip() for ln in content.splitlines() if ln.strip()]
    if sum(1 for ln in lines if _TS_SPEAKER.match(ln.strip())) >= 2:
        return "timestamped"
    if sum(1 for ln in lines if _TEAMS_HEADER.match(ln)) >= 2:
        return "teams"
    if lines and sum(1 for ln in lines if _SPEAKER_LINE.match(ln.strip())) >= max(2, len(lines) // 3):
        return "speaker_lines"
    return "paragraphs"


_NAME_SEPARATOR = re.compile(r"\s+[—–-]\s+|\s*[:|]\s+")


def _participant_name(item: str) -> str:
    """Z pozycji listy uczestników („Marta Zielińska — Analityk biznesowy (BA), prowadzi spotkanie”) zostaje samo
    imię i nazwisko: bez roli po myślniku, nawiasów i dopisków po przecinku."""
    item = re.sub(r"\([^)]*\)", "", _BULLET.sub("", item.strip()))
    item = _NAME_SEPARATOR.split(item, maxsplit=1)[0]
    return item.split(",")[0].strip()


def _header_meta(lines: list[str]) -> dict:
    meta: dict = {}
    # Wpis „Klucz: wartość” bywa złamany na kilka wierszy (eksport z Worda) — sklejamy go przed rozpoznaniem.
    # Lista punktowana pod „Uczestnicy:” to osobne pozycje (każda: osoba — rola), a nie ciąg dalszy jednego wpisu.
    entries: list[str] = []
    participants_bullets: list[str] = []
    in_list = False
    for raw in lines:
        line = unmarkdown(raw).strip().lstrip("#").strip()
        if not line:
            continue
        if _PARTICIPANTS_HEADING.match(line):
            in_list = True
        elif in_list and _BULLET.match(line):
            participants_bullets.append(line)
        else:
            in_list = False  # wiersz spoza listy (np. nagłówek „Transkrypt”) kończy listę uczestników
            if entries and not _HEADER_KEY.match(line):
                entries[-1] = f"{entries[-1]} {line}"
            else:
                entries.append(line)
    known = meta.setdefault("participants", [])
    for line in entries:
        if m := _PARTICIPANTS.match(line):
            names = [_participant_name(p) for p in re.split(r",|;", re.sub(r"\([^)]*\)", "", m.group(1)))]
            known.extend(n for n in names if n and n not in known)
        if "date" not in meta and (d := _DATE.search(line)):
            meta["date"] = d.group(1)
    known.extend(n for n in (_participant_name(b) for b in participants_bullets) if n and n not in known)
    if not known:
        del meta["participants"]
    return meta


def _cues(content: str, fmt: str) -> list[Fragment]:
    out: list[Fragment] = []
    current: list | None = None
    for raw in content.splitlines():
        line = raw.strip()
        if m := _CUE.match(line):
            current = [to_ms(m.group(1)), to_ms(m.group(2)), []]
            out.append(current)  # type: ignore[arg-type]
        elif not line:
            current = None
        elif current is not None:
            current[2].append(line)
    fragments = []
    for start, end, lines in out:  # type: ignore[misc]
        speaker, texts = None, []
        for line in lines:
            voice = _VOICE.match(line) if fmt == "vtt" else None
            named = _SPEAKER_LINE.match(line) if fmt == "srt" and not texts else None
            if voice:
                speaker, line = voice.group(1).strip(), voice.group(2)
            elif named:
                speaker, line = named.group(1).strip(), named.group(2)
            texts.append(re.sub(r"</?v[^>]*>", "", line).strip())
        text = " ".join(t for t in texts if t)
        if text:
            fragments.append(Fragment(len(fragments) + 1, text, speaker, start, end))
    return fragments


def _teams(content: str) -> tuple[list[Fragment], list[str]]:
    fragments: list[Fragment] = []
    header: list[str] = []
    current: Fragment | None = None
    for raw in content.splitlines():
        line = raw.strip()
        if m := _TEAMS_HEADER.match(raw.rstrip()):
            current = Fragment(len(fragments) + 1, "", m.group(1).strip(), to_ms(m.group(2)))
            fragments.append(current)
        elif line and current is not None:
            current.text = f"{current.text} {line}".strip()
        elif line and not fragments:
            header.append(line)
        elif not line:
            current = None
    kept = [f for f in fragments if f.text]
    for i, f in enumerate(kept, 1):
        f.seq = i
    return kept, header


def _speaker_lines(content: str) -> tuple[list[Fragment], list[str]]:
    fragments: list[Fragment] = []
    header: list[str] = []
    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            continue
        if _PARTICIPANTS.match(line) and not fragments:
            header.append(line)
        elif m := _SPEAKER_LINE.match(line):
            fragments.append(Fragment(len(fragments) + 1, m.group(2).strip(), m.group(1).strip()))
        elif fragments:
            fragments[-1].text = f"{fragments[-1].text} {line}"
        else:
            header.append(line)
    return fragments, header


def _timestamped(content: str) -> tuple[list[Fragment], list[str], dict[str, str]]:
    """Wypowiedzi z czasem; wiersz bez czasu dokleja się do bieżącej wypowiedzi. Nagłówki sekcji (`## Czat`,
    `# Notatki`) i linie poziome kończą wypowiedź; tekst sekcji bez mówcy to osobny fragment z nazwą sekcji."""
    fragments: list[Fragment] = []
    header: list[str] = []
    roles: dict[str, str] = {}
    current: Fragment | None = None
    section: str | None = None
    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            if current is not None and current.speaker is None:
                current = None  # akapit sekcji kończy pusty wiersz; wypowiedź trwa do następnego mówcy
            continue
        if h := _HEADING.match(line):
            section, current = h.group(1).strip(), None
            if not fragments:
                header.append(line)
            continue
        if _RULE.match(line):
            current = None
            continue
        if m := _TS_SPEAKER.match(line):
            speaker, role = m.group(2).strip(), None
            if r := _ROLE.match(speaker):
                speaker, role = r.group(1).strip(), r.group(2).strip()
                roles.setdefault(speaker, role)
            prefix = "[czat] " if section and re.search(r"czat|chat", section, re.IGNORECASE) else ""
            current = Fragment(len(fragments) + 1, prefix + m.group(3).strip(), speaker, to_ms(m.group(1)))
            fragments.append(current)
        elif current is not None:
            sep = "\n" if _BULLET.match(line) else " "
            current.text = f"{current.text}{sep}{line}".strip()
        elif not fragments:
            header.append(line)
        else:
            current = Fragment(len(fragments) + 1, (f"[{section}] " if section else "") + line)
            fragments.append(current)
    kept = [f for f in fragments if f.text.strip()]
    for i, f in enumerate(kept, 1):
        f.seq = i
    return kept, header, roles


def _paragraphs(content: str) -> list[Fragment]:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", content) if b.strip()]
    fragments = []
    for block in blocks:
        text = " ".join(ln.strip() for ln in block.splitlines())
        while text:
            fragments.append(Fragment(len(fragments) + 1, text[:_MAX_FRAGMENT]))
            text = text[_MAX_FRAGMENT:]
    return fragments


def parse(filename: str | None, content: str) -> Parsed:
    content = content.replace("\r\n", "\n").replace("﻿", "")
    if not content.strip():
        raise ParseError("Plik jest pusty — nie ma czego podzielić na fragmenty.")
    if re.search(r"\*\*|\\\[|\\$", content, re.MULTILINE) and not content.lstrip().startswith("WEBVTT"):
        plain = unmarkdown(content)
        if detect_format(None, plain) == "timestamped":
            content = plain
    fmt = detect_format(filename, content)
    header: list[str] = []
    roles: dict[str, str] = {}
    if fmt == "timestamped":
        fragments, header, roles = _timestamped(content)
        # Metryczka (data, temat, uczestnicy) przydaje się modelowi — pierwszy fragment bez mówcy.
        head_text = "\n".join(ln.lstrip("#").strip() for ln in header if ln.strip())
        if head_text and fragments:
            fragments.insert(0, Fragment(0, head_text))
            for i, f in enumerate(fragments, 1):
                f.seq = i
    elif fmt in ("vtt", "srt"):
        fragments = _cues(content, fmt)
        head = content.split("-->", 1)[0].splitlines()[:-1]
        header = [ln for ln in head if ln.strip() and ln.strip() != "WEBVTT"]
    elif fmt == "teams":
        fragments, header = _teams(content)
    elif fmt == "speaker_lines":
        fragments, header = _speaker_lines(content)
    else:
        fragments = _paragraphs(content)
    if not fragments:
        raise ParseError(
            "Nie udało się odczytać wypowiedzi ani akapitów z pliku. Sprawdź, czy to transkrypt lub tekst "
            f"w obsługiwanym formacie ({SUPPORTED_LABEL})."
        )
    meta = _header_meta(header)
    speakers = sorted({f.speaker for f in fragments if f.speaker})
    if speakers:
        meta["speakers"] = speakers
    if roles:
        meta["roles"] = roles
    return Parsed(fmt, fragments, meta)
