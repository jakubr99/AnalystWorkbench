"""Iteracja 8: źródła, maskowanie, operacje AI w tle, skrzynka propozycji i pochodzenie (ADR-19, ADR-20)."""

import json
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest

from app.ai.context import ExtractionContext
from app.ai.provider import AiRequest, AiUsage, cost_of, get_provider
from app.ai.providers.anthropic import AnthropicProvider
from app.ai.providers.simulated import RECORDINGS, SimulatedProvider, heuristic
from app.ai.skills import load_skill
from app.ai.validate import ExtractionOut, check
from app.config import Settings, get_settings
from app.db import SessionLocal, utcnow
from app.models import AiOperation, AiOperationStatus
from app.seed.kredyt import seed
from app.services import ai_operations
from app.services.masking import Masker, pesel_checksum_ok
from app.services.parsing import parse
from app.services.sources import EXAMPLES, EXAMPLES_DIR, example_path

ROOT = Path(__file__).resolve().parents[2]


def run_queue() -> list[AiOperation]:
    done = []
    with SessionLocal.begin() as s:
        while (op := ai_operations.run_next_operation(s)) is not None:
            done.append(op)
    return done


@pytest.fixture
def demo(as_user):
    """Dane przykładowe (proces kredytowy, A-01…, R-01…) i analityk A."""
    with SessionLocal.begin() as s:
        seed(s)
    analyst = as_user("analityk.a@bank.example.com")
    ws = analyst.get("/me", 200).json()["workspaces"][0]
    project = analyst.get(f"/workspaces/{ws['id']}/projects", 200).json()[0]
    process = analyst.get(f"/projects/{project['id']}/processes", 200).json()[0]
    keys = {a["key"]: a for a in analyst.get(f"/projects/{project['id']}/artifacts?include_workspace=true", 200).json()}
    return analyst, project, process, keys


def extract_example(api, project, process, name):
    source = api.post(
        f"/projects/{project['id']}/sources/examples/{name}", 201, json={"process_id": process["id"]}
    ).json()
    op = api.post(f"/sources/{source['id']}/extract", 202, json={}).json()
    assert op["status"] == "queued"
    run_queue()
    return source, api.get(f"/ai-operations/{op['id']}", 200).json()


# ---------------------------------------------------------------- skrypty (bez bazy)


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_przyklady_dziela_sie_na_fragmenty_z_mowca_i_czasem(name):
    parsed = parse(name, example_path(name).read_text(encoding="utf-8"))
    assert len(parsed.fragments) >= 15
    # Transkrypt z Worda (zestaw testowy oceny) ma też metryczkę i notatki — fragmenty bez mówcy i czasu.
    spoken = [f for f in parsed.fragments if f.start_ms is not None] if name.endswith(".md") else parsed.fragments
    assert len(spoken) >= 15 and all(f.speaker and f.start_ms is not None and f.text for f in spoken)
    assert [f.seq for f in parsed.fragments] == list(range(1, len(parsed.fragments) + 1))


def test_parsowanie_tekstu_z_mowcami_i_akapitow():
    lines = parse(
        None,
        "Uczestnicy: Anna Nowak, Jan Wiśniewski\nAnna Nowak: Klient musi podać dochód.\n"
        "Jan Wiśniewski: Ile miesięcy wstecz?\nAnna Nowak: Sześć.",
    )
    assert lines.format == "speaker_lines"
    assert [f.speaker for f in lines.fragments] == ["Anna Nowak", "Jan Wiśniewski", "Anna Nowak"]
    assert lines.meta["participants"] == ["Anna Nowak", "Jan Wiśniewski"]
    paragraphs = parse("notatka.md", "# Notatka\n\nPierwszy akapit.\n\nDrugi akapit\nw dwóch wierszach.")
    assert [f.text for f in paragraphs.fragments] == [
        "# Notatka",
        "Pierwszy akapit.",
        "Drugi akapit w dwóch wierszach.",
    ]


