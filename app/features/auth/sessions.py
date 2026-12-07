from datetime import datetime, timedelta, timezone
from uuid import uuid4

from flask import current_app, g, request
from flask_login import current_user, login_user, logout_user
from flask_login.config import COOKIE_DURATION
from sqlalchemy import case, select, update

from app import db
from app.features.auth.models import User, UserSession


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def start_user_session(user: User, remember: bool, second_factor_verified: bool = False) -> bool:
    """Log the user in and record the server-side session.

    Single entry point for every login path (#28): a user with 2FA is only logged in
    when the caller has checked the second factor, so a new login path (e.g. ORCID)
    cannot skip it by mistake.
    """
    if not user.is_active:
        return False
    if user.two_factor_enabled and not second_factor_verified:
        return False

    now = _utcnow()
    lifetime = current_app.permanent_session_lifetime
    if remember:
        lifetime = current_app.config.get("REMEMBER_COOKIE_DURATION", COOKIE_DURATION)
        if isinstance(lifetime, int):
            lifetime = timedelta(seconds=lifetime)

    session_id = uuid4().hex
    db.session.add(
        UserSession(
            id=session_id,
            user_id=user.id,
            user_agent=request.user_agent.string[:512],
            ip_address=request.remote_addr,
            created_at=now,
            last_activity_at=now,
            expires_at=now + lifetime,
        )
    )
    db.session.commit()
    g.user_session_id = session_id
    return login_user(user, remember=remember)


def load_session_user(session_id: str) -> User | None:
    # Cookies from before session tracking contain a numeric user ID.
    if len(session_id) != 32:
        return None

    now = _utcnow()
    result = db.session.execute(
        update(UserSession)
        .where(UserSession.id == session_id, UserSession.active_at(now))
        .values(last_activity_at=case((UserSession.last_activity_at < now, now), else_=UserSession.last_activity_at))
    )
    if not result.rowcount:
        db.session.rollback()
        return None

    user = db.session.scalar(select(User).join(UserSession).where(UserSession.id == session_id))
    db.session.commit()
    g.user_session_id = session_id
    return user


def revoke_user_session(user_id: int, session_id: str) -> bool:
    now = _utcnow()
    result = db.session.execute(
        update(UserSession)
        .where(UserSession.id == session_id, UserSession.user_id == user_id, UserSession.active_at(now))
        .values(ended_at=now)
    )
    db.session.commit()
    return bool(result.rowcount)


def revoke_other_user_sessions(user_id: int, current_session_id: str) -> int:
    now = _utcnow()
    result = db.session.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user_id,
            UserSession.active_at(now),
            UserSession.id != current_session_id,
        )
        .values(ended_at=now)
    )
    db.session.commit()
    return result.rowcount


def revoke_all_user_sessions(user_id: int) -> int:
    now = _utcnow()
    result = db.session.execute(
        update(UserSession).where(UserSession.user_id == user_id, UserSession.active_at(now)).values(ended_at=now)
    )
    db.session.commit()
    return result.rowcount


def end_user_session() -> None:
    session_id = g.pop("user_session_id", None)
    if session_id is not None:
        revoke_user_session(current_user.id, session_id)
    logout_user()


def current_session_id() -> str | None:
    return g.get("user_session_id")


def list_active_sessions(user_id: int):
    return db.session.scalars(
        select(UserSession)
        .where(UserSession.user_id == user_id, UserSession.active_at(_utcnow()))
        .order_by(UserSession.last_activity_at.desc(), UserSession.id)
    ).all()
