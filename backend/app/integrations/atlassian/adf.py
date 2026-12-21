"""Atlassian Document Format (ADF) ↔ tekst AWB — konwersja skryptem w obie strony (ADR-15, ADR-31).

Jira REST v3 przyjmuje i zwraca opis zgłoszenia jako ADF (JSON). AWB wysyła opis storki jako tekst (akapity) i
kryteria akceptacji jako sekcję „Kryteria akceptacji” (nagłówek + lista punktowana, Z14-12); przy odczycie skrypt
wydziela tę sekcję z powrotem na listę kryteriów. Konwersja jest deterministyczna: tekst → ADF → tekst daje ten sam
tekst (po normalizacji odstępów), więc odcisk treści po wysyłce zgadza się z odciskiem w AWB.
"""

import re
from typing import Any

AC_HEADING = "Kryteria akceptacji"
# Nagłówki sekcji kryteriów rozpoznawane przy odczycie (wielkość liter i dwukropek bez znaczenia).
AC_HEADINGS = {"kryteria akceptacji", "acceptance criteria", "ac"}
_LIST_TYPES = {"bulletList", "orderedList", "taskList"}


# ---------------------------------------------------------------- tekst → ADF


def _text_nodes(value: str) -> list[dict[str, Any]]:
    return [{"type": "text", "text": value}] if value else []


def paragraph(value: str) -> dict[str, Any]:
    return {"type": "paragraph", "content": _text_nodes(value)}


def text_to_adf(description: str | None, criteria: list[str] | None = None) -> dict[str, Any]:
    """Opis (każda niepusta linia = akapit) i opcjonalnie sekcja „Kryteria akceptacji” jako lista punktowana."""
    content: list[dict[str, Any]] = [
        paragraph(line.strip()) for line in (description or "").splitlines() if line.strip()
    ]
    items = [c.strip() for c in criteria or [] if c and c.strip()]
    if items:
        content.append(
            {"type": "heading", "attrs": {"level": 3}, "content": _text_nodes(AC_HEADING)},
        )
        content.append(
            {"type": "bulletList", "content": [{"type": "listItem", "content": [paragraph(c)]} for c in items]}
        )
    return {"type": "doc", "version": 1, "content": content}


def list_to_adf(items: list[str]) -> dict[str, Any]:
    """Własne pole kryteriów (`AWB_JIRA_AC_FIELD`) typu „tekst wielowierszowy” — sama lista punktowana."""
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {"type": "bulletList", "content": [{"type": "listItem", "content": [paragraph(c.strip())]} for c in items]}
        ]
        if items
        else [],
    }


# ---------------------------------------------------------------- ADF → tekst


def _inline_text(node: dict[str, Any]) -> str:
    kind = node.get("type")
    attrs = node.get("attrs") or {}
    if kind == "text":
        return node.get("text") or ""
    if kind == "hardBreak":
        return "\n"
    if kind in ("mention", "status"):
        return str(attrs.get("text") or "")
    if kind == "emoji":
        return str(attrs.get("text") or attrs.get("shortName") or "")
    if kind in ("inlineCard", "blockCard", "embedCard"):
        return str(attrs.get("url") or "")
    if kind == "date":
        return str(attrs.get("timestamp") or "")
    return "".join(_inline_text(c) for c in node.get("content") or [])


def _block_lines(node: dict[str, Any]) -> list[str]:
    kind = node.get("type")
    children = node.get("content") or []
    if kind in ("paragraph", "heading", "codeBlock"):
        return _inline_text(node).split("\n")
    if kind == "rule":
        return []
    if kind in ("listItem", "taskItem"):
        lines: list[str] = []
        inline: list[str] = []
        for child in children:
            if child.get("type") in _LIST_TYPES:
                lines.append(" ".join(inline).strip())
                inline = []
                lines += _block_lines(child)
            elif child.get("type") in ("text", "hardBreak", "mention", "emoji", "inlineCard", "status", "date"):
                inline.append(_inline_text(child))
            else:
                inline.append(" ".join(x for x in _block_lines(child) if x.strip()))
        if inline:
            lines.append(" ".join(inline).strip())
        return lines
    if kind == "tableRow":
        return [" ".join(" ".join(_block_lines(cell)).strip() for cell in children)]
    lines = []
    for child in children:
        lines += _block_lines(child)
    return lines


def adf_to_text(doc: Any) -> str:
    """Tekst opisu: każdy akapit, nagłówek i punkt listy w osobnej linii (puste linie pomijamy)."""
    if not doc:
        return ""
    if isinstance(doc, str):  # pole tekstowe bez ADF (np. starsze pole własne)
        return doc.strip()
    lines = _block_lines(doc)
    return "\n".join(re.sub(r"[ \t\u00a0]+", " ", line).strip() for line in lines if line and line.strip())


def adf_list_items(doc: Any) -> list[str]:
    """Punkty wszystkich list dokumentu (własne pole kryteriów); bez list — niepuste linie tekstu."""
    if not doc:
        return []
    if isinstance(doc, str):
        return [line.strip(" -•*\t") for line in doc.splitlines() if line.strip(" -•*\t")]
    items: list[str] = []
    for block in doc.get("content") or []:
        if block.get("type") in _LIST_TYPES:
            items += [x for x in _block_lines(block) if x.strip()]
    return items or [line for line in adf_to_text(doc).splitlines() if line.strip()]


def _is_ac_heading(block: dict[str, Any]) -> bool:
    if block.get("type") not in ("heading", "paragraph"):
        return False
    text = _inline_text(block).strip().rstrip(":").strip().lower()
    return text in AC_HEADINGS


def split_criteria(doc: Any) -> tuple[str, list[str]]:
    """Opis bez sekcji „Kryteria akceptacji” i lista kryteriów z tej sekcji (listy bezpośrednio pod nagłówkiem)."""
    if not doc or isinstance(doc, str):
        return adf_to_text(doc), []
    rest: list[dict[str, Any]] = []
    criteria: list[str] = []
    blocks = list(doc.get("content") or [])
    i = 0
    while i < len(blocks):
        block = blocks[i]
        if _is_ac_heading(block) and i + 1 < len(blocks) and blocks[i + 1].get("type") in _LIST_TYPES:
            i += 1
            while i < len(blocks) and blocks[i].get("type") in _LIST_TYPES:
                criteria += [x for x in _block_lines(blocks[i]) if x.strip()]
                i += 1
            continue
        rest.append(block)
        i += 1
    return adf_to_text({"type": "doc", "content": rest}), [re.sub(r"\s+", " ", c).strip() for c in criteria]
