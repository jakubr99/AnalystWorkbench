"""Parsowanie źródeł na fragmenty (mówca, czas, tekst) — skrypt, bez AI (ADR-15).

Obsługiwane: WebVTT (`<v Mówca>`), SRT („Mówca: tekst”), eksport TXT z Teams („Mówca   m:ss”, tekst w kolejnym
wierszu), tekst z wierszami „Mówca: tekst”, zwykły tekst i Markdown (akapity). Nagłówek pliku (tytuł, data,
„Uczestnicy: …”) trafia do metadanych — lista uczestników zasila maskowanie danych osobowych.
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
_PARTICIPANTS = re.compile(r"^(?:Uczestnicy|Obecni|Participants)\s*:\s*(.+)$", re.IGNORECASE)
_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
_MAX_FRAGMENT = 4000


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


def detect_format(filename: str | None, content: str) -> str:
    name = (filename or "").lower()
    if name.endswith(".vtt") or content.lstrip().startswith("WEBVTT"):
        return "vtt"
    if name.endswith(".srt") or re.search(r"^\d+\s*\n" + _TIME + r"\s+-->", content, re.MULTILINE):
        return "srt"
    lines = [ln.rstrip() for ln in content.splitlines() if ln.strip()]
    if sum(1 for ln in lines if _TEAMS_HEADER.match(ln)) >= 2:
        return "teams"
    if lines and sum(1 for ln in lines if _SPEAKER_LINE.match(ln.strip())) >= max(2, len(lines) // 3):
        return "speaker_lines"
    return "paragraphs"


def _header_meta(lines: list[str]) -> dict:
    meta: dict = {}
    for line in lines:
        line = line.strip()
        if m := _PARTICIPANTS.match(line):
            names = [p.strip() for p in re.split(r",|;", re.sub(r"\([^)]*\)", "", m.group(1)))]
            meta["participants"] = [n for n in names if n]
        if "date" not in meta and (d := _DATE.search(line)):
            meta["date"] = d.group(1)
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
    fmt = detect_format(filename, content)
    header: list[str] = []
    if fmt in ("vtt", "srt"):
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
    return Parsed(fmt, fragments, meta)
