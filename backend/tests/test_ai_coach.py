"""AI Coach (ADR-40): porady liczone skryptem w panelu „Zużycie AI” i podsumowanie z AI na żądanie (symulacja)."""

from sqlalchemy import select

from app.ai.providers.simulated_actions import simulate as simulate_action
from app.db import SessionLocal, utcnow
from app.models import (
    AiOperation,
    AiOperationKind,
    AiOperationStatus,
    Artifact,
    AuditEvent,
    Project,
    Proposal,
    ProposalKind,
    ProposalStatus,
)
from app.services.ai_coach import CoachOut, validate

from .test_iteration8 import run_queue
from .test_iteration17 import GRACJAN, LEAD, hipo  # noqa: F401 — fixture

ADMIN = "admin@bank.example.com"


def _ops(project_id, kind, n, *, artifact_key=None, status=AiOperationStatus.succeeded, proposals=()):
    """Operacje AI wprost w bazie — reguły Coacha liczą z dziennika operacji, a nie z treści."""
    with SessionLocal.begin() as s:
        project = s.get(Project, project_id)
        artifact = (
            s.scalar(select(Artifact).where(Artifact.project_id == project.id, Artifact.key == artifact_key))
            if artifact_key
            else None
        )
        for i in range(n):
            op = AiOperation(
                workspace_id=project.workspace_id, project_id=project.id, kind=kind, status=status,
                artifact_id=artifact.id if artifact else None, skill="test", provider="simulated",
                model="symulacja", requests=1, finished_at=utcnow(),
            )  # fmt: skip
            s.add(op)
            s.flush()
            for j, st in enumerate(proposals):
                s.add(Proposal(
                    workspace_id=project.workspace_id, project_id=project.id, operation_id=op.id,
                    kind=ProposalKind.draft_change, status=st, ref=f"T{i}-{j}", payload={"title": "x"},
                ))  # fmt: skip


def test_coach_without_operations_says_so_and_refuses_summary(hipo, as_user):  # noqa: F811
    g, project, _ = hipo
    lead = as_user(LEAD)
    data = lead.get(f"/projects/{project['id']}/ai-coach?days=30", 200).json()
    assert [t["code"] for t in data["tips"]] == ["C00"] and data["summary_operation"] is None
    r = lead.post(f"/projects/{project['id']}/ai-coach/summary", 422, json={"days": 30}).json()
    assert "nie ma czego podsumować" in r["detail"]


def test_coach_rules_from_operation_log(hipo, as_user):  # noqa: F811
    g, project, _ = hipo
    rejected = [ProposalStatus.rejected, ProposalStatus.rejected, ProposalStatus.accepted]
    _ops(project["id"], AiOperationKind.story_criteria, 4, artifact_key="H-01", proposals=rejected)
    _ops(project["id"], AiOperationKind.story_draft, 1, proposals=[ProposalStatus.edited] * 3)
    _ops(project["id"], AiOperationKind.story_quality, 3, status=AiOperationStatus.failed)
    tips = {t["code"]: t for t in as_user(LEAD).get(f"/projects/{project['id']}/ai-coach", 200).json()["tips"]}
    assert tips["C01"]["kind"] == "story_criteria" and "33%" in tips["C01"]["detail"]
    assert tips["C02"]["kind"] == "story_draft"
    assert "H-01" in tips["C03"]["detail"] and "4 razy" in tips["C03"]["detail"]
    assert tips["C04"]["severity"] == "warn" and "3 z 8" in tips["C04"]["detail"]
    assert tips["C05"]["kind"] == "story_criteria"  # 4 z 8 zapytań
    # porady „do poprawy” są pierwsze
    order = [t["severity"] for t in as_user(LEAD).get(f"/projects/{project['id']}/ai-coach", 200).json()["tips"]]
    assert order == sorted(order, key={"warn": 0, "info": 1, "ok": 2}.get)


def test_coach_permissions_and_admin_without_content(hipo, as_user):  # noqa: F811
    g, project, _ = hipo
    _ops(project["id"], AiOperationKind.story_quality, 3, artifact_key="H-02")
    g.get(f"/projects/{project['id']}/ai-coach", 403)  # analityk — tylko lider i administrator, jak panel
    as_user("obcy@bank.example.com").get(f"/projects/{project['id']}/ai-coach", 404)
    tips = {t["code"]: t for t in as_user(ADMIN).get(f"/projects/{project['id']}/ai-coach", 200).json()["tips"]}
    assert "H-02" not in tips["C03"]["detail"] and "tego samego elementu" in tips["C03"]["detail"]


def test_summary_one_request_small_model_and_cache(hipo, as_user):  # noqa: F811
    g, project, _ = hipo
    _ops(project["id"], AiOperationKind.story_criteria, 3, proposals=[ProposalStatus.rejected] * 3)
    lead = as_user(LEAD)
    out = lead.post(f"/projects/{project['id']}/ai-coach/summary", 202, json={"days": 30}).json()
    assert out["action"] == "coach" and out["operation"]["tier"] == "small"
    run_queue()
    data = lead.get(f"/projects/{project['id']}/ai-coach?days=30", 200).json()
    op = data["summary_operation"]
    assert op["status"] == "succeeded" and op["requests"] == 1 and data["summary_current"] is True
    coach = op["result_summary"]["coach"]
    assert coach["summary"].startswith("Tryb symulacji") and coach["actions"][0]["based_on"] == "C01"
    # te same porady → wynik z pamięci, bez nowego zapytania
    again = lead.post(f"/projects/{project['id']}/ai-coach/summary", 200, json={"days": 30}).json()
    assert again["cached"] is True and again["operation"]["id"] == op["id"]
    # nowe operacje zmieniają porady → podsumowanie nieaktualne
    _ops(project["id"], AiOperationKind.story_quality, 1)
    assert lead.get(f"/projects/{project['id']}/ai-coach?days=30", 200).json()["summary_current"] is False
    with SessionLocal() as s:
        actions = set(s.scalars(select(AuditEvent.action).where(AuditEvent.entity_id == op["id"])))
    assert {"ai_operation.queued", "ai_operation.finished"} <= actions


def test_validate_keeps_only_actions_based_on_tips():
    raw = {"tips": [{"code": "C01"}, {"code": "C04"}]}
    res = CoachOut(
        summary="Podsumowanie testowe dla lidera.",
        actions=[
            {"text": "Rozstrzygnij propozycje.", "based_on": "c01"},
            {"text": "Wymyślony krok.", "based_on": "C99"},
            {"text": "Uruchamiaj poza szczytem.", "based_on": "C04"},
        ],
    )
    coach, dropped, _ = validate(res, raw)
    assert [a["based_on"] for a in coach["actions"]] == ["C01", "C04"] and len(dropped) == 1


def test_simulated_coach_summary():
    out = simulate_action(
        {"mode": "coach_summary", "numbers": {"operations": 5},
         "tips": [{"code": "C01", "severity": "warn", "title": "Propozycje są często odrzucane"},
                  {"code": "C09", "severity": "ok", "title": "Część pracy wykonał skrypt"}]}
    )  # fmt: skip
    assert "5 operacji" in out["summary"] and out["actions"] == [
        {"text": "Zajmij się poradą C01: propozycje są często odrzucane.", "based_on": "C01"}
    ]
