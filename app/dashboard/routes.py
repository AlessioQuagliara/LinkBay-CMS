"""Dashboard: elenco siti, editor a form (con anteprime HTML / Markdown /
JSON-LD) e statistiche bot.

L'editor è un form HTML server-side senza JavaScript: ogni collezione
(offerte, FAQ, link, orari) è resa come N+4 slot, compilati dai dati
esistenti; una riga vuota = riga eliminata. La validazione è la stessa
Pydantic del rendering (app/geo/schema.py): il form non può salvare dati
che il motore non sa renderizzare.
"""
from datetime import datetime, timedelta, timezone

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_babel import gettext as _
from flask_login import current_user, login_required
from pydantic import ValidationError

from app.extensions import db
from app.geo.hosts import (
    normalize_external_url,
    site_base_url,
    site_url_for,
    slug_from_external_url,
)
from app.geo.render import build_jsonld, invalidate_cache, render_page
from app.geo.schema import (
    PALETTES,
    SCHEMA_TYPE_GROUPS,
    SCHEMA_VERSION,
    THEMES,
    business_type_for_schema,
    validate_site_data,
    validate_slug,
)

MAX_LOGO_BYTES = 300 * 1024
# Solo raster: niente SVG (un /logo SVG aperto in browser può eseguire script).
_IMAGE_MAGIC = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
}
from app.models import BotHitDaily, ReservedSlug, Site
from app.models.reserved_slug import DEFAULT_RESERVED

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

# Riga vuota di default per ogni repeater: il resto lo aggiunge il JS (max 8).
_MIN_ROWS = 1


@dashboard_bp.app_context_processor
def inject_tenant_helpers():
    """tenant_url(site) e public_domain per i template della dashboard."""
    return {
        "tenant_url": lambda site: site_url_for(site.slug),
        "public_domain": current_app.config["BASE_DOMAIN"] or "subdomain.localhost",
    }


def _owned_site_or_404(site_id: int) -> Site:
    site = db.session.get(Site, site_id)
    # 404 (non 403): l'esistenza di id altrui non va rivelata.
    if site is None or site.user_id != current_user.id:
        abort(404)
    return site


@dashboard_bp.route("/")
@login_required
def sites():
    sites = (
        Site.query.filter_by(user_id=current_user.id)
        .order_by(Site.updated_at.desc())
        .all()
    )
    # Visite bot aggregate negli ultimi 7 giorni, una sola query raggruppata.
    since = datetime.now(timezone.utc).date() - timedelta(days=6)
    hits7d: dict[int, int] = {}
    if sites:
        rows = (
            db.session.query(BotHitDaily.site_id, db.func.sum(BotHitDaily.hits))
            .filter(BotHitDaily.site_id.in_([s.id for s in sites]), BotHitDaily.day >= since)
            .group_by(BotHitDaily.site_id)
            .all()
        )
        hits7d = {sid: int(total or 0) for sid, total in rows}
    for s in sites:
        s.bot_hits_7d = hits7d.get(s.id, 0)
    return render_template(
        "dashboard/sites.html",
        sites=sites,
        site_limit=current_app.config["MAX_SITES_PER_USER"],
        can_create=len(sites) < current_app.config["MAX_SITES_PER_USER"],
    )


