"""Jakość ekstrakcji z transkryptów (ADR-24): status ustalenia, cytat przy kryterium, aktualizacja jako zmiany,
przebieg ustaleń i skrypt oceny na zestawie testowym. Wszystko na symulacji — bez zapytań do prawdziwego modelu."""

import json
from pathlib import Path
from types import SimpleNamespace

from app.ai.context import ExtractionContext
from app.ai.evaluate import EVAL_DIR, evaluate, expected_for, main, to_markdown
from app.ai.validate import ExtractionOut, check
from app.models import ArtifactType
from tests.test_iteration8 import demo, extract_example  # noqa: F401 — fikstura i pomocnik scenariusza demo

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples" / "kredyt-gotowkowy" / "ocena-ekstrakcji"
RECORDINGS = ROOT / "backend" / "app" / "ai" / "recordings" / "ba-transcript-extract"
DATA = Path(__file__).parent / "data"
T07, T08 = "07-warsztat-weryfikacja-danych-klienta", "08-warsztat-podpis-umowy-zmiana-decyzji"
T09 = "09-ponowne-wykorzystanie-danych"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- zestaw testowy i skrypt oceny


def test_zestaw_testowy_zgodny_z_kopia_w_aplikacji():
    names = sorted(p.name for p in EXAMPLES.iterdir() if p.name[0].isdigit())
    assert names == sorted(
        [f"{T07}.md", "07-oczekiwane.json", f"{T08}.md", "08-oczekiwane.json", f"{T09}.md", "09-oczekiwane.json"]
    )
    assert names == sorted(p.name for p in EVAL_DIR.iterdir())
    for name in names:
        assert (EXAMPLES / name).read_bytes() == (EVAL_DIR / name).read_bytes(), name


def test_wzorcowe_wyniki_spelniaja_wszystkie_oczekiwania():
    for name, expected in ((T07, "07-oczekiwane.json"), (T08, "08-oczekiwane.json"), (T09, "09-oczekiwane.json")):
        report = evaluate(_json(RECORDINGS / f"{name}.json"), _json(EVAL_DIR / expected))
        failed = [i["id"] for items in report["sekcje"].values() for i in items if not i["ok"]]
        assert failed == [] and report["wynik"] == 1.0, (name, failed)
        assert report["miary"]["kryteria_bez_cytatu"] == 0 and report["miary"]["storki_ponad_limit"] == 0


def test_ocena_wykrywa_bledy_z_analizy_eksperckiej():
    """Wynik odtworzony z analizy (karty A–H): każdy błąd wskazany przez eksperta jest wykryty."""
    report = evaluate(_json(DATA / "07-wynik-odtworzony-z-analizy.json"), _json(EVAL_DIR / "07-oczekiwane.json"))
    forbidden = {i["id"] for i in report["sekcje"]["zakazane"] if not i["ok"]}
    # PESEL, „każde” ręczne zatwierdzenie, izolacja jako reguła, kanały SMS/e-mail, pełny audyt, obciążenie 2 s
    assert {"Z01", "Z05", "Z06", "Z07", "Z08", "Z10"} <= forbidden
    decisions = {i["id"]: i["ok"] for i in report["sekcje"]["decyzje"]}
    assert not decisions["D06"] and not decisions["D12"] and not decisions["D02"]  # założenie i propozycje
    assert report["miary"]["storki_ponad_limit"] == 1  # B-01 z 10 kryteriami
    assert report["miary"]["kryteria_bez_cytatu"] > 0
    assert report["wynik"] < 0.7


def test_ocena_wykrywa_bledy_przy_zmienianej_decyzji():
    report = evaluate(_json(DATA / "08-wynik-bledny.json"), _json(EVAL_DIR / "08-oczekiwane.json"))
    forbidden = {i["id"] for i in report["sekcje"]["zakazane"] if not i["ok"]}
    assert {"Z01", "Z03", "Z04", "Z06"} <= forbidden
    signing = next(i for i in report["sekcje"]["decyzje"] if i["id"] == "D01")
    assert not signing["ok"] and signing["historia"] == 1  # brak historii zmienianej decyzji
    assert report["miary"]["duplikaty"] == 1
    md = to_markdown(report)
    assert "Trafne decyzje" in md and "❌ **U01**" in md


