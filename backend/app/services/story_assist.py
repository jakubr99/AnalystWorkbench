"""Asystent storki bez AI (iteracja 9, ADR-15): zgodność z szablonem, jakość i podpowiedzi z biblioteki.

Wszystko liczy skrypt. Ta sama funkcja `checklist` blokuje przekazanie storki do weryfikacji i zatwierdzenie
(`services/workflow.py`) i zasila panel podpowiedzi w kreatorze — analityk widzi na żywo dokładnie to, co później
sprawdzi przepływ pracy.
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
    RelationType,
    StoryQuestion,
    StoryTemplate,
)
from app.models import Relation as RelationModel
from app.services.artifacts import LINK_FOR_TYPE
from app.services.graph import NAMED_TYPES, _analyze, _mentions, _name_stems, _similar

MAX_CRITERIA = 8  # więcej kryteriów = sygnał „podziel storkę” (wzorzec z ba-story-quality)
MIN_SECTION_WORDS = 3

# Q02 z `skills/ba-story-quality/SKILL.md`: sformułowania niejednoznaczne (rdzeń → jak pokazać)
AMBIGUOUS = [
    (r"szybk\w*", "szybko"),
    (r"intuicyjn\w*", "intuicyjnie"),
    (r"łatw\w*", "łatwo"),
    (r"odpowiedni\w*", "odpowiednio"),
    (r"poprawni\w*", "poprawnie"),
    (r"itp\.?", "itp."),
    (r"i inne", "i inne"),
    (r"w miarę możliwości", "w miarę możliwości"),
    (r"optymaln\w*", "optymalnie"),
    (r"przyjazn\w*", "przyjazny"),
    (r"sprawn\w*", "sprawnie"),
]
_AMBIGUOUS = [(re.compile(rf"(?<!\w){p}(?!\w)", re.IGNORECASE), label) for p, label in AMBIGUOUS]
# Kryterium dotyczące czasu lub wydajności powinno mieć liczbę (np. „p95 ≤ 2 s”).
_MEASURE_WORDS = re.compile(r"(?<!\w)(czas\w*|wydajn\w*|natychmiast\w*|krótk\w*|długo\w*|szybk\w*)", re.IGNORECASE)
_NEGATIVE = re.compile(
    r"(?<!\w)(nie|brak\w*|błęd\w*|błąd|odrzuc\w*|odmow\w*|odmów\w*|negatywn\w*|niepoprawn\w*|nieprawidłow\w*|"
    r"przekrocz\w*|w przeciwnym|w pozostałych przypadkach|niedostępn\w*|niezgodn\w*)(?!\w)",
    re.IGNORECASE,
)
_STORY_FORM = re.compile(r"(?<!\w)jako(?!\w).+?(?<!\w)chc[ęe](?!\w).+?(?<!\w)(aby|żeby|by)(?!\w)", re.I | re.S)
PLACEHOLDER = re.compile(r"\{[^{}\n]{1,40}\}")
_KEY = re.compile(r"(?<![\w-])[A-Z][A-Z0-9]{0,9}(?:-[A-Z0-9]+)+(?![\w-])")
_BLOCK = re.compile(r"</(p|li|h[1-6]|tr|blockquote|pre)>|<br\s*/?>", re.IGNORECASE)
_HEADING = re.compile(r"<h[2-4][^>]*>(.*?)</h[2-4]>", re.IGNORECASE | re.S)
_TAG = re.compile(r"<[^>]+>")
_SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n+")
_WORDS = re.compile(r"[^\W_]+", re.UNICODE)


# ---------------------------------------------------------------- tekst


def to_text(body: str | None) -> str:
    """Treść HTML z edytora → zwykły tekst; nagłówki jako linie „## Nazwa”, akapity w osobnych liniach."""
    if not body:
        return ""
    t = _HEADING.sub(lambda m: "\n## " + _TAG.sub("", m.group(1)) + "\n", body)
    t = _BLOCK.sub("\n", t)
    t = html.unescape(_TAG.sub("", t))
    return "\n".join(line.strip() for line in t.splitlines() if line.strip())


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().strip(":#").strip()).lower()


def _words(text_: str) -> list[str]:
    return [w for w in _WORDS.findall(text_) if not w.startswith("#")]


def sections(text_: str, names: list[str]) -> dict[str, str | None]:
    """Treść sekcji o podanych nazwach: nagłówek z edytora (H2–H4) albo linia z samą nazwą (z dwukropkiem lub bez).
    None = brak nagłówka."""
    wanted = {_norm(n): n for n in names}
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in text_.splitlines():
        heading = line.startswith("## ")
        name = _norm(line[3:] if heading else line)
        if name in wanted:
            current = wanted[name]
            found.setdefault(current, [])
            continue
        if heading:
            current = None
            continue
        if current:
            found[current].append(line)
    return {n: (" ".join(found[n]) if n in found else None) for n in names}