@dashboard_bp.route("/sites/new", methods=["GET", "POST"])
@login_required
def site_new():
    count = Site.query.filter_by(user_id=current_user.id).count()
    if count >= current_app.config["MAX_SITES_PER_USER"]:
        flash(_("You've reached the maximum number of sites for your account."), "error")
        return redirect(url_for("dashboard.sites"))

    data = {}
    slug = ""
    mode = "standalone"
    external_url = ""
    if request.method == "POST":
        mode = (request.form.get("mode") or "standalone").strip().lower()
        if mode not in ("standalone", "headless"):
            mode = "standalone"
        data = _collect_form(request.form)
        errors = []

        if mode == "headless":
            # Lo slug del sito headless NON si sceglie: deriva dal dominio
            # (è solo l'identificativo interno, le pagine non vengono servite).
            raw = (request.form.get("external_url") or "").strip()
            try:
                external_url = normalize_external_url(raw)
                slug = _free_slug_for(external_url)
            except ValueError as exc:
                external_url = raw  # riproposto nel form così com'è stato scritto
                errors.append(str(exc))
            # Il logo non serve (grafica gestita dal CMS ospite): ignorato.
            logo = None
        else:
            slug = (request.form.get("slug") or "").strip().lower()
            try:
                slug = validate_slug(slug)
            except ValueError as exc:
                errors.append(str(exc))
            if slug in DEFAULT_RESERVED or ReservedSlug.query.filter_by(slug=slug).first():
                errors.append(_("That subdomain is reserved, choose another one."))
            if Site.query.filter_by(slug=slug).first():
                errors.append(_("That subdomain is already taken."))
            logo = None
            try:
                logo = _process_logo_upload()
            except ValueError as exc:
                errors.append(str(exc))

        errors += _validate_data(data)
        if not errors:
            site = Site(
                user_id=current_user.id,
                slug=slug,
                data=data,
                schema_version=SCHEMA_VERSION,
                mode=mode,
            )
            if mode == "headless":
                site.external_domain = external_url
            elif logo:
                site.logo, site.logo_mime = logo
            db.session.add(site)
            db.session.commit()
            invalidate_cache(site.id)
            flash(_("Site created."), "success")
            if mode == "headless":
                return redirect(url_for("dashboard.site_integration", site_id=site.id))
            return redirect(url_for("dashboard.site_published", site_id=site.id))
        for err in errors:
            flash(err, "error")

    return render_template(
        "dashboard/edit.html",
        site=None,
        slug=slug,
        mode=mode,
        external_url=external_url,
        ctx_data=data,
        action=url_for("dashboard.site_new"),
        public_base=current_app.config["BASE_DOMAIN"] or "subdomain.localhost",
        schema_types=SCHEMA_TYPE_GROUPS,
        schema_type_default=data.get("schema_type") or "LocalBusiness",
        themes=THEMES, palettes=PALETTES, has_logo=False,
        **_pad_collection_rows(data),
    )


def _free_slug_for(external_url: str) -> str:
    """Slug interno derivato dal dominio esterno, reso unico con un suffisso
    casuale in caso di collisione (lo slug headless non è pubblico, quindi
    l'utente non lo vede e la collisione non ha impatto percepito)."""
    import secrets

    base = slug_from_external_url(external_url)
    slug = base
    while (
        slug in DEFAULT_RESERVED
        or ReservedSlug.query.filter_by(slug=slug).first()
        or Site.query.filter_by(slug=slug).first()
    ):
        slug = f"{base}-{secrets.token_hex(2)}"[:63].strip("-")
    return slug


@dashboard_bp.route("/sites/<int:site_id>/published")
@login_required
def site_published(site_id: int):
    """Schermata di celebrazione post-pubblicazione, con i link diretti ai
    formati generati (HTML, Markdown, llms.txt) sul sottodominio del tenant.
    I siti headless non hanno una pagina LinkBay da celebrare: si va diretti
    alla guida di integrazione."""
    site = _owned_site_or_404(site_id)
    if site.is_headless:
        return redirect(url_for("dashboard.site_integration", site_id=site.id))
    url = site_url_for(site.slug)
    return render_template(
        "dashboard/published.html", site=site, base_url=url.rstrip("/")
    )


@dashboard_bp.route("/sites/<int:site_id>/integration")
@login_required
def site_integration(site_id: int):
    """Guida all'integrazione headless: script 1-click, plugin WordPress,
    reverse proxy/Cloudflare Worker, endpoint dati. Il sito ospitante resta la
    fonte canonica: LinkBay eroga solo i payload GEO da /v1/geo/*."""
    site = _owned_site_or_404(site_id)
    api_base = (current_app.config.get("APP_BASE_URL") or "").rstrip("/") + "/v1/geo"
    return render_template(
        "dashboard/integration.html",
        site=site,
        api_base=api_base,
        canonical_url=site_base_url(site),
    )