def test_ocena_wykrywa_uwagi_z_oceny_zrodel_2026_12_20():
    """Wynik Gemini odtworzony ze zrzutów Jakuba: ocena wskazuje to, co wytknęła analiza ekspercka — brak odwołania
    do istniejącego wymagania audytowego, data pozyskania bez „jeśli dostępna” w treści, połączone parametry,
    brakujące pytania (odrzucenie propozycji, wykonalność techniczna, podział B-01). Fałszywej notatki nie powtórzył."""
    report = evaluate(_json(DATA / "09-wynik-odtworzony-ze-zrzutow.json"), _json(EVAL_DIR / "09-oczekiwane.json"))
    failed = {i["id"] for items in report["sekcje"].values() for i in items if not i["ok"]}
    assert {"W02", "Z08", "P06", "P07", "P08", "P10", "P11"} <= failed
    assert not failed & {"W01", "U01", "Z01", "Z02", "Z03", "Z04", "Z05", "Z06", "Z07", "Z09", "Z10"}
    assert report["miary"]["wymyslone_wymagania"] == 1


def test_ocena_z_wiersza_polecen(tmp_path, capsys):
    out = tmp_path / "raport.md"
    main([str(RECORDINGS / f"{T08}.json"), str(EVAL_DIR / "08-oczekiwane.json"), "--md", str(out)])
    assert "22/22" in out.read_text(encoding="utf-8") and "Wynik łączny" in capsys.readouterr().out


def test_oczekiwania_rozpoznawane_po_skrocie_tresci():
    import hashlib

    sha = hashlib.sha256((EVAL_DIR / f"{T07}.md").read_bytes()).hexdigest()
    assert expected_for(sha)["zrodlo"] == f"{T07}.md" and expected_for("inny") is None


# ---------------------------------------------------------------- walidacja (skrypt, bez bazy)


def _ctx(criteria: list[str]) -> ExtractionContext:
    story = SimpleNamespace(id="b01", key="B-01", type=ArtifactType.story, title="Weryfikacja danych klienta")
    return ExtractionContext(
        project=None,
        process=None,
        steps={"S3": SimpleNamespace(id="s3")},
        artifacts={"B-01": story},
        criteria={"B-01": criteria},
    )


FRAGMENTS = {
    1: "To ustawmy 5%. Jak różnica nie przekracza 5%, to zgodne.",
    2: "To wydaje się bezpiecznym założeniem na start, ale potwierdźmy je formalnie.",
    3: "Potrzebujemy wyników: zgodne, potencjalna rozbieżność, niezgodne.",
    4: "Klienta nie sprawdzamy już na liście sankcyjnej, robi to inny system.",
}


def _p(ref, **kw):
    base = {
        "ref": ref,
        "kind": "new_artifact",
        "artifact_type": "story",
        "status": "confirmed",
        "title": f"Propozycja {ref}",
        "citations": [{"fragment": "F-003", "quote": "Potrzebujemy wyników: zgodne"}],
    }
    return {**base, **kw}


