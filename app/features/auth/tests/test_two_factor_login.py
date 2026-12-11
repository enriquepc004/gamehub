"""Login with a second factor (#200): the code step after the password."""

import pyotp
import pytest

from app import db
from app.features.auth import pending_login
from app.features.auth.models import User, UserSession

pytestmark = pytest.mark.integration

PASSWORD = "a-test-password"
SECRET = pyotp.random_base32()


def create_user(test_app, email, two_factor=True):
    client = test_app.test_client()
    client.post("/signup/", data={"email": email, "password": PASSWORD, "name": "Two", "surname": "Factor"})
    with test_app.app_context():
        user = User.query.filter_by(email=email).one()
        if two_factor:
            user.totp_secret = SECRET
            user.two_factor_enabled = True
        # Forget the session opened by the signup so each test starts logged out.
        UserSession.query.filter_by(user_id=user.id).delete()
        db.session.commit()
        return user.id


def active_sessions(test_app, user_id):
    with test_app.app_context():
        return UserSession.query.filter_by(user_id=user_id, ended_at=None).count()


def login(client, email):
    return client.post("/login", data={"email": email, "password": PASSWORD})


def valid_code():
    return pyotp.TOTP(SECRET).now()


def wrong_code():
    totp = pyotp.TOTP(SECRET)
    return next(code for code in ("000000", "111111", "222222") if not totp.verify(code, valid_window=1))


def test_user_without_2fa_logs_in_directly(test_app, test_client):
    user_id = create_user(test_app, "plain@example.com", two_factor=False)

    response = login(test_client, "plain@example.com")

    assert response.status_code == 302
    assert "/login/2fa" not in response.headers["Location"]
    assert active_sessions(test_app, user_id) == 1


def test_password_step_asks_for_code_without_logging_in(test_app, test_client):
    user_id = create_user(test_app, "pending@example.com")

    response = login(test_client, "pending@example.com")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login/2fa")
    assert active_sessions(test_app, user_id) == 0
    assert test_client.get_cookie("remember_token") is None


def test_pending_login_cannot_access_protected_pages(test_app, test_client):
    create_user(test_app, "blocked@example.com")
    login(test_client, "blocked@example.com")

    response = test_client.get("/profile/edit")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_valid_code_logs_in_and_creates_session(test_app, test_client):
    user_id = create_user(test_app, "valid@example.com")
    login(test_client, "valid@example.com")

    response = test_client.post("/login/2fa", data={"code": valid_code()})

    assert response.status_code == 302
    assert "/login" not in response.headers["Location"]
    assert active_sessions(test_app, user_id) == 1
    assert test_client.get_cookie("remember_token") is not None
    assert test_client.get("/profile/edit").status_code == 200


def test_invalid_code_does_not_log_in(test_app, test_client):
    user_id = create_user(test_app, "invalid@example.com")
    login(test_client, "invalid@example.com")

    response = test_client.post("/login/2fa", data={"code": wrong_code()})

    assert response.status_code == 200
    assert "Invalid verification code" in response.get_data(as_text=True)
    assert active_sessions(test_app, user_id) == 0
    assert test_client.get("/profile/edit").status_code == 302


def test_code_step_without_password_step_redirects_to_login(test_client):
    response = test_client.get("/login/2fa")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login?notice=2fa-expired")


def test_too_many_invalid_codes_restart_the_login(test_app, test_client):
    user_id = create_user(test_app, "attempts@example.com")
    login(test_client, "attempts@example.com")

    for _ in range(pending_login.MAX_ATTEMPTS - 1):
        assert test_client.post("/login/2fa", data={"code": wrong_code()}).status_code == 200
    response = test_client.post("/login/2fa", data={"code": wrong_code()})

    assert response.headers["Location"].endswith("/login?notice=2fa-attempts")
    assert "Too many invalid codes" in test_client.get(response.headers["Location"]).get_data(as_text=True)
    # Even a valid code is refused now: the user must type the password again.
    retry = test_client.post("/login/2fa", data={"code": valid_code()})
    assert retry.headers["Location"].endswith("/login?notice=2fa-expired")
    assert active_sessions(test_app, user_id) == 0


