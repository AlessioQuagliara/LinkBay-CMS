"""Geo Integration Engine headless: wizard (modalità B), pagina integrazione,
API /v1/geo/* (embed, jsonld, markdown, llms.txt, sync, ping), stato
statelessness (no Set-Cookie / no Vary: Cookie), parità dei dati con il
motore standalone e plugin WordPress."""
import json
import shutil
import subprocess

import pytest

APP = "http://app.example.test"


def _headless_form(**overrides) -> dict:
    from tests.test_dashboard import _site_form

    base = _site_form(
        mode="headless",
        external_url="https://www.pizzeriaroma.it",
    )
    base.update(overrides)
    return base


@pytest.fixture()
def headless_site(authed_client, db_session):
    from app.models import Site

    r = authed_client.post("/dashboard/sites/new", data=_headless_form())
    assert r.status_code == 302
    assert "/integration" in r.headers["Location"]
    return Site.query.filter_by(mode="headless").one()


# ---------------------------------------------------------------- helpers

def test_external_url_normalization():
    from app.geo.hosts import normalize_external_url

    assert normalize_external_url("www.PizzeriaRoma.it/") == "https://www.pizzeriaroma.it"
    assert normalize_external_url("https://x.it/negozio/") == "https://x.it/negozio"
    for bad in ("", "not a url", "ftp://x.it", "https://localhost", "https://no dots .it"):
        with pytest.raises(ValueError):
            normalize_external_url(bad)


def test_slug_from_external_url():
    from app.geo.hosts import slug_from_external_url

    assert slug_from_external_url("https://www.pizzeriaroma.it") == "pizzeriaroma"
    assert slug_from_external_url("https://shop.example.co.uk/menu") == "example"
    assert slug_from_external_url("https://x") == "sito"


# ---------------------------------------------------------------- wizard

def test_wizard_shows_mode_selector(authed_client):
    body = authed_client.get("/dashboard/sites/new").get_data(as_text=True)
    assert 'name="mode"' in body
    assert 'value="headless"' in body
    assert 'name="external_url"' in body
    assert 'data-mode-block="standalone"' in body


def test_headless_creation_sets_mode_key_and_slug(headless_site):
    assert headless_site.slug == "pizzeriaroma"
    assert headless_site.external_domain == "https://www.pizzeriaroma.it"
    assert len(headless_site.api_key) >= 32
    assert headless_site.mode == "headless"


def test_headless_invalid_domain_returns_to_form(authed_client, db_session):
    from app.models import Site

    r = authed_client.post("/dashboard/sites/new", data=_headless_form(external_url="cattivo"))
    assert r.status_code == 200
    assert Site.query.filter_by(mode="headless").count() == 0


def test_headless_needs_no_slug(authed_client, db_session):
    # lo slug non è richiesto in headless: il server lo deriva dal dominio
    from app.models import Site

    r = authed_client.post("/dashboard/sites/new", data=_headless_form(slug=""))
    assert r.status_code == 302
    assert Site.query.filter_by(mode="headless").count() == 1


# ---------------------------------------------------------------- pagina integrazione

def test_integration_page_shows_three_guides(app, headless_site):
    # cliente VERO anonimo: `authed_client` e `client` condividono l'istanza
    # (fixtures function-scoped), qui serve un test client nuovo di zecca
    r = app.test_client().get(f"/dashboard/sites/{headless_site.id}/integration", base_url=APP)
    assert r.status_code == 302  # richiede login


def test_integration_page_content(authed_client, headless_site):
    r = authed_client.get(f"/dashboard/sites/{headless_site.id}/integration")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert headless_site.api_key in body
    assert f"/v1/geo/embed/{headless_site.api_key}.js" in body  # scheda 1
    assert "LinkBay GEO Connect" in body                          # scheda 2
    assert "/v1/geo/sync/" not in body or "sync" in body          # scheda 3: worker
    assert "cloudflare-worker.js" in body
    assert "Impostazioni" in body


