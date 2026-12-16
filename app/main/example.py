"""Due pagine d'esempio RESA con lo STESSO motore dei siti dei clienti
(app/geo/render.py): sono la prova concreta di ciò che LinkBayCMS genera, e
fanno da target per "Esempio" e "Vedi come" nella landing.

Non toccano il DB: i dati sono qui. base_url = <app>/esempio[/parrucchiere], così
i link interni (index.md, llms.txt) restano cliccabili dentro l'app.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone

from flask import Response, request

from app.geo.render import render_page

# Aggiornato "a mano" in modo stabile: la cache di render_page è keyed su questo.
_STAMP = datetime(2026, 12, 15, tzinfo=timezone.utc)


@dataclass
class ExampleSite:
    id: int
    slug: str
    data: dict
    updated_at: datetime = field(default=_STAMP)
    status: str = "active"


RISTORANTE = ExampleSite(
    id=-1,
    slug="ristorante",
    data={
        "name": "Ristorante da Paperino",
        "tagline": "Cucina di mare a Bologna",
        "description": "Ristorante familiare con pesce fresco ogni giorno, nel centro di Bologna. Menù di terra e di mare, dehors estivo.",
        "business_type": "local",
        "phone": "+39 051 222 333",
        "email": "prenota@paperino.example",
        "price_range": "€€",
        "address": {"street": "Via Pescherie Vecchie 3", "locality": "Bologna", "postal_code": "40125", "country": "Italia"},
        "opening_hours": [{"days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "opens": "12:00", "closes": "22:30"}],
        "offers": [
            {"name": "Menu pranzo", "description": "Primo, secondo e acqua, dal martedì al venerdì.", "price": "15€", "price_value": 15.0, "price_currency": "EUR"},
            {"name": "Degustazione di mare", "description": "Cinque portate a scelta dello chef.", "price": "35€", "price_value": 35.0, "price_currency": "EUR"},
        ],
        "faqs": [
            {"question": "Serve prenotare?", "answer": "Consigliato nel weekend; per il pranzo feriale di solito c'è posto."},
            {"question": "Accettate carte?", "answer": "Sì, tutte i principali circuiti. Non prendiamo assegni."},
            {"question": "Siete adatti ai bambini?", "answer": "Sì, menù bimbi e seggioloni disponibili."},
        ],
        "links": [{"label": "Instagram", "url": "https://instagram.com/esempio.paperino"}],
    },
)

PARRUCCHIERE = ExampleSite(
    id=-2,
    slug="saluto-stile",
    data={
        "name": "Saluto & Stile",
        "tagline": "Parrucchiere unisex a Milano",
        "description": "Salone di parrucchiere in zona Porta Venezia: tagli, colore, trattamenti e acconciature su appuntamento.",
        "business_type": "local",
        "phone": "+39 02 330 1122",
        "email": "ciao@salutostile.example",
        "price_range": "€€",
        "address": {"street": "Via Palermo 12", "locality": "Milano", "postal_code": "20121", "country": "Italia"},
        "opening_hours": [{"days": ["Wednesday", "Thursday", "Friday", "Saturday"], "opens": "09:30", "closes": "19:00"}],
        "offers": [
            {"name": "Taglio donna", "description": "Taglio e piega.", "price": "40€", "price_value": 40.0, "price_currency": "EUR"},
            {"name": "Colore completo", "description": "Tintura totale con trattamento.", "price": "75€", "price_value": 75.0, "price_currency": "EUR"},
        ],
        "faqs": [
            {"question": "Fate i matrimoni?", "answer": "Sì, acconciature sposa su appuntamento in sede o a domicilio."},
            {"question": "Usate prodotti senza ammoniaca?", "answer": "Sì, abbiamo linee senza ammoniaca e vegane."},
        ],
        "links": [{"label": "Sito", "url": "https://example.com/saluto-stile"}],
    },
)

_SAMPLES = {"": RISTORANTE, "/parrucchiere": PARRUCCHIERE}


def _base(path: str) -> str:
    # url_root finisce con "/", ma aggiungiamo esplicito lo slash prima di "esempio".
    return request.url_root.rstrip("/") + "/esempio" + path


def example(path: str = "", fmt: str = "html"):
    """Renderizza un esempio. path '' → ristorante, '/parrucchiere' → salone.
    fmt in {"html","md","llms_txt"} (nomi attributo di Rendered).
    (Già dentro un request/app context: nessuna spinta manuale.)"""
    site = _SAMPLES.get(path, RISTORANTE)
    r = render_page(site, _base(path))
    body = getattr(r, fmt)
    mimetype = {"html": "text/html", "md": "text/markdown", "llms_txt": "text/plain"}.get(fmt, "text/html")
    return Response(body, mimetype=mimetype)
