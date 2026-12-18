"""Motore di rendering GEO: da un Site (JSON `data` validato) produce TUTTE le
rappresentazioni pubbliche — HTML, Markdown, JSON-LD, llms.txt, robots.txt,
sitemap.xml — da un'unica sorgente e da un unico contesto (vedi `_context`).

Principio GEO #1 (PLAN.md): HTML e Markdown contengono gli stessi fatti,
perché entrambi renderizzano la stessa struttura. Il test di parità
(tests/test_geo.py) lo verifica.
"""
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from flask import current_app
from jinja2 import Environment, FileSystemLoader

from app.geo.schema import SCHEMA_VERSION, SiteData, display_price, palette_vars

_TEMPLATE_DIR = Path(__file__).parent / "templates"

def _autoescape(name: str | None) -> bool:
    """HTML e XML vanno sfuggati; Markdown e testo NO (sarebbero entità
    HTML nel .md). Con i nomi "x.html.j2" l'estensione dopo l'ultimo punto
    è sempre "j2", quindi si valuta il suffisso composito."""
    return bool(name) and name.endswith((".html.j2", ".xml.j2"))


_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=_autoescape,
    trim_blocks=True,
    lstrip_blocks=True,
)

# Cache in-memory per worker, chiave (site_id, updated_at, schema_version).
# Non serve invalidazione: la chiave CAMBIA a ogni salvataggio. Limitata per
# non crescere all'infinito su un VPS piccolo.
_cache: dict[tuple, "Rendered"] = {}
_CACHE_MAX = 256


@dataclass
class Rendered:
    html: str
    md: str
    jsonld: str  # JSON-LD canonico (stringa serializzata, riusata dentro html)
    llms_txt: str
    etag_html: str
    etag_md: str

    def get(self, key: str) -> str:
        return getattr(self, key)


@dataclass
class PageContext:
    """Fatti già pronti per i template: una sola lista, usata da HTML e MD."""

    name: str
    tagline: str
    description: str
    url: str
    business_type_label: str  # per il testo della pagina
    phone: str
    email: str
    price_range: str
    address_lines: list[str] = field(default_factory=list)
    hours_lines: list[str] = field(default_factory=list)
    offers: list[dict] = field(default_factory=list)
    faqs: list[dict] = field(default_factory=list)
    links: list[dict] = field(default_factory=list)
    theme: str = "classico"
    palette: str = "rosso"
    css_vars: dict = field(default_factory=dict)  # --bg,--surface,--fg,--muted,--accent,--on-accent,--border


def build_context(site, base_url: str) -> PageContext:
    data = SiteData.model_validate(site.data)
    address_lines = []
    if data.address:
        a = data.address
        parts = [p for p in [a.street, ", ".join(x for x in [a.postal_code, a.locality] if x), a.region, a.country] if p]
        address_lines = [p for p in parts if p]
    day_abbr = {
        "Monday": "Lun", "Tuesday": "Mar", "Wednesday": "Mer", "Thursday": "Gio",
        "Friday": "Ven", "Saturday": "Sab", "Sunday": "Dom",
    }
    hours_lines = []
    for oh in data.opening_hours:
        days = ", ".join(day_abbr[d] for d in oh.days)
        if oh.opens and oh.closes:
            hours_lines.append(f"{days}: {oh.opens}–{oh.closes}")
        else:
            hours_lines.append(days)
    type_labels = {"local": "Attività locale", "online": "Attività online", "organization": "Organizzazione"}
    return PageContext(
        name=data.name,
        tagline=data.tagline,
        description=data.description,
        url=base_url.rstrip("/"),
        business_type_label=type_labels[data.business_type],
        phone=data.phone,
        email=data.email,
        price_range=data.price_range,
        address_lines=address_lines,
        hours_lines=hours_lines,
        offers=[
            {
                "name": o.name,
                "description": o.description,
                # display_price: testo scelto dall'utente o "[valore] [simbolo]"
                # dal prezzo numerico — la stessa stringa in HTML e Markdown.
                "price": display_price(o),
                "url": o.url,
            }
            for o in data.offers
        ],
        faqs=[{"q": f.question, "a": f.answer} for f in data.faqs],
        links=[{"label": l.label, "url": l.url} for l in data.links],
        theme=data.theme,
        palette=data.palette,
        css_vars=palette_vars(data.palette, data.accent),
    )


