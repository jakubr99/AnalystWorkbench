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
    add_member("kontrybutor@bank.example.com", "contributor")
    as_user("kontrybutor@bank.example.com").put(f"/sources/{source['id']}/mask-people", 403, json={"people": ["X Y"]})
    out = owner.put(
        f"/sources/{source['id']}/mask-people", 200, json={"people": [" Jan  Kowalski ", "Karolina Nowicka"]}
    ).json()
    assert out["meta"]["extra_people"] == ["Jan Kowalski", "Karolina Nowicka"]
    after = owner.get(f"/sources/{source['id']}/masked-preview", 200).json()
    blob = " ".join(f["text"] for f in after["fragments"])
    assert "Kowalski" not in blob and "Nowicka" not in blob and after["replacements"]["OSOBA"] == 2
    history = owner.get(f"/workspaces/{project['workspace_id']}/audit", 200).json()
    assert any(e["action"] == "source.masking_updated" for e in history)
