"""2FA must apply on every login path (#28)."""

import pyotp
import pytest

from app import db
from app.features.auth.models import User, UserSession
from app.features.auth.sessions import start_user_session

pytestmark = pytest.mark.integration

PASSWORD = "a-test-password"
SETUP_URL = "/profile/2fa/setup"


def signup(client, email):
    client.post("/signup/", data={"email": email, "password": PASSWORD, "name": "En", "surname": "Force"})


def login(client, email):
    return client.post("/login", data={"email": email, "password": PASSWORD})


def user_id_of(test_app, email):
    with test_app.app_context():
        return User.query.filter_by(email=email).one().id


def active_sessions(test_app, user_id):
    with test_app.app_context():
        return UserSession.query.filter_by(user_id=user_id, ended_at=None).count()


def enable_2fa_from(client, test_app, email):
    client.get(SETUP_URL)
    with test_app.app_context():
        secret = User.query.filter_by(email=email).one().totp_secret
    client.post(SETUP_URL, data={"code": pyotp.TOTP(secret).now()})
    return secret


def test_start_user_session_refuses_a_2fa_user_without_the_second_factor(test_app):
    signup(test_app.test_client(), "guard@example.com")
    user_id = user_id_of(test_app, "guard@example.com")
    with test_app.app_context():
        user = db.session.get(User, user_id)
        user.two_factor_enabled = True
        user.totp_secret = pyotp.random_base32()
        UserSession.query.filter_by(user_id=user_id).delete()
        db.session.commit()

        with test_app.test_request_context("/"):
            assert start_user_session(db.session.get(User, user_id), remember=True) is False

    assert active_sessions(test_app, user_id) == 0


def test_enabling_2fa_ends_the_other_sessions_and_keeps_the_current_one(test_app):
    phone, laptop = test_app.test_client(), test_app.test_client()
    signup(phone, "other-sessions@example.com")
    login(laptop, "other-sessions@example.com")
    user_id = user_id_of(test_app, "other-sessions@example.com")
    assert active_sessions(test_app, user_id) == 2

    enable_2fa_from(phone, test_app, "other-sessions@example.com")

    assert active_sessions(test_app, user_id) == 1
    assert phone.get("/profile/edit").status_code == 200
    assert laptop.get("/profile/edit").status_code == 302


def test_old_remember_me_cookie_does_not_skip_the_code(test_app):
    owner = test_app.test_client()
    signup(owner, "remember@example.com")

    other = test_app.test_client()
    login(other, "remember@example.com")
    remember_token = other.get_cookie("remember_token").value

    # A browser that only kept the remember-me cookie (session cookie gone) is logged in...
    returning = test_app.test_client()
    returning.set_cookie("remember_token", remember_token)
    assert returning.get("/profile/edit").status_code == 200

    # ...until 2FA is enabled: from then on that cookie must not open a session.
    enable_2fa_from(owner, test_app, "remember@example.com")

    stale = test_app.test_client()
    stale.set_cookie("remember_token", remember_token)
    response = stale.get("/profile/edit")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_remember_me_after_the_code_keeps_working(test_app):
    owner = test_app.test_client()
    signup(owner, "remember-after@example.com")
    secret = enable_2fa_from(owner, test_app, "remember-after@example.com")

    browser = test_app.test_client()
    login(browser, "remember-after@example.com")
    browser.post("/login/2fa", data={"code": pyotp.TOTP(secret).now()})
    remember_token = browser.get_cookie("remember_token").value

    returning = test_app.test_client()
    returning.set_cookie("remember_token", remember_token)
    assert returning.get("/profile/edit").status_code == 200
