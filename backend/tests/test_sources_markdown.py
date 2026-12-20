"""Transkrypt w Markdown z Worda/pandoc (fikcyjny, z prawdziwego warsztatu Jakuba): mówcy, czas, czat, notatki,
metryczka i maskowanie uczestników."""

from pathlib import Path

from app.services.masking import Masker
from app.services.parsing import parse, unmarkdown

SAMPLE = Path(__file__).parent / "data" / "transkrypt-markdown-pandoc.md"
PEOPLE = ["Piotr Nowak", "Marta Zielińska", "Anna Kaczmarek", "Tomasz Wójcik", "Ewa Lewandowska"]


def test_zdejmuje_znaczniki_pandoc():
    line = r"**\[10:00:31\] Marta Zielińska (BA):** Tak." + "\\"
    assert unmarkdown(line) == "[10:00:31] Marta Zielińska (BA): Tak."


def test_rozpoznaje_wypowiedzi_czat_i_notatki():
    parsed = parse("warsztat.md", SAMPLE.read_text())
    assert parsed.format == "timestamped"
    frags = parsed.fragments
    assert frags[0].speaker is None and "Temat: Usprawnienie weryfikacji danych klienta" in frags[0].text
    second = frags[1]
    assert (second.speaker, second.start_ms) == ("Piotr Nowak", (10 * 3600 + 4) * 1000)
    assert second.text.endswith("transkrypcja już chyba działa.")  # wypowiedź złamana na 3 wiersze
    marta = frags[2]
    assert marta.speaker == "Marta Zielińska" and "**" not in marta.text and "\\" not in marta.text
    chat = [f for f in frags if f.text.startswith("[czat]")]
    assert [f.speaker for f in chat] == ["Piotr Nowak", "Anna Kaczmarek", "Marta Zielińska"]
    notes = frags[-1]
    assert notes.speaker is None and notes.text.startswith("[Notatki po spotkaniu")
    assert "retencja" in notes.text
    assert parsed.meta["roles"] == {"Marta Zielińska": "BA"}
    assert set(parsed.meta["participants"]) == set(PEOPLE)  # lista złamana na kilka wierszy + organizator


def test_maskuje_uczestnikow_z_metryczki_i_mowcow():
    parsed = parse("warsztat.md", SAMPLE.read_text())
    masker = Masker(people=parsed.meta["participants"] + parsed.meta["speakers"])
    masked = [masker.mask(f.text) for f in parsed.fragments] + [
        masker.mask_speaker(f.speaker) or "" for f in parsed.fragments
    ]
    blob = "\n".join(masked)
    for person in PEOPLE:
        assert person not in blob and person.split()[0] not in blob
    assert masker.replacements["OSOBA"] == len(PEOPLE)


def test_wklejony_tekst_przez_api_to_transkrypt_z_maskowaniem(owner, project):
    source = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": SAMPLE.read_text()}).json()
    assert source["kind"] == "transcript"
    detail = owner.get(f"/sources/{source['id']}", 200).json()
    assert detail["fragments"][1]["speaker"] == "Piotr Nowak" and detail["fragments"][1]["start_ms"] == 36004000
    masked = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    assert masked["replacements"]["OSOBA"] == len(PEOPLE)
    assert all("Nowak" not in (f["speaker"] or "") + f["text"] for f in masked["fragments"])


def test_podglad_przed_importem_bez_zapisu(owner, project):
    preview = owner.post(f"/projects/{project['id']}/sources/analyze-text", 200, json={"text": SAMPLE.read_text()})
    data = preview.json()
    assert data["format"] == "timestamped" and data["is_transcript"] and data["fragment_count"] == 13
    assert set(data["people_to_mask"]) == set(PEOPLE) and data["replacements"]["OSOBA"] == len(PEOPLE)
    assert data["warnings"] == [] and data["sample"][1]["speaker"] == "Piotr Nowak"
    assert owner.get(f"/projects/{project['id']}/sources", 200).json() == []  # nic nie zapisano

    plain = owner.post(
        f"/projects/{project['id']}/sources/analyze-text", 200, json={"text": "Spotkanie o dochodach.\n\nBez mówców."}
    ).json()
    assert plain["format"] == "paragraphs" and not plain["is_transcript"] and len(plain["warnings"]) == 2

    files = {"file": ("warsztat.md", SAMPLE.read_bytes(), "text/markdown")}
    assert owner.post(f"/projects/{project['id']}/sources/analyze", 200, files=files).json()["fragment_count"] == 13
    owner.post(f"/projects/{project['id']}/sources/analyze", 422, files={"file": ("a.docx", b"x", "application/x")})


