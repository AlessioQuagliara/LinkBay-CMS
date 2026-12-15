"""Config gunicorn per la produzione (usata da Dockerfile: `gunicorn -c gunicorn.conf.py run:app`)."""

bind = "0.0.0.0:3000"
workers = 3
timeout = 30
accesslog = "-"
errorlog = "-"


def on_starting(server):
    """Eseguito nel master, prima del fork dei worker: applica le migrazioni
    Alembic (`upgrade head`) una volta sola, così nessun worker tocca lo
    schema (niente race su pg_type). Vedi app/__init__.py::init_db_schema."""
    from app import init_db_schema

    init_db_schema()
