"""Dane przykładowe projektu HIPO „Kredyt hipoteczny” (iteracja 16, Z16-10): drugi projekt przestrzeni z osobnym
zespołem — pokazuje dostęp per projekt (ADR-32) i wspólne pojęcia przestrzeni używane przez dwa projekty.

Projekt HIPO jest docelowym kontekstem na oddanie projektu: te same kroki procesu i storki opisuje
`docs/demo/hipo-dane-demo.md` (treści do Jiry i Confluence HIPO). Treści nie przesądzają przepisów (np. rekomendacji
nadzorczych dla kredytów hipotecznych) — wymagania prawne są pytaniami do Compliance/Prawnego.

Idempotentne: gdy w przestrzeni jest już projekt HIPO (np. założony ręcznie na demo), niczego nie zmienia.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Artifact,
    ArtifactStatus,
    ArtifactType,
    Origin,
    Process,
    ProcessStep,
    Project,
    Proposal,
    ProposalKind,
    ProposalOrigin,
    Relation,
    RelationType,
    Role,
    Team,
    TeamMember,
    User,
    Workspace,
)
from app.services import artifacts as svc
from app.services import audit
from app.services import questions as qsvc
from app.services.deletion import was_deleted
from app.services.team import sync_workspace_access

KEY = "HIPO"
TEAM_NAME = "Zespół Hipoteka"
PROCESS_NAME = "Wnioskowanie o kredyt hipoteczny"

# zespół: kod → (e-mail, imię i nazwisko, rola)
PEOPLE = {
    "lead": ("mateusz.nowak@bank.example.com", "Mateusz Nowak", Role.owner),
    "G": ("gracjan.dubowski@bank.example.com", "Gracjan Dubowski", Role.analyst),
    "M": ("mariusz.kowalski@bank.example.com", "Mariusz Kowalski", Role.analyst),
}

STEPS = [
    ("S1", "Nowy wniosek"),
    ("S2", "Dane wnioskodawców"),
    ("S3", "Dochody i zobowiązania"),
    ("S4", "Nieruchomości"),
    ("S5", "Zgody i oświadczenia"),
    ("S6", "Przyjęcie wniosku"),
    ("S7", "Podpisanie umowy kredytowej"),
]

# klucz, właściciel, krok, status, tytuł, treść, kryteria akceptacji
STORIES = [
    ("H-01", "G", "S1", "approved", "Rozpoczęcie wniosku o kredyt hipoteczny",
     "Jako Wnioskodawca chcę rozpocząć wniosek o kredyt hipoteczny online i podać cel kredytu, kwotę i okres, "
     "aby wiedzieć, czy mogę kontynuować.",
     ["Wnioskodawca wybiera cel kredytu z listy (zakup mieszkania, zakup domu, budowa, refinansowanie).",
      "Wnioskodawca podaje wnioskowaną kwotę, okres kredytowania i wartość nieruchomości.",
      "System pokazuje wstępny wskaźnik LTV i informację, czy wniosek może być kontynuowany online.",
      "Wniosek zapisuje się jako szkic, do którego można wrócić."]),
    ("H-02", "G", "S2", "in_analysis", "Dane wnioskodawców i współkredytobiorcy",
     "Jako Wnioskodawca chcę dodać do wniosku drugą osobę, aby kredyt był udzielony nam wspólnie.",
     ["Wniosek może mieć od jednego do czterech wnioskodawców.",
      "Każdy wnioskodawca podaje dane osobowe i dane kontaktowe.",
      "Każdy dodatkowy wnioskodawca potwierdza udział we wniosku z własnego dostępu."]),
    ("H-03", "M", "S3", "in_analysis", "Dochody i zobowiązania wnioskodawców",
     "Jako Wnioskodawca chcę podać źródła dochodu i obecne zobowiązania, aby bank mógł ocenić zdolność kredytową.",
     ["Wnioskodawca wybiera źródło dochodu (umowa o pracę, działalność gospodarcza, inne) i podaje kwotę netto.",
      "Wnioskodawca podaje miesięczne raty obecnych kredytów i limity kart.",
      "Brak dochodu u co najmniej jednego wnioskodawcy jest dozwolony, jeśli dochód ma inny wnioskodawca."]),
    ("H-04", "M", "S4", "draft", "Dane nieruchomości będącej zabezpieczeniem",
     "Jako Wnioskodawca chcę podać dane nieruchomości, aby bank mógł ocenić zabezpieczenie kredytu.",
     ["Wnioskodawca podaje rodzaj nieruchomości, adres i numer księgi wieczystej (jeśli jest).",
      "System sprawdza format numeru księgi wieczystej.",
      "Wnioskodawca może dołączyć operat szacunkowy albo zamówić wycenę."]),
    ("H-05", "G", "S5", "draft", "Zgody i oświadczenia wnioskodawców",
     "Jako Wnioskodawca chcę złożyć wymagane zgody i oświadczenia, aby bank mógł rozpatrzyć wniosek.",
     ["Każdy wnioskodawca składa zgody osobno.",
      "Zgody obowiązkowe i dobrowolne są oznaczone.",
      "Bez zgód obowiązkowych nie można przejść do przyjęcia wniosku."]),
    ("H-06", "M", "S6", "draft", "Przyjęcie wniosku i potwierdzenie dla wnioskodawców",
     "Jako Wnioskodawca chcę otrzymać potwierdzenie przyjęcia wniosku, aby wiedzieć, co dalej.",
     ["Po wysłaniu wniosek dostaje numer i status „przyjęty”.",
      "Każdy wnioskodawca dostaje potwierdzenie z listą brakujących dokumentów.",
      "Doradca widzi wniosek w swojej kolejce."]),
    ("H-07", "G", "S7", "draft", "Podpisanie umowy kredytowej",
     "Jako Kredytobiorca chcę podpisać umowę kredytu hipotecznego, aby bank mógł uruchomić środki.",
     ["Przed podpisaniem Kredytobiorca widzi umowę, harmonogram i RRSO.",
      "Umowę podpisują wszyscy kredytobiorcy.",
      "Po podpisaniu status wniosku zmienia się na „umowa podpisana”."]),
]  # fmt: skip

# biblioteka projektu HIPO (tylko ten projekt)
LIBRARY = [
    ("T-LTV", "term", "Wskaźnik LTV",
     "Stosunek kwoty kredytu do wartości nieruchomości stanowiącej zabezpieczenie, w procentach.", "Słownik", "M"),
    ("R-H01", "rule", "Maksymalny wskaźnik LTV jest parametrem ustalanym przez Departament Ryzyka",
     "Wartość progu i jej zależność od wkładu własnego — do potwierdzenia z Ryzykiem i Compliance.", "Limity i progi", "M"),
]  # fmt: skip

# powiązania: storka HIPO → element (także wspólne pojęcia przestrzeni z projektu KRED)
RELATIONS = [
    ("H-01", "uses_term", "T-WNIOSKODAWCA"), ("H-01", "uses_term", "T-LTV"), ("H-01", "applies", "R-H01"),
    ("H-02", "uses_term", "T-WNIOSKODAWCA"), ("H-02", "uses_term", "T-KREDYTOBIORCA"),
    ("H-04", "uses_term", "T-LTV"), ("H-07", "uses_term", "T-KREDYTOBIORCA"), ("H-07", "uses_term", "T-RRSO"),
    ("H-06", "depends_on", "H-05"),
]  # fmt: skip

# Zgłoszenia z Jiry czekające w skrzynce bez kroku (iteracja 17, „Zaproponuj kroki”, ADR-33): HIPO-4 dopasuje skrypt
# (S7 „Podpisanie umowy kredytowej”), HIPO-5 nie pasuje do żadnego kroku — trafia do AI.
JIRA_WAITING = [
    ("HIPO-4", "Harmonogram spłat przed podpisaniem umowy",
     "Jako Kredytobiorca chcę zobaczyć harmonogram spłat przed podpisaniem umowy, aby znać wysokość rat.",
     ["Harmonogram pokazuje raty kapitałowo-odsetkowe dla całego okresu kredytowania.",
      "Harmonogram można pobrać jako PDF przed podpisaniem umowy."]),
    ("HIPO-5", "Raport miesięczny dla zarządu",
     "Jako członek zarządu chcę dostać miesięczne zestawienie sprzedaży, aby śledzić wyniki.",
     ["Zestawienie pokazuje sprzedaż według regionów."]),
]  # fmt: skip

QUESTIONS = [
    ("H-05", "Które zgody i oświadczenia są obowiązkowe przy kredycie hipotecznym, a które dobrowolne? "
     "Czy każdy wnioskodawca składa je osobno?", ["Prawny", "Compliance"], "krytyczny"),
    ("H-04", "Czy wycena nieruchomości może być zamówiona online i kto ponosi jej koszt?", ["Biznes/Produkt"], "wysoki"),
]  # fmt: skip


def _user(session: Session, email: str, name: str) -> User:
    u = session.scalar(select(User).where(User.email == email))
    if u is None:
        u = User(email=email, display_name=name)
        session.add(u)
        session.flush()
    return u


def ensure_hipo(session: Session, ws: Workspace, *, restore: bool = False) -> Project | None:
    """Projekt HIPO z zespołem, procesem w 7 krokach, storkami i pytaniami; None, gdy już istniał.

    Projektu usuniętego przez administratora (ADR-35) nie odtwarza, chyba że `restore`."""
    if not restore and was_deleted(session, "project.deleted", workspace_id=ws.id, key=KEY):
        return None
    if session.scalar(select(Project.id).where(Project.workspace_id == ws.id, Project.key == KEY)):
        return None
    if session.scalar(select(Artifact.id).where(Artifact.workspace_id == ws.id, Artifact.key == STORIES[0][0])):
        return None  # klucze H-xx zajęte — nie mieszamy danych
    people = {code: _user(session, email, name) for code, (email, name, _) in PEOPLE.items()}
    team = session.scalar(select(Team).where(Team.name == TEAM_NAME))
    if team is None:
        team = Team(name=TEAM_NAME)
        team.members = [TeamMember(user_id=people[c].id, role=role) for c, (_, _, role) in PEOPLE.items()]
        session.add(team)
        session.flush()
    project = Project(workspace_id=ws.id, key=KEY, name="Kredyt hipoteczny", team_id=team.id)
    session.add(project)
    session.flush()
    sync_workspace_access(session, ws.id)
    lead = people["lead"]
    process = Process(project_id=project.id, name=PROCESS_NAME, lead_id=lead.id)
    process.steps = [ProcessStep(code=c, name=n, position=i) for i, (c, n) in enumerate(STEPS)]
    session.add(process)
    session.flush()
    steps = {s.code: s.id for s in process.steps}

    by_key = {a.key: a for a in session.scalars(select(Artifact).where(Artifact.workspace_id == ws.id))}
    for key, type_, title, body, category, owner in LIBRARY:
        if key not in by_key:
            by_key[key] = svc.create_artifact(
                session, actor=people[owner], workspace_id=ws.id, project_id=project.id, type=ArtifactType(type_),
                key=key, title=title, body=body, category=category, owner_id=people[owner].id, origin=Origin.import_,
            )  # fmt: skip
    for key, owner, step, status_, title, body, ac in STORIES:
        by_key[key] = svc.create_artifact(
            session, actor=people[owner], workspace_id=ws.id, project_id=project.id, type=ArtifactType.story,
            key=key, title=title, body=body, attributes={"acceptance_criteria": ac}, step_id=steps[step],
            owner_id=people[owner].id, origin=Origin.import_, status_=ArtifactStatus(status_),
        )  # fmt: skip
    existing = set(
        session.execute(select(Relation.source_id, Relation.target_id).where(Relation.workspace_id == ws.id))
    )
    for src, rel, tgt in RELATIONS:
        if src in by_key and tgt in by_key and (by_key[src].id, by_key[tgt].id) not in existing:
            svc.create_relation(
                session, actor=lead, type=RelationType(rel), source=by_key[src], target=by_key[tgt], origin=Origin.import_
            )  # fmt: skip
    for story_key, text_, addressee, priority in QUESTIONS:
        qsvc.create_question(
            session, by_key[story_key], actor=people["G"], text=text_, addressees=addressee, priority=priority
        )
    for ref, title, body, ac in JIRA_WAITING:
        session.add(
            Proposal(
                origin=ProposalOrigin.integration, workspace_id=ws.id, project_id=project.id, ref=ref,
                kind=ProposalKind.new_artifact, artifact_type=ArtifactType.story, step_id=None,
                payload={"title": title, "body": body, "acceptance_criteria": ac, "labels": ["hipoteka"],
                         "step_match": None, "rationale": f"Nowe zgłoszenie w Jirze ({ref}) bez etykiety kroku."},
                citations=[], external_ref={"system": "jira", "external_id": ref, "kind": "Story", "revision": 1},
            )
        )  # fmt: skip
    audit.record(
        session, workspace_id=ws.id, actor=lead, action="seed.loaded", entity_type="project", entity_id=project.id,
        summary=f"Załadowano dane przykładowe: projekt {KEY}, proces „{PROCESS_NAME}”",
        data={"project_id": str(project.id)},
    )  # fmt: skip
    return project
