from flask import abort, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from splent_framework.utils.form_helpers import form_error, form_success

from app.features.auth.forms import ChangePasswordForm
from app.features.auth.services import AuthenticationService
from app.features.auth.sessions import (
    current_session_id,
    end_user_session,
    list_active_sessions,
    revoke_other_user_sessions,
    revoke_user_session,
)
from app.features.profile import profile_bp
from app.features.profile.forms import UserProfileForm
from app.features.profile.services import UserProfileService

authentication_service = AuthenticationService()
user_profile_service = UserProfileService()


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    profile = authentication_service.get_authenticated_user_profile()
    if not profile:
        return redirect(url_for("public.index"))

    # obj=profile prefills the form on GET; on POST it backfills any field
    # absent from the submitted data, so a partial edit keeps stored values.
    form = UserProfileForm(obj=profile)
    if request.method == "POST":
        result, errors = user_profile_service.update_profile(profile.id, form)
        if errors:
            return form_error("profile/edit.html", form, errors)
        return form_success("profile.edit_profile", "Profile updated successfully")

    return render_template("profile/edit.html", form=form)


@profile_bp.route("/profile/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if request.method == "POST":
        if not form.validate_on_submit():
            return form_error("profile/change_password.html", form, form.errors)
        if not authentication_service.change_password(form.current_password.data, form.new_password.data):
            return form_error(
                "profile/change_password.html",
                form,
                {"current_password": ["Current password is incorrect."]},
            )
        return form_success("profile.change_password", "Password changed successfully")

    return render_template("profile/change_password.html", form=form)


@profile_bp.route("/profile/summary")
@login_required
def my_profile():
    page = request.args.get("page", 1, type=int)
    summary = user_profile_service.summary_for_user(current_user.id, page)
    return render_template(
        "profile/summary.html",
        user_profile=current_user.profile,
        user=current_user,
        **summary,
    )


@profile_bp.route("/profile/sessions")
@login_required
def active_sessions():
    return render_template(
        "profile/sessions.html",
        sessions=list_active_sessions(current_user.id),
        current_session_id=current_session_id(),
        form=FlaskForm(),
    )


@profile_bp.post("/profile/sessions/<session_id>/close")
@login_required
def close_session(session_id):
    if not FlaskForm().validate_on_submit():
        abort(400)

    is_current = session_id == current_session_id()
    if is_current:
        end_user_session()
    elif not revoke_user_session(current_user.id, session_id):
        abort(404)

    destination = "public.index" if is_current else "profile.active_sessions"
    return redirect(url_for(destination))


@profile_bp.post("/profile/sessions/close-others")
@login_required
def close_other_sessions():
    if not FlaskForm().validate_on_submit():
        abort(400)

    session_id = current_session_id()
    if session_id is None:
        abort(403)

    revoke_other_user_sessions(current_user.id, session_id)
    return redirect(url_for("profile.active_sessions"))
