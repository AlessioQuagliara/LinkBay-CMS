"""Blueprint pubblico dei tenant: le pagine servono SOLO sui sottodomini
(``{slug}.BASE_DOMAIN`` — il dispatcher in app/__init__.py garantisce che
sull'host app questi endpoint rispondano 404, e viceversa).

Regole (PLAN.md, Fase 3):
- nessun cookie, nessuna sessione: niente Set-Cookie su questi host;
- content negotiation su ``/``: ``Accept: text/markdown`` → Markdown, sempre
  con ``Vary: Accept`` (stesso URL, mai cloaking da User-Agent);
- lo User-Agent serve SOLO a contare le visite dei bot (bot_hits_daily);
- ETag + 304 e cache in-memory keyed su (site_id, updated_at).
"""
import re
from datetime import datetime, timezone

from flask import Blueprint, Response, abort, g, request

from app.extensions import db
from app.geo.hosts import site_url_for
from app.geo.render import render_page, render_robots, render_sitemap
from app.models import BotHitDaily, Site

public_bp = Blueprint("public", __name__)

# User-Agent dei bot più comuni (crawler AI e search). Il nome canonico è
# quello salvato in bot_hits_daily.bot. matching case-insensitive su token.
_BOT_PATTERNS = [
    (r"\bGPTBot\b", "GPTBot"),
    (r"OAI-SearchBot", "OAI-SearchBot"),
    (r"ChatGPT-User", "ChatGPT-User"),
    (r"Claude[- ]?(Bot|WebFetch|SearchBot|User|Web)", "ClaudeBot"),
    (r"PerplexityBot", "PerplexityBot"),
    (r"Perplexity-User", "Perplexity-User"),
    (r"Googlebot", "Googlebot"),
    (r"Google-Extended", "Google-Extended"),
    (r"Bingbot", "Bingbot"),
    (r"DuckAssistBot", "DuckAssistBot"),
    (r"Applebot-Extended", "Applebot"),
    (r"Amazonbot", "Amazonbot"),
    (r"cohere-ai", "Cohere"),
    (r"MistralAI-User", "Mistral"),
    (r"Bytespider", "Bytespider"),
    (r"CCBot", "CCBot"),
    (r"meta-externalagent", "MetaBot"),
    (r"LinkedInBot", "LinkedInBot"),
    (r"DuckDuckBot", "DuckDuckBot"),
]
_BOT_RE = [(re.compile(p, re.I), name) for p, name in _BOT_PATTERNS]


def _detect_bot(user_agent: str) -> str | None:
    for rx, name in _BOT_RE:
        if rx.search(user_agent or ""):
            return name
    return None


def _current_site() -> tuple[Site, str]:
    slug = getattr(g, "tenant_slug", None)
    if not slug:
        abort(404)
    site = Site.query.filter_by(slug=slug, status="active").first()
    if site is None:
        # Slug inesistente o sospeso: 404, senza dire quale dei due (anti
        # enumeration dei tenant).
        abort(404)
    if site.mode == "headless":
        # Il sito headless vive sul dominio del cliente: i suoi dati si erogano
        # da /v1/geo/* (host app). Lo slug è solo un identificativo interno.
        abort(404)
    return site, site_url_for(slug)


def _wants_markdown() -> bool:
    return "text/markdown" in (request.headers.get("Accept") or "").lower()


def _conditional(etag: str, body: str, mimetype: str, extra_headers: dict) -> Response:
    """`mimetype` senza charset: Werkzeug aggiunge ; charset=utf-8 da solo per
    i tipi text/* (passarlo due volte darebbe "utf-8; charset=utf-8")."""
    inm = request.headers.get("If-None-Match")
    if inm and inm.strip() == etag:
        resp = Response(status=304)
    else:
        resp = Response(body, mimetype=mimetype)
    resp.headers["ETag"] = etag
    resp.headers["Cache-Control"] = "public, max-age=120"
    for k, v in extra_headers.items():
        resp.headers[k] = v
    return resp


@public_bp.route("/")
def page():
    site, base_url = _current_site()
    r = render_page(site, base_url)
    md = _wants_markdown()
    bot = _detect_bot(request.headers.get("User-Agent", ""))
    if bot:
        _record_bot_hit(site.id, bot, "markdown" if md else "html")
    if md:
        return _conditional(r.etag_md, r.md, "text/markdown",
                            {"Vary": "Accept", "Content-Security-Policy": "default-src 'none'"})
    return _conditional(r.etag_html, r.html, "text/html",
                        {"Vary": "Accept"})


@public_bp.route("/index.md")
def index_md():
    site, base_url = _current_site()
    r = render_page(site, base_url)
    bot = _detect_bot(request.headers.get("User-Agent", ""))
    if bot:
        _record_bot_hit(site.id, bot, "markdown")
    return _conditional(r.etag_md, r.md, "text/markdown",
                        {"Content-Security-Policy": "default-src 'none'"})


@public_bp.route("/llms.txt")
def llms_txt():
    site, base_url = _current_site()
    r = render_page(site, base_url)
    return _conditional(_etag_of(r.llms_txt), r.llms_txt, "text/plain", {})


@public_bp.route("/robots.txt")
def robots_txt():
    site, base_url = _current_site()
    body = render_robots(site, base_url)
    return _conditional(_etag_of(body), body, "text/plain", {})


@public_bp.route("/sitemap.xml")
def sitemap_xml():
    site, base_url = _current_site()
    body = render_sitemap(site, base_url)
    return _conditional(_etag_of(body), body, "application/xml", {})


@public_bp.route("/logo")
def logo():
    """Logo dell'attività (base64 in DB), servito sul sottodominio del tenant:
    usato come favicon e intestazione. 404 se il sito non ha logo."""
    import base64

    site, _ = _current_site()
    if not site.logo:
        abort(404)
    try:
        data = base64.b64decode(site.logo)
    except Exception:  # noqa: BLE001 — dato corrotto: meglio 404 che 500
        abort(404)
    resp = Response(data, mimetype=site.logo_mime or "image/png")
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp


def _etag_of(body: str) -> str:
    import hashlib

    return '"' + hashlib.sha256(body.encode("utf-8")).hexdigest()[:32] + '"'


def _record_bot_hit(site_id: int, bot: str, fmt: str) -> None:
    """Aggregazione (site, giorno, bot, formato) con un solo statement:
    INSERT ... ON CONFLICT DO UPDATE SET hits = hits + 1. Il conteggio non
    deve MAI rompere la risposta: qualunque errore è silenzioso."""
    try:
        dialect = db.engine.dialect.name
        if dialect == "postgresql":
            from sqlalchemy.dialects.postgresql import insert as upsert
        elif dialect == "sqlite":
            from sqlalchemy.dialects.sqlite import insert as upsert
        else:
            return
        stmt = upsert(BotHitDaily.__table__).values(
            site_id=site_id, day=datetime.now(timezone.utc).date(), bot=bot, format=fmt, hits=1
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["site_id", "day", "bot", "format"],
            set_={"hits": BotHitDaily.__table__.c.hits + 1},
        )
        db.session.execute(stmt)
        db.session.commit()
    except Exception:  # noqa: BLE001 — statistiche: mai un 500 su una pagina pubblica
        db.session.rollback()