def test_pending_login_expires(test_app, test_client, monkeypatch):
    user_id = create_user(test_app, "expired@example.com")
    login(test_client, "expired@example.com")

    started = pending_login.time.time()
    monkeypatch.setattr(pending_login.time, "time", lambda: started + pending_login.MAX_AGE_SECONDS + 1)
    response = test_client.post("/login/2fa", data={"code": valid_code()})

    assert response.headers["Location"].endswith("/login?notice=2fa-expired")
    assert "Your login has expired" in test_client.get(response.headers["Location"]).get_data(as_text=True)
    assert active_sessions(test_app, user_id) == 0


def test_unknown_notice_shows_nothing(test_client):
    body = test_client.get("/login?notice=made-up-notice").get_data(as_text=True)

    assert "made-up-notice" not in body
    assert "alert-danger" not in body


def test_invalid_code_error_is_not_shown_on_later_pages(test_app, test_client):
    create_user(test_app, "stale@example.com")
    login(test_client, "stale@example.com")
    test_client.post("/login/2fa", data={"code": wrong_code()})
    test_client.post("/login/2fa", data={"code": valid_code()})

    assert "Invalid verification code" not in test_client.get("/profile/edit").get_data(as_text=True)


def test_service_login_refuses_users_with_2fa(test_app):
    create_user(test_app, "service@example.com")
    from app.features.auth.services import AuthenticationService

    with test_app.test_request_context():
        assert AuthenticationService().authenticate("service@example.com", PASSWORD) is not None
        assert AuthenticationService().login("service@example.com", PASSWORD) is False


# ----- Recovery codes at login (#26) -----


def recovery_codes_for(test_app, email):
    from app.features.auth.two_factor import TwoFactorService

    with test_app.app_context():
        return TwoFactorService().generate_recovery_codes(User.query.filter_by(email=email).one())


def test_recovery_code_logs_in_and_creates_session(test_app, test_client):
    user_id = create_user(test_app, "rc-login@example.com")
    code = recovery_codes_for(test_app, "rc-login@example.com")[0]
    login(test_client, "rc-login@example.com")

    response = test_client.post("/login/2fa", data={"code": code})

    assert response.status_code == 302
    assert "/login" not in response.headers["Location"]
    assert active_sessions(test_app, user_id) == 1


def test_used_recovery_code_cannot_be_used_again(test_app, test_client):
    user_id = create_user(test_app, "rc-reuse@example.com")
    code = recovery_codes_for(test_app, "rc-reuse@example.com")[0]
    login(test_client, "rc-reuse@example.com")
    test_client.post("/login/2fa", data={"code": code})
    test_client.get("/logout")

    login(test_client, "rc-reuse@example.com")
    response = test_client.post("/login/2fa", data={"code": code})

    assert response.status_code == 200
    assert "Invalid verification code" in response.get_data(as_text=True)
    assert active_sessions(test_app, user_id) == 0


def test_wrong_recovery_code_counts_as_a_failed_attempt(test_app, test_client):
    create_user(test_app, "rc-wrong@example.com")
    codes = recovery_codes_for(test_app, "rc-wrong@example.com")
    unknown = next(c for c in ("AAAA-AAAA", "BBBB-BBBB", "CCCC-CCCC") if c not in codes)
    login(test_client, "rc-wrong@example.com")

    for _ in range(pending_login.MAX_ATTEMPTS - 1):
        assert test_client.post("/login/2fa", data={"code": unknown}).status_code == 200
    response = test_client.post("/login/2fa", data={"code": unknown})

    assert response.headers["Location"].endswith("/login?notice=2fa-attempts")
