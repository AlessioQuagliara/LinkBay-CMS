"""Impostazioni account: lingua e password."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_required

from app.extensions import db
from app.settings.forms import PasswordForm, ProfileForm

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    profile_form = ProfileForm(locale=current_user.locale, prefix="profile")
    password_form = PasswordForm(prefix="password")

    if profile_form.submit.data and profile_form.validate_on_submit():
        current_user.locale = profile_form.locale.data
        db.session.commit()
        flash(_("Settings saved."), "success")
        return redirect(url_for("settings.index"))

    if password_form.submit.data and password_form.validate_on_submit():
        if not current_user.check_password(password_form.current_password.data):
            flash(_("Current password is incorrect."), "error")
        else:
            current_user.set_password(password_form.new_password.data)
            db.session.commit()
            flash(_("Password changed."), "success")
            return redirect(url_for("settings.index"))

    return render_template(
        "settings/index.html",
        profile_form=profile_form,
        password_form=password_form,
    )