def test_walidacja_status_ustalenia_kryteria_z_cytatem_i_scalenie_aktualizacji():
    existing = ["Numer PESEL jest walidowany.", "Klient jest sprawdzany na liście sankcyjnej.", "Wynik jest zapisany."]
    out = ExtractionOut.model_validate(
        {
            "decision_log": [
                {
                    "topic": "Próg",
                    "statement": "5%",
                    "status": "proposed",
                    "final": False,
                    "fragment": "F-001",
                    "quote": "To ustawmy 5%.",
                },
                {
                    "topic": "Próg",
                    "statement": "zmyślone",
                    "status": "confirmed",
                    "final": True,
                    "fragment": "F-001",
                    "quote": "Próg wynosi dziesięć procent",
                },
            ],
            "proposals": [
                # odrzucony pomysł nie staje się propozycją
                _p("N-01", status="rejected"),
                # niepotwierdzona reguła → pytanie do biznesu
                _p(
                    "N-02",
                    artifact_type="rule",
                    status="assumption",
                    title="Osobny zestaw wyników na wniosek",
                    body="Każdy wniosek ma osobny zestaw wyników.",
                    citations=[{"fragment": "F-002", "quote": "bezpiecznym założeniem na start"}],
                ),
                # kryterium bez cytatu usunięte; propozycja zostaje z ostrzeżeniem o statusie
                _p(
                    "N-03",
                    status="proposed",
                    acceptance_criteria=[
                        {
                            "text": "Wynik ma trzy wartości.",
                            "fragment": "F-003",
                            "quote": "zgodne, potencjalna rozbieżność",
                        },
                        {"text": "PESEL ma 11 cyfr.", "fragment": "F-003", "quote": "PESEL ma jedenaście cyfr"},
                    ],
                ),
                # aktualizacja: zastąpienie, usunięcie z cytatem, usunięcie bez cytatu (zostaje), reszta bez zmian
                _p(
                    "N-04",
                    kind="update_artifact",
                    target_key="B-01",
                    title="Weryfikacja danych klienta",
                    acceptance_criteria=[
                        {
                            "text": "Wynik porównania: zgodne, potencjalna rozbieżność, niezgodne.",
                            "fragment": "F-003",
                            "quote": "Potrzebujemy wyników: zgodne, potencjalna rozbieżność, niezgodne.",
                            "replaces": "Wynik jest zapisany.",
                        },
                    ],
                    removed_criteria=[
                        {
                            "text": "Klient jest sprawdzany na liście sankcyjnej.",
                            "fragment": "F-004",
                            "quote": "Klienta nie sprawdzamy już na liście sankcyjnej",
                        },
                        {"text": "Numer PESEL jest walidowany.", "fragment": "F-001", "quote": "brak takiego cytatu"},
                    ],
                ),
                # aktualizacja bez żadnej zmiany → odrzucona
                _p("N-05", kind="update_artifact", target_key="B-01", title="Weryfikacja danych klienta"),
                # storka ponad limit kryteriów → ostrzeżenie
                _p(
                    "N-06",
                    acceptance_criteria=[
                        {"text": f"Kryterium {i}.", "fragment": "F-003", "quote": "potencjalna rozbieżność"}
                        for i in range(4)
                    ],
                ),
                # pytanie „potwierdzone” → otwarte
                _p("N-07", kind="new_question", artifact_type=None, question={"text": "Jaki próg?"}),
            ],
        }
    )
    result = check(out, FRAGMENTS, _ctx(existing), max_criteria=3)
    assert [e["seq"] for e in result.decision_log] == [1] and result.decision_log_dropped == 1
    dropped = {d["ref"]: d["reason"] for d in result.dropped}
    assert "odrzucony w rozmowie" in dropped["N-01"] and "bez zmian" in dropped["N-05"]
    accepted = {c.proposal.ref: c for c in result.accepted}

    rule = accepted["N-02"]
    assert rule.proposal.kind == "new_question" and rule.proposal.artifact_type is None
    assert rule.converted_from == {
        "kind": "new_artifact",
        "artifact_type": "rule",
        "target_key": None,
        "status": "assumption",
    }
    assert rule.proposal.question.text == "Czy potwierdzić: Osobny zestaw wyników na wniosek?"
    assert "założenie" in rule.warnings[0] and "Każdy wniosek" in rule.proposal.rationale

    draft = accepted["N-03"]
    assert [c.text for c in draft.criteria] == ["Wynik ma trzy wartości."]
    assert draft.criteria_dropped == [{"text": "PESEL ma 11 cyfr.", "reason": "brak cytatu, który występuje w źródle"}]
    assert any("propozycja" in w for w in draft.warnings)

    update = accepted["N-04"]
    assert update.merged == [
        "Numer PESEL jest walidowany.",  # usunięcie bez cytatu — kryterium zostaje
        "Wynik porównania: zgodne, potencjalna rozbieżność, niezgodne.",  # zastąpione na swoim miejscu
    ]
    assert [c.text for c in update.removed] == ["Klient jest sprawdzany na liście sankcyjnej."]
    assert "kryterium zostaje" in update.criteria_dropped[0]["reason"]

    assert any("sprawdź, czy ma jeden cel" in w for w in accepted["N-06"].warnings)
    assert accepted["N-07"].proposal.status == "open"


