"""Dane startowe: proces „Wniosek kredytowy online” z examples/kredyt-gotowkowy.

Uruchomienie:  uv run python -m app.seed.kredyt
Idempotentne — jeśli przestrzeń „kredyty-detaliczne” istnieje, nic nie robi.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import (
    ArtifactType,
    Membership,
    Origin,
    Process,
    ProcessStep,
    Project,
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

RELATIONS = [
    ("A-01", "applies", "R-01"), ("A-04", "applies", "R-01"), ("B-03", "applies", "R-01"), ("B-03", "applies", "R-02"),
    ("A-04", "depends_on", "B-03"), ("B-03", "depends_on", "B-02"), ("B-02", "depends_on", "A-03"),
    ("C-01", "depends_on", "A-04"), ("C-01", "depends_on", "C-02"),
    ("A-01", "uses_term", "T-WNIOSKODAWCA"), ("A-02", "uses_term", "T-WNIOSKODAWCA"),
    ("A-03", "uses_term", "T-WNIOSKODAWCA"), ("A-04", "uses_term", "T-WNIOSKODAWCA"),
]  # fmt: skip


def seed(session: Session, owner_email: str = "lider@bank.example.com") -> Workspace | None:
    if session.scalar(select(Workspace).where(Workspace.slug == SLUG)):
        return None

    def user(email: str, name: str) -> User:
        u = session.scalar(select(User).where(User.email == email))
        if u is None:
            u = User(email=email, display_name=name)
            session.add(u)
            session.flush()
        return u

    lead = user(owner_email, "Lider zespołu analityków")
    ws = Workspace(name="Departament Kredytów Detalicznych", slug=SLUG)
    session.add(ws)
    session.flush()
    session.add(Membership(workspace_id=ws.id, user_id=lead.id, role=Role.owner))
    people = {code: user(email, name) for code, (email, name) in ANALYSTS.items()}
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

    made = {}
    made["T-WNIOSKODAWCA"] = svc.create_artifact(
        session,
        actor=people["A"],
        workspace_id=ws.id,
        project_id=None,
        type=ArtifactType.term,
        key="T-WNIOSKODAWCA",
        title="Wnioskodawca",
        body="Osoba składająca wniosek o kredyt w kanale online",
        origin=Origin.import_,
        change_note="dane przykładowe",
    )
    for key, owner, text, attrs in RULES:
        made[key] = svc.create_artifact(
            session,
            actor=people[owner],
            workspace_id=ws.id,
            project_id=project.id,
            type=ArtifactType.rule,
            key=key,
            title=text,
            attributes=attrs,
            owner_id=people[owner].id,
            origin=Origin.import_,
        )
    for key, owner, step, sprint, title, body, ac in STORIES:
        made[key] = svc.create_artifact(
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
    for src, rel, tgt in RELATIONS:
        svc.create_relation(
            session, actor=lead, type=RelationType(rel), source=made[src], target=made[tgt], origin=Origin.import_
        )
    audit.record(
        session, workspace_id=ws.id, actor=lead, action="seed.loaded", entity_type="workspace", entity_id=ws.id,
        summary="Załadowano dane przykładowe: proces „Wniosek kredytowy online”",
    )  # fmt: skip
    return ws


if __name__ == "__main__":
    with SessionLocal.begin() as s:
        ws = seed(s)
    print("Załadowano dane przykładowe." if ws else f"Przestrzeń „{SLUG}” już istnieje — pominięto.")