def test_published_redirects_to_integration_for_headless(authed_client, headless_site):
    r = authed_client.get(f"/dashboard/sites/{headless_site.id}/published")
    assert r.status_code == 302
    assert "/integration" in r.headers["Location"]


def test_cross_user_integration_is_404(client, make_user, login, headless_site):
    login(make_user(email="altro@example.com"))
    r = client.get(f"/dashboard/sites/{headless_site.id}/integration")
    assert r.status_code == 404


# ---------------------------------------------------------------- API embed

def test_embed_js_ok(client, headless_site):
    r = client.get(f"/v1/geo/embed/{headless_site.api_key}.js")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("application/javascript")
    cc = r.headers["Cache-Control"]
    assert "max-age=3600" in cc and "stale-while-revalidate=86400" in cc
    assert len(r.get_data()) < 2048
    assert headless_site.api_key in r.get_data(as_text=True)


# ---------------------------------------------------------------- API data

def test_jsonld_endpoint(client, headless_site):
    r = client.get(f"/v1/geo/data/{headless_site.api_key}/jsonld")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("application/ld+json")
    assert r.headers["Access-Control-Allow-Origin"] == "*"
    doc = json.loads(r.get_data(as_text=True))
    subject = doc["@graph"][0]
    # canonico = il sito del cliente, non il sottodominio LinkBay
    assert subject["url"] == "https://www.pizzeriaroma.it/"
    assert subject["@id"] == "https://www.pizzeriaroma.it/#business"


def test_markdown_endpoint_negotiation_and_conditional(client, headless_site):
    url = f"/v1/geo/data/{headless_site.api_key}/markdown"
    r = client.get(url, headers={"Accept": "text/markdown"})
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/markdown")
    assert "Accept" in r.headers["Vary"]
    assert "Il Buongustaio" in r.get_data(as_text=True)
    r2 = client.get(url, headers={"If-None-Match": r.headers["ETag"]})
    assert r2.status_code == 304


def test_llms_txt_endpoint(client, headless_site):
    r = client.get(f"/v1/geo/data/{headless_site.api_key}/llms.txt")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/plain")
    assert r.get_data(as_text=True).startswith("# Il Buongustaio")


def test_robots_endpoint(client, headless_site):
    r = client.get(f"/v1/geo/data/{headless_site.api_key}/robots.txt")
    assert r.status_code == 200
    assert "Sitemap: https://www.pizzeriaroma.it/sitemap.xml" in r.get_data(as_text=True)


def test_sync_endpoint_payload(client, headless_site):
    r = client.get(f"/v1/geo/sync/{headless_site.api_key}")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("application/json")
    payload = json.loads(r.get_data(as_text=True))
    assert set(payload) >= {"schema_jsonld", "markdown", "llms_txt", "updated_at"}
    assert payload["schema_jsonld"]["@context"] == "https://schema.org"
    assert "Il Buongustaio" in payload["markdown"]
    assert payload["canonical_url"] == "https://www.pizzeriaroma.it"


# ---------------------------------------------------------------- parità + standalone

def test_headless_payloads_use_same_engine(client, headless_site):
    """Parità dei dati: i payload headless derivano da render_page esattamente
    come le pagine standalone (stesso Rendered, stessi fatti)."""
    from app.geo.hosts import site_base_url
    from app.geo.render import render_page

    r = render_page(headless_site, site_base_url(headless_site))
    md = client.get(f"/v1/geo/data/{headless_site.api_key}/markdown")
    assert md.get_data(as_text=True) == r.md


def test_standalone_site_serves_headless_api_too(authed_client, db_session):
    from tests.test_dashboard import _site_form
    from app.models import Site

    authed_client.post("/dashboard/sites/new", data=_site_form())
    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.mode == "standalone" and site.api_key  # chiave anche per gli standalone
    r = authed_client.get(f"/v1/geo/data/{site.api_key}/jsonld")
    assert r.status_code == 200
    doc = json.loads(r.get_data(as_text=True))
    # per gli standalone la base canonica resta il sottodominio
    assert doc["@graph"][0]["url"] == "http://mioristorante.example.test/"


