"""Pagine dell'host app oltre a dashboard/auth: landing (app/main/landing.py),
esempi generati dal motore (app/main/example.py), guida GEO e informative legali,
e utility (healthz, switch lingua).

I testi lungo/legale/guida sono Markdown in ``app/content/`` resi via
Python-Markdown e messi in cache: editarli non richiede toccare il codice.
"""
from pathlib import Path

from flask import Blueprint, Response, redirect, render_template, request, session, url_for
from flask_login import current_user

from app.i18n import SUPPORTED_LOCALES

main_bp = Blueprint("main", __name__)

_CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"
_PUBLIC_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "public"
# "extra" = tabelle, liste ordinate, ecc.; niente raw HTML dai Markdown.
_MD_EXTENSIONS = ["extra", "sane_lists"]
_md_cache: dict[str, str] = {}


def _md(relpath: str) -> str:
    """Converte un file Markdown sotto app/content in HTML (cache in-process)."""
    if relpath not in _md_cache:
        import markdown

        text = (_CONTENT_DIR / relpath).read_text(encoding="utf-8")
        _md_cache[relpath] = markdown.markdown(text, extensions=_MD_EXTENSIONS)
    return _md_cache[relpath]


def _doc_page(relpath: str, title: str):
    return render_template("main/legal_doc.html", doc_html=_md(relpath), page_title=title)


@main_bp.route("/healthz")
def healthz():
    """Healthcheck per il deploy (deploy.sh) e monitoraggi locali: niente DB,
    niente auth — risponde solo che il processo è vivo e fa routing."""
    return "ok", 200, {"Content-Type": "text/plain; charset=utf-8"}


def _public_text_file(filename: str) -> Response:
    """Serve un file testuale statico di ``app/templates/public/`` con gli
    header adatti ai crawler AI (Content-Type esplicito + cache di 24 ore)."""
    body = (_PUBLIC_TEMPLATES_DIR / filename).read_text(encoding="utf-8")
    return Response(
        body,
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "Cache-Control": "public, max-age=86400",
        },
    )


@main_bp.route("/llms.txt")
def llms_txt():
    return _public_text_file("llms.txt")


@main_bp.route("/llms-full.txt")
def llms_full_txt():
    return _public_text_file("llms-full.txt")


@main_bp.route("/lang/<code>")
def set_locale(code):
    """Cambia lingua (EN/IT). Persiste su User.locale per i loggati, in sessione
    per gli anonimi. Vedi app/i18n.py::get_locale per la priorità."""
    if code in SUPPORTED_LOCALES:
        session["locale"] = code
        if current_user.is_authenticated:
            from app.extensions import db

            current_user.locale = code
            db.session.commit()
    return redirect(request.referrer or url_for("dashboard.sites"))


# --- guida GEO (SEO) ---
@main_bp.route("/cos-e-la-geo")
def cos_e_la_geo():
    return _doc_page("geo.md", "Cos'è la GEO")


# --- esempi generati dal motore (dogfooding, noindex) ---
@main_bp.route("/esempio")
def esempio():
    from app.main.example import example

    resp = example("", "html")
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@main_bp.route("/esempio/index.md")
def esempio_md():
    from app.main.example import example

    return example("", "md")


@main_bp.route("/esempio/llms.txt")
def esempio_llms():
    from app.main.example import example

    return example("", "llms_txt")


@main_bp.route("/esempio/parrucchiere")
def esempio_parrucchiere():
    from app.main.example import example

    resp = example("/parrucchiere", "html")
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@main_bp.route("/esempio/parrucchiere/index.md")
def esempio_parrucchiere_md():
    from app.main.example import example

    return example("/parrucchiere", "md")


@main_bp.route("/esempio/parrucchiere/llms.txt")
def esempio_parrucchiere_llms():
    from app.main.example import example

    return example("/parrucchiere", "llms_txt")


# --- informative legali ---
@main_bp.route("/terms-of-service")
def terms_of_service():
    return _doc_page("legal/terms.md", "Termini di servizio")


@main_bp.route("/privacy-policy")
def privacy_policy():
    return _doc_page("legal/privacy.md", "Informativa sulla privacy")


@main_bp.route("/cookie-policy")
def cookie_policy():
    return _doc_page("legal/cookies.md", "Cookie Policy")