# ---------------------------------------------------------------- lista kontrolna (wymuszana)


@dataclass
class CheckItem:
    code: str
    label: str  # pozycja listy kontrolnej („Forma „Jako… chcę… aby…””)
    ok: bool
    problem: str  # opis braku w zdaniu („brak formy …”)
    gate: str = "review"  # review — blokuje przekazanie do weryfikacji i zatwierdzenie; approval — tylko zatwierdzenie


def checklist(title: str, body: str | None, criteria: list[str], template: StoryTemplate | None) -> list[CheckItem]:
    """Wymagania szablonu (albo minimum dla storki bez szablonu): forma, kryteria, scenariusz negatywny, sekcje,
    pola do uzupełnienia, długość treści."""
    text_ = to_text(body)
    crit = [c.strip() for c in criteria if c and c.strip()]
    items: list[CheckItem] = []
    if template is None or template.require_story_form:
        items.append(
            CheckItem("story_form", "Forma „Jako… chcę… aby…”", bool(_STORY_FORM.search(text_)),
                      "brak formy „Jako… chcę… aby…” w treści")
        )  # fmt: skip
    need = max(template.min_criteria if template else 1, 1)
    items.append(
        CheckItem(
            "criteria",
            f"Kryteria akceptacji (co najmniej {need})",
            len(crit) >= need,
            "brak kryteriów akceptacji"
            if not crit
            else f"za mało kryteriów akceptacji ({len(crit)} z wymaganych {need})",
        )
    )
    if template and template.require_negative:
        items.append(
            CheckItem("negative", "Scenariusz negatywny w kryteriach", any(_NEGATIVE.search(c) for c in crit),
                      "brak scenariusza negatywnego w kryteriach akceptacji (co się dzieje, gdy coś pójdzie nie tak)")
        )  # fmt: skip
    if template and template.required_sections:
        for name, content in sections(text_, template.required_sections).items():
            filled = content is not None and len(_words(PLACEHOLDER.sub("", content))) >= MIN_SECTION_WORDS
            problem = f"brak sekcji „{name}”" if content is None else f"sekcja „{name}” jest pusta lub za krótka"
            items.append(CheckItem("section", f"Sekcja „{name}”", filled, problem))
    placeholders = sorted(set(PLACEHOLDER.findall(" ".join([title, text_, *crit]))))
    # Pola w klamrach sprawdzamy zawsze — także bez szablonu (np. storka z odpowiedzi na pytanie ma „{rola}”).
    items.append(
        CheckItem("placeholders", "Uzupełnione pola w klamrach" if template is None else "Uzupełnione pola szablonu",
                  not placeholders,
                  ("nieuzupełnione pola w klamrach: " if template is None else "nieuzupełnione pola szablonu: ")
                  + ", ".join(placeholders))
    )  # fmt: skip
    if template and template.min_body_words:
        count = len(_words(PLACEHOLDER.sub("", text_)))
        items.append(
            CheckItem("length", f"Treść: co najmniej {template.min_body_words} słów", count >= template.min_body_words,
                      f"za krótka treść ({count} z wymaganych {template.min_body_words} słów)")
        )  # fmt: skip
    return items


def template_of(session: Session, workspace_id: uuid.UUID, attributes: dict | None) -> StoryTemplate | None:
    raw = (attributes or {}).get("template_id")
    try:
        tid = uuid.UUID(str(raw)) if raw else None
    except ValueError:
        return None
    if tid is None:
        return None
    t = session.get(StoryTemplate, tid)
    return t if t and t.workspace_id == workspace_id else None


def content_problems(session: Session, artifact: Artifact, version: ArtifactVersion) -> list[str]:
    """Braki treści storki względem jej szablonu — blokują przekazanie do weryfikacji i zatwierdzenie."""
    attrs = version.attributes or {}
    template = template_of(session, artifact.workspace_id, attrs)
    criteria = [str(c) for c in attrs.get("acceptance_criteria") or []]
    return [i.problem for i in checklist(version.title, version.body, criteria, template) if not i.ok]


# ---------------------------------------------------------------- podpowiedzi (niewymuszane)


@dataclass
class Hint:
    code: str
    severity: str  # wysoka / średnia / niska
    message: str
    quote: str | None = None


@dataclass
class LinkSuggestion:
    artifact: Artifact
    relation_type: RelationType | None  # None — już powiązane (np. tylko konflikt wartości)
    kind: str  # library_match / mention / reference / template
    reason: str
    quote: str | None = None
    value_conflict: list[str] = field(default_factory=list)


