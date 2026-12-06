"""Login that passed the password step and is waiting for the 2FA code (#200).

Nothing here logs the user in. The pending login lives in the signed Flask
session cookie; the server-side UserSession and the remember-me cookie are only
created once the code is valid (decision D-10).
"""

import time

from flask import session

from app import db
from app.features.auth.models import User

PENDING_KEY = "two_factor_pending"
MAX_AGE_SECONDS = 5 * 60
MAX_ATTEMPTS = 5


def begin(user: User, remember: bool) -> None:
    session[PENDING_KEY] = {
        "user_id": user.id,
        "remember": remember,
        "started_at": time.time(),
        "attempts": 0,
    }


def clear() -> None:
    session.pop(PENDING_KEY, None)


def _pending() -> dict | None:
    pending = session.get(PENDING_KEY)
    if not pending:
        return None
    if time.time() - pending["started_at"] > MAX_AGE_SECONDS:
        clear()
        return None
    return pending


def get_user() -> User | None:
    """User waiting for the 2FA code, or None if there is no valid pending login."""
    pending = _pending()
    if pending is None:
        return None
    user = db.session.get(User, pending["user_id"])
    if user is None or not user.two_factor_enabled:
        clear()
        return None
    return user


def remember() -> bool:
    pending = _pending()
    return bool(pending and pending["remember"])


def register_failed_attempt() -> int:
    """Count a wrong code and return how many attempts are left (0 ends the pending login)."""
    pending = _pending()
    if pending is None:
        return 0
    pending["attempts"] += 1
    remaining = MAX_ATTEMPTS - pending["attempts"]
    if remaining <= 0:
        clear()
        return 0
    session[PENDING_KEY] = pending
    return remaining
