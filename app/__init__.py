from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config


# Valori assenti o pubblicati nel repo (vecchio default di config.py e
# placeholder di .env.example): con questi chiunque firma cookie di sessione.
_PUBLIC_SECRET_KEYS = {None, "", "dev-secret-key-change-me", "dev-secret-change-me"}


class _TenantVaryCleaner:
    """Rimuove il token ``Cookie`` dall'header ``Vary`` delle risposte dei
    tenant e delle API headless ``/v1/geo/*``. Flask-Session lo aggiunge quando
    salva la sessione — cioè DOPO gli after_request — e su questi percorsi non
    esiste né sessione né cookie: lasciarlo frammenterebbe inutilmente le cache
    condivise (CDN, proxy, crawler). Il Vary legittimo (``Accept``) resta dov'è.

    Sui /v1/geo/* in più scarta qualunque ``Set-Cookie``: il vincolo
    "completamente stateless" degli API pubblici è imposto a livello WSGI, non
    delegato alla correttezza dei singoli view.

    Nota: l'app_context qui serve solo per leggere la config (BASE_DOMAIN,
    APP_HOST) dentro tenant_slug_for_host; è un push extra trascurabile
    rispetto a quello del request context Flask."""

    def __init__(self, app, wsgi):
        self._app = app
        self._wsgi = wsgi

    def __call__(self, environ, start_response):
        from app.geo.hosts import tenant_slug_for_host

        path = environ.get("PATH_INFO", "")
        is_geo_api = path == "/v1/geo" or path.startswith("/v1/geo/")

        with self._app.app_context():
            is_tenant = tenant_slug_for_host(environ.get("HTTP_HOST", "")) is not None

        def _sr(status, headers, exc_info=None):
            if is_tenant or is_geo_api:
                cleaned = []
                for name, value in headers:
                    lname = name.lower()
                    # API pubbliche: nessun cookie, in nessun caso.
                    if is_geo_api and lname == "set-cookie":
                        continue
                    if lname == "vary":
                        keep = [t.strip() for t in value.split(",") if t.strip().lower() != "cookie"]
                        if not keep:
                            continue
                        value = ", ".join(keep)
                    cleaned.append((name, value))
                headers = cleaned
            return start_response(status, headers, exc_info)

        return self._wsgi(environ, _sr)


def create_app(config_class=Config):
    from app.errors import register_error_handlers

    app = Flask(__name__)
    app.config.from_object(config_class)
    if app.config.get("SECRET_KEY") in _PUBLIC_SECRET_KEYS and not app.testing:
        raise RuntimeError(
            "SECRET_KEY mancante o uguale a un valore pubblico: impostane una in .env "
            '(python -c "import secrets; print(secrets.token_hex(32))").'
        )

    # Dietro Traefik l'app riceve richieste in HTTP dall'host interno
    # (web:3000) ma è servita pubblicamente in HTTPS. ProxyFix fa fidare
    # Flask degli header X-Forwarded-* impostati dal primo (e unico) proxy.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
    # Middleware ESTERNO (dopo ProxyFix): agisce sulle header finali.
    app.wsgi_app = _TenantVaryCleaner(app, app.wsgi_app)

    _register_extensions(app)
    _register_blueprints(app)
    _register_host_dispatch(app)
    _register_cli(app)
    register_error_handlers(app)

    return app


