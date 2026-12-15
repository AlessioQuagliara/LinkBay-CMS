"""Pagine legali integrate dai Markdown in app/content/legal/."""
import pytest


@pytest.mark.parametrize("path,name", [
    ("/terms-of-service", "Termini di servizio"),
    ("/privacy-policy", "Informativa sulla privacy"),
    ("/cookie-policy", "Cookie Policy"),
])
def test_legal_pages_render(client, path, name):
    r = client.get(path)
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert name in body
    assert "Alessio Quagliara" in body
    assert "alessio@linkbay-cms.com" in body
    assert 'data-theme="linkbay"' in body          # tema brand


def test_terms_are_closed_source_not_open_source(client):
    body = client.get("/terms-of-service").get_data(as_text=True)
    low = body.lower()
    assert "chiuso e proprietario" in low
    assert "non è open source" in low
    # nessuna affermazione positiva che il codice sia open source
    assert "rilasciato come open source" not in low
    assert "codice sorgente è soggetto alla licenza open source" not in low


def test_privacy_has_gdpr_table_and_links(client):
    body = client.get("/privacy-policy").get_data(as_text=True)
    assert "GDPR" in body
    assert "<table" in body                          # markdown -> tabella HTML
    assert "garanteprivacy.it" in body


def test_cookie_links_to_privacy(client):
    body = client.get("/cookie-policy").get_data(as_text=True)
    assert 'href="/privacy-policy"' in body          # link interno sistemato
    assert "cookie tecnici" in body.lower()
