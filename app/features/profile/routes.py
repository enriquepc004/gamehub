from flask import abort, flash, redirect, render_template, request, session, url_for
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
from app.features.auth.two_factor import TwoFactorService
from app.features.profile import profile_bp
from app.features.profile.forms import TwoFactorSetupForm, UserProfileForm
from app.features.profile.services import UserProfileService

authentication_service = AuthenticationService()
user_profile_service = UserProfileService()
two_factor_service = TwoFactorService()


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


@profile_bp.route("/profile/2fa/setup", methods=["GET", "POST"])
@login_required
def two_factor_setup():
    if current_user.two_factor_enabled:
        flash("Two-factor authentication is already enabled", "info")
        return redirect(url_for("profile.edit_profile"))

    two_factor_service.start_setup(current_user)
    form = TwoFactorSetupForm()
    context = {
        "qr_code_svg": two_factor_service.qr_code_svg(current_user),
        "secret": current_user.totp_secret,
    }

    if request.method == "POST":
        if not form.validate():
            return form_error("profile/two_factor_setup.html", form, form.errors, **context)
        if not two_factor_service.confirm_setup(current_user, form.code.data):
            return form_error("profile/two_factor_setup.html", form, {"code": ["Invalid verification code"]}, **context)
        _show_recovery_codes_once(two_factor_service.generate_recovery_codes(current_user))
        flash("Two-factor authentication enabled", "success")
        return redirect(url_for("profile.two_factor_recovery_codes"))

    return render_template("profile/two_factor_setup.html", form=form, **context)


@profile_bp.route("/profile/2fa/disable", methods=["GET", "POST"])
@login_required
def two_factor_disable():
    if not current_user.two_factor_enabled:
        flash("Two-factor authentication is not enabled", "info")
        return redirect(url_for("profile.edit_profile"))

    # Same single "code" field as the setup form; the template renders its own button.
    form = TwoFactorSetupForm()
    if request.method == "POST":
        if not form.validate():
            return form_error("profile/two_factor_disable.html", form, form.errors)
        if not two_factor_service.disable(current_user, form.code.data):
            return form_error("profile/two_factor_disable.html", form, {"code": ["Invalid verification code"]})
        return form_success("profile.edit_profile", "Two-factor authentication disabled")

    return render_template("profile/two_factor_disable.html", form=form)


# ----- Recovery codes (#26) -----

NEW_RECOVERY_CODES_KEY = "new_recovery_codes"


def _show_recovery_codes_once(codes):
    """Keep the plain codes only until the next page shows them."""
    session[NEW_RECOVERY_CODES_KEY] = codes


@profile_bp.route("/profile/2fa/recovery-codes", methods=["GET"])
@login_required
def two_factor_recovery_codes():
    codes = session.pop(NEW_RECOVERY_CODES_KEY, None)
    if not codes:
        flash("Recovery codes are only shown once. Generate new ones if you lost them.", "info")
        return redirect(url_for("profile.edit_profile"))
    return render_template("profile/two_factor_recovery_codes.html", codes=codes)


@profile_bp.route("/profile/2fa/recovery-codes/regenerate", methods=["GET", "POST"])
@login_required
def two_factor_regenerate_recovery_codes():
    if not current_user.two_factor_enabled:
        flash("Two-factor authentication is not enabled", "info")
        return redirect(url_for("profile.edit_profile"))

    # Same single "code" field as the setup form; the template renders its own button.
    form = TwoFactorSetupForm()
    template = "profile/two_factor_regenerate_recovery_codes.html"
    if request.method == "POST":
        if not form.validate():
            return form_error(template, form, form.errors)
        codes = two_factor_service.regenerate_recovery_codes(current_user, form.code.data)
        if codes is None:
            return form_error(template, form, {"code": ["Invalid verification code"]})
        _show_recovery_codes_once(codes)
        return redirect(url_for("profile.two_factor_recovery_codes"))

    return render_template(template, form=form)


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
