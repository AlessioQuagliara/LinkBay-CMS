"""Modello Pydantic dei dati di un sito GEO (il JSON in ``sites.data``).

Unica sorgente di verità per il form, la validazione e — tramite i campi —
i template HTML/Markdown/JSON-LD (vedi render.py). Regole:

- tutti i testi sono plain text: i tag ``<``/``>`` vengono rimossi in
  validazione (la pagina HTML usa comunque l'autoescape di Jinja — è una
  seconda linea di difesa, e protegge l'output Markdown);
- gli URL dei link sono solo http/https;
- dimensioni massime strette (anti-abuso sul servizio).
"""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SCHEMA_VERSION = 1

SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])$")
# Forma "slug pulito" mostrata all'utente: blocchi alfanumerici separati da un
# solo trattino (niente spazi, underscore o caratteri speciali).
SLUG_SHAPE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SLUG_ERROR_MSG = (
    "Lo slug può contenere solo lettere minuscole, numeri e trattini "
    "(nessuno spazio)."
)
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

MAX_OFFERS = 8
MAX_FAQS = 8
MAX_LINKS = 10
MAX_HOURS = 7

# Tipi Schema.org concreti offerti nel wizard (ottimizzato per l'AI: un tipo
# specifico, sottoclasse di LocalBusiness, aiuta Google/assistenti a inquadrare
# l'attività). (value, label). I primi due (Organization/OnlineBusiness) sono
# i "non locali". business_type ne deriva automaticamente (vedi map below).
SCHEMA_TYPE_GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Ristorazione", [
        ("Restaurant", "Ristorante"),
        ("CafeOrCoffeeShop", "Bar / Caffetteria"),
        ("Bakery", "Panetteria / Pasticceria"),
    ]),
    ("Cura della persona", [
        ("HairSalon", "Parrucchiere / Barbiere"),
        ("BeautySalon", "Centro estetico"),
    ]),
    ("Salute e sport", [
        ("ExerciseGym", "Palestra"),
        ("MedicalBusiness", "Studio medico / professionale sanitario"),
    ]),
    ("Servizi e professionisti", [
        ("Store", "Negozio"),
        ("LocalBusiness", "Attività locale generica"),
        ("ProfessionalService", "Servizio professionale"),
    ]),
    ("Altro", [
        ("Organization", "Organizzazione"),
        ("OnlineBusiness", "Attività solo online"),
    ]),
]

# Set di tipi validi per la validazione.
ALLOWED_SCHEMA_TYPES: set[str] = {v for _, opts in SCHEMA_TYPE_GROUPS for v, _ in opts}

# business_type (usato dal motore per indirizzo/label) derivato dal tipo scelto.
_SCHEMA_BUSINESS: dict[str, str] = {"Organization": "organization", "OnlineBusiness": "online"}


def business_type_for_schema(schema_type: str | None) -> str:
    """Mapping tipo Schema.org -> business_type interno (default: local)."""
    return _SCHEMA_BUSINESS.get(schema_type, "local")


# ---------------------------------------------------------------- temi & palette
# I temi cambiano SOLO il layout HTML; Markdown/JSON-LD restano identici
# (parità, principio GEO #1). Ogni palette è un set di variabili CSS: così un
# SOGL file di CSS compilato (classi con var(--x)) serve tutte le combinazioni.
PALETTES: dict[str, dict[str, str]] = {
    "rosso":    {"bg": "#f8fafc", "surface": "#ffffff", "fg": "#0f172a", "muted": "#475569", "accent": "#ff5758", "on_accent": "#ffffff", "border": "#e2e8f0"},
    "arancio":  {"bg": "#fff7ed", "surface": "#ffffff", "fg": "#1c1917", "muted": "#57534e", "accent": "#ea580c", "on_accent": "#ffffff", "border": "#fed7aa"},
    "verde":    {"bg": "#f0fdf4", "surface": "#ffffff", "fg": "#052e16", "muted": "#4d7c5a", "accent": "#16a34a", "on_accent": "#ffffff", "border": "#bbf7d0"},
    "blu":      {"bg": "#eff6ff", "surface": "#ffffff", "fg": "#0f172a", "muted": "#334155", "accent": "#2563eb", "on_accent": "#ffffff", "border": "#bfdbfe"},
    "viola":    {"bg": "#faf5ff", "surface": "#ffffff", "fg": "#1e1b1b", "muted": "#6b7280", "accent": "#7c3aed", "on_accent": "#ffffff", "border": "#e9d5ff"},
    "notte":    {"bg": "#0b1020", "surface": "#131a2b", "fg": "#e5e7eb", "muted": "#9aa4b2", "accent": "#ff5758", "on_accent": "#ffffff", "border": "#26324d"},
    # Base neutra per il color picker libero: sfondo/testi standard, accento
    # scelto dall'utente (vedi `accent` in SiteData e palette_vars sotto).
    "neutra":   {"bg": "#f8fafc", "surface": "#ffffff", "fg": "#0f172a", "muted": "#475569", "accent": "#334155", "on_accent": "#ffffff", "border": "#e2e8f0"},
}