def _register_extensions(app):
    from app.extensions import admin, csrf, db, limiter, login_manager

    db.init_app(app)
    csrf.init_app(app)
    admin.init_app(app)
    limiter.init_app(app)

    # Sessioni in DB (tabella "sessions", backend SQLAlchemy = stesso Postgres
    # dei dati): login e sessioni OTP sopravvivono ai restart e funzionano con
    # gunicorn multi-worker senza Redis. Le pulisce il cron dell'host con
    # `flask cleanup-sessions`.
    from flask_session import Session

    app.config["SESSION_SQLALCHEMY"] = db
    Session(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    # Stringa semplice, non lazy_gettext: il messaggio viene FLASHATO in
    # sessione e Flask-Session (serializer msgspec) non sa serializzare gli
    # oggetti lazy di Babel.
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "info"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.admin import init_admin

    init_admin()

    from app.i18n import init_babel

    init_babel(app)


def _register_blueprints(app):
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.extensions import csrf
    from app.geo.api_routes import geo_api_bp
    from app.geo.public import public_bp
    from app.main.routes import main_bp
    from app.settings.routes import settings_bp

    for bp in [public_bp, geo_api_bp, main_bp, auth_bp, dashboard_bp, settings_bp]:
        app.register_blueprint(bp)
    # API pubbliche e stateless: GET-only, ma l'esenzione esplicita copre
    # anche futuri webhook POST (plugin) che non possono portare token CSRF.
    csrf.exempt(geo_api_bp)


def _register_host_dispatch(app):
    """Separa host app (dashboard/auth) e host tenant (pagine pubbliche).

    Sui sottodomini tenant servono SOLO gli endpoint di public_bp: gli altri
    rispondono 404, così su quegli host non esiste login, sessione né cookie.
    Sull'host app gli endpoint di public_bp rispondono 404 (le pagine dei
    tenant vivono solo sui rispettivi sottodomini)."""
    from flask import abort, g, request

    from app.geo.hosts import is_app_host, tenant_slug_for_host

    @app.before_request
    def dispatch_host():
        slug = tenant_slug_for_host(request.host)
        if slug is not None:
            g.tenant_slug = slug
            if request.blueprint and request.blueprint != "public":
                abort(404)
            return

        if not is_app_host(request.host) and not app.config.get("ALLOW_UNKNOWN_HOSTS", True):
            # Host sconosciuto: mai servire la dashboard da un host non
            # configurato (host-header poisoning, link di phishing). In dev il
            # default è tollerante; in produzione .env metti
            # ALLOW_UNKNOWN_HOSTS=0 (nei test è 0 per verifica esplicita).
            abort(404)

        if request.blueprint == "public":
            # Le route "/", /index.md, /robots.txt e /sitemap.xml appartengono
            # ai tenant (unica regola root registrata). Sull'host app le stesse
            # path servono la landing marketing della piattaforma, non un 404:
            # "/" è il dominio nudo, i siti restano confinati ai sottodomini.
            from flask import Response, redirect, url_for

            from app.main.landing import landing_html, landing_md
            from app.main.routes import llms_txt

            if request.path == "/":
                from flask_login import current_user

                if current_user.is_authenticated:
                    return redirect(url_for("dashboard.sites"))
                # Dogfooding GEO: la landing è servita come una pagina dei clienti
                # — stesso URL negozia HTML/Markdown con Vary: Accept.
                if "text/markdown" in (request.headers.get("Accept") or "").lower():
                    resp = landing_md()
                    resp.headers["Vary"] = "Accept"
                    return resp
                resp = landing_html()
                resp.headers["Vary"] = "Accept"
                return resp
            if request.path == "/index.md":
                return landing_md()
            if request.path == "/llms.txt":
                # La route pubblica /llms.txt del tenant ha la precedenza nel
                # routing; sull'host app serve il file statico della piattaforma.
                return llms_txt()
            if request.path == "/robots.txt":
                base = app.config.get("APP_BASE_URL", "").rstrip("/")
                return Response(
                    "User-agent: *\nAllow: /\nDisallow: /dashboard\nDisallow: /auth\n"
                    "Disallow: /settings\nDisallow: /admin\n"
                    "# AI Documentation\n"
                    "Allow: /llms.txt\n"
                    "Allow: /llms-full.txt\n"
                    f"Sitemap: {base}/sitemap.xml\n",
                    mimetype="text/plain",
                )
            if request.path == "/sitemap.xml":
                from datetime import date

                base = app.config.get("APP_BASE_URL", "").rstrip("/")
                today = date.today().isoformat()
                urls = [
                    # Homepage — priorità massima, aggiornamento frequente
                    (f"{base}/", today, "weekly", 1.0),
                    # Esempi pubblici — pagine di marketing più importanti
                    (f"{base}/esempio", today, "monthly", 0.8),
                    (f"{base}/esempio/parrucchiere", today, "monthly", 0.8),
                    # Spiegazione GEO — pagina informativa
                    (f"{base}/cos-e-la-geo", today, "monthly", 0.8),
                    # Pagine legali — statiche, basso priority
                    (f"{base}/terms-of-service", today, "yearly", 0.3),
                    (f"{base}/privacy-policy", today, "yearly", 0.3),
                    (f"{base}/cookie-policy", today, "yearly", 0.3),
                ]
                lines = [
                    '<?xml version="1.0" encoding="UTF-8"?>',
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
                ]
                for loc, lm, freq, pri in urls:
                    lines.append(
                        f"  <url><loc>{loc}</loc>"
                        f"<lastmod>{lm}</lastmod>"
                        f"<changefreq>{freq}</changefreq>"
                        f"<priority>{pri:.1f}</priority></url>"
                    )
                lines.append("</urlset>\n")
                return Response("\n".join(lines), mimetype="application/xml")
            abort(404)

    @app.after_request
    def immutable_geo_css(response):
        # Il file CSS dei siti ha il digest nel nome: cacheabile a tempo indeterminato.
        if request.endpoint == "static" and "geo-" in (request.view_args or {}).get("filename", ""):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def _register_cli(app):
    import click

    from app.extensions import db

    @app.cli.command("init-db")
    def init_db():
        """Crea le tabelle nel database configurato (DATABASE_URL). Lo schema
        di riferimento è quello di Alembic (``alembic upgrade head``, usato in
        produzione dall'hook gunicorn): questo comando è comodo in sviluppo
        su un DB nuovo e su SQLite per i test."""
        db.create_all()
        print("Tabelle create.")

    @app.cli.command("make-admin")
    @click.argument("email")
    def make_admin(email):
        """Dà accesso a Flask-Admin a un utente già registrato (via email)."""
        from app.models import User

        user = User.query.filter_by(email=email.lower().strip()).first()
        if not user:
            print(f"Nessun utente con email {email}.")
            return
        user.is_admin = True
        db.session.commit()
        print(f"{user.email} ora può accedere a /admin/.")

    @app.cli.command("cleanup-sessions")
    def cleanup_sessions_cmd():
        """Elimina le righe di sessione scadute (tabella ``sessions`` di
        Flask-Session). Da schedulare nel cron dell'host (vedi README)."""
        from sqlalchemy import text

        from datetime import datetime, timezone

        result = db.session.execute(
            text("DELETE FROM sessions WHERE expire < :now"),
            {"now": datetime.now(timezone.utc)},
        )
        db.session.commit()
        print(f"{result.rowcount} sessioni scadute eliminate.")


def init_db_schema():
    """Applica le migrazioni Alembic (``upgrade head``). Chiamata una volta
    sola nel master gunicorn (hook on_starting di gunicorn.conf.py) prima del
    fork dei worker: lo schema è gestito da ``migrations/``, non più da
    create_all + micro-migrazioni manuali (_ensure_columns, rimossa)."""
    import os

    from alembic import command
    from alembic.config import Config as AlembicConfig

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = AlembicConfig(os.path.join(root, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(root, "migrations"))
    command.upgrade(cfg, "head")
