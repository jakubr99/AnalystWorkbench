"""Graf powiązań i wykrywanie powtórzeń — w pełni deterministyczne (ADR-15), bez modelu AI."""

import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Artifact, ArtifactStatus, ArtifactType, ArtifactVersion, Relation

# ---------------------------------------------------------------- graf


def _artifacts(session: Session, ids: set[uuid.UUID]) -> list[Artifact]:
    if not ids:
        return []
    return list(session.scalars(select(Artifact).where(Artifact.id.in_(ids)).order_by(Artifact.key)))


def neighborhood(session: Session, root: Artifact, *, depth: int) -> tuple[list[Artifact], list[Relation]]:
    """Otoczenie artefaktu: powiązania w obie strony do `depth` kroków."""
    seen = {root.id}
    frontier = {root.id}
    edges: dict[uuid.UUID, Relation] = {}
    for _ in range(depth):
        if not frontier:
            break
        rels = session.scalars(
            select(Relation).where(or_(Relation.source_id.in_(frontier), Relation.target_id.in_(frontier)))
        ).all()
        nxt: set[uuid.UUID] = set()
        for r in rels:
            edges[r.id] = r
            for end in (r.source_id, r.target_id):
                if end not in seen:
                    nxt.add(end)
        seen |= nxt
        frontier = nxt
    # krawędzie tylko między pokazanymi węzłami
    rels = [r for r in edges.values() if r.source_id in seen and r.target_id in seen]
    return _artifacts(session, seen), rels


def project_graph(session: Session, project_id: uuid.UUID) -> tuple[list[Artifact], list[Relation]]:
    """Cały projekt: jego artefakty oraz elementy przestrzeni, z których korzysta."""
    own = set(session.scalars(select(Artifact.id).where(Artifact.project_id == project_id)))
    rels = list(session.scalars(select(Relation).where(or_(Relation.source_id.in_(own), Relation.target_id.in_(own)))))
    ids = own | {r.source_id for r in rels} | {r.target_id for r in rels}
    return _artifacts(session, ids), rels


# ---------------------------------------------------------------- powtórzenia

_STOPWORDS_TEXT = (
    "jest są być będzie oraz albo lub dla przez przy jako które który która tego tym ten ta to się "
    "nie tak gdy jeśli aby żeby może mogą musi muszą zgodnie według wraz także"
)
STOPWORDS = frozenset(_STOPWORDS_TEXT.split())
_REF = re.compile(r"\((?:reguła\s+)?[A-Z]+-[A-Z0-9-]+\)")
_NUM_GROUPS = re.compile(r"(?<=\d)[\s\xa0](?=\d{3}\b)")
_WORD = re.compile(r"[0-9]+(?:[.,][0-9]+)?|[^\W\d_]+", re.UNICODE)

MIN_SHARED = 3  # co najmniej tyle wspólnych słów (bez liczb)
MIN_OVERLAP = 0.75  # wspólne słowa / słowa krótszego zdania


@dataclass
class _Line:
    story: Artifact
    index: int
    text: str
    words: frozenset[str]
    numbers: tuple[str, ...]