def build_jsonld(site, base_url: str) -> dict:
    """JSON-LD in un solo @graph (principio GEO: completa e coerente con la
    pagina). LocalBusiness / OnlineBusiness / Organization a seconda del tipo;
    FAQPage e Offer nello stesso graph, referenziati dal soggetto."""
    data = SiteData.model_validate(site.data)
    url = base_url.rstrip("/") + "/"
    subject_types = {
        "local": ["LocalBusiness"],
        "online": ["OnlineBusiness"],
        "organization": ["Organization"],
    }
    # Un tipo Schema.org specifico (Restaurant, HairSalon, …) vince sul tipo
    # generico derivato da business_type.
    types = [data.schema_type] if data.schema_type else subject_types[data.business_type]
    subject: dict = {
        "@type": types,
        "@id": url + "#business",
        "name": data.name,
        "url": url,
    }
    if data.tagline:
        subject["slogan"] = data.tagline
    if data.description:
        subject["description"] = data.description
    if data.phone:
        subject["telephone"] = data.phone
    if data.email:
        subject["email"] = data.email
    if data.price_range:
        subject["priceRange"] = data.price_range
    if data.address and any([data.address.street, data.address.locality, data.address.region, data.address.postal_code, data.address.country]):
        a = data.address
        addr = {"@type": "PostalAddress"}
        if a.street:
            addr["streetAddress"] = a.street
        if a.locality:
            addr["addressLocality"] = a.locality
        if a.region:
            addr["addressRegion"] = a.region
        if a.postal_code:
            addr["postalCode"] = a.postal_code
        if a.country:
            addr["addressCountry"] = a.country
        subject["address"] = addr
    if data.geo:
        subject["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": data.geo.lat,
            "longitude": data.geo.lng,
        }
    if data.opening_hours:
        subject["openingHoursSpecification"] = [
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": [f"https://schema.org/{d}" for d in oh.days],
                "opens": oh.opens,
                "closes": oh.closes,
            }
            for oh in data.opening_hours
            if oh.opens and oh.closes
        ]
    if data.links:
        subject["sameAs"] = [l.url for l in data.links]

    graph: list[dict] = [subject]

    if data.offers:
        catalog_items, offers = [], []
        for i, o in enumerate(data.offers, start=1):
            offer_id = f"{url}#offer-{i}"
            offer: dict = {"@type": "Offer", "@id": offer_id, "name": o.name, "url": url}
            if o.description:
                offer["description"] = o.description
            if o.price_value is not None and o.price_currency:
                offer["price"] = f"{o.price_value:.2f}"
                offer["priceCurrency"] = o.price_currency
            offers.append(offer)
            catalog_items.append({"@type": "ListItem", "position": i, "item": {"@id": offer_id}})
        subject["hasOfferCatalog"] = {
            "@type": "OfferCatalog",
            "@id": url + "#catalog",
            "name": f"{data.name} — offerte",
            "itemListElement": catalog_items,
        }
        graph.extend(offers)

    if data.faqs:
        graph.append({
            "@type": "FAQPage",
            "@id": url + "#faq",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f.question,
                    "acceptedAnswer": {"@type": "Answer", "text": f.answer},
                }
                for f in data.faqs
            ],
        })

    return {"@context": "https://schema.org", "@graph": graph}


def render_page(site, base_url: str) -> Rendered:
    """HTML + Markdown + JSON-LD + llms.txt per un sito (con cache).

    La base_url è parte della chiave: lo stesso sito headless può essere
    renderizzato sul dominio esterno (payload API) e — in futuro — altrove;
    senza chiave estesa due basi diverse condividerebbero una cache sbagliata."""
    key = (site.id, site.updated_at, SCHEMA_VERSION, base_url)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    ctx = build_context(site, base_url)
    # json.dumps non sfugge "/" da solo: un campo che contenesse "</script>"
    # romperebbe lo script JSON-LD. I testi sono già ripuliti in validazione
    # (schema.py), ma l'escape di "<" rende il blocco blindato a prescindere.
    jsonld = json.dumps(
        build_jsonld(site, base_url), ensure_ascii=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    from datetime import datetime, timezone

    ctx_dict = {
        "ctx": ctx,
        "jsonld": jsonld,
        "slug": site.slug,
        # il CSS vive sull'host app (i tenant non servono /static): URL assoluto
        # sotto /static/, nome con hash, Cache-Control: immutable (config.GEO_CSS_FILE).
        "css_url": (current_app.config.get("APP_BASE_URL") or "").rstrip("/") + "/static/"
        + current_app.config.get("GEO_CSS_FILE", "css/geo.css"),
        "type_label": ctx.business_type_label,
        "year": datetime.now(timezone.utc).year,
        # logo servito dal route pubblico /logo del tenant (cache-bust su updated_at)
        "logo_url": (base_url.rstrip("/") + "/logo") if getattr(site, "logo", None) else None,
    }
    html = _env.get_template("page.html.j2").render(**ctx_dict)
    md = _env.get_template("page.md.j2").render(**ctx_dict)
    llms = _env.get_template("llms.txt.j2").render(**ctx_dict)

    r = Rendered(
        html=html,
        md=md,
        jsonld=jsonld,
        llms_txt=llms,
        etag_html=_etag(html),
        etag_md=_etag(md),
    )
    if len(_cache) >= _CACHE_MAX:
        _cache.clear()
    _cache[key] = r
    return r


def render_embed(site, api_base: str) -> str:
    """Script JS di integrazione headless (< 2 KB, zero dipendenze). api_base
    è l'URL assoluto radice dell'API, es. https://app.example.test/v1/geo."""
    return _env.get_template("embed.js.j2").render(api_key=site.api_key, api_base=api_base)


def render_robots(site, base_url: str) -> str:
    return _env.get_template("robots.txt.j2").render(
        base_url=base_url.rstrip("/"), slug=site.slug
    )


def render_sitemap(site, base_url: str) -> str:
    return _env.get_template("sitemap.xml.j2").render(
        base_url=base_url.rstrip("/"),
        lastmod=site.updated_at.date().isoformat() if site.updated_at else "",
    )


def _etag(content: str) -> str:
    return '"' + hashlib.sha256(content.encode("utf-8")).hexdigest()[:32] + '"'


def invalidate_cache(site_id: int | None = None) -> None:
    """La cache è keyed su updated_at, quindi un salvataggio la salta da
    sola; questa funzione svuota (tutto o un sito) dopo un cambio di stato."""
    if site_id is None:
        _cache.clear()
    else:
        for k in [k for k in _cache if k[0] == site_id]:
            _cache.pop(k, None)