def test_maskowanie_danych_osobowych_i_odmaskowanie():
    m = Masker(people=["Katarzyna Lis", "Marta Zielińska"])
    text = (
        "Katarzyna Lis: klient, pan Jan Kowalski, PESEL 85010112340, telefon 600 100 200, "
        "mail jan.kowalski@example.com, rachunek PL61 1090 1014 0000 0712 1981 2874, dowód ABC123456. Marta, zapisz."
    )
    masked = m.mask(text)
    for secret in (
        "Katarzyna Lis",
        "Jan Kowalski",
        "85010112340",
        "600 100 200",
        "jan.kowalski@",
        "1090 1014",
        "ABC123456",
        "Marta,",
    ):
        assert secret not in masked
    assert "[PESEL-1]" in masked and "[TELEFON-1]" in masked and "[EMAIL-1]" in masked and "[NRB-1]" in masked
    assert masked.count("[OSOBA-") == 3  # pełne nazwisko, „pan …”, samo imię uczestnika = ta sama osoba
    assert m.mask("Marta Zielińska") == m.mask("Marta")  # ten sam znacznik dla tej samej osoby
    # Odmaskowanie przywraca dane; samo imię uczestnika wraca jako pełne imię i nazwisko.
    restored = text.replace("Marta,", "Marta Zielińska,")
    assert m.unmask(masked) == restored
    assert m.unmask({"a": [masked]}) == {"a": [restored]}
    assert not pesel_checksum_ok("85010112340") and pesel_checksum_ok("44051401359")


def _ctx():
    from types import SimpleNamespace

    return ExtractionContext(project=None, process=None, steps={"S1": SimpleNamespace(id="s1")}, artifacts={})


def test_walidacja_odrzuca_zmyslone_cytaty_i_nieznane_kroki():
    def prop(ref, quote, step="S1", fragment="F-001"):
        return {
            "ref": ref,
            "kind": "new_artifact",
            "artifact_type": "story",
            "title": f"Storka {ref}",
            "step": step,
            "citations": [{"fragment": fragment, "quote": quote}],
            "confidence": 1.7,
        }

    out = ExtractionOut.model_validate(
        {
            "proposals": [
                prop("N-01", "klient   MOŻE wrócić do wniosku"),  # białe znaki i wielkość liter bez znaczenia
                prop("N-02", "Wniosek wygasa automatycznie po roku"),  # zmyślony
                prop("N-03", "klient może wrócić", fragment="F-099"),  # nieistniejący fragment
                prop("N-04", "przez trzydzieści dni", step="S9"),  # nieznany krok → do przypisania
            ]
        }
    )
    result = check(out, {1: "Klient może wrócić do wniosku przez trzydzieści dni."}, _ctx())
    assert [c.proposal.ref for c in result.accepted] == ["N-01", "N-04"]
    assert [c.step_code for c in result.accepted] == ["S1", None]
    assert result.accepted[0].proposal.confidence == 1.0
    assert {d["ref"] for d in result.dropped} == {"N-02", "N-03"}


def test_skill_i_nagrania_sa_spojne_z_przykladami():
    skill = load_skill("ba-transcript-extract")
    assert len(skill.version) == 12 and "Zasady ekstrakcji" in skill.system_prompt()
    assert skill.schema["required"] == ["decision_log", "proposals", "not_extracted", "assumptions"]
    # Kopia schematu i opisu skilla jest w repozytorium w jednym miejscu (skills/), nagrania wskazują istniejące pliki.
    assert (ROOT / "skills" / "ba-transcript-extract" / "schema.json").is_file()
    for path in (RECORDINGS / "ba-transcript-extract").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        import hashlib

        assert hashlib.sha256(example_path(data["source_file"]).read_bytes()).hexdigest() == data["content_sha256"]
        ExtractionOut.model_validate(data["output"])


def test_heurystyka_symulacji_zawsze_z_cytatem():
    result = heuristic(
        {
            1: "Klient musi podać dochód netto. Ile miesięcy historii bierzemy pod uwagę?",
            2: "RRSO to rzeczywista roczna stopa oprocentowania kredytu.",
        }
    )
    kinds = [(p["kind"], p["artifact_type"]) for p in result["proposals"]]
    assert kinds == [("new_artifact", "story"), ("new_question", None), ("new_artifact", "term")]
    assert all(p["citations"][0]["quote"] for p in result["proposals"])
    response = SimulatedProvider(get_settings()).complete(
        AiRequest("x", "v", "large", "system", "user", {}, 100, meta={"fragments": {1: "Klient musi podać dochód."}})
    )
    assert response.model == "symulacja (heurystyka)" and response.usage.input_tokens > 0


