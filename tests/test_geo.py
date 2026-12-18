"""Motore GEO: parità HTML↔Markdown (principio #1), content negotiation,
header (Vary/ETag/Content-Type), assenza di Set-Cookie sul pubblico, 404,
JSON-LD, llms.txt/robots.txt/sitemap.xml, conteggio bot."""
import json

import pytest

TENANT = "http://mioristorante.example.test"
APP = "http://app.example.test"


@pytest.fixture()
def site(authed_client, db_session):
    from tests.test_dashboard import _site_form
    from app.models import Site

    r = authed_client.post("/dashboard/sites/new", data=_site_form())
    assert r.status_code == 302
    return Site.query.filter_by(slug="mioristorante").one()


# ---------------------------------------------------------------- host dispatch


def test_app_host_root_serves_marketing_landing(client):
    # Sull'host app, "/" è la landing della piattaforma (non più redirect vuoto).
    r = client.get("/", base_url=APP)
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "LinkBayCMS" in body
    assert "/auth/register" in body           # CTA presente
    assert "application/ld+json" in body        # JSON-LD self-hosted
    assert '<link rel="alternate" type="text/markdown"' in body
    assert '<link rel="alternate" type="text/plain"' in body   # llms.txt
    assert "Solnovo" in body                    # badge marketplace (solo nel footer)
    # UN SOLO accento rosso, sulla domanda che chiude l'H1; "Google" NON è colorato
    assert '<span class="text-error">cosa risponde?</span>' in body
    assert 'text-error">Google' not in body
    # navigazione verso esempi veri e guida GEO
    assert "Esempi" in body and "Apri pagina web" in body
    assert "Cos'è la GEO" in body
    # GEO spiegata (sigla + esteso) nelle FAQ, non più come box sotto la CTA
    assert "Generative Engine Optimization" in body
    # gratis da usare ma CHIUSO: prezzo 0 nel JSON-LD, nessuna promessa open source
    low = body.lower()
    assert "gratis" in low
    assert '"price":"0"' in body
    assert "non è open source" in low           # dichiarato esplicitamente proprietario


def test_app_host_root_redirects_to_dashboard_when_logged_in(client, make_user, login):
    # Il cookie di sessione è host-scoped (origin_only): il login va fatto
    # sull'host che si vuole verificare, altrimenti la richiesta è anonima.
    login(make_user(), base_url=APP)
    r = client.get("/", base_url=APP)
    assert r.status_code == 302
    assert "/dashboard/" in r.headers["Location"]


def test_app_host_markdown_landing_parity(client):
    html = client.get("/", base_url=APP).get_data(as_text=True)
    md = client.get("/index.md", base_url=APP)
    assert md.status_code == 200
    assert md.headers["Content-Type"].startswith("text/markdown")
    md = md.get_data(as_text=True)
    # gli stessi fatti chiave compaiono in HTML e Markdown (principio GEO #1):
    # entrambi derivano dall'unica sorgente CTX di app/main/landing.py.
    for fact in ("LinkBayCMS", "Ristoranti", "Nessuna carta", "compili una scheda"):
        assert fact in html and fact in md, fact


def test_unknown_host_is_404(client, site):
    assert client.get("/dashboard/", base_url="http://evil.example.org").status_code == 404


def test_dashboard_on_tenant_host_is_404(client, site):
    assert client.get("/dashboard/", base_url=TENANT).status_code == 404
    assert client.get("/auth/login", base_url=TENANT).status_code == 404


def test_landing_dogfoods_geo_surfaces(client):
    # La landing è la demo di sé stessa: /llms.txt, /index.md e content
    # negotiation sul "/" con Vary: Accept, come per i siti dei clienti.
    assert client.get("/llms.txt", base_url=APP).status_code == 200
    assert client.get("/index.md", base_url=APP).status_code == 200
    # NB: sull'host app (che ha sessioni) Flask-Session aggiunge "Cookie" al
    # Vary: non è un bug, il "Vary: Accept" pulito vale solo per i tenant.
    r_md = client.get("/", base_url=APP, headers={"Accept": "text/markdown"})
    assert r_md.headers["Content-Type"].startswith("text/markdown")
    assert "Accept" in r_md.headers["Vary"]
    r_html = client.get("/", base_url=APP, headers={"Accept": "text/html"})
    assert r_html.headers["Content-Type"].startswith("text/html")
    assert "Accept" in r_html.headers["Vary"]


def test_unknown_tenant_404(client):
    assert client.get("/", base_url="http://inesistente.example.test").status_code == 404


def test_suspended_tenant_404(client, site, db_session):
    site.status = "suspended"
    db_session.commit()
    from app.geo.render import invalidate_cache

    invalidate_cache(site.id)
    assert client.get("/", base_url=TENANT).status_code == 404


