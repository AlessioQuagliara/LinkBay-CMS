"""Pagine d'esempio (resa dal motore GEO) e guida /cos-e-la-geo."""


def test_esempio_ristornate(client):
    r = client.get("/esempio")
    assert r.status_code == 200
    assert r.headers["X-Robots-Tag"] == "noindex"   # demo: non in indice
    body = r.get_data(as_text=True)
    assert "Ristorante da Paperino" in body
    assert "Menu pranzo" in body
    assert "application/ld+json" in body
    # il CSS deve essere servito sotto /static/ (bug noto: link senza prefisso)
    assert 'href="' + "/static/css/geo-" in body or "static/css/geo-" in body
    # i link del piè di pagina devono avere lo slash: mai "...comesempio/..."
    assert "comesempio" not in body
    assert "/esempio/index.md" in body and "/esempio/llms.txt" in body


def test_esempio_markdown_version(client):
    r = client.get("/esempio/index.md")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/markdown")
    assert "Ristorante da Paperino" in r.get_data(as_text=True)


def test_esempio_llms(client):
    assert client.get("/esempio/llms.txt").status_code == 200


def test_esempio_parrucchiere(client):
    body = client.get("/esempio/parrucchiere").get_data(as_text=True)
    assert "Saluto & Stile" in body or "Saluto &amp; Stile" in body


def test_esempio_footer_links_resolve(client):
    # i link "versione testo/llms" del piè di pagina esempio devono esistere
    assert client.get("/esempio/index.md").status_code == 200
    assert client.get("/esempio/parrucchiere/index.md").status_code == 200
    assert client.get("/esempio/parrucchiere/llms.txt").status_code == 200


def test_cos_e_la_geo(client):
    r = client.get("/cos-e-la-geo")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "Generative Engine Optimization" in body
    assert "nessun" in body.lower() and "garantire" in body.lower()  # onestà
    assert 'href="/esempio"' in body                                  # link alla demo
