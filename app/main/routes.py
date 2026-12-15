"""Pagine dell'host app oltre a dashboard/auth: le informative legali e
l'interruttore di lingua.

La pagina pubblica "/" non esiste sull'host app: il dispatcher in
app/__init__.py la usa come redirect verso la dashboard, e il root "/"
reale appartiene ai sottodomini tenant (app/geo/public.py). Il dominio
nudo e l'host app sono la stessa app; un marketing site separato è un
"Dopo l'MVP" (PLAN.md).
"""
from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user

from app.i18n import SUPPORTED_LOCALES

main_bp = Blueprint("main", __name__)

LEGAL_OPERATOR = "LinkBay GEO (Alessio Quagliara)"
LEGAL_CONTACT_EMAIL = "quagliara.alessio@gmail.com"
LEGAL_LAST_UPDATED = "December 15, 2026"


@main_bp.route("/healthz")
def healthz():
    """Healthcheck per il deploy (deploy.sh) e per monitoraggi locali: niente
    DB, niente auth — risponde solo che il processo è vivo e fa routing."""
    return "ok", 200, {"Content-Type": "text/plain; charset=utf-8"}


@main_bp.route("/lang/<code>")
def set_locale(code):
    """Cambia lingua (EN/IT). Per chi è loggato persiste su User.locale
    (sovrascritta comunque dalla pagina Settings); per gli anonimi resta
    solo in sessione. Vedi app/i18n.py::get_locale per l'ordine di priorità."""
    if code in SUPPORTED_LOCALES:
        session["locale"] = code
        if current_user.is_authenticated:
            from app.extensions import db

            current_user.locale = code
            db.session.commit()
    return redirect(request.referrer or url_for("dashboard.sites"))


_LEGAL_INTROS = {
    "Terms of Service": "The terms that govern your use of this LinkBay GEO instance.",
    "Privacy Policy": (
        "What this service stores and how it is protected. In short: an email "
        "address, a password hash, and the content you publish."
    ),
    "Cookie Policy": (
        "This app sets exactly one cookie: the signed session cookie that keeps "
        "you logged in to the dashboard. Public pages served on tenant "
        "subdomains set no cookies at all."
    ),
}


def _legal(title):
    return render_template("main/legal.html", page_title=title, intro=_LEGAL_INTROS[title])


@main_bp.route("/terms-of-service")
def terms_of_service():
    return _legal("Terms of Service")


@main_bp.route("/privacy-policy")
def privacy_policy():
    return _legal("Privacy Policy")


@main_bp.route("/cookie-policy")
def cookie_policy():
    return _legal("Cookie Policy")
