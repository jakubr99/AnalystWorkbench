"""Odczyt transkryptów spotkań (WebVTT, SRT, eksport TXT z Teams) do listy wypowiedzi — skrypt, bez AI (ADR-15).

Wspólny format wyniku przyda się skillowi „transkrypt → storki i pytania” (iteracja 7): wypowiedź ma znacznik czasu
i mówcę, więc propozycje mogą wskazywać fragment źródła.
"""

import re
from dataclasses import dataclass

_TIME = r"(\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
_CUE = re.compile(rf"^({_TIME})\s+-->\s+({_TIME})")
_VOICE = re.compile(r"^<v\s+([^>]+)>(.*?)(?:</v>)?$")
_SRT_SPEAKER = re.compile(r"^([^:]{2,60}):\s+(.+)$")
_TEAMS_HEADER = re.compile(r"^(.{2,80}?)\s{2,}(\d{1,2}:\d{2}(?::\d{2})?)\s*$")


@dataclass
class Segment:
    start: str
    speaker: str | None
    text: str


def detect_format(filename: str, content: str) -> str:
    name = filename.lower()
    if name.endswith(".vtt") or content.lstrip().startswith("WEBVTT"):
        return "vtt"
    if name.endswith(".srt"):
        return "srt"
    return "txt"


def _clock(value: str) -> str:
    """00:01:02.500 / 00:01:02,500 / 1:02 → 00:01:02."""
    value = re.split(r"[.,]", value)[0]
    parts = [int(p) for p in value.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    h, m, s = parts
    return f"{h:02d}:{m:02d}:{s:02d}"


def _cues(content: str) -> list[tuple[str, list[str]]]:
    cues: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for raw in content.splitlines():
        line = raw.strip()
        match = _CUE.match(line)
        if match:
            current = (_clock(match.group(1)), [])
            cues.append(current)
        elif not line:
            current = None
        elif current is not None:
            current[1].append(line)
    return cues


def parse(filename: str, content: str) -> list[Segment]:
    fmt = detect_format(filename, content)
    segments: list[Segment] = []
    if fmt in ("vtt", "srt"):
        for start, lines in _cues(content):
            speaker, texts = None, []
            for line in lines:
                voice = _VOICE.match(line) if fmt == "vtt" else None
                named = _SRT_SPEAKER.match(line) if fmt == "srt" and not texts else None
                if voice:
                    speaker, line = voice.group(1).strip(), voice.group(2)
                elif named:
                    speaker, line = named.group(1).strip(), named.group(2)
                texts.append(re.sub(r"</?v[^>]*>", "", line).strip())
            text = " ".join(t for t in texts if t)
            if text:
                segments.append(Segment(start, speaker, text))
        return segments
    # Eksport TXT z Teams: „Mówca   m:ss”, a w kolejnych wierszach wypowiedź.
    current: Segment | None = None
    for raw in content.splitlines():
        line = raw.strip()
        header = _TEAMS_HEADER.match(raw.rstrip())
        if header:
            current = Segment(_clock(header.group(2)), header.group(1).strip(), "")
            segments.append(current)
        elif line and current is not None:
            current.text = f"{current.text} {line}".strip()
        elif not line:
            current = None
    return [s for s in segments if s.text]
