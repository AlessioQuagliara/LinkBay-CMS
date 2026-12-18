"""Landing marketing dell'host app / dominio nudo.

Tema daisyUI ``linkbay``: bianco/nero + rosso #FF5758, font Dubai.

LinkBayCMS è **chiuso e proprietario**, marchio registrato di Alessio Quagliara:
servizio **gratis da usare**, ma NON open source e NON self-hostable. Copy
asciutta e concreta, verbi attivi, zero promesse su posizioni in classifica:
la promessa è tecnica (dati puliti, leggibili dalle macchine).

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
    "date_modified": "2026-12-18",
    # --- hero ---
    "eyebrow": "Gratis · Zero cookie · Pronto in 3 minuti",
    # Un SOLO accento rosso, sulla domanda che resta in testa al lettore.
    "h1_lead": "Quando chiedono della tua attività a ChatGPT, ",
    "h1_kw": "cosa risponde?",
    "h1": "Quando chiedono della tua attività a ChatGPT, cosa risponde?",
    "subtitle": (
        "Oggi le persone cercano su Google, ma chiedono consigli anche agli assistenti "
        "AI. Se il tuo sito è lento o disordinato, i bot si inventano prezzi e orari. "
        "Con LinkBay compili una scheda essenziale: crei una pagina veloce per chi "
        "naviga e un file pulito per i bot che devono consigliarti."
    ),
    "cta_primary": "Crea la tua scheda gratis",
    "cta_secondary": "Guarda un esempio reale",
    "subnote": "Nessuna carta di credito. Nessun codice da scrivere.",
    # --- anteprima interattiva dell'hero (due viste della STESSA scheda) ---
    "preview": {
        "domain": "ristorante.linkbay-cms.com",
        "name": "Ristorante da Paperino",
        "kind": "Cucina di mare · Bologna",
        "phone_label": "+39 051 222 333",
        "phone_href": "tel:+39051222333",
        "hours": "Mar–Dom · 12:00–22:30",
        "open_now": "Aperto adesso",
        "offers": [
            {"name": "Menu pranzo", "price": "15€", "note": "Primo, secondo, acqua"},
            {"name": "Degustazione di mare", "price": "35€", "note": "Cinque portate a scelta dello chef"},
        ],
        "faq": {"q": "Accettate carte?", "a": "Sì, tutte."},
        "jsonld": '{"@type": "Restaurant", "servesCuisine": "Pesce", "priceRange": "€€", "openingHours": "Tu-Su 12:00-22:30"}',
    },
    # --- per chi è (tag semplici, non bottoni) ---
    "audience_title": "Progettato per attività che lavorano nel mondo reale",
    "audiences": [
        {"icon": "ri-restaurant-2-line", "label": "Ristoranti e Bar", "note": "orari e menu del giorno sempre allineati"},
        {"icon": "ri-scissors-2-line", "label": "Saloni e Benessere", "note": "listino trattamenti chiaro"},
        {"icon": "ri-stethoscope-line", "label": "Studi Medici e Professionisti", "note": "prestazioni e modalità di prenotazione"},
        {"icon": "ri-tools-line", "label": "Artigiani e Riparazioni", "note": "zone coperte e recapiti diretti"},
    ],
    # --- confronto: vecchio sito vs LinkBay ---
    "compare_title": "Il web è cambiato. La maggior parte dei siti è rimasta a dieci anni fa.",
    "compare_old_label": "Il solito sito fai-da-te",
    "compare_old": [
        "Pagine pesanti, cariche di plugin e banner cookie che coprono il contenuto.",
        "Cambi un orario o un prezzo e devi ricordarti di aggiornarlo su quattro piattaforme diverse.",
        "I crawler AI leggono codice sporco, si bloccano o si inventano prezzi e orari.",
    ],
    "compare_new_label": "Con LinkBayCMS",
    "compare_new": [
        "Pagine leggere e veloci: HTML pulito, zero cookie, zero tracciamenti inutili.",
        "Una sola sorgente di verità: compili un form e si aggiornano pagina, testo e dati ovunque.",
        "Markdown e Schema.org serviti così come sono, direttamente ai crawler (GPTBot, ClaudeBot, PerplexityBot).",
    ],
    # --- esempi veri in home ---
    "examples_title": "Due esempi veri. Niente mockup inventati.",
    "examples": [
        {
            "name": "Ristorante da Paperino",
            "kind": "Ristorante · Bologna",
            "desc": "Trattoria di pesce nel centro storico: 2 offerte col prezzo, 3 FAQ, orari settimanali.",
            "path": "",
            "web": "main.esempio",
            "md": "main.esempio_md",
        },
        {
            "name": "Saluto & Stile",
            "kind": "Parrucchiere · Milano",
            "desc": "Salone unisex in zona Porta Venezia: taglio 40€, colore 75€, appuntamenti e FAQ.",
            "path": "/parrucchiere",
            "web": "main.esempio_parrucchiere",
            "md": "main.esempio_parrucchiere_md",
        },
    ],
    # --- come funziona (niente codice intimidatorio: l'output vero sta negli esempi) ---
    "how_title": "Come funziona",
    "steps": [
        {"n": "1", "title": "Compili il form in 3 minuti", "text": "Nome, orari, via, cosa vendi con i relativi prezzi e le tre domande che i clienti ti fanno più spesso al telefono."},
        {"n": "2", "title": "Generiamo due versioni sincronizzate", "text": "Una pagina pulita per chi visita da smartphone e una versione in puro testo strutturato per i bot degli assistenti AI."},
        {"n": "3", "title": "Usi il tuo link ovunque", "text": "Mettilo nella scheda Google Maps, sulla bio di Instagram o invialo su WhatsApp. È uno solo e resta aggiornato."},
    ],
    # --- cosa ottieni (formati: solo testo/markdown/JSON-LD, via CTX per md + llms + JSON-LD) ---
    "formats_title": "Cosa ottieni",
    "formats_lead": "Un indirizzo tutto tuo, pronto da condividere.",
    "formats": [
        {"icon": "lucide:file-code-2", "name": "Pagina web", "note": "veloce, per i clienti"},
        {"icon": "lucide:file-text", "name": "Testo semplice", "note": "per gli assistenti AI"},
        {"icon": "lucide:braces", "name": "Dati strutturati", "note": "per Google e i motori"},
        {"icon": "lucide:map", "name": "Pronta per l'indice", "note": "sitemap e robots"},
    ],
    # --- FAQ (nat <details>; "open source" compare SOLO in negazione) ---
    "faq_title": "Domande frequenti",
    "faqs": [
        {"q": "Garantite che ChatGPT o Perplexity consiglino la mia attività?",
         "a": "No, e diffida da chiunque te lo prometta. I motori di ricerca e i modelli linguistici decidono autonomamente cosa mostrare. Quello che fa LinkBay è eliminare gli ostacoli tecnici: fornisce dati strutturati, prezzi chiari e orari ufficiali in un formato che le AI possono leggere e citare senza errori."},
        {"q": "Cos'è la GEO e perché mi serve?",
         "a": "GEO sta per Generative Engine Optimization: preparare la pagina perché anche i motori con intelligenza artificiale — ChatGPT, Perplexity, la ricerca di Google con AI — la leggano e consiglino. Con LinkBayCMS nasce già così.",
         "link": "geo"},
        {"q": "Perché è gratis? Dov'è il trucco?",
         "a": "Nessun trucco. Le pagine sono leggerissime e costano poco da servire, quindi il servizio è gratuito: ogni account pubblica fino a 3 pagine. Non vendiamo dati personali e non inseriamo annunci pubblicitari sulle tue pagine. Se in futuro arriveranno funzioni a pagamento, te lo diremo prima."},
        {"q": "È open source? Posso installarlo su un mio server?",
         "a": "No. Il servizio è gratis da usare, ma il software e il marchio LinkBayCMS sono chiusi e proprietari (marchio registrato di Alessio Quagliara): non è open source e non si auto-ospita."},
        {"q": "Posso usare un dominio personalizzato (es. www.mioristorante.it)?",
         "a": "Oggi ogni attività riceve un sottodominio sicuro gratuito: nome.linkbay-cms.com. Il supporto per collegare un dominio tuo è in arrivo; nel frattempo il sottodominio fa tutto il suo lavoro."},
        {"q": "Devo installare qualcosa o saper programmare?",
         "a": "Zero. Funziona tutto dal browser: accedi, inserisci i testi, clicchi salva e la pagina è online."},
    ],
    # --- CTA finale (unica, stesso verbo dell'hero, senza badge) ---
    "final_cta_title": "Metti in chiaro chi sei e cosa offri. Anche per le intelligenze artificiali.",
    "final_cta_sub": "Crea la tua pagina gratis adesso. Richiede meno tempo di un caffè.",
    "final_cta_btn": "Crea la tua scheda gratis",
    # --- badge Solnovo (SOLO nel footer) ---
    "solnovo_title": "LinkBayCMS è anche su Solnovo",
    "solnovo_url": "https://solnovo.it/solution/linkbaycms-marketing-seo--sol-1788795997242?ref=badge",
    "solnovo_badge": "https://solnovo.it/badges/solnovo-badge-light.svg",
    "footer_note": "micro-CMS gratuito per attività locali: pagina web, testo per l'AI e dati strutturati.",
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
