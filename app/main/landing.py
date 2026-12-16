"""Landing marketing dell'host app / dominio nudo.

Struttura dal template acquistato (saas-landingpage-html@2) adattata al brand
LinkBayCMS (tema daisyUI ``linkbay``: bianco/nero + rosso #FF5758, font Dubai).

LinkBayCMS è **chiuso e proprietario**, marchio registrato di Alessio Quagliara:
servizio **gratis da usare**, ma NON open source e NON self-hostable. Copy
semplice e corta, per titolari d'attività non tecnici.

Unica sorgente ``CTX`` per HTML (``/``), Markdown (``/index.md``) e llms.txt
(``/llms.txt``) — la pagina è la demo di ciò che il prodotto fa coi siti dei
clienti (dogfooding GEO). Il JSON-LD FAQPage esce dallo stesso ``CTX["faqs"]``.
"""
from flask import Response, current_app, render_template

BRAND = "LinkBayCMS"

CTX = {
    "brand": BRAND,
    "lang": "it",
    "seo_title": "GEO Gratis | Pagina web per attività locali, pronta per Google e AI Crawler",
    "seo_description": (
        "Compili un modulo e pubblichi la pagina della tua attività in HTML, testo "
        "e dati strutturati: veloce, coerente e leggibile da Google, ChatGPT e Perplexity."
    ),
    "date_modified": "2026-12-15",
    # --- hero ---
    "eyebrow": "GEO · Gratis · Per attività locali",
    # Un SOLO accento rosso, sulla novità: "assistenti AI".
    "h1_lead": "La pagina della tua attività, leggibile da Google e dagli ",
    "h1_kw": "assistenti AI",
    "h1": "La pagina della tua attività, leggibile da Google e dagli assistenti AI",
    "subtitle": (
        "Compili un modulo con servizi, prezzi e domande frequenti. In pochi minuti "
        "hai una pagina veloce sul tuo indirizzo, nel formato che i motori di ricerca "
        "e l'AI capiscono."
    ),
    "cta_primary": "Crea la tua pagina gratis",
    "cta_secondary": "Come funziona",
    "subnote": "Gratis. Nessuna carta. Nessun codice da scrivere.",
    # --- "per chi è" (tag semplici, non bottoni) ---
    "audience_title": "Pensato per",
    "audiences": [
        {"label": "Ristoranti", "icon": "lucide:utensils"},
        {"label": "Parrucchieri", "icon": "lucide:scissors"},
        {"label": "Studi professionali", "icon": "lucide:briefcase"},
        {"label": "Palestre", "icon": "lucide:dumbbell"},
        {"label": "Artigiani", "icon": "lucide:hammer"},
        {"label": "Hotel", "icon": "lucide:bed-double"},
    ],
    # --- benefici (problemi risolti), titolo dal punto di vista del lettore ---
    "benefits_title": "Una pagina, una sola verità",
    "benefits_lead": "Il sito lo facciamo noi: tu curi solo i contenuti.",
    "benefits": [
        {"icon": "lucide:layout-template", "title": "Niente sito da gestire", "text": "Compili un modulo: della pagina, del layout e della messa online pensiamo noi."},
        {"icon": "lucide:link-2", "title": "Una sola fonte di verità", "text": "Prezzi e orari vivono in un punto unico e restano uguali ovunque, senza copie in disaccordo."},
        {"icon": "lucide:cpu", "title": "Dati che le macchine capiscono", "text": "Scheda attività, FAQ e offerte in formato strutturato: leggibili da persone e assistenti AI."},
    ],
    # --- come funziona (il codice vive qui, non nell'hero) ---
    "how_title": "Come funziona",
    "steps": [
        {"n": "1", "title": "Compila il modulo", "text": "Servizi, prezzi, FAQ e contatti della tua attività."},
        {"n": "2", "title": "Pubblichiamo", "text": "Creiamo la pagina sul tuo indirizzo e la aggiorniamo quando cambi."},
        {"n": "3", "title": "Ti trovano", "text": "Esce anche in testo semplice per ChatGPT, Perplexity e simili."},
    ],
    # --- cosa ottieni (formati) ---
    "formats_title": "Cosa ottieni",
    "formats_lead": "Un indirizzo tutto tuo, pronto da condividere.",
    "formats": [
        {"icon": "lucide:file-code-2", "name": "Pagina web", "note": "veloce, per i clienti"},
        {"icon": "lucide:file-text", "name": "Testo semplice", "note": "per gli assistenti AI"},
        {"icon": "lucide:braces", "name": "Dati strutturati", "note": "per Google e i motori"},
        {"icon": "lucide:map", "name": "Pronta per l'indice", "note": "sitemap e robots"},
    ],
    # --- mini esempi (prove concrete) ---
    "examples_title": "Guarda due esempi veri",
    "examples": [
        {"name": "Ristorante da Paperino", "kind": "Ristorante · Bologna", "href": "esempio"},
        {"name": "Saluto & Stile", "kind": "Parrucchiere · Milano", "href": "esempio_parrucchiere"},
    ],
    # --- anteprima hero (solo pagina, etichetta discreta + "Vedi come") ---
    "preview": {
        "name": "Ristorante da Paperino",
        "kind": "Ristorante · Bologna · €€",
        "desc": "Cucina di mare, pesce fresco ogni giorno.",
        "hours": "Mar–Dom · 12:00–22:30",
        "phone": "+39 051 222 333",
        "offer_name": "Menu pranzo",
        "offer_price": "15€",
        "faq_q": "Accettate carte?",
        "faq_a": "Sì, tutte.",
    },
    # --- FAQ (qui vive la definizione di GEO, non nell'hero) ---
    "faq_title": "Domande frequenti",
    "faqs": [
        {"q": "Cos'è la GEO e perché mi serve?", "a": "GEO sta per Generative Engine Optimization: preparare la pagina perché anche i motori con intelligenza artificiale — ChatGPT, Perplexity, la ricerca di Google con AI — la leggano e consiglino. Con LinkBayCMS nasce già così: leggi la guida."},
        {"q": "È davvero gratis? Qual è il limite?", "a": "Sì, gratis, senza carta di credito. Ogni account pubblica fino a 3 pagine. Se ti serve di più, scrivici."},
        {"q": "Perché è gratis? Dove sta il trucco?", "a": "Nessun trucco: offriamo il servizio a costo zero per far conoscere il prodotto. Se in futuro arriveranno funzioni a pagamento, ti avviseremo prima e potrai sempre esportare."},
        {"q": "È open source? Posso installarlo sul mio server?", "a": "No. Il servizio è gratis da usare, ma il software e il marchio LinkBayCMS sono chiusi e proprietari (marchio registrato di Alessio Quagliara): non è open source e non si auto-ospita."},
        {"q": "Cosa garantite e cosa no?", "a": "Garantiamo una pagina corretta, veloce e con dati strutturati. La GEO aumenta le probabilità di essere consigliato, ma nessuno può promettere una posizione precisa: diffida di chi lo fa."},
        {"q": "Devo saper fare qualcosa di tecnico?", "a": "No. Compili un modulo con i dati della tua attività; la pagina la creiamo e la pubblichiamo noi."},
    ],
    # --- CTA finale (stesso verbo dell'hero) ---
    "final_cta_title": "Pubblica la tua prima pagina in 5 minuti",
    "final_cta_btn": "Crea la tua pagina gratis",
    # --- badge Solnovo (solo nel footer) ---
    "solnovo_title": "LinkBayCMS è anche su Solnovo",
    "solnovo_url": "https://solnovo.it/solution/linkbaycms-marketing-seo--sol-1788795997242?ref=badge",
    "solnovo_badge": "https://solnovo.it/badges/solnovo-badge-light.svg",
    "footer_note": "micro-CMS gratuito per le attività locali.",
    "founder_url": "https://www.alessioquagliara.com",
}


def _base_url() -> str:
    return current_app.config.get("APP_BASE_URL", "").rstrip("/")


def landing_html():
    # Werkzeug aggiunge ; charset=utf-8 da solo per i text/*: mimetype secco.
    return Response(render_template("main/landing.html", base_url=_base_url(), **CTX), mimetype="text/html")


def landing_md():
    return Response(render_template("main/landing.md", base_url=_base_url(), **CTX), mimetype="text/markdown")


def landing_llms():
    return Response(render_template("main/llms.txt", base_url=_base_url(), **CTX), mimetype="text/plain")
