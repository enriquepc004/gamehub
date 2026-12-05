"""Repository-level tests for auth — UserRepository against the DB."""

import pytest

from app import db
from app.features.auth.models import RecoveryCode
from app.features.auth.repositories import UserRepository

pytestmark = pytest.mark.repository


def test_get_by_email_returns_none_when_absent(test_app):
    with test_app.app_context():
        assert UserRepository().get_by_email("ghost@example.com") is None


def test_create_then_get_by_email(test_app):
    with test_app.app_context():
        repo = UserRepository()
        repo.create(email="dave@example.com", password="davepass")
        found = repo.get_by_email("dave@example.com")
        assert found is not None
        assert found.email == "dave@example.com"
        assert found.check_password("davepass") is True


def test_create_user_without_2fa_data(test_app):
    with test_app.app_context():
        user = UserRepository().create(email="no2fa@example.com", password="nopass")
        db.session.refresh(user)
        assert user.two_factor_enabled is False
        assert user.totp_secret is None
        assert user.recovery_codes == []


def test_create_user_with_2fa_data(test_app):
    with test_app.app_context():
        repo = UserRepository()
        repo.create(
            email="with2fa@example.com",
            password="pass",
            totp_secret="JBSWY3DPEHPK3PXP",
            two_factor_enabled=True,
        )
        found = repo.get_by_email("with2fa@example.com")
        assert found.two_factor_enabled is True
        assert found.totp_secret == "JBSWY3DPEHPK3PXP"


def test_recovery_codes_are_saved_unused_and_hashed(test_app):
    with test_app.app_context():
        user = UserRepository().create(email="codes@example.com", password="pass")
        user.recovery_codes.append(RecoveryCode(code="ABCD-1234"))
        db.session.commit()

        db.session.refresh(user)
        assert len(user.recovery_codes) == 1
        saved = user.recovery_codes[0]
        assert saved.used is False
        assert saved.used_at is None
        assert saved.code_hash != "ABCD-1234"
        assert saved.check_code("ABCD-1234") is True


def test_deleting_user_deletes_recovery_codes(test_app):
    with test_app.app_context():
        user = UserRepository().create(email="cascade@example.com", password="pass")
        user.recovery_codes.append(RecoveryCode(code="ABCD-1234"))
        db.session.commit()

        user_id = user.id
        db.session.delete(user)
        db.session.commit()
        assert RecoveryCode.query.filter_by(user_id=user_id).count() == 0
