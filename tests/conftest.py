"""Fixture harness Flask/DB.

Gotcha da rispettare: `create_app()` registra le view di Flask-Admin sul
singleton globale `app.extensions.admin` (via app/admin/__init__.py::init_admin).
Chiamarlo due volte nello stesso processo fa esplodere Flask-Admin con "view
already registered" — per questo `app` è una fixture session-scoped:
create_app() gira esattamente una volta per l'intera sessione di test.
"""
import secrets

import pytest
from sqlalchemy.pool import StaticPool

from app import create_app
from app.extensions import db as _db
from config import Config


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    # StaticPool: una singola connessione condivisa per tutto il processo,
    # altrimenti ogni nuova connessione a "sqlite:///:memory:" vedrebbe un DB
    # vuoto diverso (SQLite in-memory non è condiviso tra connessioni).
    SQLALCHEMY_ENGINE_OPTIONS = {
        "poolclass": StaticPool,
        "connect_args": {"check_same_thread": False},
    }
    SECRET_KEY = "test-secret-key"
    APP_BASE_URL = "http://localhost:3000"
    # Sottodomini tenant testabili via base_url (app/geo/hosts.py ammette
    # *.localhost sempre, e BASE_DOMAIN per gli host "veri" nei test).
    BASE_DOMAIN = "example.test"
    APP_HOST = "app.example.test"
    # Gli host non configurati devono rispondere 404 (test esplicito).
    ALLOW_UNKNOWN_HOSTS = False
    RATELIMIT_ENABLED = False
    RESEND_API = None
    TURNSTILE_SITE_KEY = None
    TURNSTILE_SECRET_KEY = None
    MAX_SITES_PER_USER = 3


@pytest.fixture(scope="session")
def app():
    application = create_app(TestConfig)
    # ATTENZIONE ai contesti annidati: Flask riusa l'app context già attivo per
    # ogni RequestContext (flask/ctx.py, "RequestContext.push"), quindi se il
    # fixture db_session tiene un context aperto per tutta la durata del test,
    # TUTTE le richieste del test condividono un singolo `g` — e la cache di
    # Flask-Login (g._login_user) sopravvive a logout/client nuovi: i client
    # "anonimi" risulterebbero autenticati. In produzione non accade (nessun
    # context esterno al request). Qui si forza un app context per richiesta al
    # confine WSGI: il RequestContext riutilizza quello fresco → `g` isolato.
    _wsgi = application.wsgi_app

    def _per_request_context(environ, start_response):
        with application.app_context():
            return _wsgi(environ, start_response)

    application.wsgi_app = _per_request_context
    with application.app_context():
        _db.create_all()
    yield application
    with application.app_context():
        _db.drop_all()


@pytest.fixture()
def db_session(app):
    """Isolamento per-test: ogni test parte da schema pulito senza mai
    richiamare create_app() più di una volta. Più lento di un vero
    SAVEPOINT/rollback ma robusto con la scoped_session di Flask-SQLAlchemy."""
    with app.app_context():
        yield _db.session
        _db.session.remove()
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def make_user(db_session):
    from app.models import User

    def _make(email=None, password="testpass123", is_admin=False, **kwargs):
        email = email or f"user-{secrets.token_hex(4)}@example.com"
        user = User(email=email, email_verified=True, is_admin=is_admin, **kwargs)
        user.set_password(password)
        db_session.add(user)
        db_session.commit()
        return user

    return _make


@pytest.fixture()
def login(client, monkeypatch):
    """Login completo (password + OTP) con codice deterministico, come nella
    vecchia suite di sicurezza: monkeypatch del generatore, niente rete.

    NB: il cookie di sessione è host-scoped (origin_only): chi poi richiede la
    dashboard su un host diverso da quello del login è ANONIMO. Passare
    base_url quando il test lavora su un host esplicito (es. APP_HOST)."""
    monkeypatch.setattr("app.auth.otp._generate_code", lambda: "123456")

    def _login(user, password="testpass123", base_url=None):
        # Se il client ha già una sessione, /auth/login e /auth/verify
        # rimandano alla dashboard SENZA cambiare utente: disconnettere prima
        # rende il fixture affidabile anche per login multipli nello stesso test.
        client.get("/auth/logout", base_url=base_url)
        r = client.post("/auth/login", data={"email": user.email, "password": password},
                        base_url=base_url)
        assert r.status_code == 302
        r = client.post("/auth/verify", data={"code": "123456"}, base_url=base_url)
        assert r.status_code == 302
        return r

    return _login


@pytest.fixture()
def authed_client(client, make_user, login):
    login(make_user())
    return client