def test_koszt_z_tabeli_cen():
    usage = AiUsage(input_tokens=1_000_000, output_tokens=100_000, cache_read_tokens=1_000_000)
    assert cost_of("claude-opus-5-5", usage) == pytest.approx(4.0 + 2.0 + 0.2)
    assert cost_of("nieznany-model", usage) is None


# ---------------------------------------------------------------- adapter Anthropic (sieć zastąpiona nagraniem)


def _anthropic(handler) -> AnthropicProvider:
    settings = Settings(ai_provider="anthropic", ai_api_key="test-key")
    return AnthropicProvider(settings, transport=httpx.MockTransport(handler))


def _request() -> AiRequest:
    return AiRequest("ba-transcript-extract", "abc", "large", "SKILL", "ŹRÓDŁO", {"type": "object"}, 1000)


def test_adapter_anthropic_buduje_zapytanie_i_czyta_zuzycie():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["headers"], seen["body"] = request.headers, json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "model": "claude-opus-5-5",
                "stop_reason": "end_turn",
                "content": [
                    {"type": "text", "text": json.dumps({"proposals": [], "not_extracted": [], "assumptions": []})}
                ],
                "usage": {
                    "input_tokens": 1200,
                    "output_tokens": 300,
                    "cache_read_input_tokens": 800,
                    "cache_creation_input_tokens": 0,
                },
            },
        )

    response = _anthropic(handler).complete(_request())
    assert seen["headers"]["x-api-key"] == "test-key" and seen["headers"]["anthropic-version"]
    body = seen["body"]
    assert body["model"] == "claude-opus-5-5"
    assert body["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert body["output_config"]["format"] == {"type": "json_schema", "schema": {"type": "object"}}
    assert response.content == {"proposals": [], "not_extracted": [], "assumptions": []}
    assert (response.usage.input_tokens, response.usage.output_tokens, response.usage.cache_read_tokens) == (
        1200,
        300,
        800,
    )


@pytest.mark.parametrize(("code", "fragment"), [(401, "klucz API"), (429, "limit zapytań"), (529, "niedostępny")])
def test_adapter_anthropic_bledy_po_polsku(code, fragment):
    from app.ai.provider import AiError

    with pytest.raises(AiError, match=fragment):
        _anthropic(lambda r: httpx.Response(code, json={"error": {"message": "x"}})).complete(_request())


def test_adapter_anthropic_odmowa_modelu():
    from app.ai.provider import AiError

    refusal = {"model": "claude-opus-5-5", "stop_reason": "refusal", "content": [], "usage": {}}
    with pytest.raises(AiError, match="odmówił"):
        _anthropic(lambda r: httpx.Response(200, json=refusal)).complete(_request())


def test_kontrakt_dostawcow():
    """Ten sam kontrakt dla każdego adaptera — podstawa wymienności dostawcy (iteracja 11)."""
    ok = {"model": "m", "stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}], "usage": {}}
    for provider in (SimulatedProvider(get_settings()), _anthropic(lambda r: httpx.Response(200, json=ok))):
        assert provider.name and provider.model_for("large")
        response = provider.complete(_request())
        assert isinstance(response.content, dict) and response.usage is not None
    assert get_provider().name == "simulated"


# ---------------------------------------------------------------- źródła i uprawnienia (PostgreSQL)


def test_wgranie_zrodla_duplikat_i_nieobslugiwany_format(owner, project, process):
    vtt = (EXAMPLES_DIR / "04-warsztat-it-core-umowa.vtt").read_bytes()
    files = {"file": ("warsztat.vtt", vtt, "text/vtt")}
    source = owner.post(
        f"/projects/{project['id']}/sources", 201, files=files, data={"process_id": process["id"]}
    ).json()
    assert source["kind"] == "transcript" and source["fragment_count"] == 26
    assert source["title"] == "warsztat" and source["meta"]["date"] == "2026-12-08"
    # Ta sama treść bez propozycji → ponowny podział aktualnym parserem (to samo źródło), wycofane → 409.
    again = owner.post(f"/projects/{project['id']}/sources", 201, files=files).json()
    assert again["id"] == source["id"] and again["fragment_count"] == 26
    owner.post(f"/sources/{source['id']}/archive", 200)
    duplicate = owner.post(f"/projects/{project['id']}/sources", 409, files=files).json()
    assert "już w projekcie" in duplicate["detail"]
    docx = owner.post(f"/projects/{project['id']}/sources", 422, files={"file": ("spec.docx", b"x", "application/x")})
    assert "Obsługiwane: VTT, SRT, TXT, MD" in docx.json()["detail"]
    big = owner.post(f"/projects/{project['id']}/sources", 413, files={"file": ("d.txt", b"a" * (2 * 1024 * 1024 + 1))})
    assert "2 MB" in big.json()["detail"]
    note = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": "Klient musi podać dochód."})
    # Tytuł wklejonego tekstu: rodzaj i data, nie pierwszy wiersz (bywa danymi osobowymi; przegląd 0.19.1, nr 1).
    assert note.json()["kind"] == "note" and note.json()["title"] == f"Notatka {date.today():%d.%m.%Y}"
    detail = owner.get(f"/sources/{source['id']}", 200).json()
    assert detail["fragments"][0]["speaker"] == "Joanna Wójcik"
    masked = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    assert masked["fragments"][0]["speaker"].startswith("[OSOBA-") and masked["replacements"]["OSOBA"] >= 3
    history = owner.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    assert any(e["action"] == "source.created" and "26 fragmentów" in e["summary"] for e in history)


def test_uprawnienia_zrodel_i_propozycji(owner, project, process, add_member, as_user):
    add_member("czytelnik@bank.example.com", "viewer")
    add_member("kontrybutor@bank.example.com", "contributor")
    viewer, contributor = as_user("czytelnik@bank.example.com"), as_user("kontrybutor@bank.example.com")
    stranger, admin = as_user("obcy@bank.example.com"), as_user("admin@bank.example.com")
    source = owner.post(
        f"/projects/{project['id']}/sources/text", 201, json={"text": "Klient musi podać dochód."}
    ).json()
    owner.post(f"/sources/{source['id']}/extract", 202)
    (op,) = run_queue()
    assert op.status == AiOperationStatus.succeeded, op.error
    assert op.result_summary["proposed"] == 1, op.result_summary
    assert viewer.get(f"/projects/{project['id']}/sources", 200).json()[0]["pending_proposals"] == 1
    viewer.get(f"/projects/{project['id']}/proposals", 403)  # cytaty dosłowne — jak treść źródła (Z8-6)
    assert viewer.get(f"/projects/{project['id']}/proposals/count", 200).json() == 1
    proposal = contributor.get(f"/projects/{project['id']}/proposals", 200).json()[0]
    viewer.get(f"/sources/{source['id']}", 403)  # treść źródła tylko od kontrybutora (Z8-6)
    contributor.get(f"/sources/{source['id']}", 200)
    viewer.post(f"/projects/{project['id']}/sources/text", 403, json={"text": "x"})
    contributor.post(f"/sources/{source['id']}/extract", 403)
    contributor.post(f"/proposals/{proposal['id']}/accept", 403)
    stranger.get(f"/projects/{project['id']}/proposals", 404)
    stranger.get(f"/sources/{source['id']}", 404)
    admin.get(f"/sources/{source['id']}", 404)  # administrator systemu nie widzi treści (ADR-16)


# ---------------------------------------------------------------- scenariusz demo na danych przykładowych


def test_ekstrakcja_z_nagrania_i_decyzje(demo):
    analyst, project, process, keys = demo
    examples = analyst.get(f"/projects/{project['id']}/sources/examples", 200).json()
    assert len(examples) == 10 and examples[0]["loaded_source_id"] is None
    source, op = extract_example(analyst, project, process, "01-warsztat-produkt-kanal-cyfrowy.vtt")
    assert op["status"] == "succeeded" and op["model"] == "symulacja (nagranie)" and op["cost"] == 0
    assert op["result_summary"]["proposed"] == 8 and op["result_summary"]["dropped"] == 1  # zmyślony cytat N-09
    assert op["skill_version"] and op["input_tokens"] > 0 and op["decisions"] == {"pending": 8}

    proposals = {p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals", 200).json()}
    assert len(proposals) == 8
    story = proposals["N-03"]
    assert story["kind"] == "new_artifact" and story["artifact_type"] == "story"
    assert story["citations"][0]["speaker"] == "Katarzyna Lis" and story["citations"][0]["start_ms"] == 152100
    update = proposals["N-07"]
    assert update["target"]["key"] == "A-04" and not update["target"]["changed_since"]
    # Dane osobowe klienta nie trafiły do żadnej propozycji.
    assert "85010112340" not in json.dumps(list(proposals.values()), ensure_ascii=False)

    # Akceptacja storki → na tablicy z pochodzeniem AI.
    accepted = analyst.post(f"/proposals/{story['id']}/accept", 200).json()
    # Klucz z inicjałem właściciela (A-05), jak podpowiada interfejs.
    assert accepted["status"] == "accepted" and accepted["result_artifact_key"] == "A-05"
    created = analyst.get(f"/artifacts/{accepted['result_artifact_id']}", 200).json()
    assert created["step_id"] == next(s["id"] for s in process["steps"] if s["code"] == "S1")
    assert (
        created["attributes"]["acceptance_criteria"][1]
        == "Wnioskodawca może wrócić do przerwanego wniosku przez 30 dni."
    )
    versions = analyst.get(f"/artifacts/{created['id']}/versions", 200).json()
    assert versions[0]["origin"] == "ai" and versions[0]["change_note"].startswith("Z propozycji AI")
    provenance = analyst.get(f"/artifacts/{created['id']}/provenance", 200).json()
    assert provenance[0]["source_title"].startswith("Warsztat z Produktem")
    assert provenance[0]["operation"]["provider"] == "simulated" and provenance[0]["decided_by_name"]

    # Pytanie do proponowanej storki, której jeszcze nie zaakceptowano → 409; po akceptacji — pytanie w storce.
    push_question = proposals["N-05"]
    blocked = analyst.post(f"/proposals/{push_question['id']}/accept", 409).json()
    assert "najpierw ją zaakceptuj" in blocked["detail"]
    push_story = analyst.post(f"/proposals/{proposals['N-04']['id']}/accept", 200).json()
    analyst.post(f"/proposals/{push_question['id']}/accept", 200)
    questions = analyst.get(f"/artifacts/{push_story['result_artifact_id']}/questions", 200).json()
    assert questions[0]["addressees"] == ["Compliance"] and questions[0]["priority"] == "wysoki"

    # Popraw i akceptuj → status „zaakceptowana z poprawką”.
    limit_q = proposals["N-06"]
    edited = analyst.post(
        f"/proposals/{limit_q['id']}/accept",
        200,
        json={"payload": {"question": {"text": "Który limit obowiązuje: 50 000 czy 80 000 zł?"}}},
    ).json()
    assert edited["status"] == "edited"
    a01_questions = analyst.get(f"/artifacts/{keys['A-01']['id']}/questions", 200).json()
    assert any(q["text"] == "Który limit obowiązuje: 50 000 czy 80 000 zł?" for q in a01_questions)

    # Odrzucenie z powodem.
    rejected = analyst.post(f"/proposals/{proposals['N-02']['id']}/reject", 200, json={"reason": "już zadane"}).json()
    assert rejected["status"] == "rejected" and rejected["decision_note"] == "już zadane"
    analyst.post(f"/proposals/{proposals['N-02']['id']}/accept", 409)

    # Aktualizacja storki → nowa wersja z pochodzeniem AI.
    analyst.post(f"/proposals/{update['id']}/accept", 200)
    a04 = analyst.get(f"/artifacts/{keys['A-04']['id']}", 200).json()
    assert a04["current_version"] == keys["A-04"]["current_version"] + 1
    assert "aplikacja nie wylicza jej ponownie" in " ".join(a04["attributes"]["acceptance_criteria"])

    op = analyst.get(f"/ai-operations/{op['id']}", 200).json()
    assert op["decisions"] == {"accepted": 4, "edited": 1, "rejected": 1, "pending": 2}
    history = analyst.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    actions = [e["action"] for e in history]
    for action in ("ai_operation.finished", "proposal.accepted", "proposal.edited", "proposal.rejected"):
        assert action in actions
    finished = next(e for e in history if e["action"] == "ai_operation.finished")
    assert "8 propozycji, 1 odrzucone przez walidację" in finished["summary"]
    created_event = next(e for e in history if e["action"] == "artifact.created" and e["entity_id"] == created["id"])
    assert created_event["actor_type"] == "ai"


def test_decyzja_komitetu_aktualizuje_regule_i_oznacza_storki(demo):
    analyst, project, process, keys = demo
    _, op = extract_example(analyst, project, process, "05-komitet-produktowy-decyzje.txt")
    proposals = {
        p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals?operation_id={op['id']}", 200).json()
    }
    assert proposals["N-01"]["target"]["key"] == "R-01"
    decision = proposals["N-02"]
    # Zbiorczo: aktualizacja reguły i nowa decyzja w jednej transakcji.
    done = analyst.post(
        f"/projects/{project['id']}/proposals/decisions",
        200,
        json={
            "items": [{"id": proposals["N-01"]["id"], "action": "accept"}, {"id": decision["id"], "action": "accept"}]
        },
    ).json()
    assert done["failed"] == []
    done = done["done"]
    assert [d["status"] for d in done] == ["accepted", "accepted"]
    assert done[1]["result_artifact_key"] == "D-01"
    r01 = analyst.get(f"/artifacts/{keys['R-01']['id']}", 200).json()
    assert r01["title"] == "Maksymalna kwota kredytu w kanale online wynosi 60 000 zł."
    flagged = analyst.get(f"/projects/{project['id']}/artifacts?review_required=true", 200).json()
    assert {"A-01", "A-04", "B-03"} <= {a["key"] for a in flagged}  # propagacja aktualności

    # Cel zmienił się po powstaniu propozycji → zmiana przenoszona na aktualną wersję (przegląd 0.19.1, nr 15).
    a01_id = keys["A-01"]["id"]
    a01 = analyst.patch(f"/artifacts/{a01_id}", 200, json={"title": "Rozpoczęcie wniosku w aplikacji"}).json()
    stale = analyst.get(f"/projects/{project['id']}/proposals", 200).json()
    n03 = next(p for p in stale if p["ref"] == "N-03")
    assert n03["target"]["changed_since"]
    moved = analyst.post(f"/proposals/{n03['id']}/accept", 200).json()
    assert moved["status"] == "accepted"
    versions = analyst.get(f"/artifacts/{keys['A-01']['id']}/versions", 200).json()
    assert versions[-1]["version"] == a01["current_version"] + 1
    assert "przeniesiono z wersji" in versions[-1]["change_note"]


def test_ponowna_ekstrakcja_w_toku_i_przerwana_operacja(demo):
    analyst, project, process, _ = demo
    source = analyst.post(
        f"/projects/{project['id']}/sources/examples/06-refinement-zespol-deweloperski.vtt", 201
    ).json()
    op = analyst.post(f"/sources/{source['id']}/extract", 202).json()
    assert "już trwa" in analyst.post(f"/sources/{source['id']}/extract", 409).json()["detail"]
    with SessionLocal.begin() as s:
        row = s.get(AiOperation, op["id"])
        row.status, row.started_at = AiOperationStatus.running, utcnow() - timedelta(hours=1)
    with SessionLocal.begin() as s:
        assert ai_operations.fail_stale(s) == 1
    failed = analyst.get(f"/ai-operations/{op['id']}", 200).json()
    assert failed["status"] == "failed" and "uruchom ekstrakcję ponownie" in failed["error"]
    # Heurystyka symulacji dla transkryptu bez nagrania — propozycje z niską pewnością i cytatem.
    analyst.post(f"/sources/{source['id']}/extract", 202)
    (done,) = run_queue()
    assert done.status == AiOperationStatus.succeeded and done.model == "symulacja (heurystyka)"
    proposals = analyst.get(f"/projects/{project['id']}/proposals?source_id={source['id']}", 200).json()
    assert proposals and all(p["confidence"] == 0.3 and p["citations"] for p in proposals)


def test_szacunek_i_potwierdzenie_kosztu_u_prawdziwego_dostawcy(demo, monkeypatch):
    analyst, project, process, _ = demo
    source = analyst.post(f"/projects/{project['id']}/sources/examples/02-warsztat-ryzyko-scoring.srt", 201).json()
    estimate = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert (
        estimate["provider"] == "simulated" and estimate["estimated_cost"] == 0 and not estimate["needs_confirmation"]
    )
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_provider", "anthropic")
    monkeypatch.setattr(settings, "ai_api_key", "test-key")
    monkeypatch.setattr(settings, "ai_confirm_above_tokens", 100)
    monkeypatch.setattr(settings, "integrations_mode", "off")  # ADR-34: inaczej AI w symulacji
    estimate = analyst.get(f"/sources/{source['id']}/estimate", 200).json()
    assert estimate["model"] == "claude-opus-5-5" and estimate["estimated_cost"] > 0 and estimate["needs_confirmation"]
    assert "Potwierdź uruchomienie" in analyst.post(f"/sources/{source['id']}/extract", 409, json={}).json()["detail"]
    analyst.post(f"/sources/{source['id']}/extract", 202, json={"confirm_estimate": True})
    status = analyst.get("/ai/status", 200).json()
    assert status["provider"] == "anthropic" and "Anthropic" in status["mode_label"]


def test_wycofanie_zrodla(demo, as_user):
    analyst, project, _, _ = demo
    source = analyst.post(f"/projects/{project['id']}/sources/text", 201, json={"text": "Notatka ze spotkania."}).json()
    as_user("analityk.b@bank.example.com").post(f"/sources/{source['id']}/archive", 403)
    analyst.post(f"/sources/{source['id']}/archive", 200)
    assert analyst.get(f"/projects/{project['id']}/sources", 200).json() == []
    assert len(analyst.get(f"/projects/{project['id']}/sources?archived=true", 200).json()) == 1
    analyst.post(f"/sources/{source['id']}/extract", 409)


def test_decyzje_zbiorcze_z_wyborem_kroku_i_bledem_jednej_karty(demo):
    """Przegląd 0.19.1, nr 4: zbiorcza akceptacja bierze krok z karty, a błąd jednej nie przekreśla pozostałych."""
    analyst, project, process, _ = demo
    extract_example(analyst, project, process, "01-warsztat-produkt-kanal-cyfrowy.vtt")
    proposals = {p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals", 200).json()}
    s3 = next(s["id"] for s in process["steps"] if s["code"] == "S3")
    result = analyst.post(
        f"/projects/{project['id']}/proposals/decisions",
        200,
        json={
            "items": [
                {"id": proposals["N-03"]["id"], "action": "accept", "step_id": s3},
                # pytanie do proponowanej storki, której nie przyjęto — błąd tylko tej karty
                {"id": proposals["N-05"]["id"], "action": "accept"},
                {"id": proposals["N-02"]["id"], "action": "reject", "reason": "duplikat"},
            ]
        },
    ).json()
    assert [d["status"] for d in result["done"]] == ["accepted", "rejected"]
    assert [f["id"] for f in result["failed"]] == [proposals["N-05"]["id"]]
    assert "najpierw ją zaakceptuj" in result["failed"][0]["message"]
    created = analyst.get(f"/artifacts/{result['done'][0]['result_artifact_id']}", 200).json()
    assert created["step_id"] == s3  # krok wybrany na karcie, nie podpowiedź AI (S1)
    still = analyst.get(f"/projects/{project['id']}/proposals", 200).json()
    assert proposals["N-05"]["id"] in {p["id"] for p in still}  # czeka dalej
