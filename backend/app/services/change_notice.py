"""Komunikat o zmianie elementu (iteracja 18, punkt 7 planu 17, uwaga 37) — sam skrypt, bez modelu i bez wysyłki.

Z analizy wpływu (bezpośrednio zależne storki „Do aktualizacji”) i różnicy dwóch ostatnich wersji składa gotowy tekst
do skopiowania (np. do Teams albo maila). Elementy projektów, do których osoba nie ma dostępu, są tylko policzone —
bez kluczy i tytułów (ADR-32)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Artifact, ArtifactVersion, ProcessStep, Project, User
from app.services import artifacts as svc
from app.services.access import Visibility
from app.services.story_assist import to_text

TYPE_NOUN = {
    "rule": "reguła",
    "term": "pojęcie",
    "component": "komponent",
    "nfr": "wymaganie niefunkcjonalne",
    "data_object": "obiekt danych",
    "decision": "decyzja",
    "story": "storka",
}


def _short(text: str, limit: int = 300) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build(session: Session, artifact: Artifact, user: User) -> dict:
    versions = list(
        session.scalars(
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact.id)
            .order_by(ArtifactVersion.version.desc())
            .limit(2)
        )
    )
    current = versions[0] if versions else None
    previous = versions[1] if len(versions) > 1 else None
    author = session.get(User, current.created_by) if current and current.created_by else None
    noun = TYPE_NOUN.get(artifact.type.value, "element")

    seen = Visibility(session, user)
    direct = [a for a, depth in svc.impact(session, artifact, max_depth=1) if depth == 1]
    flagged = [a for a in direct if a.review_required] or direct
    visible = [a for a in flagged if seen.can_see(a)]
    hidden: dict[str, int] = {}
    for a in flagged:
        if not seen.can_see(a):
            key = session.scalar(select(Project.key).where(Project.id == a.project_id)) or "?"
            hidden[key] = hidden.get(key, 0) + 1

    owners = {
        u.id: u for u in session.scalars(select(User).where(User.id.in_({a.owner_id for a in visible if a.owner_id})))
    }
    steps = {
        s.id: s
        for s in session.scalars(
            select(ProcessStep).where(ProcessStep.id.in_({a.step_id for a in visible if a.step_id}))
        )
    }

    when = current.created_at.strftime("%d.%m.%Y") if current else ""
    subject = f"Zmiana: {artifact.key} {artifact.title}"[:200]
    lines = ["Cześć,", ""]
    head = f"zmieniła się {noun} {artifact.key} „{artifact.title}”"
    if current:
        head += f" (wersja {current.version}, {when}" + (f", {author.display_name}" if author else "") + ")"
    lines.append(head + ".")
    if previous and previous.title != artifact.title:
        lines += [f"Było: {previous.title}", f"Jest: {artifact.title}"]
    if previous and current and to_text(previous.body) != to_text(current.body):
        lines += [f"Treść teraz: {_short(to_text(current.body))}"]
    if current and current.change_note:
        lines.append(f"Opis zmiany: {current.change_note}")
    lines.append("")
    if visible:
        lines.append("Storki i elementy do przejrzenia (oznaczone „Do aktualizacji”):" if flagged is not direct or any(
            a.review_required for a in visible) else "Elementy, które z tego korzystają:")  # fmt: skip
        for a in visible:
            parts = []
            if a.step_id in steps:
                parts.append(f"krok {steps[a.step_id].code} {steps[a.step_id].name}")
            if a.owner_id in owners:
                parts.append(f"właściciel: {owners[a.owner_id].display_name}")
            lines.append(f"- {a.key} „{a.title}”" + (f" — {', '.join(parts)}" if parts else ""))
    if hidden:
        lines.append(
            "Zmiana dotyczy też elementów w projektach, do których nie masz dostępu: "
            + ", ".join(f"{k} ({n})" for k, n in sorted(hidden.items()))
            + " — przekaż informację ich zespołom."
        )
    if not visible and not hidden:
        lines.append("Nic nie zależy bezpośrednio od tego elementu — komunikat jest tylko informacją.")
    else:
        lines += [
            "",
            "Proszę o sprawdzenie, czy są nadal aktualne: popraw je albo potwierdź aktualność w Analyst Workbench "
            "(w storce: „Dostosuj do zmiany (AI)” albo „Potwierdzam aktualność”).",
        ]
    return {
        "subject": subject,
        "text": "\n".join(lines).strip() + "\n",
        "recipients": sorted({u.display_name for u in owners.values()}),
        "stories": [a.key for a in visible],
        "hidden_projects": hidden,
        "artifact_id": artifact.id,
    }
