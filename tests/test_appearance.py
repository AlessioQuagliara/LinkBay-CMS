"""Test temi, palette e upload logo (rendering HTML + serving /logo)."""
import base64
import io

TENANT = "http://mioristorante.example.test"
# PNG 1x1
_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _form(**over):
    from tests.test_dashboard import _site_form
    return _site_form(**over)


def _create(authed_client, db_session, **over):
    from app.models import Site
    authed_client.post("/dashboard/sites/new", data=_form(**over))
    return Site.query.filter_by(slug="mioristorante").one()


def test_palette_vars_appear_in_html(client, authed_client, db_session):
    _create(authed_client, db_session, theme="classico", palette="blu")
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    assert "--accent:#2563eb" in html
    assert "--bg:#eff6ff" in html


def test_theme_vetrina_changes_layout(client, authed_client, db_session):
    _create(authed_client, db_session, theme="vetrina", palette="verde")
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    assert "Contatta ora" in html                 # CTA solo della vetrina
    assert "--accent:#16a34a" in html             # palette verde


def test_theme_classico_no_vetrina_cta(client, authed_client, db_session):
    _create(authed_client, db_session)            # default classico
    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    assert "Contatta ora" not in html


def test_logo_upload_served_and_used_as_favicon(client, authed_client, db_session):
    from app.models import Site

    data = _form()
    data["logo"] = (io.BytesIO(_PNG), "logo.png")
    r = authed_client.post("/dashboard/sites/new", data=data, content_type="multipart/form-data")
    assert r.status_code == 302
    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.logo and site.logo_mime == "image/png"

    html = client.get("/", base_url=TENANT).get_data(as_text=True)
    assert 'rel="icon"' in html and "/logo" in html   # favicon
    # anteprima dashboard
    assert client.get(f"/dashboard/sites/{site.id}/logo").status_code == 200


def test_logo_rejects_svg(client, authed_client, db_session):
    from app.models import Site

    data = _form()
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    data["logo"] = (io.BytesIO(svg), "evil.svg")
    authed_client.post("/dashboard/sites/new", data=data, content_type="multipart/form-data")
    # non deve essere stato creato con un logo svg
    site = Site.query.filter_by(slug="mioristorante").first()
    assert site is None or not site.logo
