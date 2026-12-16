from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON

from app.extensions import db


class Site(db.Model):
    """Una landing page GEO: tutti i contenuti stanno in `data` (JSON),
    validato da app/geo/schema.py. Dallo stesso JSON derivano HTML, Markdown,
    JSON-LD, llms.txt, robots.txt e sitemap.xml — un'unica sorgente."""

    __tablename__ = "sites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Sottodominio pubblico: {slug}.BASE_DOMAIN. Unico a livello globale.
    slug = db.Column(db.String(63), unique=True, nullable=False, index=True)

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

    def __repr__(self):
        return f"<Site {self.slug}>"