def test_reczne_dopisanie_osob_do_maskowania(owner, project, add_member, as_user):
    text = "Notatka: Jan Kowalski z Operacji zgłosił problem.\n\nKarolina Nowicka potwierdziła."
    source = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
    before = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    assert "Jan Kowalski" in before["fragments"][0]["text"]
    assert {"Jan Kowalski", "Karolina Nowicka"} <= set(before["suggestions"])  # podpowiedzi przed dopisaniem
    add_member("kontrybutor@bank.example.com", "contributor")
    as_user("kontrybutor@bank.example.com").put(f"/sources/{source['id']}/mask-people", 403, json={"people": ["X Y"]})
    out = owner.put(
        f"/sources/{source['id']}/mask-people", 200, json={"people": [" Jan  Kowalski ", "Karolina Nowicka"]}
    ).json()
    assert out["meta"]["extra_people"] == ["Jan Kowalski", "Karolina Nowicka"]
    after = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    blob = " ".join(f["text"] for f in after["fragments"])
    assert "Kowalski" not in blob and "Nowicka" not in blob and after["replacements"]["OSOBA"] == 2
    assert after["suggestions"] == [] and after["people"] == ["Jan Kowalski", "Karolina Nowicka"]
    history = owner.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    assert any(e["action"] == "source.masking_updated" for e in history)


def test_stare_zrodlo_bez_propozycji_dzielone_ponownie(owner, project):
    """Źródło wczytane starszym parserem (jeden blok, brak mówców) — ponowne wklejenie tej samej treści dzieli je na
    nowo, zachowując ręcznie dopisane osoby; w podglądzie modelu nie ma żadnego z pięciu nazwisk."""
    from app.db import SessionLocal
    from app.models import Source, SourceFragment

    text = SAMPLE.read_text()
    source = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
    with SessionLocal.begin() as s:  # stan sprzed poprawki parsera
        row = s.get(Source, source["id"])
        row.fragments.clear()
        s.flush()
        row.fragments.append(SourceFragment(seq=1, text=text))
        row.meta, row.fragment_count = {"format": "paragraphs", "extra_people": ["Jan Kowalski"]}, 1
    again = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
    assert again["id"] == source["id"] and again["fragment_count"] == 13
    assert again["meta"]["extra_people"] == ["Jan Kowalski"] and again["meta"]["format"] == "timestamped"
    masked = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    blob = "\n".join((f["speaker"] or "") + " " + f["text"] for f in masked["fragments"])
    for person in PEOPLE:
        assert person not in blob and person.split()[1] not in blob
    assert "\\[" not in blob and "**" not in blob


def test_lista_uczestnikow_z_rolami_i_dowolne_wartosci_do_maskowania(owner, project):
    """Lista punktowana „Uczestnicy:” daje same nazwiska (bez ról i nagłówka „Transkrypt”); analityk może
    zamaskować dowolną wartość (znacznik [DANE-n])."""
    text = (
        "Transkrypt spotkania Teams\nCzas: 48 minut\nUczestnicy:\n"
        "- Marta Zielińska — Analityk biznesowy (BA), prowadzi spotkanie\n"
        "- Piotr Nowak — Product Owner (PO)\nTranskrypt\n"
        "[09:00:04] Marta: Rozmawiamy o projekcie Orzeł z firmą Alfa Sp. z o.o.\n"
        "[09:00:31] Piotr: Orzeł startuje w styczniu.\n"
    )
    preview = owner.post(f"/projects/{project['id']}/sources/analyze-text", 200, json={"text": text}).json()
    assert preview["people_to_mask"] == ["Marta Zielińska", "Piotr Nowak"]
    source = owner.post(f"/projects/{project['id']}/sources/text", 201, json={"text": text}).json()
    owner.put(f"/sources/{source['id']}/mask-people", 200, json={"people": [], "terms": ["Orzeł", "Alfa Sp. z o.o."]})
    after = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    blob = " ".join(f["text"] for f in after["fragments"])
    assert "Orzeł" not in blob and "Alfa" not in blob and after["replacements"]["DANE"] == 2
    assert after["terms"] == ["Orzeł", "Alfa Sp. z o.o."]