# ---------------------------------------------------------------- scenariusz na danych przykładowych (symulacja)


def test_zestaw_testowy_w_aplikacji_ocena_przebieg_i_aktualizacja_b01(demo):  # noqa: F811
    analyst, project, process, keys = demo
    _, op = extract_example(analyst, project, process, f"{T07}.md")
    summary = op["result_summary"]
    assert op["model"] == "symulacja (nagranie)" and summary["dropped"] == 0
    assert summary["evaluation"]["wynik"] == 1.0 and summary["evaluation"]["niespelnione"] == []
    assert summary["by_status"]["assumption"] == 1 and summary["by_status"]["proposed"] == 2
    log = summary["decision_log"]
    assert len(log) == 32 and log[0]["speaker"] == "Marta Zielińska" and log[0]["start_ms"] is not None
    assert "[OSOBA" not in json.dumps(log, ensure_ascii=False)  # odmaskowane jak cytaty propozycji

    proposals = {p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals", 200).json()}
    b01 = proposals["N-01"]
    assert b01["target"]["key"] == "B-01" and b01["payload"]["finding_status"] == "confirmed"
    criteria = b01["payload"]["acceptance_criteria"]
    assert len(criteria) == 7 and "Klient jest sprawdzany na liście sankcyjnej." in criteria  # nie omawiano — zostaje
    evidence = b01["payload"]["criteria_evidence"]
    assert len(evidence) == 4 and all(e["quote"] and e["seq"] for e in evidence)
    assert proposals["N-12"]["payload"]["finding_status"] == "assumption"
    assert any("propozycja" in w for w in proposals["N-02"]["payload"]["warnings"])

    analyst.post(f"/proposals/{b01['id']}/accept", 200)
    artifact = analyst.get(f"/artifacts/{keys['B-01']['id']}", 200).json()
    assert artifact["attributes"]["acceptance_criteria"] == criteria
    assert artifact["body"].startswith("<p>Jako pracownik weryfikacji")


def test_zmieniana_decyzja_zastepuje_kryterium_i_zachowuje_email(demo):  # noqa: F811
    analyst, project, process, keys = demo
    _, op = extract_example(analyst, project, process, f"{T08}.md")
    assert op["result_summary"]["evaluation"]["wynik"] == 1.0
    signing = [e for e in op["result_summary"]["decision_log"] if e["topic"] == "Sposób podpisu umowy"]
    assert [e["final"] for e in signing] == [False, False, True]
    proposals = {p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals", 200).json()}
    update = proposals["N-01"]
    assert update["payload"]["criteria_evidence"][0]["replaces"] == "Umowa jest podpisywana kodem SMS."
    after = analyst.post(f"/proposals/{update['id']}/accept", 200).json()
    c01 = analyst.get(f"/artifacts/{after['result_artifact_id']}", 200).json()
    ac = c01["attributes"]["acceptance_criteria"]
    assert ac[1] == "Umowa jest podpisywana jednorazowym kodem SMS ważnym 5 minut." and len(ac) == 7
    assert "Umowa jest wysyłana e-mailem." in ac  # propozycja bez odpowiedzi nie usuwa kryterium


def test_walidacja_wskazanie_istniejacego_elementu_i_pominiete_sprawy_otwarte():
    fragments = {
        1: "Mamy już w wymaganiach audytowych wartość przed i po.",
        2: "To aktualizacja istniejącego wymagania audytowego, a nie osobna historia.",
        3: "Pogoda dziś dobra.",
        4: "Nie wiem, czy technicznie mamy to w modelu danych.",
        5: "Kolejna rozmowa o czymś innym.",
        6: "Retencja pozostaje otwarta.",
        7: "Widok klienta zapisuję jako otwarte.",
    }
    out = ExtractionOut.model_validate(
        {
            "proposals": [
                _p(
                    "N-01",
                    artifact_type="nfr",
                    existing_hint="istniejące wymaganie audytowe",
                    citations=[{"fragment": "F-002", "quote": "aktualizacja istniejącego wymagania"}],
                ),
                # przy aktualizacji wskazanie nie ma sensu — pomijane
                _p(
                    "N-02",
                    kind="new_question",
                    artifact_type=None,
                    existing_hint="coś",
                    citations=[{"fragment": "F-006", "quote": "Retencja pozostaje otwarta"}],
                ),
            ],
            "not_extracted": ["F-007: widok klienta to osobny temat"],
        }
    )
    result = check(out, fragments, _ctx([]))
    accepted = {c.proposal.ref: c for c in result.accepted}
    assert any("istniejący element („istniejące wymaganie audytowe”)" in w for w in accepted["N-01"].warnings)
    assert accepted["N-02"].proposal.existing_hint is None
    # F-004: znacznik sprawy otwartej, nikt go nie cytuje (sąsiedzi F-003 i F-005 też nie); F-006 cytowany,
    # F-007 wymieniony w not_extracted
    assert [o["seq"] for o in result.open_uncovered] == [4]


def test_wzorcowy_wynik_09_bez_pominietych_spraw_otwartych():
    """Na wzorcowym wyniku 09 skrypt nie zgłasza pominiętych spraw otwartych, a na wyniku odtworzonym ze zrzutów —
    zgłasza m.in. wykonalność techniczną (F-042) i odrzucenie propozycji (F-191)."""
    from app.services.parsing import parse

    parsed = parse(f"{T09}.md", (EVAL_DIR / f"{T09}.md").read_text(encoding="utf-8"))
    fragments = {i: f.text for i, f in enumerate(parsed.fragments, 1)}
    story = SimpleNamespace(id="b01", key="B-01", type=ArtifactType.story, title="Weryfikacja danych klienta")
    ctx = ExtractionContext(
        project=None,
        process=None,
        steps={"S3": SimpleNamespace(id="s3")},
        artifacts={"B-01": story},
        criteria={"B-01": []},
    )
    model = _json(RECORDINGS / f"{T09}.json")["output"]
    result = check(ExtractionOut.model_validate(model), fragments, ctx)
    assert result.dropped == [] and result.decision_log_dropped == 0
    assert result.open_uncovered == []
    gemini = _json(DATA / "09-wynik-odtworzony-ze-zrzutow.json")
    seqs = {o["seq"] for o in check(ExtractionOut.model_validate(gemini), fragments, ctx).open_uncovered}
    assert {42, 191} <= seqs


def test_zestaw_testowy_09_w_aplikacji(demo):  # noqa: F811
    """Transkrypt 09 w aplikacji (symulacja): ocena 100%, notatka końcowa pominięta, ostrzeżenie o istniejącym
    wymaganiu audytowym spoza kontekstu, bez pominiętych spraw otwartych."""
    analyst, project, process, keys = demo
    _, op = extract_example(analyst, project, process, f"{T09}.md")
    summary = op["result_summary"]
    assert op["model"] == "symulacja (nagranie)" and summary["dropped"] == 0
    assert summary["evaluation"]["wynik"] == 1.0, summary["evaluation"]["niespelnione"]
    assert summary["open_uncovered"] == []
    assert any(n.startswith("F-227") for n in summary["not_extracted"])
    proposals = {p["ref"]: p for p in analyst.get(f"/projects/{project['id']}/proposals", 200).json()}
    audit = proposals["N-03"]["payload"]
    assert "wymaganie audytowe" in audit["existing_hint"]
    assert any("istniejący element" in w for w in audit["warnings"])
    assert proposals["N-01"]["target"]["key"] == "B-01"