# key -> (etichetta, layout). `palettes` = quelle offerte per quel tema.
THEMES: dict[str, dict] = {
    "classico":  {"label": "Classico",   "palettes": ["rosso", "arancio", "verde", "blu", "viola", "notte", "neutra"]},
    "vetrina":   {"label": "Vetrina",    "palettes": ["rosso", "arancio", "verde", "blu", "viola", "notte", "neutra"]},
    "essenziale": {"label": "Essenziale", "palettes": ["rosso", "blu", "notte", "neutra"]},
}
DEFAULT_THEME = "classico"

ACCENT_RE = re.compile(r"^#[0-9a-f]{6}$")

# Swatch rapidi del form: (etichetta, hex, palette-base). Il color picker
# permette qualunque hex; questi sono i "consigliati" con base armonizzata.
COLOR_SWATCHES: list[dict[str, str]] = [
    {"label": "Rosso Brand", "hex": "#ef4444", "palette": "rosso"},
    {"label": "Blu", "hex": "#3b82f6", "palette": "blu"},
    {"label": "Smeraldo", "hex": "#10b981", "palette": "verde"},
    {"label": "Arancio", "hex": "#f97316", "palette": "arancio"},
    {"label": "Ardesia", "hex": "#334155", "palette": "neutra"},
]

# Valute offerte nel listino (code ISO-4217 → simbolo mostrato).
CURRENCY_SYMBOLS = {"EUR": "€", "USD": "$", "GBP": "£", "CHF": "Fr."}