@dataclass
class Assessment:
    template: StoryTemplate | None
    checklist: list[CheckItem]
    hints: list[Hint]
    links: list[LinkSuggestion]
    similar: list[tuple[Artifact, float]]
    questions: list[tuple[StoryQuestion, Artifact]]


MSG_AMBIGUOUS_AC = "Kryterium {i}: „{word}” jest niejednoznaczne — podaj wartość, którą da się sprawdzić."
MSG_MEASURABLE = "Kryterium {i} dotyczy czasu lub wydajności, ale nie ma wartości mierzalnej (np. „p95 ≤ 2 s”)."
MSG_AMBIGUOUS_BODY = "W treści: „{word}” — sformułowanie niejednoznaczne."
MSG_NEGATIVE = "Brak scenariusza negatywnego — co się dzieje, gdy dane są błędne albo warunek nie jest spełniony?"
MSG_SPLIT = "Storka ma {n} kryteriów akceptacji — rozważ podział (np. ścieżka, reguła, dane, interfejs)."
MSG_FORM = "Treść nie ma formy „Jako… chcę… aby…” — czy rola i korzyść są jasne?"


def _ambiguous(text_: str) -> re.Match | None:
    return next((m for rx, _ in _AMBIGUOUS if (m := rx.search(text_))), None)


def _quality_hints(text_: str, criteria: list[str], template: StoryTemplate | None) -> list[Hint]:
    hints: list[Hint] = []
    for i, c in enumerate(criteria, 1):
        if m := _ambiguous(c):
            hints.append(Hint("ambiguous", "wysoka", MSG_AMBIGUOUS_AC.format(i=i, word=m.group(0)), c))
        elif _MEASURE_WORDS.search(c) and not re.search(r"\d", c):
            hints.append(Hint("measurable", "średnia", MSG_MEASURABLE.format(i=i), c))
    if m := _ambiguous(text_):
        hints.append(
            Hint("ambiguous", "średnia", MSG_AMBIGUOUS_BODY.format(word=m.group(0)), _sentence_with(text_, m.start()))
        )
    if criteria and not (template and template.require_negative) and not any(_NEGATIVE.search(c) for c in criteria):
        hints.append(Hint("negative", "średnia", MSG_NEGATIVE))
    if len(criteria) > MAX_CRITERIA:
        hints.append(Hint("split", "średnia", MSG_SPLIT.format(n=len(criteria))))
    if template and not template.require_story_form and text_ and not _STORY_FORM.search(text_):
        hints.append(Hint("story_form", "niska", MSG_FORM))
    return hints


def _sentence_with(text_: str, pos: int) -> str:
    start = max(text_.rfind("\n", 0, pos), text_.rfind(". ", 0, pos)) + 1
    end = min([i for i in (text_.find("\n", pos), text_.find(". ", pos)) if i != -1] or [len(text_)])
    return text_[start : end + 1].strip()


def _sentences(text_: str, criteria: list[str]) -> list[str]:
    lines = [s.strip() for s in _SENTENCE.split(text_) if s.strip() and not s.startswith("## ")]
    return [*criteria, *lines]


