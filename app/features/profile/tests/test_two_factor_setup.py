"""HTTP integration tests for enabling 2FA from the profile (#24)."""

import pyotp
import pytest

from app.features.auth.repositories import UserRepository

pytestmark = pytest.mark.integration

SETUP_URL = "/profile/2fa/setup"


def signup(test_client, email):
    return test_client.post(
        "/signup/",
        data={"email": email, "password": "profilepass", "name": "Ada", "surname": "Lovelace"},
        follow_redirects=False,
    )


def get_user(test_app, email):
    with test_app.app_context():
        return UserRepository().get_by_email(email)


def wrong_code(secret):
    """A 6-digit code that is not accepted right now (not even with clock drift)."""
    totp = pyotp.TOTP(secret)
    return next(code for code in ("000000", "111111", "222222") if not totp.verify(code, valid_window=1))


def test_setup_requires_login(test_client):
    response = test_client.get(SETUP_URL, follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "/login" in response.headers["Location"]


def test_setup_page_shows_qr_code_and_secret(test_app, test_client):
    signup(test_client, "page@example.com")

    response = test_client.get(SETUP_URL)

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    secret = get_user(test_app, "page@example.com").totp_secret
    assert "<svg" in body
    assert secret in body
    assert get_user(test_app, "page@example.com").two_factor_enabled is False


def test_valid_code_enables_2fa(test_app, test_client):
    signup(test_client, "ok@example.com")
    test_client.get(SETUP_URL)
    secret = get_user(test_app, "ok@example.com").totp_secret

    response = test_client.post(SETUP_URL, data={"code": pyotp.TOTP(secret).now()}, follow_redirects=False)

    assert response.status_code in (302, 303)
    # After enabling, the user is shown the recovery codes once (#26).
    assert response.headers["Location"].endswith("/profile/2fa/recovery-codes")
    assert get_user(test_app, "ok@example.com").two_factor_enabled is True


def test_invalid_code_does_not_enable_2fa(test_app, test_client):
    signup(test_client, "ko@example.com")
    test_client.get(SETUP_URL)
    secret = get_user(test_app, "ko@example.com").totp_secret

    response = test_client.post(SETUP_URL, data={"code": wrong_code(secret)})

    assert response.status_code == 200
    assert "Invalid verification code" in response.get_data(as_text=True)
    assert get_user(test_app, "ko@example.com").two_factor_enabled is False


def test_setup_redirects_when_already_enabled(test_app, test_client):
    signup(test_client, "twice@example.com")
    test_client.get(SETUP_URL)
    secret = get_user(test_app, "twice@example.com").totp_secret
    test_client.post(SETUP_URL, data={"code": pyotp.TOTP(secret).now()})

    response = test_client.get(SETUP_URL, follow_redirects=False)

    assert response.status_code in (302, 303)
    assert "/profile/edit" in response.headers["Location"]


def test_profile_page_links_to_setup(test_client):
    signup(test_client, "link@example.com")

    body = test_client.get("/profile/edit").get_data(as_text=True)
    assert SETUP_URL in body
