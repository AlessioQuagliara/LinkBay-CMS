"""Configurazione dell'app, letta da variabili d'ambiente (.env)."""
import glob
import os

from dotenv import load_dotenv

load_dotenv()


def _resolve_geo_css() -> str:
    """Il CSS dei siti pubblici ha il digest nel nome (geo-<hash>.css,
    generato da scripts/build_geo_css.sh). Se il file non è ancora stato
    costruito, si usa il nome fisso css/geo.css — la pagina resta leggibile,
    senza stili: il layout single-column è pensato per degradare bene."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = sorted(glob.glob(os.path.join(here, "app", "static", "css", "geo-*.css")))
    if candidates:
        return "css/" + os.path.basename(candidates[-1])
    return "css/geo.css"


class Config:
    # Nessun default: una chiave pubblica nel repo permetterebbe di forgiare
    # cookie di sessione. create_app() rifiuta di partire se manca.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://linkbay:linkbay@localhost:5432/linkbay_geo"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Host canonico della dashboard (app.tuodominio.it). Usato anche come base
    # assoluto per il CSS dei siti, che i tenant non servono in proprio.
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:3000")

    # Dominio dei tenant: ogni sito è servito su {slug}.BASE_DOMAIN. Vuoto =
    # modalità monodominio (solo dev). APP_HOST ne è il sottodominio di default.
    BASE_DOMAIN = os.environ.get("BASE_DOMAIN", "").strip().lower()
    APP_HOST = os.environ.get("APP_HOST", f"app.{BASE_DOMAIN}" if BASE_DOMAIN else "localhost").strip().lower()

    # Quando l'app è servita in HTTPS (produzione dietro Traefik) rendiamo i
    # cookie di sessione sicuri e coerenti con lo schema.
    _IS_HTTPS = APP_BASE_URL.startswith("https://")
    PREFERRED_URL_SCHEME = "https" if _IS_HTTPS else "http"
    SESSION_COOKIE_SECURE = _IS_HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Sessioni in DB (tabella "sessions" gestita da Flask-Session, backend
    # SQLAlchemy → PostgreSQL): sopravvivono ai restart e restano valide con
    # gunicorn multi-worker. Aggancio dell'istanza db in app/__init__.py.
    SESSION_TYPE = "sqlalchemy"

    # Rate limiter: storage in-memory. Un solo container web, e i limiti che
    # contano (login/OTP/registrazione) sono anti-abuso, non di precisione.
    # L'istanza `limiter` di Flask-Limiter usa memory:// di default.
    RATELIMIT_STORAGE_URI = "memory://"

    # Anti-abusi del servizio gratuito.
    MAX_SITES_PER_USER = int(os.environ.get("MAX_SITES_PER_USER", "3"))

    # Host sconosciuti (non BASE_DOMAIN/APP_HOST/localhost) → 404. Di default
    # SECURE (reject): la dashboard non deve mai rispondere da un host che
    # nessuno ha configurato. Metti 1 solo per debug su host locali esotici.
    ALLOW_UNKNOWN_HOSTS = os.environ.get("ALLOW_UNKNOWN_HOSTS", "0") == "1"

    # CSS GEO (nome con hash, Cache-Control: immutable — vedi _resolve_geo_css).
    GEO_CSS_FILE = _resolve_geo_css()

    # Cloudflare Turnstile — verifica anti-bot sul form di registrazione (vedi
    # app/auth/captcha.py). Se assenti, il widget non compare e la verifica è
    # saltata (dev/staging).
    TURNSTILE_SITE_KEY = os.environ.get("TURNSTILE_SITE_KEY")
    TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY")

    # Resend — invio email transazionali (codici OTP, reset password).
    # RESEND_API è la API key (re_...). RESEND_FROM è il mittente: deve usare
    # un dominio verificato su Resend.
    RESEND_API = os.environ.get("RESEND_API")
    RESEND_FROM = os.environ.get("RESEND_FROM", "LinkBay GEO <no-reply@localhost>")

    # OTP via email al login/registrazione. Codice numerico a 6 cifre, valido
    # OTP_TTL_SECONDS, max OTP_MAX_ATTEMPTS tentativi, e un nuovo invio non è
    # richiedibile prima di OTP_RESEND_COOLDOWN secondi.
    OTP_TTL_SECONDS = int(os.environ.get("OTP_TTL_SECONDS", "600"))
    OTP_MAX_ATTEMPTS = int(os.environ.get("OTP_MAX_ATTEMPTS", "5"))
    OTP_RESEND_COOLDOWN = int(os.environ.get("OTP_RESEND_COOLDOWN", "60"))

    # Recupero password via email (link, non codice). Valido
    # PASSWORD_RESET_TTL_SECONDS, un nuovo invio non è richiedibile prima di
    # PASSWORD_RESET_RESEND_COOLDOWN secondi (vedi app/auth/password_reset.py).
    PASSWORD_RESET_TTL_SECONDS = int(os.environ.get("PASSWORD_RESET_TTL_SECONDS", "3600"))
    PASSWORD_RESET_RESEND_COOLDOWN = int(os.environ.get("PASSWORD_RESET_RESEND_COOLDOWN", "60"))
