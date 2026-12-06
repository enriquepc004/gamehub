"""HTTP integration tests for disabling 2FA from the profile (#200)."""

import pyotp
import pytest

from app import db
from app.features.auth.repositories import UserRepository

pytestmark = pytest.mark.integration

DISABLE_URL = "/profile/2fa/disable"


def signup(test_client, email):
    return test_client.post(
        "/signup/",
        data={"email": email, "password": "profilepass", "name": "Ada", "surname": "Lovelace"},
        follow_redirects=False,
    )


def get_user(test_app, email):
    with test_app.app_context():
        return UserRepository().get_by_email(email)


def enable_2fa(test_app, email):
    with test_app.app_context():
        user = UserRepository().get_by_email(email)
        user.totp_secret = pyotp.random_base32()
        user.two_factor_enabled = True
        db.session.commit()
        return user.totp_secret


def wrong_code(secret):
    """A 6-digit code that is not accepted right now (not even with clock drift)."""
    totp = pyotp.TOTP(secret)
    return next(code for code in ("000000", "111111", "222222") if not totp.verify(code, valid_window=1))


def test_disable_requires_login(test_client):
    response = test_client.get(DISABLE_URL, follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_disable_page_redirects_when_2fa_is_not_enabled(test_client):
    signup(test_client, "disable-off@example.com")

    response = test_client.get(DISABLE_URL, follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/edit")


def test_profile_offers_disable_button_when_2fa_is_enabled(test_app, test_client):
    signup(test_client, "disable-button@example.com")
    enable_2fa(test_app, "disable-button@example.com")

    body = test_client.get("/profile/edit").get_data(as_text=True)

    assert "Disable 2FA" in body
    assert DISABLE_URL in body


def test_valid_code_disables_2fa(test_app, test_client):
    signup(test_client, "disable-valid@example.com")
    secret = enable_2fa(test_app, "disable-valid@example.com")

    response = test_client.post(DISABLE_URL, data={"code": pyotp.TOTP(secret).now()}, follow_redirects=True)

    assert response.status_code == 200
    assert "Two-factor authentication disabled" in response.get_data(as_text=True)
    user = get_user(test_app, "disable-valid@example.com")
    assert user.two_factor_enabled is False
    assert user.totp_secret is None


def test_invalid_code_keeps_2fa_enabled(test_app, test_client):
    signup(test_client, "disable-invalid@example.com")
    secret = enable_2fa(test_app, "disable-invalid@example.com")

    response = test_client.post(DISABLE_URL, data={"code": wrong_code(secret)})

    assert response.status_code == 200
    assert "Invalid verification code" in response.get_data(as_text=True)
    user = get_user(test_app, "disable-invalid@example.com")
    assert user.two_factor_enabled is True
    assert user.totp_secret == secret


def test_2fa_can_be_enabled_again_with_a_new_key(test_app, test_client):
    signup(test_client, "disable-again@example.com")
    old_secret = enable_2fa(test_app, "disable-again@example.com")
    test_client.post(DISABLE_URL, data={"code": pyotp.TOTP(old_secret).now()})

    test_client.get("/profile/2fa/setup")

    new_secret = get_user(test_app, "disable-again@example.com").totp_secret
    assert new_secret and new_secret != old_secret
