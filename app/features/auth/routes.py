from datetime import timezone

from flask import abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from splent_framework.utils.form_helpers import form_error

from app.features.auth import auth_bp
from app.features.auth.forms import LoginForm, SignupForm
from app.features.auth.services import AuthenticationService
from app.features.auth.sessions import (
    current_session_id,
    end_user_session,
    list_active_sessions,
    revoke_user_session,
    start_user_session,
)
from app.features.profile.services import UserProfileService

authentication_service = AuthenticationService()
user_profile_service = UserProfileService()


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
        if authentication_service.login(form.email.data, form.password.data):
            return redirect(url_for("public.index"))
        return form_error("auth/login_form.html", form, {"credentials": ["Invalid credentials"]})

    return render_template("auth/login_form.html", form=form)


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
