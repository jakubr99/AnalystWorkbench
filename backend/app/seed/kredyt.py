"""Dane startowe: proces „Wniosek kredytowy online” z examples/kredyt-gotowkowy.

Uruchomienie:  uv run python -m app.seed.kredyt
Idempotentne — przy pierwszym uruchomieniu tworzy przestrzeń z procesem; przy kolejnych uzupełnia tylko
brakujące elementy biblioteki projektu (po kluczu), nie zmieniając tego, co użytkownicy już edytowali.
"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal, utcnow
from app.models import (
    Artifact,
    ArtifactStatus,
    ArtifactType,
    Origin,
    Process,
    ProcessStep,
    Project,
    QuestionEntryKind,
    QuestionStatus,
    Relation,
    RelationType,
    Role,
    Sprint,
    StoryQuestion,
    StoryTemplate,
    Team,
    TeamMember,
    User,
    Workspace,
)
from app.seed.hipoteka import ensure_hipo
from app.services import artifacts as svc
from app.services import audit, planning
from app.services import proposals as psvc
from app.services import questions as qsvc
from app.services import sources as srcsvc
from app.services import story_templates as tsvc
from app.services.deletion import was_deleted
from app.services.team import sync_workspace_access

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

# Status storki w nowej przestrzeni (przepływ pracy analitycznej, ADR-13)
STORY_STATUS = {
    "A-01": "in_analysis", "A-02": "approved", "A-03": "in_analysis", "A-04": "in_review",
    "B-01": "draft", "B-02": "in_analysis", "B-03": "in_analysis", "C-01": "changes_requested", "C-02": "approved",
}  # fmt: skip

# Pytania do biznesu (z analizy luk — examples/kredyt-gotowkowy/wyniki/01-luki-ba-gap-discovery.md):
# storka, treść, adresat, priorytet, status, wpisy w wątku (rodzaj, treść, autor)
QUESTIONS = [
    ("A-01", "Czy wniosek online jest dostępny tylko dla obecnych klientów banku, czy także dla nowych? Jak wtedy przebiega weryfikacja tożsamości?",
     "Biznes/Produkt, Compliance", "krytyczny", "asked",
     [("clarification", "Zadane na warsztacie 02.12 — Produkt wróci z decyzją po komitecie.", "A")]),
    ("A-03", "Które zgody są obowiązkowe, a które dobrowolne? Co, gdy klient nie udzieli zgody związanej z BIK?",
     "Prawny, Compliance", "krytyczny", "answered",
     [("answer", "Obowiązkowe: przetwarzanie danych w celu rozpatrzenia wniosku i zapytanie do BIK; marketingowa — dobrowolna. Bez zgody na zapytanie do BIK wniosku nie da się kontynuować online.", "A")]),
    ("A-04", "Czy zmiana kwoty na ekranie oferty wymaga ponownej decyzji kredytowej?", "Ryzyko", "sredni", "closed",
     [("answer", "W ramach przyznanego limitu — nie; powyżej — tak, ponowny scoring.", "A"),
      ("note", "Uwzględnione w kryterium 2; do rozważenia wydzielenie reguły.", "A")]),
    ("B-02", "Skąd pochodzą dane o dochodach i zobowiązaniach do oceny zdolności?", "Ryzyko", "krytyczny", "open", []),
    ("B-02", "Jak ma się zachować proces, gdy BIK jest niedostępny lub nie odpowie na czas?", "Ryzyko, IT/Architektura", "wysoki", "open", []),
    ("B-03", "Czy istnieje ścieżka decyzji manualnej i kto ją podejmuje?", "Ryzyko, Biznes/Produkt", "krytyczny", "open", []),
    ("C-01", "Jakie dokumenty przekazujemy klientowi przed zawarciem umowy?", "Prawny, Compliance", "krytyczny", "asked", []),
    ("C-01", "Jakim mechanizmem klient zawiera umowę i czy spełnia on wymogi silnego uwierzytelnienia?", "Bezpieczeństwo, Prawny", "wysoki", "open", []),
]  # fmt: skip

RELATIONS = [
    ("A-01", "applies", "R-01"), ("A-04", "applies", "R-01"), ("B-03", "applies", "R-01"), ("B-03", "applies", "R-02"),
    ("A-04", "depends_on", "B-03"), ("B-03", "depends_on", "B-02"), ("B-02", "depends_on", "A-03"),
    ("C-01", "depends_on", "A-04"), ("C-01", "depends_on", "C-02"),
    ("A-01", "uses_term", "T-WNIOSKODAWCA"), ("A-02", "uses_term", "T-WNIOSKODAWCA"),
    ("A-03", "uses_term", "T-WNIOSKODAWCA"), ("A-04", "uses_term", "T-WNIOSKODAWCA"),
    ("A-01", "applies", "R-03"), ("A-01", "constrained_by", "NFR-01"), ("A-03", "constrained_by", "NFR-02"),
    ("A-04", "uses_term", "T-RRSO"), ("C-01", "uses_term", "T-KREDYTOBIORCA"), ("C-02", "uses_term", "T-KREDYTOBIORCA"),
    ("B-02", "touches", "C-BIK"), ("C-01", "touches", "C-CORE"),
]  # fmt: skip


ADMIN_EMAIL = "admin@bank.example.com"
TEAM_NAME = "Zespół analityków kredytowych"


def _user(session: Session, email: str, name: str) -> User:
    u = session.scalar(select(User).where(User.email == email))
    if u is None:
        u = User(email=email, display_name=name)
        session.add(u)
        session.flush()
    return u


def seed(
    session: Session,
    owner_email: str = "lider@bank.example.com",
    *,
    ai_demo: bool | None = None,
    restore: bool = False,
) -> Workspace | None:
    """Zwraca nową przestrzeń albo None, jeśli istniała (wtedy tylko uzupełnia bibliotekę).

    Tego, co administrator trwale usunął (ADR-35), start aplikacji nie odtwarza — ślad jest w dzienniku audytu.
    Świadome przywrócenie danych przykładowych: `python -m app.seed.kredyt` (`restore`).

    `ai_demo` (domyślnie z `AWB_SEED_AI_DEMO`): czy dołożyć przetworzone transkrypty i propozycje (D-01)."""
    if ai_demo is None:
        from app.config import get_settings

        ai_demo = get_settings().seed_ai_demo
    existing = session.scalar(select(Workspace).where(Workspace.slug == SLUG))
    admin = _user(session, ADMIN_EMAIL, "Administrator systemu")
    admin.is_admin = True  # tworzy przestrzenie, projekty i procesy; nie należy do zespołu (ADR-16)
    if existing is None and not restore and was_deleted(session, "workspace.deleted", slug=SLUG):
        return None
    lead = _user(session, owner_email, "Lider zespołu analityków")
    people = {code: _user(session, email, name) for code, (email, name) in ANALYSTS.items()}
    if existing:
        project = session.scalar(select(Project).where(Project.workspace_id == existing.id, Project.key == "KRED"))
        # Po usunięciu procesu uzupełnianie przywracałoby jego treść (np. powiązania i propozycje) — pomijamy.
        if project and not was_deleted(session, "process.deleted", project_id=str(project.id)):
            _ensure_library(session, existing, project, people, lead)
            _ensure_sprint_dates(session, project, lead)
            _ensure_planning_demo(session, project, lead)
            _ensure_integration_settings(session, project)
            if ai_demo:
                _ensure_ai_demo(session, project, people)
                _ensure_integration_demo(session, project, people)
        _ensure_templates(session, existing, lead)
        ensure_hipo(session, existing, restore=restore)
        return None

    ws = Workspace(name="Departament Kredytów Detalicznych", slug=SLUG)
    session.add(ws)
    session.flush()
    # Zespół projektu (ADR-18): lider + analitycy; dostęp do przestrzeni wynika z zespołu.
    team = session.scalar(select(Team).where(Team.name == TEAM_NAME)) or Team(name=TEAM_NAME)
    if team.id is None:
        team.members = [TeamMember(user_id=lead.id, role=Role.owner)] + [
            TeamMember(user_id=u.id, role=Role.analyst) for u in people.values()
        ]
        session.add(team)
        session.flush()

    # wip_limit = 2: w danych demo Analityk B ma więcej storek w toku niż limit (pulpit lidera, iteracja 12).
    project = Project(
        workspace_id=ws.id, key="KRED", name="Cyfrowy kredyt gotówkowy", team_id=team.id, wip_limit=2
    )  # fmt: skip
    session.add(project)
    sync_workspace_access(session, ws.id)
    process = Process(project_id=project.id, name="Wniosek kredytowy online", lead_id=lead.id)
    process.steps = [ProcessStep(code=c, name=n, position=i) for i, (c, n) in enumerate(STEPS)]
    session.add(process)
    session.flush()
    steps = {s.code: s.id for s in process.steps}
    sprints = {n: _sprint(session, project, n, start, end) for n, start, end in sprint_dates()}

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
            attributes={"acceptance_criteria": ac},
            step_id=steps[step],
            owner_id=people[owner].id,
            origin=Origin.import_,
            status_=ArtifactStatus(STORY_STATUS[key]),
        ).sprint_id = sprints[sprint].id  # dane startowe: bez wpisu planowania (storka dopiero powstaje)
    _ensure_library(session, ws, project, people, lead)
    _ensure_templates(session, ws, lead)
    _ensure_planning_demo(session, project, lead)
    _ensure_integration_settings(session, project)
    if ai_demo:
        _ensure_ai_demo(session, project, people)
        _ensure_integration_demo(session, project, people)
    audit.record(
        session, workspace_id=ws.id, actor=lead, action="seed.loaded", entity_type="workspace", entity_id=ws.id,
        summary="Załadowano dane przykładowe: proces „Wniosek kredytowy online”",
    )  # fmt: skip
    ensure_hipo(session, ws, restore=restore)  # drugi projekt z osobnym zespołem (iteracja 16, ADR-32)
    return ws


def _ensure_planning_demo(session: Session, project: Project, lead: User) -> None:
    """Plan demo wygląda jak typowy dzień lidera, nie jak awaria (iteracja 13, D-02): Sprinty 4–5 są już zamknięte
    (niegotowe storki przeniesione dalej — widać to w historii), trwa Sprint 6 z dwiema przeterminowanymi storkami (B-01, A-04),
    a praca w analizie czeka w Sprincie 7. Idempotentne; dotyka tylko sprintów 4–5, które się skończyły, a nikt ich nie
    zamknął — plan, który ktoś już ułożył, zostaje."""
    sprints = {s.number: s for s in planning.project_sprints(session, project.id)}
    on = planning.today()
    closed_any = False
    for n in (4, 5):
        sprint = sprints.get(n)
        if sprint and sprint.closed_at is None and sprint.ends_on and sprint.ends_on < on:
            planning.close_sprint(session, sprint, project, actor=lead, default_action="move", decisions={})
            closed_any = True
    if not closed_any:
        return
    # Praca w analizie przechodzi do Sprintu 7 (termin gotowości za 2 dni robocze); w trwającym Sprincie 6 zostają
    # B-01 i A-04 — dwie realnie przeterminowane storki (A-04 zależy od B-03 z późniejszego sprintu) zamiast alarmu
    # na całym pulpicie.
    target = sprints.get(7)
    if target is None:
        return
    for key in ("A-01", "A-03"):
        story = session.scalar(select(Artifact).where(Artifact.project_id == project.id, Artifact.key == key))
        if story and story.sprint_id == sprints[6].id:
            planning.set_planning(session, story, {"sprint_id": target.id}, actor=lead, reason="sprint_closed")


# Wiek pytań w dniach (iteracja 13, D-02): pytania nie powstają „dzisiaj”, tylko od kilku dni czekają na biznes.
QUESTION_AGE_DAYS = [9, 12, 15, 6, 4, 3, 8, 2]


def _ensure_ai_demo(session: Session, project: Project, people: dict) -> None:
    """Rdzeń AI widoczny od startu demo (iteracja 13, D-01): dwa przykładowe transkrypty przetworzone z **nagrań**
    symulacji (bez zapytań do modelu i bez kosztu, niezależnie od skonfigurowanego dostawcy), z propozycjami do
    decyzji i dwiema przyjętymi. Idempotentne — tylko gdy projekt nie ma jeszcze żadnego źródła."""
    from app.ai import routing
    from app.ai.provider import get_provider
    from app.config import get_settings
    from app.models import AiOperation, AiOperationKind, AiOperationStatus, Proposal, ProposalStatus, Source
    from app.services import ai_operations

    if session.scalar(select(Source.id).where(Source.project_id == project.id).limit(1)):
        return
    process = session.scalar(select(Process).where(Process.project_id == project.id))
    analyst = people["A"]
    simulated = get_provider(get_settings().model_copy(update={"ai_provider": "simulated"}))
    original = routing.provider_for
    routing.provider_for = lambda slot="primary", settings=None: simulated  # tylko na czas ładowania danych
    try:
        for name in ("01-warsztat-produkt-kanal-cyfrowy.vtt", "05-komitet-produktowy-decyzje.txt"):
            source = srcsvc.load_example(session, project, actor=analyst, name=name, process_id=process.id)
            info = ai_operations.estimate(session, source)
            op = AiOperation(
                workspace_id=source.workspace_id, project_id=project.id,
                kind=AiOperationKind.extract_from_source, status=AiOperationStatus.running, requested_by=analyst.id,
                source_id=source.id, skill=ai_operations.EXTRACT_SKILL, estimated_input_tokens=info["base_input_tokens"],
                provider="simulated", model=info["model"], tier=info["tier"], started_at=utcnow(),
            )  # fmt: skip
            session.add(op)
            session.flush()
            session.refresh(op)  # poziom modelu jako słownik, nie napis
            ai_operations.run_operation(session, op)
    finally:
        routing.provider_for = original
    session.flush()
    first = session.scalar(select(Source).where(Source.meta["origin_ref"].astext.like("examples/01-%")))
    pending = list(
        session.scalars(
            select(Proposal)
            .where(Proposal.source_id == first.id, Proposal.status == ProposalStatus.pending)
            .order_by(Proposal.created_at)
        )
    )
    for proposal in pending[:2]:
        psvc.accept(session, proposal, actor=analyst)


def _ensure_integration_settings(session: Session, project: Project) -> None:
    """Ustawienia integracji projektu (ADR-30): etykieta „scoring” z Jiry → krok S4, publikacja w Confluence pod
    stroną „Analiza — Analyst Workbench”. Tylko gdy lider jeszcze niczego nie ustawił."""
    if project.integration_settings:
        return
    step = session.scalar(
        select(ProcessStep)
        .join(Process, Process.id == ProcessStep.process_id)
        .where(Process.project_id == project.id, ProcessStep.code == "S4")
    )
    project.integration_settings = {
        "jira_issue_types": ["Story"],
        "step_mapping": [{"match": "scoring", "step_id": str(step.id)}] if step else [],
        "confluence_space": "KRED",
        "confluence_parent_id": "98340",
        "confluence_parent_title": "Analiza — Analyst Workbench",
    }
    session.flush()


def _ensure_integration_demo(session: Session, project: Project, people: dict) -> None:
    """Integracje przez skrzynkę propozycji widoczne od startu demo (iteracja 14): A-02 powiązana z KRED-118, w którym
    „zespół w Jirze” dopisał kryterium (stan „zmiany w systemie” — do sprawdzenia przyciskiem), i storki z Jiry
    czekające w skrzynce jako propozycje. Idempotentne — tylko gdy projekt nie ma jeszcze powiązań z Jirą."""
    from fastapi import HTTPException

    from app.integrations.base import IntegrationError
    from app.integrations.registry import get_simulator, is_simulated
    from app.models import ExternalLink, IntegrationSystem
    from app.services import integration_proposals, integrations

    if not is_simulated(project) or session.scalar(
        select(ExternalLink.id).where(
            ExternalLink.project_id == project.id, ExternalLink.system == IntegrationSystem.jira
        )
    ):
        return
    analyst = people["A"]
    story = session.scalar(select(Artifact).where(Artifact.project_id == project.id, Artifact.key == "A-02"))
    try:
        if story is not None:
            integrations.link_existing(session, project, IntegrationSystem.jira, "KRED-118", story, actor=analyst)
            get_simulator(session, IntegrationSystem.jira, project).simulate_remote_change(
                integrations.jira_key(project), "KRED-118"
            )
        integration_proposals.fetch_jira(session, project, actor=analyst)
    except (IntegrationError, HTTPException):  # losowa awaria symulacji — demo bez tej części, bez przerywania startu
        return


def _backdate_question(session: Session, q: StoryQuestion, days: int) -> None:
    when = utcnow() - timedelta(days=days)
    q.created_at = when
    for i, entry in enumerate(q.entries):
        entry.created_at = when + timedelta(hours=i + 1)
    session.flush()


# Sprinty demo (ADR-27): 4–9 po 14 dni, daty względem dnia uruchomienia seeda — zawsze jest sprint zakończony,
# trwający (6) i następny (7). Start Sprintu 7 wypada 4 dni robocze od dziś, więc przy buforze 2 dni robocze termin
# gotowości storek Sprintu 7 jest za 2 dni robocze (B-02 „W analizie” — zbliża się termin z ryzykiem).
SPRINT_NUMBERS = range(4, 10)
NEXT_SPRINT = 7


def sprint_dates(today: date | None = None) -> list[tuple[int, date, date]]:
    start_next = planning.add_workdays(today or planning.today(), 4)
    out = []
    for n in SPRINT_NUMBERS:
        start = start_next + timedelta(days=14 * (n - NEXT_SPRINT))
        out.append((n, start, start + timedelta(days=13)))
    return out


def _sprint(session: Session, project: Project, number: int, start: date, end: date) -> Sprint:
    sprint = Sprint(project_id=project.id, number=number, name=f"Sprint {number}", starts_on=start, ends_on=end)
    session.add(sprint)
    session.flush()
    return sprint


def _ensure_sprint_dates(session: Session, project: Project, lead: User) -> None:
    """Demo po migracji (sprinty z liczb, bez dat — Z12-3): przykładowy projekt dostaje daty sprintów, ale tylko gdy
    żaden sprint nie ma jeszcze dat (nie nadpisujemy planu, który ktoś już ustalił)."""
    existing = {s.number: s for s in planning.project_sprints(session, project.id)}
    if any(s.starts_on for s in existing.values()):
        return
    project.wip_limit = 2  # jak w nowym seedzie: Analityk B ponad limitem (scenariusz demo)
    for n, start, end in sprint_dates():
        if n in existing:
            existing[n].starts_on, existing[n].ends_on = start, end
        else:
            _sprint(session, project, n, start, end)
    audit.record(
        session, workspace_id=project.workspace_id, actor=lead, action="sprint.updated", entity_type="project",
        entity_id=project.id, summary=f"Dane przykładowe: ustawiono daty sprintów {SPRINT_NUMBERS.start}–"
        f"{SPRINT_NUMBERS.stop - 1} w projekcie {project.key}",
    )  # fmt: skip


_STORY = "<h2>Historia użytkownika</h2><p>Jako {rola} chcę {cel}, aby {korzyść}.</p>"

# Startowe szablony storek (iteracja 9, Z-7): nazwa, kiedy używać, szkielet, wymagane sekcje, kryteria,
# min. liczba kryteriów, min. liczba słów treści, sugerowane powiązania. Pola do uzupełnienia w {nawiasach}.
TEMPLATES = [
    (
        "Formularz / ekran",
        "Nowy ekran albo formularz w kanale klienta: pola, walidacje, przejścia między krokami.",
        _STORY + "<h2>Kontekst</h2><p>{gdzie w procesie jest ekran, co go poprzedza}</p>"
        "<h2>Pola i walidacje</h2><ul><li>{pole} — {format} — {wymagalność}</li></ul>",
        ["Kontekst", "Pola i walidacje"],
        [
            "Ekran wyświetla pola: {lista pól}.",
            "Gdy {warunek}, Wnioskodawca przechodzi do kroku {krok}.",
            "Gdy pole {pole} jest niepoprawne, wyświetlany jest komunikat „{komunikat}” i nie można przejść dalej.",
        ],
        3,
        25,
        ["T-WNIOSKODAWCA"],
    ),
    (
        "Integracja z systemem",
        "Wymiana danych z systemem wewnętrznym lub zewnętrznym (BIK, core banking, scoring).",
        _STORY + "<h2>Kontekst</h2><p>{po co integracja, w którym kroku procesu}</p>"
        "<h2>System i interfejs</h2><p>{system, operacja, dane wejściowe i wyjściowe}</p>"
        "<h2>Obsługa błędów</h2><p>{co się dzieje przy braku odpowiedzi lub błędzie systemu}</p>",
        ["Kontekst", "System i interfejs", "Obsługa błędów"],
        [
            "System {system} zwraca {dane} w czasie nie dłuższym niż {czas} s.",
            "Wynik jest zapisywany we wniosku wraz z datą zapytania.",
            "Gdy {system} nie odpowiada w ciągu {czas} s, {zachowanie}.",
        ],
        3,
        30,
        [],
    ),
    (
        "Zmiana parametru biznesowego",
        "Zmiana limitu, progu lub innego parametru (najpierw sprawdź, czy jest już regułą w bibliotece).",
        _STORY + "<h2>Parametr</h2><p>{nazwa, obecna i nowa wartość, zakres}</p>"
        "<h2>Właściciel parametru</h2><p>{kto zatwierdza zmianę i od kiedy obowiązuje}</p>",
        ["Parametr", "Właściciel parametru"],
        ["Parametr {nazwa} ma wartość {wartość} od {data}.", "Wartość spoza zakresu {zakres} jest odrzucana."],
        2,
        20,
        [],
    ),
    (
        "Raport",
        "Zestawienie lub eksport danych dla biznesu, ryzyka albo audytu.",
        _STORY + "<h2>Odbiorca i cel</h2><p>{kto korzysta z raportu i jaką decyzję podejmuje}</p>"
        "<h2>Dane i filtry</h2><p>{kolumny, filtry, sortowanie}</p><h2>Częstotliwość</h2><p>{kiedy i jak dostarczany}</p>",
        ["Odbiorca i cel", "Dane i filtry", "Częstotliwość"],
        [
            "Raport zawiera kolumny: {kolumny}.",
            "Raport jest dostępny {kiedy}.",
            "Gdy brak danych za okres, raport pokazuje komunikat „{komunikat}”.",
        ],
        3,
        25,
        [],
    ),
    (
        "Powiadomienie",
        "Wiadomość do klienta lub pracownika (SMS, e-mail, push) po zdarzeniu w procesie.",
        _STORY + "<h2>Zdarzenie wyzwalające</h2><p>{co powoduje wysłanie}</p>"
        "<h2>Kanał i treść</h2><p>{kanał, odbiorca, treść, zgody wymagane do wysyłki}</p>",
        ["Zdarzenie wyzwalające", "Kanał i treść"],
        [
            "Po {zdarzenie} {odbiorca} otrzymuje {kanał} w ciągu {czas} min.",
            "Gdy wysyłka się nie powiedzie, {zachowanie}.",
        ],
        2,
        20,
        [],
    ),
    (
        "Obsługa błędu",
        "Zachowanie systemu w sytuacji wyjątkowej: niedostępność, błąd danych, przekroczony czas.",
        _STORY + "<h2>Sytuacja błędu</h2><p>{kiedy występuje}</p><h2>Zachowanie systemu</h2><p>{co system robi}</p>"
        "<h2>Komunikat dla użytkownika</h2><p>{treść komunikatu i dalsze kroki}</p>",
        ["Sytuacja błędu", "Zachowanie systemu", "Komunikat dla użytkownika"],
        ["Gdy {sytuacja}, system {zachowanie}.", "Użytkownik widzi komunikat „{komunikat}”."],
        2,
        20,
        [],
    ),
]


def _ensure_templates(session: Session, ws: Workspace, lead: User) -> None:
    """Dodaje brakujące szablony startowe (po nazwie) — bezpieczne przy ponownym uruchomieniu."""
    have = set(session.scalars(select(StoryTemplate.name).where(StoryTemplate.workspace_id == ws.id)))
    for name, description, body, sections, criteria, min_criteria, min_words, links in TEMPLATES:
        if name in have:
            continue
        tsvc.create_template(
            session,
            workspace_id=ws.id,
            actor=lead,
            name=name,
            description=description,
            body=body,
            required_sections=sections,
            criteria=criteria,
            min_criteria=min_criteria,
            min_body_words=min_words,
            suggested_links=links,
        )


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
    _ensure_questions(session, by_key, people)


def _ensure_questions(session: Session, by_key: dict, people: dict) -> None:
    """Dodaje brakujące pytania do biznesu (po treści) — także na bazie z wcześniejszej wersji."""
    for story_key, text_, addressee, priority, status_, entries in QUESTIONS:
        story = by_key.get(story_key)
        if story is None:
            continue
        exists = session.scalar(
            select(StoryQuestion.id).where(StoryQuestion.artifact_id == story.id, StoryQuestion.text == text_)
        )
        if exists:
            continue
        author = people.get(story_key[0], next(iter(people.values())))
        q = qsvc.create_question(
            session,
            story,
            actor=author,
            text=text_,
            addressees=[a.strip() for a in addressee.split(",")],
            priority=priority,
        )
        for kind, entry_text, who in entries:
            qsvc.add_entry(session, story, q, actor=people[who], kind=QuestionEntryKind(kind), text=entry_text)
        if q.status != QuestionStatus(status_):
            qsvc.update_question(session, story, q, {"status": QuestionStatus(status_)}, actor=author)
        _backdate_question(
            session, q, QUESTION_AGE_DAYS[QUESTIONS.index((story_key, text_, addressee, priority, status_, entries))]
        )


if __name__ == "__main__":
    with SessionLocal.begin() as s:
        ws = seed(s, restore=True)
    print("Załadowano dane przykładowe." if ws else f"Przestrzeń „{SLUG}” już istnieje — pominięto.")
