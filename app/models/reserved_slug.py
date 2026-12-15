from app.extensions import db

# Sottodomini riservati: non assegnabili a un sito. I DEFAULT_RESERVED coprono
# i service name tipici di un host (www, app, api…); la tabella permette di
# aggiungerne altri senza deploy (uso Flask-Admin).
DEFAULT_RESERVED = [
    "www", "app", "api", "admin", "mail", "smtp", "imap", "pop", "ns1", "ns2",
    "dashboard", "static", "assets", "cdn", "blog", "docs", "help", "support",
    "status", "beta", "dev", "staging", "test", "demo", "new", "try", "signup",
    "register", "login", "account", "my", "shop", "store", "cart", "checkout",
    "billing", "pay", "secure", "root", "webmaster", "postmaster", "abuse",
    "noreply", "no-reply", "privacy", "terms", "legal", "info", "contact",
    "feedback", "survey", "en", "it",
]


class ReservedSlug(db.Model):
    __tablename__ = "reserved_slugs"

    slug = db.Column(db.String(63), primary_key=True)

    @classmethod
    def is_reserved(cls, slug: str) -> bool:
        """True se lo slug è riservato. Il confronto è case-insensitive e
        include la lista di default, così non serve seed per funzionare."""
        return slug.lower() in set(DEFAULT_RESERVED) or (
            cls.query.filter_by(slug=slug.lower()).first() is not None
        )
