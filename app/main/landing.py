"""Landing marketing dell'host app/dominio nudo.

Stessa filosofia dei siti dei tenant: pagina pubblica, leggera, senza cookie né
CDN, e — per coerenza col prodotto — generata da UNICA sorgente di testo che
rende sia l'HTML (`/`) sia il Markdown (`/index.md`): vedi app/geo/render.py.
Non è il blueprint public_bp (quello serve i tenant): il dispatcher in
app/__init__.py richiama queste funzioni quando la richiesta arriva sull'host
app sulle path `/` e `/index.md`.
"""
from flask import Response, render_template

# Contenuto: unica fonte per HTML e Markdown. I testi sono msgid in inglese
# (lingua sorgente dell'app, vedi app/i18n.py) passabili a pybabel; i template
# li involucriamo con _() dove serve la traduzione.
BRAND = "LinkBay GEO"

CTX = {
    "brand": BRAND,
    "tagline": "Pagine web che i motori generativi sanno leggere.",
    "lede": (
        "Un micro-CMS gratuito e open source. Compili un form e pubblichi una "
        "landing ottimizzata per SEO e GEO: HTML, Markdown, JSON-LD Schema.org e "
        "llms.txt dallo stesso contenuto, sul tuo sottodominio."
    ),
    "steps": [
        {"title": "1. Compila il form", "text": "Identità, offerte e prezzi, FAQ, contatti, orari: un'unica scheda."},
        {"title": "2. Pubblica", "text": "Lo stesso JSON genera HTML, Markdown pulito, JSON-LD completo, robots.txt e sitemap.xml."},
        {"title": "3. Fatti trovare", "text": "GPTBot, ClaudeBot, Googlebot e PerplexityBot leggono la pagina sul tuo sottodominio, in HTML o in Markdown."},
    ],
    "features": [
        "Gratuito e open source",
        "Nessun cookie né tracker sulle pagine pubbliche",
        "Markdown sullo stesso URL (Accept: text/markdown)",
        "JSON-LD LocalBusiness / Organization, FAQPage e Offer",
        "Multi-sito su sottodomini con un solo deploy",
    ],
    # Titoli di sezione nella sorgente condivisa (non tradotti): così HTML e
    # Markdown riportano esattamente lo stesso testo (parità, principio GEO #1).
    "how_title": "Come funziona",
    "what_title": "Cosa ottieni",
}


def landing_html():
    # Werkzeug aggiunge ; charset=utf-8 da solo per i text/*: mimetype secco.
    return Response(render_template("main/landing.html", **CTX), mimetype="text/html")


def landing_md():
    # `base_url` dal config (il .md non ha accesso a url_for _external affidabile
    # dietro dispatcher); è la stessa base usata dall'HTML via config.APP_BASE_URL.
    from flask import current_app

    ctx = dict(CTX, base_url=current_app.config.get("APP_BASE_URL", "").rstrip("/"))
    return Response(render_template("main/landing.md", **ctx), mimetype="text/markdown")
