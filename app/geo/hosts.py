"""Risoluzione degli host: dashboard sull'host app, siti pubblici sui
sottodomini tenant ({slug}.{BASE_DOMAIN}).

In dev/test si possono usare i sottodomini di ``localhost``
(``paperino.localhost:3000`` — macOS e Chrome li risolvono su 127.0.0.1
senza touchare /etc/hosts), quindi ``.localhost`` è ammesso come dominio
tenant aggiuntivo fuori produzione.
"""
import re

from flask import current_app

# Slug: etichetta DNS singola, minuscola. 2-63 caratteri, alfanumerico,
# trattini interni.
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])$")


def _strip_port(host: str) -> str:
    host = host.strip().rstrip(".").lower()
    if host.startswith("["):  # IPv6 [::1]:3000
        return host
    return host.split(":", 1)[0] if ":" in host else host


def _tenant_domains() -> list[str]:
    base = (current_app.config.get("BASE_DOMAIN") or "").strip().lower().lstrip(".")
    domains = [base] if base else []
    # .localhost è sempre ammesso come dominio tenant: è irraggiungibile dalla
    # rete (i DNS pubblici non lo risolvono), non crea confusione in produzione
    # e rende i sottodomini testabili ovunque.
    if "localhost" not in domains:
        domains.append("localhost")
    return [d for d in domains if d]


def tenant_slug_for_host(host: str) -> str | None:
    """Slug del tenant se `host` è "{slug}." + un dominio tenant, altrimenti
    None. Gli host non-tenant (app, bare domain, host sconosciuti) passano
    al normale routing della dashboard. L'APP_HOST esplicito (es.
    app.tuodominio.it) NON è mai un tenant, anche se cade sotto BASE_DOMAIN."""
    bare = _strip_port(host)
    app_host = _strip_port(current_app.config.get("APP_HOST") or "")
    if app_host and bare == app_host:
        return None
    for domain in _tenant_domains():
        suffix = "." + domain
        if bare.endswith(suffix):
            slug = bare[: -len(suffix)]
            # una sola etichetta: x.y.tuodominio.it non è un tenant
            if "." in slug or not slug:
                return None
            return slug
    return None


def is_app_host(host: str) -> bool:
    """True se l'host è l'host dell'app (dashboard/auth) o il dominio nudo."""
    bare = _strip_port(host)
    # Il loopback è sempre ammesso: servono i healthcheck dentro il container
    # (curl 127.0.0.1:3000). Non è raggiungibile dall'esterno con questo Host:
    # Traefik riscrive sempre l'Host header reale.
    if bare in ("localhost", "127.0.0.1", "::1"):
        return True
    app_host = _strip_port(current_app.config.get("APP_HOST") or "")
    for domain in _tenant_domains():
        if bare == domain or (app_host and bare == app_host):
            return True
    if not current_app.config.get("BASE_DOMAIN"):
        # Single-domain dev: qualsiasi host locale è "app" (nessun tenant).
        return bare.endswith(".localhost")
    return False


def site_url_for(slug: str) -> str:
    """URL pubblico canonico di un sito tenant (https sul sottodominio)."""
    domain = (current_app.config.get("BASE_DOMAIN") or "localhost").strip().lower()
    scheme = "https" if current_app.config.get("APP_BASE_URL", "").startswith("https://") else "http"
    return f"{scheme}://{slug}.{domain}"
