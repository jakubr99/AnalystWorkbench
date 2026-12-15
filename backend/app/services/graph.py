"""Graf powiązań i wykrywanie powtórzeń — w pełni deterministyczne (ADR-15), bez modelu AI."""

import hashlib
import json
import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models import (
    Artifact,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Project,
    Relation,
    RelationType,
    ReuseDismissal,
)
from app.services.artifacts import LINK_FOR_TYPE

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
    """Cały projekt: jego artefakty oraz wszystkie elementy przestrzeni (także bez powiązań, jak w bibliotece)."""
    workspace_id = session.scalar(select(Project.workspace_id).where(Project.id == project_id))
    own = set(
        session.scalars(
            select(Artifact.id).where(
                or_(
                    Artifact.project_id == project_id,
                    and_(Artifact.workspace_id == workspace_id, Artifact.project_id.is_(None)),
                )
            )
        )
    )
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
_PAREN = re.compile(r"\([^)]*\)")
# Elementy biblioteki rozpoznawane po nazwie w treści storki (komponenty, pojęcia, obiekty danych).
NAMED_TYPES = (ArtifactType.component, ArtifactType.term, ArtifactType.data_object)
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
    # "repeated" — ta sama treść w kilku storkach; "library_match" — treść podobna do reguły / NFR;
    # "missing_link" — storka wymienia element biblioteki z nazwy, ale nie jest z nim powiązana
    kind: str
    text: str
    occurrences: list[Occurrence]
    library: Artifact | None = None
    linked: bool = False  # storki są już powiązane z elementem biblioteki
    value_conflict: list[str] = field(default_factory=list)  # różne wartości liczbowe w podobnych zdaniach
    suggested_relation: RelationType | None = None  # jakim powiązaniem dołączyć storkę do elementu

    @property
    def fingerprint(self) -> str:
        """Odcisk sugestii: rodzaj, element biblioteki, storki i słowa kluczowe ich zdań (bez kolejności)."""
        occ = sorted([str(o.story.id), sorted(_analyze(o.text)[0])] for o in self.occurrences)
        raw = json.dumps([self.kind, str(self.library.id) if self.library else "", occ], ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()


def _name_stems(title: str) -> frozenset[str]:
    """Rdzenie słów nazwy elementu (bez dopisków w nawiasach), dłuższe niż przy porównaniu zdań — nazwa musi paść
    w treści: „System centralny (core banking)” → {syst, centra}; „Kredytobiorca” nie pasuje do „kredytu”."""
    t = _PAREN.sub(" ", title).lower()
    return frozenset(
        tok[: max(4, len(tok) - 3)] for tok in _WORD.findall(t) if not tok[0].isdigit() and len(tok) >= 3
        and tok not in STOPWORDS
    )  # fmt: skip


def _tokens(text_: str) -> list[str]:
    return [tok for tok in _WORD.findall(_REF.sub("", text_).lower()) if not tok[0].isdigit()]


def _mentions(stems: frozenset[str], text_: str) -> bool:
    tokens = _tokens(text_)
    return all(any(tok.startswith(st) for tok in tokens) for st in stems)


def reuse_candidates(
    session: Session, project_id: uuid.UUID, workspace_id: uuid.UUID, user_id: uuid.UUID | None = None
) -> list[ReuseCandidate]:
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
    all_lines: list[_Line] = []
    library: list[tuple[Artifact, frozenset[str], tuple[str, ...], str]] = []
    named: list[tuple[Artifact, frozenset[str]]] = []
    for art, ver in rows:
        if art.type == ArtifactType.story:
            if art.project_id != project_id:
                continue
            for i, crit in enumerate((ver.attributes or {}).get("acceptance_criteria") or []):
                words, nums = _analyze(str(crit))
                all_lines.append(_Line(art, i, str(crit), words, nums))
                if len(words) >= MIN_SHARED:
                    lines.append(_Line(art, i, str(crit), words, nums))
        elif art.type in NAMED_TYPES:
            stems = _name_stems(art.title)
            if stems:
                named.append((art, stems))
        elif art.type in (ArtifactType.rule, ArtifactType.nfr):
            text_ = art.title if not ver.body else f"{art.title} {ver.body}"
            words, nums = _analyze(text_)
            if len(words) >= MIN_SHARED:
                library.append((art, words, nums, art.title))

    linked_pairs = {
        pair
        for s, t in session.execute(select(Relation.source_id, Relation.target_id)).all()
        for pair in ((s, t), (t, s))
    }
    out: list[ReuseCandidate] = []

    # 0) storka wymienia element biblioteki z nazwy (np. „System centralny”), ale nie jest z nim powiązana
    for art, stems in named:
        by_story: dict[uuid.UUID, list[_Line]] = {}
        for line in all_lines:
            if (line.story.id, art.id) not in linked_pairs and _mentions(stems, line.text):
                by_story.setdefault(line.story.id, []).append(line)
        for found in by_story.values():
            out.append(
                ReuseCandidate(
                    kind="missing_link",
                    text=found[0].text,
                    occurrences=[Occurrence(ln.story, ln.index, ln.text) for ln in found],
                    library=art,
                    suggested_relation=LINK_FOR_TYPE.get(art.type, RelationType.depends_on),
                )
            )

    # 1) treść podobna do elementu biblioteki — jedna sugestia na parę storka–element, nawet gdy pasuje kilka
    # kryteriów tej storki (np. to samo zdanie wpisane dwa razy); osobne sugestie miałyby ten sam odcisk,
    # a interfejs pomylił je przy odrzucaniu (uwaga 47)
    matched: set[int] = set()
    by_pair: dict[tuple[uuid.UUID, uuid.UUID], ReuseCandidate] = {}
    for li, line in enumerate(lines):
        for art, words, nums, _title in library:
            if not _similar(line.words, words):
                continue
            matched.add(li)
            linked = (line.story.id, art.id) in linked_pairs
            conflict = sorted(set(line.numbers) ^ set(nums)) if line.numbers and nums and line.numbers != nums else []
            if linked and not conflict:
                continue  # storka korzysta z elementu i wartości się zgadzają — nic do zrobienia
            occurrence = Occurrence(line.story, line.index, line.text)
            found = by_pair.get((line.story.id, art.id))
            if found:
                found.occurrences.append(occurrence)
                found.value_conflict = sorted(set(found.value_conflict) | set(conflict))
                continue
            by_pair[(line.story.id, art.id)] = candidate = ReuseCandidate(
                kind="library_match",
                text=line.text,
                occurrences=[occurrence],
                library=art,
                linked=linked,
                value_conflict=conflict,
                suggested_relation=None if linked else LINK_FOR_TYPE.get(art.type, RelationType.depends_on),
            )
            out.append(candidate)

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

    # odrzucenia są osobiste: ukrywają sugestię tylko osobie, która ją odrzuciła (`user_id`; bez niego — czyjekolwiek)
    stmt = select(ReuseDismissal.fingerprint).where(ReuseDismissal.project_id == project_id)
    if user_id is not None:
        stmt = stmt.where(ReuseDismissal.dismissed_by == user_id)
    dismissed = set(session.scalars(stmt))
    # odcisk jest kluczem sugestii (odrzucenie, klucz na liście w interfejsie) — musi być unikalny
    unique: dict[str, ReuseCandidate] = {}
    for c in out:
        if c.fingerprint not in dismissed:
            unique.setdefault(c.fingerprint, c)
    out = list(unique.values())
    order = {"repeated": 0, "library_match": 1, "missing_link": 2}
    out.sort(
        key=lambda c: (
            order[c.kind],
            -len(c.occurrences),
            c.occurrences[0].story.key,
            c.library.key if c.library else "",
        )
    )
    return out
