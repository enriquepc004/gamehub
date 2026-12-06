"""Two-factor authentication (TOTP) logic (#24)."""

import pyotp
import qrcode
import qrcode.image.svg

from app import db

ISSUER_NAME = "GameHub"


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
        return True

    def disable(self, user, code: str) -> bool:
        """Turn 2FA off. Requires a current valid code; removes the secret and the recovery codes."""
        if not user.two_factor_enabled or not self.verify_code(user, code):
            return False

        user.two_factor_enabled = False
        user.totp_secret = None
        user.recovery_codes.clear()
        db.session.commit()
        return True