def test_public_page_has_no_cookies(client, site):
    r = client.get("/", base_url=TENANT)
    assert r.status_code == 200
    assert "Set-Cookie" not in r.headers


# ---------------------------------------------------------------- contenuti base


def test_html_page_serves_expected_headers(client, site):
    r = client.get("/", base_url=TENANT)
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/html")
    assert r.headers["Vary"] == "Accept"
    assert "ETag" in r.headers
    assert "Cache-Control" in r.headers


def test_markdown_negotiation_same_url(client, site):
    r = client.get("/", base_url=TENANT, headers={"Accept": "text/markdown"})
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/markdown")
    assert r.headers["Vary"] == "Accept"


def test_explicit_index_md(client, site):
    r = client.get("/index.md", base_url=TENANT)
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/markdown")


def test_etag_304(client, site):
    r1 = client.get("/", base_url=TENANT)
    r2 = client.get("/", base_url=TENANT, headers={"If-None-Match": r1.headers["ETag"]})
    assert r2.status_code == 304


def test_reparse_after_edit(client, site, db_session):
    from app.models import Site

    site2 = db_session.get(Site, site.id)
    data = dict(site2.data)
    data["name"] = "Nome Aggiornato"
    site2.data = data
    db_session.commit()
    from datetime import datetime, timezone

    site2.updated_at = datetime.now(timezone.utc)
    db_session.commit()
    r = client.get("/", base_url=TENANT)
    assert "Nome Aggiornato" in r.get_data(as_text=True)


# ---------------------------------------------------------------- parità (principio #1)

FACTS = [
    "Il Buongustaio",
    "Cucina romana dal 1962",
    "Ristorante familiare nel centro di Bologna.",
    "Pranzo di lavoro",
    "12€",
    "Siete aperti la domenica?",
    "Solo a pranzo, 12-15.",
    "+39 051 123456",
    "ciao@buongustaio.example",
    "Via Rossi 1",
    "Instagram",
]


@pytest.mark.parametrize("fact", FACTS)
def test_fact_present_in_html_and_markdown(client, site, fact):
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    md = client.get("/index.md", base_url=TENANT).get_data(as_text=True)
    assert fact in html, f"manca nell'HTML: {fact}"
    assert fact in md, f"manca nel Markdown: {fact}"


# ---------------------------------------------------------------- JSON-LD


def test_jsonld_graph_complete(client, site):
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    start = html.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
    end = html.index("</script>", start)
    graph = json.loads(html[start:end])["@graph"]
    types = [n["@type"][0] if isinstance(n["@type"], list) else n["@type"] for n in graph]
    assert "LocalBusiness" in types
    assert "FAQPage" in types
    assert "Offer" in types
    faq = next(n for n in graph if n["@type"] == "FAQPage")
    assert faq["mainEntity"][0]["name"] == "Siete aperti la domenica?"
    offer = next(n for n in graph if n["@type"] == "Offer")
    assert offer["price"] == "12.00"
    assert offer["priceCurrency"] == "EUR"


# ---------------------------------------------------------------- llms/robots/sitemap


def test_llms_txt(client, site):
    r = client.get("/llms.txt", base_url=TENANT)
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/plain")
    body = r.get_data(as_text=True)
    assert body.startswith("# Il Buongustaio")
    assert "/index.md" in body


def test_robots_txt(client, site):
    body = client.get("/robots.txt", base_url=TENANT).get_data(as_text=True)
    assert "User-agent: *" in body
    assert TENANT + "/sitemap.xml" in body


def test_sitemap_xml(client, site):
    r = client.get("/sitemap.xml", base_url=TENANT)
    assert r.headers["Content-Type"].startswith("application/xml")
    body = r.get_data(as_text=True)
    assert "<loc>" + TENANT + "/</loc>" in body


def test_markdown_alternate_link_in_html(client, site):
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    assert '<link rel="alternate" type="text/markdown"' in html
    assert "application/ld+json" in html


# ---------------------------------------------------------------- bot counting


@pytest.mark.parametrize(
    "ua,expected",
    [("Mozilla/5.0 (compatible; GPTBot/1.1)", "GPTBot"),
     ("claudebot", "ClaudeBot"),
     ("Mozilla/5.0 (compatible; Googlebot/2.1)", "Googlebot")],
)
def test_bot_hits_recorded(client, site, db_session, ua, expected):
    client.get("/", base_url=TENANT, headers={"User-Agent": ua})
    client.get("/", base_url=TENANT, headers={"User-Agent": ua, "Accept": "text/markdown"})
    from app.models import BotHitDaily

    rows = {(r.bot, r.format): r.hits for r in BotHitDaily.query.all()}
    assert rows[(expected, "html")] == 1
    assert rows[(expected, "markdown")] == 1


def test_no_bot_for_humans(client, site, db_session):
    client.get("/", base_url=TENANT, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
    from app.models import BotHitDaily

    assert BotHitDaily.query.count() == 0