@dashboard_bp.route("/sites/<int:site_id>", methods=["GET", "POST"])
@login_required
def site_edit(site_id: int):
    site = _owned_site_or_404(site_id)
    data = dict(site.data or {})
    if request.method == "POST":
        data = _collect_form(request.form)
        errors = _validate_data(data)
        logo = None
        try:
            logo = _process_logo_upload()
        except ValueError as exc:
            errors.append(str(exc))
        if not errors:
            site.data = data
            site.schema_version = SCHEMA_VERSION
            if logo:
                site.logo, site.logo_mime = logo
            db.session.commit()
            invalidate_cache(site.id)
            flash(_("Site saved."), "success")
            return redirect(url_for("dashboard.site_edit", site_id=site.id))
        for err in errors:
            flash(err, "error")

    return render_template(
        "dashboard/edit.html",
        site=site,
        slug=site.slug,
        mode=site.mode or "standalone",
        external_url=site.external_domain or "",
        ctx_data=data,
        action=url_for("dashboard.site_edit", site_id=site.id),
        public_base=current_app.config["BASE_DOMAIN"] or "subdomain.localhost",
        schema_types=SCHEMA_TYPE_GROUPS,
        schema_type_default=data.get("schema_type") or _DEFAULT_SCHEMA_BY_BT.get(data.get("business_type", "local"), "LocalBusiness"),
        themes=THEMES, palettes=PALETTES, has_logo=bool(site.logo),
        **_pad_collection_rows(data),
    )


# Siti legacy salvati prima di schema_type: mostra il tipo coerente col
# business_type esistente.
_DEFAULT_SCHEMA_BY_BT = {"local": "LocalBusiness", "online": "OnlineBusiness", "organization": "Organization"}


def _pad_collection_rows(data: dict) -> dict:
    """Prepara le righe del form: elementi esistenti + _MIN_ROWS slot vuoti,
    con indici stabili per il re-POST."""
    return {
        "offer_rows": list(data.get("offers") or []) + [{}] * _MIN_ROWS,
        "faq_rows": list(data.get("faqs") or []) + [{}] * _MIN_ROWS,
        "link_rows": list(data.get("links") or []) + [{}] * _MIN_ROWS,
        "hour_rows": list(data.get("opening_hours") or []) + [{}] * _MIN_ROWS,
    }


@dashboard_bp.route("/sites/<int:site_id>/delete", methods=["POST"])
@login_required
def site_delete(site_id: int):
    site = _owned_site_or_404(site_id)
    db.session.delete(site)
    db.session.commit()
    invalidate_cache(site_id)
    flash(_("Site deleted."), "success")
    return redirect(url_for("dashboard.sites"))


@dashboard_bp.route("/sites/<int:site_id>/preview")
@login_required
def site_preview(site_id: int):
    """Anteprima: html (iframe), markdown, jsonld. Niente SEO qui: è una
    vista autenticata, non il pubblico."""
    site = _owned_site_or_404(site_id)
    fmt = request.args.get("fmt", "html")
    # Base canonica: dominio esterno per gli headless (il JSON-LD mostrato in
    # anteprima deve essere quello vero servito dall'API), sottodominio per gli
    # standalone.
    url = site_base_url(site)
    rendered = render_page(site, url)
    if fmt == "markdown":
        return render_template(
            "dashboard/preview.html", site=site, fmt="markdown", content=rendered.md
        )
    if fmt == "jsonld":
        import json

        pretty = json.dumps(build_jsonld(site, url), indent=2, ensure_ascii=False)
        return render_template(
            "dashboard/preview.html", site=site, fmt="jsonld", content=pretty
        )
    # html: re-indirizzato verso il pubblico reale
    return redirect(url + "/")


@dashboard_bp.route("/sites/<int:site_id>/stats")
@login_required
def site_stats(site_id: int):
    site = _owned_site_or_404(site_id)
    since = datetime.now(timezone.utc).date() - timedelta(days=13)
    rows = (
        BotHitDaily.query.filter(BotHitDaily.site_id == site.id, BotHitDaily.day >= since)
        .order_by(BotHitDaily.day.desc(), BotHitDaily.bot)
        .all()
    )
    totals: dict[str, dict] = {}
    for r in rows:
        t = totals.setdefault(r.bot, {"html": 0, "markdown": 0, "total": 0})
        t[r.format] = t.get(r.format, 0) + r.hits
        t["total"] += r.hits
    days = sorted({r.day.isoformat() for r in rows}, reverse=True)
    return render_template(
        "dashboard/stats.html",
        site=site,
        rows=rows,
        totals=sorted(totals.items(), key=lambda kv: -kv[1]["total"]),
        days=days,
    )


@dashboard_bp.route("/sites/<int:site_id>/logo")
@login_required
def site_logo(site_id: int):
    """Anteprima logo in dashboard (il pubblico lo serve su /logo sul tenant)."""
    import base64

    site = _owned_site_or_404(site_id)
    if not site.logo:
        abort(404)
    try:
        data = base64.b64decode(site.logo)
    except Exception:  # noqa: BLE001
        abort(404)
    resp = Response(data, mimetype=site.logo_mime or "image/png")
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ---------------------------------------------------------------- form → data

