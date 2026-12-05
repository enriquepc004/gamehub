"""Service-level tests for TOTP 2FA setup (#24)."""

import pyotp
import pytest

from app.features.auth.repositories import UserRepository
from app.features.auth.two_factor import TwoFactorService

pytestmark = pytest.mark.service


def make_user(email):
    return UserRepository().create(email=email, password="secret")


def wrong_code(secret):
    """A 6-digit code that is not accepted right now (not even with clock drift)."""
    totp = pyotp.TOTP(secret)
    return next(code for code in ("000000", "111111", "222222") if not totp.verify(code, valid_window=1))


def test_start_setup_creates_secret_but_keeps_2fa_disabled(test_app):
    with test_app.app_context():
        user = make_user("setup@example.com")
        secret = TwoFactorService().start_setup(user)
        assert secret and len(secret) == 32
        assert user.totp_secret == secret
        assert user.two_factor_enabled is False


def test_start_setup_reuses_pending_secret(test_app):
    with test_app.app_context():
        user = make_user("reuse@example.com")
        service = TwoFactorService()
        assert service.start_setup(user) == service.start_setup(user)


def test_qr_code_is_svg_with_issuer(test_app):
    with test_app.app_context():
        user = make_user("qr@example.com")
        service = TwoFactorService()
        service.start_setup(user)
        assert service.qr_code_svg(user).startswith("<svg")
        assert "issuer=GameHub" in service.provisioning_uri(user)


def test_valid_code_enables_2fa(test_app):
    with test_app.app_context():
        user = make_user("valid@example.com")
        service = TwoFactorService()
        secret = service.start_setup(user)
        assert service.confirm_setup(user, pyotp.TOTP(secret).now()) is True
        assert user.two_factor_enabled is True


def test_invalid_code_does_not_enable_2fa(test_app):
    with test_app.app_context():
        user = make_user("invalid@example.com")
        service = TwoFactorService()
        secret = service.start_setup(user)
        assert service.confirm_setup(user, wrong_code(secret)) is False
        assert user.two_factor_enabled is False


def test_confirm_without_setup_fails(test_app):
    with test_app.app_context():
        user = make_user("nosetup@example.com")
        assert TwoFactorService().confirm_setup(user, "123456") is False
        assert user.two_factor_enabled is False


def test_start_setup_refuses_when_already_enabled(test_app):
    with test_app.app_context():
        user = make_user("enabled@example.com")
        service = TwoFactorService()
        secret = service.start_setup(user)
        service.confirm_setup(user, pyotp.TOTP(secret).now())
        with pytest.raises(ValueError):
            service.start_setup(user)
