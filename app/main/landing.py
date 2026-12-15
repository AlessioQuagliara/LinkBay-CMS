"""Landing marketing dell'host app / dominio nudo.

Riusa la struttura del template acquistato (saas-landingpage-html@2: topbar +
hero con card3d + features + formati + prezzo + FAQ + footer) adattata al brand
LinkBayCMS (tema daisyUI ``linkbay`` = bianco/nero + rosso #FF5758, font Dubai,
vedi app/static/css/brand-theme.css) e ai contenuti del prodotto GEO-Lite.

Coerente col prodotto: la copy vive in UNICA sorgente (``CTX``) da cui derivano
sia l'HTML (``/``) sia il Markdown (``/index.md``) — stesso principio dei siti
dei tenant (app/geo/render.py). Il JSON-LD FAQPage nel template è generato
dallo stesso ``CTX["faqs"]`` mostrato in pagina, così restano allineati.
"""
from flask import Response, render_template

BRAND = "LinkBayCMS"

CTX = {
    "brand": BRAND,
    # --- hero (#home) ---
    "kicker": "Open source · gratuito · self-hosted",
    "h1_pre": "Pagine web che ",
    "h1_hi": "i motori generativi",
    "h1_post": " sanno leggere.",
    "lede": (
        "LinkBayCMS è un micro-CMS leggero: compili un form (identità, offerte e "
        "prezzi, FAQ, contatti) e pubblichi una landing ottimizzata per SEO e GEO "
        "— HTML, Markdown, JSON-LD Schema.org e llms.txt dallo stesso contenuto, "
        "sul tuo sottodominio."
    ),
    "cta_primary": "Crea il tuo sito gratis",
    "cta_secondary": "Come funziona",
    # --- lettori della pagina (crawler di ricerca e AI) ---
    "readers_title": "Una pagina, letta sia dai crawler di ricerca sia da quelli AI",
    "readers": ["Google", "ChatGPT", "Perplexity", "Claude", "Bing", "Copilot"],
    # --- features (#features) ---
    "features_title": "Un solo form. Tutto il resto lo genera.",
    "features_lead": "Niente tracciamento, niente build step, niente da installare sul sito: compili i dati, LinkBayCMS li pubblica in ogni formato che serve.",
    "features": [
        {
            "icon": "lucide:file-code-2",
            "badge": "Un form",
            "title": "Inserisci i dati una volta sola",
            "text": "Identità, offerte e prezzi, FAQ, contatti e orari in un'unica scheda, validata.",
            "bullets": [
                "Campi controllati (lunghezze, URL solo https, testi plain)",
                "Ogni sito sul proprio sottodominio: cliente.tuodominio.it",
                "Limite di siti per account, anti-abuso",
            ],
        },
        {
            "icon": "lucide:file-text",
            "badge": "Stessi fatti",
            "title": "HTML e Markdown, mai incoerenti",
            "text": "Dallo stesso JSON derivano HTML e Markdown con gli identici contenuti: un test verifica la parità, fatto per fatto.",
            "bullets": [
                "Accept: text/markdown sullo stesso URL",
                "Vary: Accept — nessuna versione nascosta per bot",
                "llms.txt e /index.md espliciti",
            ],
        },
        {
            "icon": "lucide:braces",
            "badge": "Machine-readable",
            "title": "JSON-LD Schema.org completo",
            "text": "Un unico @graph con l'entità principale, le FAQ e le offerte: i dati strutturati che i motori usano davvero.",
            "bullets": [
                "LocalBusiness / OnlineBusiness / Organization",
                "FAQPage con domande e risposte",
                "Offer con prezzo e valuta",
            ],
        },
    ],
    # --- formati di output (#integrations) ---
    "formats_title": "Cosa pubblichi, dai tuoi dati",
    "formats_lead": "Ogni rappresentazione nasce dallo stesso JSON validato: nessuna delle due può divergere dall'altra.",
    "formats": [
        {"icon": "lucide:file-code-2", "name": "HTML", "note": "landing veloce e leggibile"},
        {"icon": "lucide:file-text", "name": "Markdown", "note": "/index.md, stessi fatti"},
        {"icon": "lucide:braces", "name": "JSON-LD", "note": "Schema.org in un @graph"},
        {"icon": "lucide:sparkles", "name": "llms.txt", "note": "indice per i LLM"},
        {"icon": "lucide:bot", "name": "robots.txt", "note": "crawler-friendly"},
        {"icon": "lucide:map", "name": "sitemap.xml", "note": "indicizzazione"},
    ],
    # --- come funziona (band) ---
    "steps": [
        {"n": "1", "title": "Compila il form", "text": "Aggiungi identità, offerte/prezzi, FAQ e contatti dalla dashboard."},
        {"n": "2", "title": "Pubblica", "text": "Il JSON genera HTML, Markdown, JSON-LD, robots.txt e sitemap.xml."},
        {"n": "3", "title": "Fatti trovare", "text": "Googlebot, GPTBot, ClaudeBot e PerplexityBot leggono la pagina sul tuo sottodominio."},
    ],
    # --- prezzo (band #pricing) ---
    "plan_label": "Tutto incluso",
    "plan_price": "0",
    "plan_period": "gratuito, per sempre",
    "plan_bullets": [
        "Nessun costo né abbonamento",
        "Open source, licenza MIT",
        "Self-host su un VPS con Docker",
        "Nessun cookie né tracker sulle pagine pubbliche",
    ],
    "plan_cta": "Inizia gratis",
    # --- FAQ (#faq) ---
    "faq_title": "Domande frequenti",
    "faq_lead": "Le cose che chiedi nei primi due minuti.",
    "faqs": [
        {
            "q": "Cos'è la GEO e perché mi serve?",
            "a": "La Generative Engine Optimization è l'equivalente della SEO per i motori generativi (ChatGPT, Perplexity, Copilot…): significa pubblicare la stessa pagina in forme che anche un LLM sa leggere — Markdown pulito e JSON-LD completo, oltre all'HTML. LinkBayCMS lo fa automaticamente dai dati del tuo form.",
        },
        {
            "q": "Devo saper programmare?",
            "a": "No. Compili un form con i dati della tua attività: il resto (HTML, Markdown, JSON-LD, robots.txt, sitemap) è generato e pubblicato da solo sul tuo sottodominio.",
        },
        {
            "q": "È davvero gratuito?",
            "a": "Sì: open source con licenza MIT. Lo puoi usare, copiare e modificare. Il costo è solo l'hosting sul tuo server (un VPS economico basta).",
        },
        {
            "q": "Markdown e HTML sono due pagine diverse?",
            "a": "No: sono la stessa pagina in due formati, generati dallo stesso contenuto. Richiedendo text/markdown ottieni il Markdown; senza, l'HTML. I fatti sono identici e un test automatico lo verifica.",
        },
        {
            "q": "I bot vedono contenuti diversi dagli umani?",
            "a": "Mai. Lo User-Agent serve solo a contare le visite dei crawler, non a cambiare ciò che viene servito: evitare il cloaking è un requisito, non un optional.",
        },
    ],
    "footer_note": "micro-CMS open source per pagine ottimizzate SEO e GEO.",
    "founder_url": "https://www.alessioquagliara.com",
}


def landing_html():
    # Werkzeug aggiunge ; charset=utf-8 da solo per i text/*: mimetype secco.
    return Response(render_template("main/landing.html", **CTX), mimetype="text/html")


def landing_md():
    # `base_url` dal config (il .md non ha url_for _external affidabile dietro
    # dispatcher); è la stessa base usata dall'HTML via config.APP_BASE_URL.
    from flask import current_app

    ctx = dict(CTX, base_url=current_app.config.get("APP_BASE_URL", "").rstrip("/"))
    return Response(render_template("main/landing.md", **ctx), mimetype="text/markdown")
