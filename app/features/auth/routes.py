from datetime import timezone

from flask import abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from splent_framework.utils.form_helpers import form_error

from app.features.auth import auth_bp, pending_login
from app.features.auth.forms import LoginForm, SignupForm, TwoFactorLoginForm
from app.features.auth.services import AuthenticationService
from app.features.auth.sessions import (
    current_session_id,
    end_user_session,
    list_active_sessions,
    revoke_user_session,
    start_user_session,
)
from app.features.auth.two_factor import TwoFactorService
from app.features.profile.services import UserProfileService

authentication_service = AuthenticationService()
user_profile_service = UserProfileService()
two_factor_service = TwoFactorService()

# Messages shown on the login page after the 2FA step sends the user back to it.
# Passed as a query parameter rather than flashed, so they cannot reappear on another page.
LOGIN_NOTICES = {
    "2fa-expired": "Your login has expired. Please log in again.",
    "2fa-attempts": "Too many invalid codes. Please log in again.",
}


@auth_bp.route("/signup/", methods=["GET", "POST"])
def show_signup_form():
    if current_user.is_authenticated:
        return redirect(url_for("public.index"))

    form = SignupForm()
    if form.validate_on_submit():
        email = form.email.data
        if not authentication_service.is_email_available(email):
            return form_error("auth/signup_form.html", form, {"email": [f"{email} in use"]})

        user = authentication_service.create_with_profile(**form.data)
        start_user_session(user, remember=True)
        return redirect(url_for("public.index"))

    return render_template("auth/signup_form.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("public.index"))

    form = LoginForm()
    if request.method == "POST" and form.validate_on_submit():
        user = authentication_service.authenticate(form.email.data, form.password.data)
        if user is None:
            return render_template("auth/login_form.html", form=form, error="Invalid credentials")

        if user.two_factor_enabled:
            # D-10: no UserSession or remember-me cookie until the code is valid.
            pending_login.begin(user, remember=True)
            return redirect(url_for("auth.login_two_factor"))

        start_user_session(user, remember=True)
        return redirect(url_for("public.index"))

    return render_template("auth/login_form.html", form=form, error=LOGIN_NOTICES.get(request.args.get("notice")))


@auth_bp.route("/login/2fa", methods=["GET", "POST"])
def login_two_factor():
    if current_user.is_authenticated:
        return redirect(url_for("public.index"))

    user = pending_login.get_user()
    if user is None:
        return redirect(url_for("auth.login", notice="2fa-expired"))

    form = TwoFactorLoginForm()
    if request.method == "POST" and form.validate_on_submit():
        code = form.code.data
        is_totp = code.strip().isdigit()
        valid = (
            two_factor_service.verify_code(user, code) if is_totp else two_factor_service.use_recovery_code(user, code)
        )
        if valid:
            remember = pending_login.remember()
            pending_login.clear()
            start_user_session(user, remember=remember, second_factor_verified=True)
            return redirect(url_for("public.index"))

        if pending_login.register_failed_attempt() == 0:
            return redirect(url_for("auth.login", notice="2fa-attempts"))
        return render_template("auth/login_two_factor.html", form=form, error="Invalid verification code")

    return render_template("auth/login_two_factor.html", form=form)


@auth_bp.route("/logout")
def logout():
    end_user_session()
    return redirect(url_for("public.index"))


@auth_bp.get("/sessions")
@login_required
def active_sessions():
    session_id = current_session_id()
    response = jsonify(
        [
            {
                "id": record.id,
                "is_current": record.id == session_id,
                "user_agent": record.user_agent,
                "ip_address": record.ip_address,
                "created_at": record.created_at.replace(tzinfo=timezone.utc).isoformat(),
                "last_activity_at": record.last_activity_at.replace(tzinfo=timezone.utc).isoformat(),
            }
            for record in list_active_sessions(current_user.id)
        ]
    )
    response.cache_control.no_store = True
    return response


@auth_bp.post("/sessions/<session_id>/revoke")
@login_required
def revoke_session(session_id):
    if not FlaskForm().validate_on_submit():
        abort(400)

    if session_id == current_session_id():
        end_user_session()
    elif not revoke_user_session(current_user.id, session_id):
        abort(404)

    return "", 204
