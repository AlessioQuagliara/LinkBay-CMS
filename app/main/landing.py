"""Landing marketing dell'host app / dominio nudo.

Riusa la struttura del template acquistato (saas-landingpage-html@2: topbar,
hero, benefici, formati, FAQ, CTA, footer) adattata al brand LinkBayCMS (tema
daisyUI ``linkbay``: bianco/nero + rosso #FF5758, font Dubai) e ai contenuti del
prodotto GEO-Lite.

LinkBayCMS è un **prodotto proprietario** di Alessio Quagliara (marchio
registrato): servizio gestito da noi, NON open source, NON self-hosted, NON
"gratis". La copy è volutamente semplice e corta, per un pubblico non tecnico.

Unica sorgente ``CTX`` per HTML (``/``), Markdown (``/index.md``) e llms.txt
(``/llms.txt``): la pagina è la demo di ciò che il prodotto fa coi siti dei
clienti (dogfooding GEO). Il JSON-LD FAQPage esce dallo stesso ``CTX["faqs"]``.
"""
from flask import Response, render_template

BRAND = "LinkBayCMS"

CTX = {
    "brand": BRAND,
    # --- SEO on-page (lingua sorgente: it) ---
    "lang": "it",
    "seo_title": "Pagina web per attività locali, pronta per Google e AI",
    "seo_description": (
        "Compili un modulo e pubblichi la pagina della tua attività in HTML, testo "
        "e dati strutturati: veloce, coerente e leggibile da Google, ChatGPT e Perplexity."
    ),
    # dataModified onesto: riflette la revisione attuale della landing.
    "date_modified": "2026-12-15",
    # --- hero ---
    "eyebrow": "Gratis · Per attività locali",
    # H1 spezzato per colorare di rosso le keyword "Google" e "assistenti AI".
    "h1_lead": "La pagina della tua attività, leggibile da ",
    "h1_kw1": "Google",
    "h1_mid": " e dagli ",
    "h1_kw2": "assistenti AI",
    "h1": "La pagina della tua attività, leggibile da Google e dagli assistenti AI",
    "subtitle": (
        "Compili un modulo con servizi, prezzi e domande frequenti. In pochi minuti "
        "hai una pagina veloce sul tuo indirizzo, con i dati nel formato che i motori "
        "di ricerca capiscono."
    ),
    "cta_primary": "Crea la tua pagina gratis",
    "cta_secondary": "Come funziona",
    "subnote": "Gratis. Nessuna carta. Nessun codice da scrivere.",
    # --- GEO, spiegato in chiaro (è il nome del problema che risolviamo) ---
    "geo_badge": "GEO · Generative Engine Optimization",
    "geo_note": (
        "Si chiama GEO: far capire la tua pagina anche all'intelligenza artificiale "
        "— non solo a Google."
    ),
    # --- "per chi è" ---
    "audience_title": "Fatto su misura per la tua attività",
    "audiences": ["Ristoranti", "Parrucchieri", "Studi professionali", "Palestre", "Artigiani", "Hotel"],
    # --- benefici (problemi risolti) ---
    "benefits_title": "Il problema che risolviamo",
    "benefits": [
        {"icon": "lucide:layout-template", "text": "Niente sito da gestire: compili un modulo."},
        {"icon": "lucide:link-2", "text": "Una sola fonte di verità: prezzi e orari uguali per tutti."},
        {"icon": "lucide:cpu", "text": "Dati che le macchine capiscono: scheda attività, FAQ e offerte strutturate."},
    ],
    # --- come funziona ---
    "how_title": "Come funziona",
    "steps": [
        {"n": "1", "title": "Compila il modulo", "text": "Servizi, prezzi, FAQ e contatti della tua attività."},
        {"n": "2", "title": "Pubblichiamo", "text": "Creiamo la pagina sul tuo indirizzo, in più formati."},
        {"n": "3", "title": "Ti trovano", "text": "Google e gli assistenti AI leggono e consigliano i tuoi dati."},
    ],
    # --- cosa ottieni (formati) ---
    "formats_title": "Cosa ottieni",
    "formats_lead": "Un indirizzo tutto tuo, pronto da condividere.",
    "formats": [
        {"icon": "lucide:file-code-2", "name": "Pagina web", "note": "veloce, per i clienti"},
        {"icon": "lucide:file-text", "name": "Testo semplice", "note": "per gli assistenti AI"},
        {"icon": "lucide:braces", "name": "Dati strutturati", "note": "LocalBusiness, FAQ, offerte"},
        {"icon": "lucide:map", "name": "Pronta per l'indice", "note": "sitemap e robots"},
    ],
    # --- anteprima (scheda demo, non screenshot) ---
    "preview": {
        "name": "Ristorante da Paperino",
        "kind": "Ristorante · Bologna",
        "desc": "Cucina di mare, pesce fresco ogni giorno.",
        "price_range": "€€",
        "hours": "Mar–Dom · 12:00–22:30",
        "phone": "+39 051 222 333",
        "offer_name": "Menu pranzo",
        "offer_price": "15€",
        "faq_q": "Accettate carte?",
        "faq_a": "Sì, tutte.",
    },
    # --- FAQ ---
    "faq_title": "Domande frequenti",
    "faqs": [
        {"q": "Cos'è la GEO?", "a": "GEO sta per Generative Engine Optimization: preparare la pagina perché anche i motori con intelligenza artificiale — ChatGPT, Perplexity, la ricerca di Google con AI — la leggano e consiglino. Con LinkBayCMS la pagina nasce già così."},
        {"q": "È davvero gratis? Qual è il limite?", "a": "Sì, gratis, senza carta di credito. Ogni account pubblica fino a 3 pagine. Se ti serve di più, scrivici e vediamo come aiutarti."},
        {"q": "È open source? Posso installarlo sul mio server?", "a": "No. Il servizio è gratuito da usare, ma il software e il marchio LinkBayCMS sono proprietari e registrati a nome di Alessio Quagliara: non è open source e non si installa su server propri."},
        {"q": "Dove esce la mia pagina?", "a": "Su un indirizzo tutto tuo, del tipo nome-attivita.tuodominio, pronto da condividere e mettere in vetrina. Il dominio personalizzato è in arrivo."},
        {"q": "Cosa garantite e cosa no?", "a": "Garantiamo una pagina corretta, veloce e con dati strutturati. La GEO aumenta le probabilità di essere consigliato dai motori AI, ma nessuno può promettere una posizione precisa: diffida di chi lo fa."},
        {"q": "Devo saper fare qualcosa di tecnico?", "a": "No. Compili un modulo con i dati della tua attività; la pagina la creiamo e la pubblichiamo noi."},
    ],
    # --- CTA finale (non ripete l'hero) ---
    "final_cta_title": "Pubblica la tua prima pagina in 5 minuti",
    "final_cta_btn": "Inizia gratis",
    # --- badge Solnovo ---
    "solnovo_title": "LinkBayCMS è anche su Solnovo",
    "solnovo_url": "https://solnovo.it/solution/linkbaycms-marketing-seo--sol-1788795997242?ref=badge",
    "solnovo_badge": "https://solnovo.it/badges/solnovo-badge-light.svg",
    "footer_note": "servizio professionale per pagine web che leggono sia le persone sia l'intelligenza artificiale.",
    "founder_url": "https://www.alessioquagliara.com",
}


def _render(name, **extra):
    return render_template(name, **CTX, **extra)


def landing_html():
    # Werkzeug aggiunge ; charset=utf-8 da solo per i text/*: mimetype secco.
    return Response(_render("main/landing.html"), mimetype="text/html")


def landing_md():
    from flask import current_app

    base = current_app.config.get("APP_BASE_URL", "").rstrip("/")
    return Response(_render("main/landing.md", base_url=base), mimetype="text/markdown")


def landing_llms():
    from flask import current_app

    base = current_app.config.get("APP_BASE_URL", "").rstrip("/")
    return Response(_render("main/llms.txt", base_url=base), mimetype="text/plain")
