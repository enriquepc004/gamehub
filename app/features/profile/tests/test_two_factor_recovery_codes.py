"""HTTP integration tests for 2FA recovery codes in the profile (#26)."""

import re

import pyotp
import pytest

from app.features.auth.repositories import UserRepository

pytestmark = pytest.mark.integration

SETUP_URL = "/profile/2fa/setup"
CODES_URL = "/profile/2fa/recovery-codes"
REGENERATE_URL = "/profile/2fa/recovery-codes/regenerate"
CODE_RE = re.compile(r"<code[^>]*>([A-Z0-9]{4}-[A-Z0-9]{4})</code>")


def signup(test_client, email):
    test_client.post("/signup/", data={"email": email, "password": "profilepass", "name": "Ada", "surname": "Lovelace"})


def secret_of(test_app, email):
    with test_app.app_context():
        return UserRepository().get_by_email(email).totp_secret


def enable_2fa(test_app, test_client, email):
    """Enable 2FA through the setup page and return the secret and the codes shown afterwards."""
    signup(test_client, email)
    test_client.get(SETUP_URL)
    secret = secret_of(test_app, email)
    response = test_client.post(SETUP_URL, data={"code": pyotp.TOTP(secret).now()}, follow_redirects=True)
    return secret, CODE_RE.findall(response.get_data(as_text=True))


def wrong_code(secret):
    totp = pyotp.TOTP(secret)
    return next(code for code in ("000000", "111111", "222222") if not totp.verify(code, valid_window=1))


def test_enabling_2fa_shows_ten_recovery_codes(test_app, test_client):
    _, codes = enable_2fa(test_app, test_client, "rc-show@example.com")

    assert len(codes) == 10


def test_recovery_codes_are_shown_only_once(test_app, test_client):
    enable_2fa(test_app, test_client, "rc-once-page@example.com")

    response = test_client.get(CODES_URL, follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/edit")


def test_profile_shows_how_many_codes_are_left(test_app, test_client):
    enable_2fa(test_app, test_client, "rc-count@example.com")

    body = test_client.get("/profile/edit").get_data(as_text=True)

    assert "Recovery codes left: <strong>10</strong>" in body
    assert REGENERATE_URL in body


def test_regenerate_with_valid_code_shows_new_codes(test_app, test_client):
    secret, old = enable_2fa(test_app, test_client, "rc-regen-page@example.com")

    response = test_client.post(REGENERATE_URL, data={"code": pyotp.TOTP(secret).now()}, follow_redirects=True)

    new = CODE_RE.findall(response.get_data(as_text=True))
    assert len(new) == 10
    assert set(new).isdisjoint(old)


def test_regenerate_with_invalid_code_keeps_the_old_codes(test_app, test_client):
    secret, _ = enable_2fa(test_app, test_client, "rc-regen-bad-page@example.com")

    response = test_client.post(REGENERATE_URL, data={"code": wrong_code(secret)})

    assert response.status_code == 200
    assert "Invalid verification code" in response.get_data(as_text=True)
    assert "Recovery codes left: <strong>10</strong>" in test_client.get("/profile/edit").get_data(as_text=True)


def test_regenerate_redirects_when_2fa_is_not_enabled(test_client):
    signup(test_client, "rc-regen-off@example.com")

    response = test_client.get(REGENERATE_URL, follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/edit")
