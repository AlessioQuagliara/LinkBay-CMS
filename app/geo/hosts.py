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


# ------------------------------------------------------------- headless: sito esterno
# Dominio: etichette DNS separate da punti, con almeno un punto (niente "localhost").
_HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?)+$")


def normalize_external_url(raw: str) -> str:
    """Normalizza l'URL del sito ospitante di un'integrazione headless.
    https forzato (http tenuto solo per host locale, utile in dev), host
    minuscolo, niente porta/query/fragment/trailing slash; eventualmente viene
    mantenuto un path di sottocartella. Solleva ValueError leggibile."""
    from urllib.parse import urlsplit

    v = (raw or "").strip()
    if not v:
        raise ValueError("Inserisci l'URL del tuo sito, es. https://www.pizzeriaroma.it.")
    if "://" not in v:
        v = "https://" + v
    p = urlsplit(v)
    if p.scheme not in ("http", "https"):
        raise ValueError("Schema non supportato: usa http/https (es. https://www.pizzeriaroma.it).")
    host = (p.hostname or "").lower().rstrip(".")
    if not _HOST_RE.match(host):
        raise ValueError(f"Dominio non valido: «{host or v}». Usa es. https://www.pizzeriaroma.it")
    scheme = "http" if (p.scheme == "http" and ("." not in host or host.endswith(".localhost"))) else "https"
    path = (p.path or "").rstrip("/")
    url = f"{scheme}://{host}{path}"
    if len(url) > 255:
        raise ValueError("URL troppo lungo (massimo 255 caratteri).")
    return url


def slug_from_external_url(url: str) -> str:
    """Slug interno derivato dal dominio (i siti headless non scelgono lo
    slug): www.pizzeriaroma.it → pizzeriaroma, shop.example.co.uk → shop.
    Sempre valido secondo SLUG_RE; l'unicità la garantisce il chiamante."""
    from urllib.parse import urlsplit

    host = (urlsplit(url).hostname or "").lower()
    parts = [label for label in host.split(".") if label]
    if parts and parts[0] == "www":
        parts = parts[1:]
    if len(parts) >= 3 and parts[-2] in {"co", "com", "net", "org", "gov", "edu"}:
        base = parts[-3]
    elif len(parts) >= 2:
        base = parts[-2]
    else:
        base = parts[0] if parts else "sito"
    slug = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:63].strip("-")
    return slug if SLUG_RE.match(slug) else "sito"


def site_base_url(site) -> str:
    """Base canonica per il rendering di un sito: il dominio esterno per gli
    headless (JSON-LD/llms.txt devono parlare del SITO DEL CLIENTE), il
    sottodominio LinkBay per gli standalone."""
    external = getattr(site, "external_domain", None)
    if getattr(site, "mode", "standalone") == "headless" and external:
        return external.rstrip("/")
    return site_url_for(site.slug)
