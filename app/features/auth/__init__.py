from flask import Flask, g
from flask_login import LoginManager, current_user, logout_user
from splent_framework.assets.asset_registry import register_asset
from splent_framework.blueprints.base_blueprint import BaseBlueprint

auth_bp = BaseBlueprint("auth", __name__, template_folder="templates")


def init_feature(app: Flask) -> None:
    """Configure Flask-Login when the auth feature is registered.

    Lives here (not in app/__init__.py) so the central app factory stays
    feature-agnostic — login is an auth concern, not a product concern.
    """
    from app.features.auth.sessions import load_session_user

    register_asset("js", "auth.assets", subfolder="js", filename="scripts.js")

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.id_attribute = "get_session_login_id"

    @login_manager.user_loader
    def load_user(session_id):
        user = load_session_user(session_id)
        if user is None:
            g.invalid_user_session = True
        return user

    @app.before_request
    def check_user_session():
        # Flask-Login loads users lazily. Resolve the user even for views that do not access it.
        if not current_user.is_authenticated and g.get("invalid_user_session"):
            logout_user()
