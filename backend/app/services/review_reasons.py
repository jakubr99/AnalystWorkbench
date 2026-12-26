"""Powód „Do aktualizacji” w jednym wierszu (usprawnienie z przeklikania 0.19.1) — sam skrypt, bez modelu.

Dla storki oznaczonej do aktualizacji: które elementy, od których zależy, zmieniły się od powiązania (relacja
`suspect`) i co w nich zmieniono, np. „R-03: 60 → 72 miesiące”. Elementy projektów bez dostępu — bez klucza (ADR-32).
"""

import difflib
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Artifact, ArtifactVersion, Project, Relation, RelationStatus, User
from app.services.access import Visibility
from app.services.story_assist import to_text


def _words(v: ArtifactVersion | None) -> list[str]:
    if v is None:
        return []
    criteria = (v.attributes or {}).get("acceptance_criteria") or []
    return " ".join([v.title, to_text(v.body), *[str(c) for c in criteria]]).split()


def _short(words: list[str], limit: int = 8) -> str:
    return " ".join(words[:limit]) + (" …" if len(words) > limit else "")


def change_summary(before: list[str], after: list[str]) -> str | None:
    """Pierwsza różnica słów „było → jest” (z jednym słowem kontekstu po zmianie) i liczba pozostałych."""
    ops = [op for op in difflib.SequenceMatcher(a=before, b=after, autojunk=False).get_opcodes() if op[0] != "equal"]
    if not ops:
        return None
    tag, i1, i2, j1, j2 = ops[0]
    tail = after[j2 : j2 + 1] if j2 < len(after) else []
    old, new = before[i1:i2], after[j1:j2]
    if tag == "insert":
        text = f"dodano „{_short(new + tail)}”"
    elif tag == "delete":
        text = f"usunięto „{_short(old)}”"
    else:
        text = f"{_short(old)} → {_short(new + tail)}"
    more = len(ops) - 1
    return text + (
        f" (i {more} {'inna zmiana' if more == 1 else 'inne zmiany' if more < 5 else 'innych zmian'})" if more else ""
    )


def reasons(session: Session, user: User, artifacts: list[Artifact]) -> list[dict]:
    ids = [a.id for a in artifacts if a.review_required]
    if not ids:
        return []
    rels = list(
        session.scalars(select(Relation).where(Relation.source_id.in_(ids), Relation.status == RelationStatus.suspect))
    )
    targets = {a.id: a for a in session.scalars(select(Artifact).where(Artifact.id.in_({r.target_id for r in rels})))}
    wanted = {(r.target_id, r.target_version_at_link) for r in rels} | {
        (t.id, t.current_version) for t in targets.values()
    }
    versions: dict[tuple[uuid.UUID, int], ArtifactVersion] = {
        (v.artifact_id, v.version): v
        for v in session.scalars(select(ArtifactVersion).where(ArtifactVersion.artifact_id.in_({t for t, _ in wanted})))
        if (v.artifact_id, v.version) in wanted
    }
    seen = Visibility(session, user)
    out = []
    for r in rels:
        t = targets.get(r.target_id)
        if t is None:
            continue
        visible = seen.can_see(t)
        project_key = None if visible else session.scalar(select(Project.key).where(Project.id == t.project_id))
        out.append(
            {
                "artifact_id": r.source_id,
                "target_id": t.id if visible else None,
                "target_key": t.key if visible else None,
                "target_type": t.type,
                "target_project_key": project_key,
                "from_version": r.target_version_at_link,
                "to_version": t.current_version,
                "change": change_summary(
                    _words(versions.get((t.id, r.target_version_at_link))),
                    _words(versions.get((t.id, t.current_version))),
                )
                if visible
                else None,
            }
        )
    return out
