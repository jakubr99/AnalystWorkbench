"""Panel administratora „Użytkownicy” (ADR-32, Z16-1…Z16-4): katalog osób do wyboru w zespołach."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select

from app.api.deps import SessionDep, UserDep, _get_or_404, admin_only, require_admin
from app.models import User
from app.schemas import AdminUserCreate, AdminUserOut, AdminUserUpdate, UserTeamOut
from app.services import users as svc

router = APIRouter(tags=["Użytkownicy"], prefix="/admin/users", dependencies=[Depends(admin_only)])


def _out(session, user: User) -> AdminUserOut:
    return AdminUserOut.model_validate(user).model_copy(
        update={
            "teams": [UserTeamOut(id=t.id, name=t.name, role=r) for t, r in svc.teams_of(session, user.id)],
            "can_delete": not svc.has_traces(session, user.id),
        }
    )


@router.get("", response_model=list[AdminUserOut], summary="Wszyscy użytkownicy (także nieaktywni)")
def list_users(session: SessionDep, user: UserDep):
    require_admin(user)
    rows = session.scalars(select(User).order_by(User.is_active.desc(), User.display_name)).all()
    return [_out(session, u) for u in rows]


@router.post("", response_model=AdminUserOut, status_code=status.HTTP_201_CREATED, summary="Dodaj użytkownika")
def create_user(body: AdminUserCreate, session: SessionDep, user: UserDep):
    created = svc.create_user(
        session, actor=user, email=body.email, display_name=body.display_name, is_admin=body.is_admin
    )
    return _out(session, created)


@router.patch("/{user_id}", response_model=AdminUserOut, summary="Zmień nazwę, e-mail lub rolę administratora")
def update_user(user_id: uuid.UUID, body: AdminUserUpdate, session: SessionDep, user: UserDep):
    target = _get_or_404(session, User, user_id)
    svc.update_user(
        session, target, actor=user, email=body.email, display_name=body.display_name, is_admin=body.is_admin
    )
    return _out(session, target)


@router.post(
    "/{user_id}/deactivate",
    response_model=AdminUserOut,
    summary="Dezaktywuj: znika z list wyboru i zespołów, historia zostaje",
)
def deactivate_user(user_id: uuid.UUID, session: SessionDep, user: UserDep):
    target = _get_or_404(session, User, user_id)
    return _out(session, svc.deactivate_user(session, target, actor=user))


@router.post("/{user_id}/activate", response_model=AdminUserOut, summary="Aktywuj ponownie (bez zespołów)")
def activate_user(user_id: uuid.UUID, session: SessionDep, user: UserDep):
    target = _get_or_404(session, User, user_id)
    return _out(session, svc.activate_user(session, target, actor=user))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Usuń konto bez śladów pracy")
def delete_user(user_id: uuid.UUID, session: SessionDep, user: UserDep):
    target = _get_or_404(session, User, user_id)
    svc.delete_user(session, target, actor=user)
