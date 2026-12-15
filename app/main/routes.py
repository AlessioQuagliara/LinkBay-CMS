"""Pagine dell'host app oltre a dashboard/auth: landing (vedi app/main/landing.py),
informative legali e utility (healthz, switch lingua).

Le legali sono file Markdown in ``app/content/legal/`` resi HTML all'avvio e
messi in cache: editarli non richiede toccare il codice.
"""
from pathlib import Path

from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user

from app.i18n import SUPPORTED_LOCALES

main_bp = Blueprint("main", __name__)

_LEGAL_DIR = Path(__file__).resolve().parent.parent / "content" / "legal"
# Estensioni: "extra" copre tabelle, liste ordinate, "defhint"; niente raw HTML.
_MD_EXTENSIONS = ["extra", "sane_lists", "toc"]
_legal_cache: dict[str, str] = {}


def _legal_html(fname: str) -> str:
    """Converte un file Markdown legale in HTML (con cache in-process)."""
    if fname not in _legal_cache:
        import markdown

        text = (_LEGAL_DIR / fname).read_text(encoding="utf-8")
        _legal_cache[fname] = markdown.markdown(text, extensions=_MD_EXTENSIONS)
    return _legal_cache[fname]


def _legal_page(fname: str, title: str):
    return render_template("main/legal_doc.html", doc_html=_legal_html(fname), page_title=title)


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


@main_bp.route("/terms-of-service")
def terms_of_service():
    return _legal_page("terms.md", "Termini di servizio")


@main_bp.route("/privacy-policy")
def privacy_policy():
    return _legal_page("privacy.md", "Informativa sulla privacy")


@main_bp.route("/cookie-policy")
def cookie_policy():
    return _legal_page("cookies.md", "Cookie Policy")