_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _collect_form(form) -> dict:
    """Costruisce il JSON del sito dai campi flat del form
    (``<prefix>_<indice>_<campo>``). TOLLERANTE AI BUCHI: gli indici vengono
    rilevati dalle chiavi presenti, non contati da 0 in su, così un repeater JS
    può rimuovere un blocco centrale senza spostare gli altri. Righe
    completamente vuote vengono saltate."""
    import re

    def g(name, default=""):
        return (form.get(name) or default).strip()

    def rows(prefix: str, fields: list[str]):
        """Yields (i, {campo: valore}) per ogni riga non vuota, per indice."""
        rx = re.compile(rf"^{re.escape(prefix)}_(\d+)_{re.escape(fields[0])}$")
        indices = sorted({int(m.group(1)) for k in form.keys() if (m := rx.match(k))})
        for i in indices:
            row = {f: g(f"{prefix}_{i}_{f}") for f in fields}
            if any(row.values()):
                yield i, row

    schema_type = g("schema_type") or None
    # business_type deriva dal tipo Schema.org (fallback al campo legacy).
    business_type = (
        business_type_for_schema(schema_type) if schema_type else (g("business_type") or "local")
    )

    data = {
        "name": g("name"),
        "tagline": g("tagline"),
        "description": g("description"),
        "business_type": business_type,
        "phone": g("phone"),
        "email": g("email"),
        "price_range": g("price_range"),
    }
    if schema_type:
        data["schema_type"] = schema_type
    # Aspetto: tema/palette con fallback sicuro (il selettore nel form li limita).
    th = g("theme")
    if th in THEMES:
        data["theme"] = th
    pal = g("palette")
    if pal in PALETTES:
        data["palette"] = pal

    address = {k: g(f"address_{k}") for k in ("street", "locality", "region", "postal_code", "country")}
    if any(address.values()):
        data["address"] = address

    lat, lng = g("geo_lat"), g("geo_lng")
    if lat and lng:  # non più nel form, ma retro-compatibile
        data["geo"] = {"lat": lat, "lng": lng}

    hours = []
    for i, row in rows("hour", ["opens", "closes"]):
        days = [d for d in form.getlist(f"hour_{i}_days") if d in _WEEKDAYS]
        if days:
            row["days"] = days
            hours.append(row)
    if hours:
        data["opening_hours"] = hours

    offers = []
    for i, row in rows("offer", ["name", "description", "price", "url"]):
        val, cur = g(f"offer_{i}_price_value"), g(f"offer_{i}_price_currency")
        if val:
            row["price_value"] = val
        if cur:
            row["price_currency"] = cur
        offers.append(row)
    if offers:
        data["offers"] = offers

    faqs = [row for _, row in rows("faq", ["question", "answer"])]
    if faqs:
        data["faqs"] = faqs

    links = [row for _, row in rows("link", ["label", "url"])]
    if links:
        data["links"] = links

    return data


def _process_logo_upload():
    """Logo dal <input name="logo">. Ritorna:
       - None → nessun file, mantieni l'eventuale logo esistente;
       - (base64:str, mime:str) → nuovo logo;
       Solleva ValueError con messaggio leggibile se il file è invalido."""
    f = request.files.get("logo")
    if f is None or not (f.filename or "").strip():
        return None
    raw = f.read(MAX_LOGO_BYTES + 1)
    if not raw:
        return None
    if len(raw) > MAX_LOGO_BYTES:
        raise ValueError("Logo troppo grande: massimo 300 KB.")
    mime = None
    for magic, m in _IMAGE_MAGIC.items():
        if raw.startswith(magic):
            mime = m
            break
    if mime is None and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        mime = "image/webp"
    if mime is None:
        raise ValueError("Formato non supportato: usa PNG, JPEG, WebP o GIF.")
    import base64

    return base64.b64encode(raw).decode("ascii"), mime


def _validate_data(data: dict) -> list[str]:
    """Valida il JSON raccolto con lo stesso schema Pydantic del rendering.
    Ritorna una lista di messaggi "percorso: errore" (vuota se ok)."""
    try:
        validate_site_data(data)
    except ValidationError as exc:
        return [" → ".join(str(p) for p in err["loc"]) + f": {err['msg']}" for err in exc.errors()]
    except Exception as exc:  # noqa: BLE001 — dati malformati in modi inesperati
        return [f"Validation error: {exc}"]
    return []
