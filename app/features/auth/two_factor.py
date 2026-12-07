"""Two-factor authentication (TOTP) logic (#24) and recovery codes (#26)."""

import re
import secrets
from datetime import datetime, timezone

import pyotp
import qrcode
import qrcode.image.svg

from app import db
from app.features.auth.models import RecoveryCode

ISSUER_NAME = "GameHub"

RECOVERY_CODE_COUNT = 10
# No 0/O or 1/I/L, so codes are easy to copy by hand.
RECOVERY_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
RECOVERY_CODE_PATTERN = re.compile(r"^[A-Z0-9]{4}-?[A-Z0-9]{4}$")


def normalize_recovery_code(code: str) -> str:
    """Accept lower case, spaces and a missing dash: ' abcd efgh ' -> 'ABCD-EFGH'."""
    compact = re.sub(r"[\s-]", "", (code or "")).upper()
    return f"{compact[:4]}-{compact[4:]}" if len(compact) == 8 else compact


def looks_like_recovery_code(code: str) -> bool:
    return bool(RECOVERY_CODE_PATTERN.match(normalize_recovery_code(code)))


class TwoFactorService:
    """Set up and confirm TOTP-based 2FA for a user."""

    def start_setup(self, user) -> str:
        if user.two_factor_enabled:
            raise ValueError("2FA is already enabled for this user")

        if not user.totp_secret:
            user.totp_secret = pyotp.random_base32()
            db.session.commit()
        return user.totp_secret

    def provisioning_uri(self, user) -> str:
        return pyotp.TOTP(user.totp_secret).provisioning_uri(name=user.email, issuer_name=ISSUER_NAME)

    def qr_code_svg(self, user) -> str:
        image = qrcode.make(self.provisioning_uri(user), image_factory=qrcode.image.svg.SvgPathImage)
        return image.to_string(encoding="unicode")

    def verify_code(self, user, code: str) -> bool:
        if not user.totp_secret or not code:
            return False
        return pyotp.TOTP(user.totp_secret).verify(code.strip(), valid_window=1)

    def confirm_setup(self, user, code: str) -> bool:
        if user.two_factor_enabled or not self.verify_code(user, code):
            return False

        user.two_factor_enabled = True
        db.session.commit()
        self._end_sessions_started_without_2fa(user)
        return True

    def _end_sessions_started_without_2fa(self, user) -> None:
        """Sessions (and their remember-me cookies) opened before 2FA never passed the code (#28).

        The current session is kept: its user has just entered a valid code.
        """
        from app.features.auth.sessions import (
            current_session_id,
            revoke_all_user_sessions,
            revoke_other_user_sessions,
        )

        session_id = current_session_id()
        if session_id:
            revoke_other_user_sessions(user.id, session_id)
        else:
            revoke_all_user_sessions(user.id)

    def disable(self, user, code: str) -> bool:
        """Turn 2FA off. Requires a current valid code; removes the secret and the recovery codes."""
        if not user.two_factor_enabled or not self.verify_code(user, code):
            return False

        user.two_factor_enabled = False
        user.totp_secret = None
        user.recovery_codes.clear()
        db.session.commit()
        return True

    # ----- Recovery codes (#26) -----

    def generate_recovery_codes(self, user) -> list[str]:
        """Replace the user's recovery codes. Returns the new codes in plain text: they are shown once."""
        codes = []
        while len(codes) < RECOVERY_CODE_COUNT:
            raw = "".join(secrets.choice(RECOVERY_CODE_ALPHABET) for _ in range(8))
            code = f"{raw[:4]}-{raw[4:]}"
            if code not in codes:
                codes.append(code)

        user.recovery_codes.clear()
        for code in codes:
            user.recovery_codes.append(RecoveryCode(code=code))
        db.session.commit()
        return codes

    def regenerate_recovery_codes(self, user, code: str) -> list[str] | None:
        """New codes, only with a current valid TOTP code. The old ones stop working."""
        if not user.two_factor_enabled or not self.verify_code(user, code):
            return None
        return self.generate_recovery_codes(user)

    def use_recovery_code(self, user, code: str) -> bool:
        """Accept an unused recovery code once and mark it as used."""
        if not user.two_factor_enabled or not looks_like_recovery_code(code):
            return False

        normalized = normalize_recovery_code(code)
        for recovery_code in user.recovery_codes:
            if not recovery_code.used and recovery_code.check_code(normalized):
                recovery_code.used = True
                recovery_code.used_at = datetime.now(timezone.utc)
                db.session.commit()
                return True
        return False

    def remaining_recovery_codes(self, user) -> int:
        return sum(1 for recovery_code in user.recovery_codes if not recovery_code.used)
