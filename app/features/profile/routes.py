from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from splent_framework.utils.form_helpers import form_error, form_success

from app.features.auth.services import AuthenticationService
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
        return form_success("profile.edit_profile", "Two-factor authentication enabled")

    return render_template("profile/two_factor_setup.html", form=form, **context)