def _rgb(hex_color: str) -> tuple[int, int, int]:
    return tuple(int(hex_color[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def derive_palette(accent: str | None) -> str:
    """Palette-base più vicina a un colore scelto col picker (distanza RGB).
    Se il colore non somiglia a nessuna famiglia, base neutra."""
    if not accent or not ACCENT_RE.match(accent):
        return "rosso"
    target = _rgb(accent)
    best, best_d = "neutra", 90.0  # soglia: sotto questa distanza si "somiglia"
    for name in ("rosso", "arancio", "verde", "blu", "viola"):
        rgb = _rgb(PALETTES[name]["accent"])
        d = sum((a - b) ** 2 for a, b in zip(target, rgb)) ** 0.5
        if d < best_d:
            best, best_d = name, d
    return best


def on_accent_for(accent: str) -> str:
    """Colore testo sopra l'accento: di default bianco (look del brand);
    scuro solo se il bianco scende sotto il contrasto 3:1 e il scuro legge
    meglio (es. verdi/aranci chiari)."""
    r, g, b = (c / 255 for c in _rgb(accent))

    def chan(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    lum = 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)
    c_white = 1.05 / (lum + 0.05)
    c_dark = (lum + 0.05) / 0.062  # #0f172a ha luminanza ≈ 0.012
    return "#0f172a" if c_white < 3.0 and c_dark > c_white else "#ffffff"


def palette_vars(name: str, accent: str | None = None) -> dict[str, str]:
    """Variabili CSS di una palette (fallback: rosso). Se `accent` è un hex
    valido lo applica come accento personalizzato, ricalcolando il colore del
    testo sopra gli elementi accentati (il resto della palette resta)."""
    v = dict(PALETTES.get(name, PALETTES["rosso"]))
    if accent and ACCENT_RE.match(accent.lower()):
        v["accent"] = accent.lower()
        v["on_accent"] = on_accent_for(v["accent"])
    return v


def theme_meta(key: str) -> dict:
    return THEMES.get(key, THEMES[DEFAULT_THEME])


def _clean_text(value: str) -> str:
    """Plain text: niente tag, niente caratteri di controllo."""
    value = re.sub(r"<[^>]*>", "", value)
    value = value.replace("<", "").replace(">", "")
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value).strip()


def _check_http_url(value: str) -> str:
    if not re.match(r"^https?://[^\s/]+\.[^\s]+$", value):
        raise ValueError("only http(s) URLs are allowed")
    if len(value) > 500:
        raise ValueError("URL too long")
    return value


class _Clean(BaseModel):
    """Condivide la pulizia dei campi stringa e il config rigoroso."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Address(_Clean):
    street: str = Field(default="", max_length=120)
    locality: str = Field(default="", max_length=80)
    region: str = Field(default="", max_length=80)
    postal_code: str = Field(default="", max_length=20)
    country: str = Field(default="", max_length=60)

    @field_validator("*")
    @classmethod
    def _clean(cls, v: str) -> str:
        return _clean_text(v)


class GeoPoint(_Clean):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Offer(_Clean):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=500)
    # `price` è il testo mostrato ("da 49€"); price_value/price_currency
    # popolano il JSON-LD (Offer.price/priceCurrency) solo se entrambi presenti.
    # Se `price` resta vuoto ma il valore numerico c'è, la resa usa comunque
    # "[valore] [simbolo]" (vedi display_price): ai clienti non sparisce il
    # prezzo solo perché hanno compilato la riga "per i bot".
    price: str = Field(default="", max_length=40)
    price_value: float | None = Field(default=None, ge=0, le=1_000_000)
    price_currency: str | None = Field(default=None, min_length=3, max_length=3)
    url: str = Field(default="", max_length=500)

    @field_validator("name", "description", "price")
    @classmethod
    def _clean(cls, v: str) -> str:
        return _clean_text(v)

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        return _check_http_url(v) if v else ""

    @field_validator("price_currency")
    @classmethod
    def _upper(cls, v: str | None) -> str | None:
        return v.upper() if v else None


def display_price(o: "Offer") -> str:
    """Prezzo mostrato in HTML/Markdown: il testo scelto dall'utente o, in
    automatico, "[valore] [simbolo/code]" dal prezzo numerico. Unica funzione
    usata da ogni resa → parità HTML↔MD garantita."""
    if o.price:
        return o.price
    if o.price_value is not None and o.price_currency:
        amount = f"{o.price_value:.2f}".rstrip("0").rstrip(".")
        return f"{amount} {CURRENCY_SYMBOLS.get(o.price_currency, o.price_currency)}".strip()
    return ""


class Faq(_Clean):
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=2000)

    @field_validator("question", "answer")
    @classmethod
    def _clean(cls, v: str) -> str:
        return _clean_text(v)


class Link(_Clean):
    label: str = Field(min_length=1, max_length=60)
    url: str = Field(min_length=8, max_length=500)

    @field_validator("label")
    @classmethod
    def _clean(cls, v: str) -> str:
        return _clean_text(v)

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        return _check_http_url(v)


class OpeningHours(_Clean):
    days: list[Literal[
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
    ]] = Field(min_length=1, max_length=7)
    opens: str = Field(default="")   # "HH:MM"
    closes: str = Field(default="")  # "HH:MM"

    @field_validator("opens", "closes")
    @classmethod
    def _time(cls, v: str) -> str:
        if v and not _TIME_RE.match(v):
            raise ValueError("time must be HH:MM")
        return v

    @field_validator("days")
    @classmethod
    def _unique_days(cls, v: list[str]) -> list[str]:
        return sorted(set(v), key=_DAYS.index)


class SiteData(_Clean):
    name: str = Field(min_length=1, max_length=120)
    tagline: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=3000)
    # Tipo Schema.org del soggetto: attività locale (con indirizzo), attività
    # online senza sede, o organizzazione generica.
    business_type: Literal["local", "online", "organization"] = "local"
    # Tipo Schema.org concreto (Restaurant, HairSalon, ...). Quando presente
    # vince su business_type nel @type JSON-LD; business_type ne deriva.
    schema_type: str | None = Field(default=None, max_length=40)

    # Aspetto (cambia solo l'HTML; MD/JSON-LD restano identici).
    theme: Literal["classico", "vetrina", "essenziale"] = DEFAULT_THEME
    palette: str = "rosso"
    # Accento personalizzato (#rrggbb) dal color picker: se presente vince su
    # palette per --accent/--on-accent (la base resta per bg/fg/border).
    accent: str | None = Field(default=None, max_length=7)

    @field_validator("palette")
    @classmethod
    def _palette(cls, v: str) -> str:
        return v if v in PALETTES else "rosso"

    @field_validator("accent")
    @classmethod
    def _accent(cls, v: str | None) -> str | None:
        if not v:
            return None
        v = v.strip().lower()
        if not ACCENT_RE.match(v):
            raise ValueError("Scegli un colore valido (es. #EF4444).")
        return v

    @field_validator("schema_type")
    @classmethod
    def _schema_type(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if not v:
            return None
        if v not in ALLOWED_SCHEMA_TYPES:
            raise ValueError("tipo Schema.org non riconosciuto")
        return v

    phone: str = Field(default="", max_length=40)
    email: str = Field(default="", max_length=255)
    price_range: str = Field(default="", max_length=32)

    address: Address | None = None
    geo: GeoPoint | None = None
    opening_hours: list[OpeningHours] = Field(default_factory=list, max_length=MAX_HOURS)
    offers: list[Offer] = Field(default_factory=list, max_length=MAX_OFFERS)
    faqs: list[Faq] = Field(default_factory=list, max_length=MAX_FAQS)
    links: list[Link] = Field(default_factory=list, max_length=MAX_LINKS)

    @field_validator("name", "tagline", "description", "phone", "email", "price_range")
    @classmethod
    def _clean(cls, v: str) -> str:
        return _clean_text(v)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        if v and "@" not in v:
            raise ValueError("invalid email")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        if v and not re.match(r"^[+0-9() ./-]+$", v):
            raise ValueError("phone: only digits and + ( ) . / - and spaces")
        return v


def validate_site_data(raw: dict) -> SiteData:
    """Valida il JSON del form. Solleva pydantic.ValidationError (gestita dal
    chiamante con messaggi amichevoli)."""
    return SiteData.model_validate(raw)


def validate_slug(slug: str) -> str:
    """Normalizza e valida uno slug. Solleva ValueError con messaggio
    leggibile in italiano (posto sotto al campo dal form)."""
    slug = (slug or "").strip().lower()
    if not slug:
        raise ValueError("L'indirizzo non può essere vuoto: scegli uno slug, es. mioristorante.")
    if not SLUG_SHAPE_RE.match(slug) or not SLUG_RE.match(slug):
        # Forma "a-b-c" e vincoli DNS (2–63, no trattini agli estremi).
        if not SLUG_SHAPE_RE.match(slug):
            raise ValueError(SLUG_ERROR_MSG)
        raise ValueError(
            "L'indirizzo deve essere lungo 2–63 caratteri e non iniziare o "
            "finire con un trattino."
        )
    return slug


# ---------------------------------------------------------------- errori amichevoli
# Traduce gli errori Pydantic in messaggi italiani, corti, da mettere sotto
# al campo corrispondente (vedi form_field_name + dashboard/routes.py).

_FRIENDLY = [
    ("only http(s) URLs are allowed", "Usa un link completo che inizia con http:// o https://"),
    ("URL too long", "Il link è troppo lungo (massimo 500 caratteri)."),
    ("time must be HH:MM", "Usa il formato ora HH:MM, es. 12:30."),
    ("invalid email", "L'indirizzo email non sembra valido."),
    ("phone: only digits", "Il telefono può contenere solo numeri, spazi e + ( ) . / -"),
    ("tipo Schema.org non riconosciuto", "Seleziona un tipo di attività valido."),
    ("Scegli un colore valido", "Scegli un colore valido (es. #EF4444)."),
]


def friendly_error_msg(err: dict) -> str:
    """Messo italiano sotto il campo a partire da un errore Pydantic."""
    raw = str(err.get("msg", ""))
    for needle, msg in _FRIENDLY:
        if needle in raw:
            return msg
    etype = err.get("type", "")
    ctx = err.get("ctx") or {}
    if etype == "missing" or (etype == "string_too_short" and ctx.get("min_length") == 1):
        return "Questo campo è obbligatorio."
    if etype == "string_too_long":
        return f"Massimo {ctx.get('max_length', '?')} caratteri."
    if etype == "too_short" and ctx.get("min_length") == 1:
        return "Questo campo è obbligatorio."
    if etype in ("float_parsing", "float_type", "greater_than_equal"):
        return "Inserisci un numero, es. 15.00"
    if etype in ("list_min_length",):
        return "Seleziona almeno un giorno della settimana."
    if etype == "literal_error":
        return "Valore non ammesso, ricontrolla la selezione."
    return raw
