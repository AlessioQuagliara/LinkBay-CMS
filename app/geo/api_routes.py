"""Geo Integration Engine: API pubbliche headless (blueprint ``geo_api``,
radice ``/v1/geo``).

Permette a un sito ESISTENTE (WordPress, Webflow, Shopify, custom) di usare
LinkBay come motore dati GEO senza hostare pagine nostre:

- ``/embed/<api_key>.js``   script da incollare nel <head> (JSON-LD + alternate);
- ``/data/<key>/jsonld``    payload Schema.org (application/ld+json, CORS *);
- ``/data/<key>/markdown``  versione Markdown del sito (text/markdown);
- ``/data/<key>/llms.txt``  indice per agenti AI;
- ``/data/<key>/robots.txt`` robots generato per il dominio canonico;
- ``/sync/<api_key>``       tutto in un JSON (per transient di WordPress / Worker);
- ``/ping/<api_key>``       telemetria crawler (204, scrive solo UA da bot noti).

Regole non negoziabili (vedi PLAN / task headless):
- statelessness ASSOLUTA: mai sessione, mai cookie → l'utente non deve mai
  toccare ``flask.session``/``current_user`` qui; il middleware in
  app/__init__.py rimuove ``Set-Cookie`` e ``Vary: Cookie`` su /v1/geo/* come
  seconda linea di difesa;
- stessa funzione di rendering dei siti standalone: ogni payload passa da
  ``render_page(site, site_base_url(site))`` (parità dei dati);
- risposte ultra-cacheabili: ETag + 304, Cache-Control pubblico, la cache
  in-memory di render.py keyed su (site, updated_at, base).

La chiave: ``api_key`` NON è un segreto (viene pubblicata nell'embed JS), è un
identificatore non-enumerabile di dati comunque pubblici per gli AI crawler.
"""
import json

from flask import Blueprint, Response, abort, current_app, jsonify, request
from werkzeug.exceptions import HTTPException

from app.geo.hosts import site_base_url
from app.geo.public import _detect_bot, _record_bot_hit
from app.geo.render import _etag, render_embed, render_page, render_robots
from app.models import Site

geo_api_bp = Blueprint("geo_api", __name__, url_prefix="/v1/geo")

_CACHE_DATA = "public, max-age=120"
_CACHE_EMBED = "public, max-age=3600, stale-while-revalidate=86400"


def _api_base() -> str:
    return (current_app.config.get("APP_BASE_URL") or "").rstrip("/") + geo_api_bp.url_prefix


def _site_or_404(api_key: str) -> Site:
    if not api_key or len(api_key) > 64:
        abort(404)
    site = Site.query.filter_by(api_key=api_key, status="active").first()
    if site is None:
        # chiave inesistente o sito sospeso: stesso 404 (anti-enumerazione)
        abort(404)
    return site


def _cors_headers(site: Site) -> dict:
    """CORS sui data endpoint. Default: ``*`` (i dati sono pubblici by design).
    Se il sito dichiara ``allowed_origins``, l'echo è limitato a quell'elenco
    (i consumatori server-side, senza header Origin, non ne hanno bisogno)."""
    origins = site.allowed_origins or []
    origin = request.headers.get("Origin")
    if origins:
        allow = {"Access-Control-Allow-Origin": origin} if origin in origins else {}
        if origin:
            allow["Vary"] = "Origin"
        return allow
    return {"Access-Control-Allow-Origin": "*"}


def _respond(body: str, mimetype: str, *, cors=None, cache: str = _CACHE_DATA,
             extra: dict | None = None) -> Response:
    """Risposta condizionale (ETag/304) per i payload testuali dell'API."""
    etag = _etag(body)
    inm = request.headers.get("If-None-Match")
    resp = Response(status=304) if inm and inm.strip() == etag else Response(body, mimetype=mimetype)
    resp.headers["ETag"] = etag
    resp.headers["Cache-Control"] = cache
    for k, v in (cors or {}).items():
        resp.headers[k] = v
    for k, v in (extra or {}).items():
        if k.lower() == "vary" and resp.headers.get("Vary"):
            # non calpestare un Vary già posto dal CORS (es. Origin + Accept)
            resp.headers["Vary"] = resp.headers["Vary"] + ", " + v
        else:
            resp.headers[k] = v
    return resp


