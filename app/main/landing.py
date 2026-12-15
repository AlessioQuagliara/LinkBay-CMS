"""Landing marketing dell'host app / dominio nudo.

Riusa la struttura del template acquistato (saas-landingpage-html@2: topbar,
hero con card3d, funzionalità, formati, FAQ, footer) adattata al brand
LinkBayCMS (tema daisyUI ``linkbay``: bianco/nero + rosso #FF5758, font Dubai,
vedi app/static/css/brand-theme.css).

LinkBayCMS è un **prodotto proprietario** di Alessio Quagliara, brand registrato:
il servizio è gestito da noi. La copy non promette self-hosting, open source o
prezzi, e parla a un pubblico non tecnico.

Coerente col prodotto: la copy vive in UNICA sorgente (``CTX``) da cui derivano
sia l'HTML (``/``) sia il Markdown (``/index.md``). Il JSON-LD FAQPage nel
template è generato dallo stesso ``CTX["faqs"]`` mostrato in pagina.
"""
from flask import Response, render_template

BRAND = "LinkBayCMS"

CTX = {
    "brand": BRAND,
    # --- hero (#home) ---
    "kicker": "Servizio professionale · brand registrato",
    "h1_pre": "Fatti trovare anche da ",
    "h1_hi": "Google e dall'AI",
    "h1_post": ".",
    "lede": (
        "LinkBayCMS crea e pubblica la pagina della tua attività in una forma che "
        "sia le persone sia gli assistenti virtuali — ChatGPT, Perplexity, i "
        "risultati di Google — leggono e consigliano senza fatica. Tu compili un "
        "modulo, al resto pensiamo noi."
    ),
    "cta_primary": "Richiedi il tuo sito",
    "cta_secondary": "Come funziona",
    # --- lettori della pagina ---
    "readers_title": "Pensato per come cercano le persone oggi",
    "readers": ["Google", "ChatGPT", "Perplexity", "Claude", "Bing", "Copilot"],
    # --- funzionalità (#features) ---
    "features_title": "Un solo modulo, online ovunque serva",
    "features_lead": (
        "Nessun gergo tecnico: inserisci i dati della tua attività e la pagina "
        "viene pubblicata nel formato preferito da ogni motore di ricerca o "
        "assistente AI."
    ),
    "features": [
        {
            "icon": "lucide:edit-3",
            "badge": "Semplice",
            "title": "Inserisci i dati della tua attività",
            "text": "Un unico modulo chiaro: chi sei, cosa offri, prezzi, domande frequenti, contatti.",
            "bullets": [
                "Niente codice e nessuna grafica da scegliere",
                "Una pagina veloce sul tuo indirizzo",
                "Sempre modificabile, quando vuoi",
            ],
        },
        {
            "icon": "lucide:files",
            "badge": "Coerente",
            "title": "Persone e robot vedono le stesse cose",
            "text": "La pagina è disponibile sia come sito normale sia come testo semplice per l'AI, con gli stessi contenuti.",
            "bullets": [
                "Sito leggibile dai tuoi clienti",
                "Versione in testo per gli assistenti AI",
                "Prezzi e informazioni sempre allineati",
            ],
        },
        {
            "icon": "lucide:badge-check",
            "badge": "Affidabile",
            "title": "Informazioni che i motori capiscono",
            "text": "Includiamo i dati strutturati che aiutano Google e gli assistenti a mostrarti nel modo giusto.",
            "bullets": [
                "Scheda attività con contatti e orari",
                "Domande e risposte in evidenza",
                "Offerte e prezzi leggibili",
            ],
        },
    ],
    # --- cosa ottieni (#integrations) ---
    "formats_title": "Cosa ottieni",
    "formats_lead": "Un indirizzo tutto tuo, pronto da condividere, con tutto ciò che serve per essere trovato.",
    "formats": [
        {"icon": "lucide:file-code-2", "name": "Pagina web", "note": "quella che vedono i clienti"},
        {"icon": "lucide:file-text", "name": "Testo semplice", "note": "la versione per l'AI"},
        {"icon": "lucide:braces", "name": "Dati strutturati", "note": "per Google e i motori"},
        {"icon": "lucide:sparkles", "name": "Indice per l'AI", "note": "llms.txt"},
        {"icon": "lucide:bot", "name": "Regole di lettura", "note": "robots.txt"},
        {"icon": "lucide:map", "name": "Mappa del sito", "note": "per l'indice"},
    ],
    # --- come funziona ---
    "steps": [
        {"n": "1", "title": "Compila il modulo", "text": "Raccontaci la tua attività in pochi campi."},
        {"n": "2", "title": "La pubblichiamo", "text": "Creiamo la pagina sul tuo indirizzo."},
        {"n": "3", "title": "Ti trovano", "text": "Chi cerca, anche con l'AI, ti trova."},
    ],
    # --- FAQ (#faq) ---
    "faq_title": "Domande frequenti",
    "faq_lead": "Risposte brevi, senza tecnicismi.",
    "faqs": [
        {
            "q": "Che cos'è, in parole semplici?",
            "a": "Un servizio che crea e pubblica la pagina della tua attività in una forma che sia le persone sia gli assistenti AI — come ChatGPT o Perplexity — capiscono e consigliano. Tu inserisci i dati, al resto pensiamo noi.",
        },
        {
            "q": "Devo saper fare qualcosa di tecnico?",
            "a": "No. Compili un modulo con le informazioni della tua attività; la pagina la creiamo e la mettiamo online noi.",
        },
        {
            "q": "Dove finisce la mia pagina?",
            "a": "Su un indirizzo tutto tuo, del tipo nome-attivita.tuodominio: pronto da condividere, mettere sui social o in vetrina.",
        },
        {
            "q": "E se aggiungo un'offerta o cambio i prezzi?",
            "a": "Modifichi il modulo e la pagina si aggiorna ovunque nello stesso momento, restando sempre coerente.",
        },
    ],
    # --- badge Solnovo (marketplace) ---
    "solnovo_title": "LinkBayCMS è anche su Solnovo",
    "solnovo_text": "Servizio presente sul marketplace di soluzioni digitali Solnovo.",
    "solnovo_url": "https://solnovo.it/solution/linkbaycms-marketing-seo--sol-1788795997242?ref=badge",
    "solnovo_badge": "https://solnovo.it/badges/solnovo-badge-light.svg",
    "footer_note": "servizio professionale per pagine web che leggono sia le persone sia l'intelligenza artificiale.",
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
