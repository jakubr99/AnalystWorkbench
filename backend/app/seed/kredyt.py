"""Dane startowe: proces „Wniosek kredytowy online” z examples/kredyt-gotowkowy.

Uruchomienie:  uv run python -m app.seed.kredyt
Idempotentne — przy pierwszym uruchomieniu tworzy przestrzeń z procesem; przy kolejnych uzupełnia tylko
brakujące elementy biblioteki projektu (po kluczu), nie zmieniając tego, co użytkownicy już edytowali.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import (
    Artifact,
    ArtifactType,
    Membership,
    Origin,
    Process,
    ProcessStep,
    Project,
    Relation,
    RelationType,
    Role,
    User,
    Workspace,
)
from app.services import artifacts as svc
from app.services import audit

SLUG = "kredyty-detaliczne"

ANALYSTS = {
    "A": ("analityk.a@bank.example.com", "Analityk A — kanał cyfrowy"),
    "B": ("analityk.b@bank.example.com", "Analityk B — scoring i decyzja"),
    "C": ("analityk.c@bank.example.com", "Analityk C — core banking"),
}

STEPS = [
    ("S1", "Identyfikacja klienta"),
    ("S2", "Zgody i oświadczenia"),
    ("S3", "Weryfikacja zdolności kredytowej"),
    ("S4", "Decyzja kredytowa"),
    ("S5", "Prezentacja oferty"),
    ("S6", "Zawarcie umowy"),
    ("S7", "Wypłata środków"),
]

# klucz, właściciel, krok, sprint, tytuł, treść, kryteria akceptacji
STORIES = [
    (
        "A-01",
        "A",
        "S1",
        4,
        "Rozpoczęcie wniosku online",
        "Jako Wnioskodawca chcę rozpocząć wniosek o kredyt w aplikacji mobilnej, aby szybko otrzymać kredyt.",
        [
            "Wnioskodawca jest zalogowany do aplikacji mobilnej.",
            "Formularz wniosku ładuje się szybko.",
            "Wnioskodawca wybiera kwotę od 1 000 do 50 000 zł.",
            "Wnioskodawca wybiera okres od 6 do 60 miesięcy.",
        ],
    ),
    (
        "A-02",
        "A",
        "S1",
        4,
        "Dane osobowe Wnioskodawcy",
        "Jako Wnioskodawca chcę, aby moje dane osobowe zostały uzupełnione automatycznie, aby nie wpisywać ich ręcznie.",
        [
            "Dane osobowe są uzupełniane z danych banku.",
            "Numer PESEL jest walidowany (11 cyfr, suma kontrolna).",
            "Wnioskodawca może edytować adres korespondencyjny.",
        ],
    ),
    (
        "A-03",
        "A",
        "S2",
        4,
        "Zgody i oświadczenia",
        "Jako Wnioskodawca chcę zaznaczyć wymagane zgody, aby móc kontynuować.",
        [
            "Wyświetlane są zgody: na przetwarzanie danych, na zapytanie do BIK, marketingowa.",
            "Zgody wymagane muszą być zaznaczone, aby przejść dalej.",
        ],
    ),
    (
        "A-04",
        "A",
        "S5",
        5,
        "Prezentacja oferty",
        "Jako Wnioskodawca chcę zobaczyć ofertę z RRSO, wysokością raty i całkowitym kosztem kredytu, aby podjąć decyzję.",
        [
            "Oferta jest prezentowana zgodnie z decyzją kredytową.",
            "Wnioskodawca może zmienić kwotę w ramach limitu 50 000 zł.",
            "Wyświetlany jest przycisk „Akceptuję”.",
        ],
    ),
    (
        "B-01",
        "B",
        "S3",
        6,
        "Weryfikacja danych klienta",
        "Jako system scoringowy chcę zweryfikować dane Klienta, aby ocena była rzetelna.",
        [
            "Numer PESEL jest walidowany.",
            "Klient jest wyszukiwany w bazie klientów banku.",
            "Klient jest sprawdzany na liście sankcyjnej.",
        ],
    ),
    (
        "B-02",
        "B",
        "S3",
        7,
        "Scoring klienta",
        "Jako Bank chcę ocenić zdolność kredytową Klienta, aby ograniczyć ryzyko kredytowe.",
        ["Wykonywane jest zapytanie do BIK.", "Scoring jest wyliczany według modelu.", "Wynik jest zapisany."],
    ),
    (
        "B-03",
        "B",
        "S4",
        7,
        "Decyzja kredytowa",
        "Jako Bank chcę automatycznie podejmować decyzję kredytową, aby skrócić czas obsługi wniosku.",
        [
            "Decyzja jest pozytywna, gdy scoring ≥ próg (R-02).",
            "W pozostałych przypadkach decyzja jest negatywna.",
            "Maksymalna kwota kredytu online dla Klienta wynosi 80 000 zł.",
            "Decyzja jest wyświetlana szybko i intuicyjnie.",
        ],
    ),
    (
        "C-01",
        "C",
        "S6",
        8,
        "Zawarcie umowy i wypłata",
        "Jako Kredytobiorca chcę podpisać umowę i otrzymać środki, aby zrealizować swoje plany.",
        [
            "Generowana jest umowa w formacie PDF.",
            "Umowa jest podpisywana kodem SMS.",
            "W systemie centralnym tworzony jest rachunek kredytowy.",
            "Środki są wypłacane na rachunek Kredytobiorcy.",
            "Umowa jest wysyłana e-mailem.",
            "Księgowana jest prowizja.",
            "Tworzony jest harmonogram spłat.",
        ],
    ),
    (
        "C-02",
        "C",
        "S7",
        8,
        "Harmonogram spłat",
        "Jako Kredytobiorca chcę widzieć harmonogram spłat w aplikacji, aby planować swoje wydatki.",
        ["Harmonogram jest tworzony według rat równych.", "Harmonogram jest dostępny w aplikacji mobilnej."],
    ),
]

RULES = [
    ("R-01", "A", "Maksymalna kwota kredytu w kanale online wynosi 50 000 zł.", {"limit_pln": 50000}),
    ("R-02", "B", "Próg scoringu dla decyzji pozytywnej jest parametrem konfigurowalnym przez Departament Ryzyka.", {}),
]

# Biblioteka projektu: klucz, typ, tytuł, treść, kategoria, właściciel, poziom przestrzeni (np. słownik wspólny)
LIBRARY = [
    (
        "T-WNIOSKODAWCA",
        "term",
        "Wnioskodawca",
        "Osoba składająca wniosek o kredyt w kanale online, do momentu zawarcia umowy.",
        "Słownik",
        "A",
        True,
    ),
    ("T-KREDYTOBIORCA", "term", "Kredytobiorca", "Osoba, która zawarła umowę kredytu.", "Słownik", "C", True),
    (
        "T-KLIENT-BANKU",
        "term",
        "Klient banku",
        "Osoba posiadająca relację z bankiem; pojęcie ogólne.",
        "Słownik",
        "B",
        True,
    ),
    (
        "T-RRSO",
        "term",
        "RRSO",
        "Rzeczywista roczna stopa oprocentowania — całkowity koszt kredytu wyrażony w skali roku.",
        "Słownik",
        "A",
        True,
    ),
    ("R-01", "rule", "Maksymalna kwota kredytu w kanale online wynosi 50 000 zł.", None, "Limity i progi", "A", False),
    (
        "R-02",
        "rule",
        "Próg scoringu dla decyzji pozytywnej jest parametrem konfigurowalnym przez Departament Ryzyka.",
        None,
        "Decyzja kredytowa",
        "B",
        False,
    ),
    ("R-03", "rule", "Okres kredytowania w kanale online: od 6 do 60 miesięcy.", None, "Limity i progi", "A", False),
    (
        "NFR-01",
        "nfr",
        "Czas wyświetlenia formularza wniosku",
        "Do ustalenia z biznesem (pytanie P-22) — wartość mierzalna, np. p95.",
        "Wydajność",
        "A",
        False,
    ),
    (
        "NFR-02",
        "nfr",
        "Rejestrowanie zgód klienta do celów audytu",
        "Treść, wersja, data i kanał udzielenia zgody; retencja do ustalenia (P-05).",
        "Audyt i zgodność",
        "A",
        False,
    ),
    (
        "Q-P07",
        "question",
        "Skąd pochodzą dane o dochodach i zobowiązaniach do oceny zdolności?",
        "Z analizy luk (P-07, krytyczne). Adresat: Ryzyko.",
        "Pytania do biznesu",
        "B",
        False,
    ),
    (
        "Q-P10",
        "question",
        "Czy istnieje ścieżka decyzji manualnej i kto ją podejmuje?",
        "Z analizy luk (P-10, krytyczne). Adresat: Ryzyko, Biznes.",
        "Pytania do biznesu",
        "B",
        False,
    ),
    (
        "Q-P13",
        "question",
        "Jakie dokumenty przekazujemy klientowi przed zawarciem umowy?",
        "Z analizy luk (P-13, krytyczne). Adresat: Prawny, Compliance.",
        "Pytania do biznesu",
        "A",
        False,
    ),
    (
        "C-BIK",
        "component",
        "Biuro Informacji Kredytowej (integracja)",
        "Zewnętrzne źródło danych o historii kredytowej.",
        "Integracje",
        "B",
        False,
    ),
    (
        "C-CORE",
        "component",
        "System centralny (core banking)",
        "Rachunki kredytowe, księgowania, harmonogramy.",
        "Integracje",
        "C",
        False,
    ),
]

RELATIONS = [
    ("A-01", "applies", "R-01"), ("A-04", "applies", "R-01"), ("B-03", "applies", "R-01"), ("B-03", "applies", "R-02"),
    ("A-04", "depends_on", "B-03"), ("B-03", "depends_on", "B-02"), ("B-02", "depends_on", "A-03"),
    ("C-01", "depends_on", "A-04"), ("C-01", "depends_on", "C-02"),
    ("A-01", "uses_term", "T-WNIOSKODAWCA"), ("A-02", "uses_term", "T-WNIOSKODAWCA"),
    ("A-03", "uses_term", "T-WNIOSKODAWCA"), ("A-04", "uses_term", "T-WNIOSKODAWCA"),
    ("A-01", "applies", "R-03"), ("A-01", "constrained_by", "NFR-01"), ("A-03", "constrained_by", "NFR-02"),
    ("A-04", "uses_term", "T-RRSO"), ("C-01", "uses_term", "T-KREDYTOBIORCA"), ("C-02", "uses_term", "T-KREDYTOBIORCA"),
    ("B-02", "touches", "C-BIK"), ("C-01", "touches", "C-CORE"),
    ("Q-P07", "blocks", "B-02"), ("Q-P10", "blocks", "B-03"), ("Q-P13", "blocks", "C-01"),
]  # fmt: skip


def _user(session: Session, email: str, name: str) -> User:
    u = session.scalar(select(User).where(User.email == email))
    if u is None:
        u = User(email=email, display_name=name)
        session.add(u)
        session.flush()
    return u


def seed(session: Session, owner_email: str = "lider@bank.example.com") -> Workspace | None:
    """Zwraca nową przestrzeń albo None, jeśli istniała (wtedy tylko uzupełnia bibliotekę)."""
    existing = session.scalar(select(Workspace).where(Workspace.slug == SLUG))
    lead = _user(session, owner_email, "Lider zespołu analityków")
    people = {code: _user(session, email, name) for code, (email, name) in ANALYSTS.items()}
    if existing:
        project = session.scalar(select(Project).where(Project.workspace_id == existing.id, Project.key == "KRED"))
        if project:
            _ensure_library(session, existing, project, people, lead)
        return None

    ws = Workspace(name="Departament Kredytów Detalicznych", slug=SLUG)
    session.add(ws)
    session.flush()
    session.add(Membership(workspace_id=ws.id, user_id=lead.id, role=Role.owner))
    for u in people.values():
        session.add(Membership(workspace_id=ws.id, user_id=u.id, role=Role.analyst))

    project = Project(workspace_id=ws.id, key="KRED", name="Cyfrowy kredyt gotówkowy")
    session.add(project)
    session.flush()
    process = Process(project_id=project.id, name="Wniosek kredytowy online")
    process.steps = [ProcessStep(code=c, name=n, position=i) for i, (c, n) in enumerate(STEPS)]
    session.add(process)
    session.flush()
    steps = {s.code: s.id for s in process.steps}

    for key, owner, step, sprint, title, body, ac in STORIES:
        svc.create_artifact(
            session,
            actor=people[owner],
            workspace_id=ws.id,
            project_id=project.id,
            type=ArtifactType.story,
            key=key,
            title=title,
            body=body,
            attributes={"acceptance_criteria": ac, "sprint": sprint},
            step_id=steps[step],
            owner_id=people[owner].id,
            origin=Origin.import_,
        )
    _ensure_library(session, ws, project, people, lead)
    audit.record(
        session, workspace_id=ws.id, actor=lead, action="seed.loaded", entity_type="workspace", entity_id=ws.id,
        summary="Załadowano dane przykładowe: proces „Wniosek kredytowy online”",
    )  # fmt: skip
    return ws


def _ensure_library(session: Session, ws: Workspace, project: Project, people: dict, lead: User) -> None:
    """Dodaje brakujące elementy biblioteki i powiązania (po kluczu); uzupełnia puste kategorie."""
    by_key = {a.key: a for a in session.scalars(select(Artifact).where(Artifact.workspace_id == ws.id))}
    for key, type_, title, body, category, owner, workspace_level in LIBRARY:
        if key in by_key:
            if by_key[key].category is None:
                by_key[key].category = category
            continue
        attrs = next((a for k, _, _, a in RULES if k == key), {})
        by_key[key] = svc.create_artifact(
            session,
            actor=people[owner],
            workspace_id=ws.id,
            project_id=None if workspace_level else project.id,
            type=ArtifactType(type_),
            key=key,
            title=title,
            body=body,
            attributes=attrs,
            category=category,
            owner_id=people[owner].id,
            origin=Origin.import_,
        )
    existing = set(
        session.execute(
            select(Relation.source_id, Relation.target_id, Relation.type).where(Relation.workspace_id == ws.id)
        ).all()
    )
    for src, rel, tgt in RELATIONS:
        if src in by_key and tgt in by_key and (by_key[src].id, by_key[tgt].id, RelationType(rel)) not in existing:
            svc.create_relation(
                session,
                actor=lead,
                type=RelationType(rel),
                source=by_key[src],
                target=by_key[tgt],
                origin=Origin.import_,
            )


if __name__ == "__main__":
    with SessionLocal.begin() as s:
        ws = seed(s)
    print("Załadowano dane przykładowe." if ws else f"Przestrzeń „{SLUG}” już istnieje — pominięto.")