@geo_api_bp.errorhandler(HTTPException)
def api_error(e: HTTPException):
    """Errori in JSON come le risposte: un plugin non deve mai ricevere HTML."""
    resp = jsonify(error=e.name, status=e.code)
    resp.status_code = e.code or 500
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ------------------------------------------------------------------ embed JS


@geo_api_bp.route("/embed/<api_key>.js")
def embed(api_key: str):
    """Script client-side da incollare prima di </head> sul sito del cliente."""
    site = _site_or_404(api_key)
    body = render_embed(site, _api_base())
    return _respond(
        body,
        "application/javascript",
        cors={"Access-Control-Allow-Origin": "*"},
        cache=_CACHE_EMBED,
    )


# ------------------------------------------------------------------ data endpoints


@geo_api_bp.route("/data/<api_key>/jsonld")
def data_jsonld(api_key: str):
    site = _site_or_404(api_key)
    r = render_page(site, site_base_url(site))
    return _respond(r.jsonld, "application/ld+json", cors=_cors_headers(site))


@geo_api_bp.route("/data/<api_key>/markdown")
def data_markdown(api_key: str):
    site = _site_or_404(api_key)
    r = render_page(site, site_base_url(site))
    # lo stesso URL negozia anche in base ad Accept (content negotiation), da
    # cui il Vary: Accept sempre dichiarato.
    return _respond(r.md, "text/markdown", cors=_cors_headers(site),
                    extra={"Vary": "Accept"})


@geo_api_bp.route("/data/<api_key>/llms.txt")
def data_llms(api_key: str):
    site = _site_or_404(api_key)
    r = render_page(site, site_base_url(site))
    return _respond(r.llms_txt, "text/plain", cors=_cors_headers(site))


@geo_api_bp.route("/data/<api_key>/robots.txt")
def data_robots(api_key: str):
    site = _site_or_404(api_key)
    body = render_robots(site, site_base_url(site))
    return _respond(body, "text/plain", cors=_cors_headers(site))


# ------------------------------------------------------------------ sync / telemetria


@geo_api_bp.route("/sync/<api_key>")
def sync(api_key: str):
    """Tutto in un colpo solo: un plugin server-side (transient WP) o un
    Cloudflare Worker scarica qui e serve in locale, senza chiamarci a ogni
    visita dell'utente finale."""
    site = _site_or_404(api_key)
    base = site_base_url(site)
    r = render_page(site, base)
    payload = {
        "schema_jsonld": json.loads(r.jsonld),
        "markdown": r.md,
        "llms_txt": r.llms_txt,
        "canonical_url": base,
        "updated_at": site.updated_at.isoformat() if site.updated_at else None,
    }
    body = json.dumps(payload, ensure_ascii=False)
    return _respond(body, "application/json", cors=_cors_headers(site),
                    extra={"X-Geo-Content-Version": _etag(str(site.updated_at))})


@geo_api_bp.route("/ping/<api_key>")
def ping(api_key: str):
    """Telemetria dai browser dei crawler che eseguono JS. Scrive SOLO per UA
    riconosciuti come bot (vedi _BOT_PATTERNS in public.py): niente sessioni,
    niente cookie, risposta 204 vuota e non cacheabile."""
    site = _site_or_404(api_key)
    bot = _detect_bot(request.headers.get("User-Agent", ""))
    if bot:
        _record_bot_hit(site.id, bot, "html")
    resp = Response(status=204)
    resp.headers["Cache-Control"] = "no-store"
    return resp
