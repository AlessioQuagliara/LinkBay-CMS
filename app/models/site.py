import secrets
from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON

from app.extensions import db

MODES = ("standalone", "headless")


class Site(db.Model):
    """Una landing page GEO: tutti i contenuti stanno in `data` (JSON),
    validato da app/geo/schema.py. Dallo stesso JSON derivano HTML, Markdown,
    JSON-LD, llms.txt, robots.txt e sitemap.xml — un'unica sorgente.

    Due modalità di erogazione (campo `mode`):
    - ``standalone``: il CMS serve direttamente le pagine su {slug}.BASE_DOMAIN;
    - ``headless``: il cliente ha già un sito su `external_domain` e LinkBay
      eroga SOLO i dati GEO via API pubbliche (``/v1/geo/...``, chiaviate da
      `api_key`): embed JS, JSON-LD, Markdown, llms.txt, sync per plugin."""

    __tablename__ = "sites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Sottodominio pubblico: {slug}.BASE_DOMAIN. Unico a livello globale.
    # Per i siti headless è comunque presente (identificativo interno e base
    # per i payload quando external_domain non è ancora impostato).
    slug = db.Column(db.String(63), unique=True, nullable=False, index=True)

    # "standalone" | "headless" (vedi MODES).
    mode = db.Column(db.String(20), nullable=False, default="standalone", server_default="standalone")
    # URL normalizzato del sito ospitante (solo headless), es.
    # "https://www.pizzeriaroma.it". Riferimento canonico dei payload GEO.
    external_domain = db.Column(db.String(255), nullable=True, index=True)
    # Chiave pubblica degli endpoint /v1/geo/*: NON è un segreto server-to-server
    # (finisce nell'embed JS sul sito del cliente), è un identificatore
    # non-enumerabile dei payload pubblici. Ruotabile dalla dashboard.
    api_key = db.Column(
        db.String(64), unique=True, nullable=False, index=True,
        default=lambda: secrets.token_urlsafe(32),
    )
    # Lista di origini ammesse per il CORS sui data endpoint (None = *).
    allowed_origins = db.Column(JSONB().with_variant(JSON(), "sqlite"), nullable=True)

    data = db.Column(JSONB().with_variant(JSON(), "sqlite"), nullable=False, default=dict)
    # Versione del modello Pydantic usata per l'ultimo salvataggio: permette
    # migrazioni/validazioni differite in futuro (vedi app/geo/schema.py).
    schema_version = db.Column(db.Integer, nullable=False, default=1)

    # Logo dell'attività: base64 (no filesystem → sopravvive ai rebuild e
    # funziona con più worker). Servito via /logo e usato come favicon.
    logo = db.Column(db.Text, nullable=True)
    logo_mime = db.Column(db.String(40), nullable=True)

    # "active" = servita; "suspended" = 404 (anti-abusi, senza cancellare).
    status = db.Column(db.String(20), nullable=False, default="active")

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    created_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user = db.relationship("User", back_populates="sites")

    @property
    def is_headless(self) -> bool:
        return self.mode == "headless"

    def __repr__(self):
        return f"<Site {self.slug}>"
