import os

from flask_login import current_user
from splent_framework.configuration.configuration import uploads_folder_name
from splent_framework.services.BaseService import BaseService

from app.features.auth.models import User
from app.features.auth.repositories import UserRepository
from app.features.auth.sessions import current_session_id, revoke_other_user_sessions, start_user_session
from app.features.profile.models import UserProfile
from app.features.profile.repositories import UserProfileRepository


class AuthenticationService(BaseService):
    def __init__(self):
        super().__init__(UserRepository())
        self.user_profile_repository = UserProfileRepository()

    def authenticate(self, email, password) -> User | None:
        """Check the password only. Does not log the user in."""
        user = self.repository.get_by_email(email)
        if user is not None and user.check_password(password):
            return user
        return None

    def login(self, email, password, remember=True):
        """Log in a user without 2FA. Users with 2FA must also pass the code step."""
        user = self.authenticate(email, password)
        if user is None or user.two_factor_enabled:
            return False
        return start_user_session(user, remember=remember)

    def change_password(self, current_password: str, new_password: str) -> bool:
        user = self.get_authenticated_user()
        if user is None or not user.check_password(current_password):
            return False

        session_id = current_session_id()
        if session_id is None:
            raise RuntimeError("Authenticated password changes require an active server-side session.")

        user.set_password(new_password)
        revoke_other_user_sessions(user.id, session_id)
        return True

    def is_email_available(self, email: str) -> bool:
        return self.repository.get_by_email(email) is None

    def create_with_profile(self, **kwargs):
        try:
            email = kwargs.pop("email", None)
            password = kwargs.pop("password", None)
            name = kwargs.pop("name", None)
            surname = kwargs.pop("surname", None)

            if not email:
                raise ValueError("Email is required.")
            if not password:
                raise ValueError("Password is required.")
            if not name:
                raise ValueError("Name is required.")
            if not surname:
                raise ValueError("Surname is required.")

            user_data = {"email": email, "password": password}

            profile_data = {
                "name": name,
                "surname": surname,
            }

            user = self.create(commit=False, **user_data)
            profile_data["user_id"] = user.id
            self.user_profile_repository.create(**profile_data)
            self.repository.session.commit()
        except Exception as exc:
            self.repository.session.rollback()
            raise exc
        return user

    def get_authenticated_user(self) -> User | None:
        if current_user.is_authenticated:
            return current_user
        return None

    def get_authenticated_user_profile(self) -> UserProfile | None:
        if current_user.is_authenticated:
            return current_user.profile
        return None

    def temp_folder_by_user(self, user: User) -> str:
        return os.path.join(uploads_folder_name(), "temp", str(user.id))