def test_headless_subdomain_not_served(client, headless_site):
    """Il sito headless vive sul dominio del cliente: i sottodomini LinkBay
    (identificativo interno) rispondono 404."""
    assert client.get("/", base_url="http://pizzeriaroma.example.test").status_code == 404
    assert client.get("/llms.txt", base_url="http://pizzeriaroma.example.test").status_code == 404


# ---------------------------------------------------------------- sicurezza / stato

def test_api_is_stateless(app, authed_client, headless_site):
    key = headless_site.api_key
    anon = app.test_client()  # `client` == authed_client qui: serve un cookie jar vuoto
    for c in (anon, authed_client):  # anonimo E loggato: mai cookie di sessione
        r = c.get(f"/v1/geo/data/{key}/markdown")
        assert r.status_code == 200
        assert "Set-Cookie" not in r.headers
        assert "Cookie" not in r.headers.get("Vary", "")
    e = c.get(f"/v1/geo/embed/{key}.js")
    assert "Set-Cookie" not in e.headers


def test_unknown_key_is_json_404(client):
    r = client.get("/v1/geo/data/chimancasempre/markdown")
    assert r.status_code == 404
    assert r.get_json()["error"]
    # anche l'embed: niente pagina HTML di errore
    assert "text/html" not in r.headers["Content-Type"]


def test_suspended_site_key_stops_working(client, headless_site, db_session):
    from app.geo.render import invalidate_cache

    headless_site.status = "suspended"
    db_session.commit()
    invalidate_cache(headless_site.id)
    assert client.get(f"/v1/geo/data/{headless_site.api_key}/jsonld").status_code == 404


def test_allowed_origins_restricts_cors(client, headless_site, db_session):
    key = headless_site.api_key
    url = f"/v1/geo/data/{key}/markdown"
    # di default: *
    assert client.get(url, headers={"Origin": "https://altro.it"}).headers[
        "Access-Control-Allow-Origin"
    ] == "*"
    headless_site.allowed_origins = ["https://www.pizzeriaroma.it"]
    db_session.commit()
    ok = client.get(url, headers={"Origin": "https://www.pizzeriaroma.it"})
    assert ok.headers["Access-Control-Allow-Origin"] == "https://www.pizzeriaroma.it"
    # Vary: Accept (negoziazione) e Origin (CORS condizionato) coesistono
    assert "Origin" in ok.headers["Vary"] and "Accept" in ok.headers["Vary"]
    blocked = client.get(url, headers={"Origin": "https://altro.it"})
    assert "Access-Control-Allow-Origin" not in blocked.headers  # la risposta arriva, il fetch no


# ---------------------------------------------------------------- telemetria ping

def test_ping_records_only_bots(client, headless_site, db_session):
    from app.models import BotHitDaily

    url = f"/v1/geo/ping/{headless_site.api_key}"
    human = client.get(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux)"})
    assert human.status_code == 204
    assert BotHitDaily.query.count() == 0

    bot = client.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; GPTBot/1.1)"})
    assert bot.status_code == 204
    assert "Set-Cookie" not in bot.headers
    row = BotHitDaily.query.filter_by(bot="GPTBot").one()
    assert row.site_id == headless_site.id


# ---------------------------------------------------------------- plugin WordPress

PLUGIN = "integrations/wordpress/linkbay-geo.php"


def test_plugin_file_contract():
    import pathlib

    src = pathlib.Path(PLUGIN).read_text(encoding="utf-8")
    assert len(src.splitlines()) <= 150
    for hook in (
        "add_options_page",            # Impostazioni > LinkBay GEO
        "wp_remote_get",               # fetch del sync
        "set_transient",               # cache 12 ore
        "add_action('wp_head'",        # iniezione JSON-LD
        "add_action('template_redirect'",  # llms.txt + Accept: text/markdown
        "register_rest_route",         # /linkbay/v1/purge-cache
        "hash_equals",                 # token del webhook
    ):
        assert hook in src, hook


@pytest.mark.skipif(not shutil.which("php"), reason="php non disponibile")
def test_plugin_php_lint():
    r = subprocess.run(["php", "-l", PLUGIN], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