def assess(
    session: Session,
    *,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    title: str,
    body: str | None,
    criteria: list[str],
    template: StoryTemplate | None,
    artifact: Artifact | None = None,
    step_id: uuid.UUID | None = None,
) -> Assessment:
    text_ = to_text(body)
    crit = [c.strip() for c in criteria if c and c.strip()]
    items = checklist(title, body, crit, template)
    if artifact is not None:
        from app.services.workflow import readiness_problems  # unikamy importu cyklicznego

        for p in readiness_problems(session, artifact):
            items.append(CheckItem("readiness", p[:1].upper() + p[1:], False, p, gate="approval"))
    hints = _quality_hints(text_, crit, template)

    library = list(
        session.scalars(
            select(Artifact)
            .where(
                Artifact.workspace_id == workspace_id,
                Artifact.type != ArtifactType.story,
                Artifact.status != ArtifactStatus.archived,
                or_(Artifact.project_id == project_id, Artifact.project_id.is_(None)),
            )
            .order_by(Artifact.key)
        )
    )
    linked: set[uuid.UUID] = set()
    if artifact is not None:
        linked = set(session.scalars(select(RelationModel.target_id).where(RelationModel.source_id == artifact.id)))
        linked |= set(session.scalars(select(RelationModel.source_id).where(RelationModel.target_id == artifact.id)))
    full = " ".join([title, text_, *crit])
    links: dict[uuid.UUID, LinkSuggestion] = {}

    def suggest(a: Artifact, kind: str, reason: str, quote: str | None = None, conflict: list[str] | None = None):
        if a.id in links or (a.id in linked and not conflict) or (artifact is not None and a.id == artifact.id):
            return
        rel = None if a.id in linked else LINK_FOR_TYPE.get(a.type, RelationType.depends_on)
        links[a.id] = LinkSuggestion(a, rel, kind, reason, quote, conflict or [])

    # 1) odwołania w treści (R-01, T-WNIOSKODAWCA…) — także wstawione przez „#” w edytorze
    by_key = {a.key: a for a in library}
    for key in dict.fromkeys(_KEY.findall(full)):
        if key in by_key:
            suggest(by_key[key], "reference", f"Treść odwołuje się do {key}, ale storka nie jest z nim powiązana.")
    # 2) zdanie podobne do reguły lub wymagania niefunkcjonalnego (ten sam skrypt co kandydaci do biblioteki)
    sentences = _sentences(text_, crit)
    analyzed = [(s, *_analyze(s)) for s in sentences]
    rules = []
    for a in library:
        if a.type in (ArtifactType.rule, ArtifactType.nfr):
            words, nums = _analyze(a.title)
            if len(words) >= 3:
                rules.append((a, words, nums))
    for a, words, nums in rules:
        for sentence, s_words, s_nums in analyzed:
            if len(s_words) >= 3 and _similar(s_words, words):
                conflict = sorted(set(s_nums) ^ set(nums)) if s_nums and nums and s_nums != nums else []
                reason = f"Ten warunek wygląda jak {a.key} — „{a.title}”."
                if conflict:
                    reason += (
                        " Uwaga: wartości się różnią (" + " vs ".join(conflict) + ") — sprawdź, która jest właściwa."
                    )
                suggest(a, "library_match", reason, sentence, conflict)
                break
    # 3) pojęcia, komponenty i obiekty danych wymienione z nazwy; słowa bliskie pojęciu, ale inne
    tokens = [t.lower() for t in _WORDS.findall(full)]
    for a in library:
        if a.type not in NAMED_TYPES:
            continue
        stems = _name_stems(a.title)
        if stems and any(_mentions(stems, s) for s in [title, *sentences]):
            suggest(a, "mention", f"Treść wymienia „{a.title}” — powiąż, żeby zmiana tego elementu oznaczyła storkę.")
        elif a.type == ArtifactType.term and len(stems) > 1:
            first = sorted(stems, key=lambda s: a.title.lower().find(s))[0]
            hit = next((t for t in tokens if t.startswith(first)), None)
            if hit:
                msg = (
                    f"„{hit}” jest blisko pojęcia „{a.title}” ze słownika, ale to inne słowo — użyj nazwy ze "
                    "słownika albo dodaj nowe pojęcie, żeby zespół mówił tym samym językiem."
                )
                hints.append(Hint("term", "średnia", msg))
    # 4) sugerowane powiązania szablonu
    if template:
        for key in template.suggested_links:
            if key in by_key:
                suggest(by_key[key], "template", f"Szablon „{template.name}” sugeruje powiązanie z {key}.")

    # podobne storki w projekcie (możliwy duplikat lub zależność)
    mine, _ = _analyze(" ".join([title, text_, *crit]))
    similar: list[tuple[Artifact, float]] = []
    if len(mine) >= 4:
        rows = session.execute(
            select(Artifact, ArtifactVersion)
            .join(
                ArtifactVersion,
                and_(ArtifactVersion.artifact_id == Artifact.id, ArtifactVersion.version == Artifact.current_version),
            )
            .where(
                Artifact.project_id == project_id,
                Artifact.type == ArtifactType.story,
                Artifact.status != ArtifactStatus.cancelled,
            )
        ).all()
        for a, v in rows:
            if artifact is not None and a.id == artifact.id:
                continue
            other_crit = [str(c) for c in (v.attributes or {}).get("acceptance_criteria") or []]
            theirs, _ = _analyze(" ".join([v.title, to_text(v.body), *other_crit]))
            shared = len(mine & theirs)
            score = shared / len(mine | theirs) if theirs else 0
            if shared >= 4 and score >= 0.25:
                similar.append((a, round(score, 2)))
        similar.sort(key=lambda x: -x[1])

    questions: list[tuple[StoryQuestion, Artifact]] = []
    if step_id:
        questions = [
            (q, a)
            for q, a in session.execute(
                select(StoryQuestion, Artifact)
                .join(Artifact, Artifact.id == StoryQuestion.artifact_id)
                .where(Artifact.step_id == step_id, StoryQuestion.status.in_(OPEN_QUESTION_STATUSES))
                .order_by(Artifact.key, StoryQuestion.number)
            ).all()
        ]
    return Assessment(template, items, hints, list(links.values()), similar[:5], questions)