def _analyze(text_: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """Słowa sprowadzone do 4-literowego rdzenia (proste dopasowanie odmiany) i liczby."""
    t = _NUM_GROUPS.sub("", _REF.sub("", text_)).lower()
    words, numbers = set(), []
    for tok in _WORD.findall(t):
        if tok[0].isdigit():
            numbers.append(tok.replace(",", "."))
        elif len(tok) >= 3 and tok not in STOPWORDS:
            words.add(tok[:4])
    return frozenset(words), tuple(sorted(set(numbers)))


def _similar(a: frozenset[str], b: frozenset[str]) -> bool:
    shared = len(a & b)
    return shared >= MIN_SHARED and shared / min(len(a), len(b)) >= MIN_OVERLAP


@dataclass
class Occurrence:
    story: Artifact
    index: int
    text: str


@dataclass
class ReuseCandidate:
    kind: str  # "repeated" — ta sama treść w kilku storkach; "library_match" — treść podobna do elementu biblioteki
    text: str
    occurrences: list[Occurrence]
    library: Artifact | None = None
    linked: bool = False  # storki są już powiązane z elementem biblioteki
    value_conflict: list[str] = field(default_factory=list)  # różne wartości liczbowe w podobnych zdaniach


def reuse_candidates(session: Session, project_id: uuid.UUID, workspace_id: uuid.UUID) -> list[ReuseCandidate]:
    """Kandydaci do biblioteki: powtarzające się kryteria akceptacji i treści podobne do istniejących elementów."""
    closed = [ArtifactStatus.cancelled, ArtifactStatus.archived]
    rows = session.execute(
        select(Artifact, ArtifactVersion)
        .join(
            ArtifactVersion,
            (ArtifactVersion.artifact_id == Artifact.id) & (ArtifactVersion.version == Artifact.current_version),
        )
        .where(Artifact.workspace_id == workspace_id, Artifact.status.not_in(closed))
        .where(or_(Artifact.project_id == project_id, Artifact.project_id.is_(None)))
        .order_by(Artifact.key)
    ).all()

    lines: list[_Line] = []
    library: list[tuple[Artifact, frozenset[str], tuple[str, ...], str]] = []
    for art, ver in rows:
        if art.type == ArtifactType.story:
            if art.project_id != project_id:
                continue
            for i, crit in enumerate((ver.attributes or {}).get("acceptance_criteria") or []):
                words, nums = _analyze(str(crit))
                if len(words) >= MIN_SHARED:
                    lines.append(_Line(art, i, str(crit), words, nums))
        elif art.type in (ArtifactType.rule, ArtifactType.nfr):
            text_ = art.title if not ver.body else f"{art.title} {ver.body}"
            words, nums = _analyze(text_)
            if len(words) >= MIN_SHARED:
                library.append((art, words, nums, art.title))

    linked_pairs = set(session.execute(select(Relation.source_id, Relation.target_id)).all())
    out: list[ReuseCandidate] = []

    # 1) treść podobna do elementu biblioteki
    matched: set[int] = set()
    for li, line in enumerate(lines):
        for art, words, nums, _title in library:
            if not _similar(line.words, words):
                continue
            matched.add(li)
            linked = (line.story.id, art.id) in linked_pairs
            conflict = sorted(set(line.numbers) ^ set(nums)) if line.numbers and nums and line.numbers != nums else []
            if linked and not conflict:
                continue  # storka korzysta z elementu i wartości się zgadzają — nic do zrobienia
            out.append(
                ReuseCandidate(
                    kind="library_match",
                    text=line.text,
                    occurrences=[Occurrence(line.story, line.index, line.text)],
                    library=art,
                    linked=linked,
                    value_conflict=conflict,
                )
            )

    # 2) ta sama treść w kilku storkach (łączenie w grupy)
    parent = list(range(len(lines)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            if lines[i].story.id != lines[j].story.id and _similar(lines[i].words, lines[j].words):
                parent[find(j)] = find(i)
    groups: dict[int, list[int]] = {}
    for i in range(len(lines)):
        groups.setdefault(find(i), []).append(i)
    for members in groups.values():
        stories = {lines[i].story.id for i in members}
        if len(stories) < 2 or all(i in matched for i in members):
            continue
        items = [lines[i] for i in members]
        nums = {ln.numbers for ln in items if ln.numbers}
        out.append(
            ReuseCandidate(
                kind="repeated",
                text=max((ln.text for ln in items), key=len),
                occurrences=[Occurrence(ln.story, ln.index, ln.text) for ln in items],
                value_conflict=sorted({n for t in nums for n in t}) if len(nums) > 1 else [],
            )
        )

    out.sort(key=lambda c: (c.kind != "repeated", -len(c.occurrences), c.occurrences[0].story.key))
    return out
