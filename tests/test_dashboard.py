"""Dashboard: CRUD dei siti, validazione, slug riservati, limiti, ownership."""


def _site_form(**overrides) -> dict:
    base = {
        "slug": "mioristorante",
        "name": "Il Buongustaio",
        "tagline": "Cucina romana dal 1962",
        "description": "Ristorante familiare nel centro di Bologna.",
        "business_type": "local",
        "phone": "+39 051 123456",
        "email": "ciao@buongustaio.example",
        "price_range": "€€",
        "address_street": "Via Rossi 1",
        "address_locality": "Bologna",
        "address_country": "IT",
        "offer_0_name": "Pranzo di lavoro",
        "offer_0_price": "12€",
        "offer_0_price_value": "12.00",
        "offer_0_price_currency": "EUR",
        "faq_0_question": "Siete aperti la domenica?",
        "faq_0_answer": "Solo a pranzo, 12-15.",
        "link_0_label": "Instagram",
        "link_0_url": "https://instagram.com/buongustaio",
        "hour_0_days": "Monday",
        "hour_0_opens": "12:00",
        "hour_0_closes": "15:00",
    }
    base.update(overrides)
    # Righe vuote di padding: il parser salta quelle senza alcun campo.
    for prefix in ("offer", "faq", "link"):
        for i in range(1, 6):
            for f in ("name", "description", "price", "price_value", "price_currency",
                      "url", "question", "answer", "label"):
                base.setdefault(f"{prefix}_{i}_{f}", "")
    for i in range(1, 6):
        base.setdefault(f"hour_{i}_opens", "")
        base.setdefault(f"hour_{i}_closes", "")
    return base


def test_dashboard_requires_login(client):
    assert client.get("/dashboard/").status_code == 302


def test_site_creation_and_persistence(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form())
    assert r.status_code == 302

    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.data["name"] == "Il Buongustaio"
    assert site.data["offers"][0]["price_value"] == "12.00"
    assert site.data["opening_hours"] == [
        {"opens": "12:00", "closes": "15:00", "days": ["Monday"]}
    ]


def test_reserved_and_duplicate_slug_rejected(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form(slug="www"))
    assert r.status_code == 200  # torna al form con l'errore
    from app.models import Site

    assert Site.query.filter_by(slug="www").first() is None

    authed_client.post("/dashboard/sites/new", data=_site_form())
    r = authed_client.post("/dashboard/sites/new", data=_site_form(slug="mioristorante"))
    assert r.status_code == 200
    assert Site.query.filter_by(slug="mioristorante").count() == 1


def test_empty_name_fails_validation(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form(name=""))
    assert r.status_code == 200
    from app.models import Site

    assert Site.query.count() == 0


def test_edit_updates_and_strips_empty_rows(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    updated = _site_form(name="Nuovo Nome")
    r = authed_client.post(f"/dashboard/sites/{site.id}", data=updated)
    assert r.status_code == 302

    db_session.refresh(site)
    assert site.data["name"] == "Nuovo Nome"
    assert len(site.data["offers"]) == 1  # le righe vuote non creano offerte fantasma


def test_cross_user_site_is_404(client, make_user, login, authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()

    login(make_user(email="altro@example.com"))
    assert client.get(f"/dashboard/sites/{site.id}").status_code == 404
    # POST di delete su sito altrui: 404 (non 403: l'esistenza non si rivela).
    assert client.post(f"/dashboard/sites/{site.id}/delete").status_code == 404
    # GET su delete (metodo non ammesso): 405.
    assert client.get(f"/dashboard/sites/{site.id}/delete").status_code == 405


def test_site_limit_per_user(authed_client, db_session):
    for slug in ("uno", "due", "tre"):
        authed_client.post("/dashboard/sites/new", data=_site_form(slug=slug))
    r = authed_client.post("/dashboard/sites/new", data=_site_form(slug="quattro"))
    assert r.status_code == 302  # redirect alla lista con flash di errore
    from app.models import Site

    assert Site.query.count() == 3


def test_delete_site(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    r = authed_client.post(f"/dashboard/sites/{site.id}/delete")
    assert r.status_code == 302
    assert Site.query.count() == 0


def test_stats_page_ok(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    from app.models import Site

    site = Site.query.one()
    r = authed_client.get(f"/dashboard/sites/{site.id}/stats")
    assert r.status_code == 200
    assert "bot" in r.get_data(as_text=True).lower()


# ---------------------------------------------------------------- wizard refactor


def test_schema_type_select_drives_jsonld(authed_client, db_session):
    # Il wizard manda schema_type=Restaurant; business_type ne deriva (local) e il
    # JSON-LD usa il tipo Schema.org specifico.
    authed_client.post("/dashboard/sites/new", data=_site_form(schema_type="Restaurant"))
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.data["schema_type"] == "Restaurant"
    assert site.data["business_type"] == "local"

    r = authed_client.get("/", base_url="http://mioristorante.example.test")
    assert '"Restaurant"' in r.get_data(as_text=True)


def test_created_site_redirects_to_published(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form(), follow_redirects=True)
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "online e indicizzabile" in body
    assert "/llms.txt" in body and "/index.md" in body  # formati collegati


def test_sites_list_shows_bot_7d_badge(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    body = authed_client.get("/dashboard/").get_data(as_text=True)
    assert "AI Crawlers" in body
    assert "negli ultimi 7 giorni" in body


def test_repeater_gaps_are_tolerated(authed_client, db_session):
    # Il JS può lasciare buchi negli indici: il server deve comunque raccogliere
    # l'offerta all'indice 5 e scartare le righe vuote.
    data = _site_form()
    for f in ("name", "price", "description", "price_value", "price_currency", "url"):
        data.pop(f"offer_0_{f}", None)
    data["offer_5_name"] = "Menu della sera"
    data["offer_5_price"] = "30€"
    authed_client.post("/dashboard/sites/new", data=data)
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    assert len(site.data["offers"]) == 1
    assert site.data["offers"][0]["name"] == "Menu della sera"


def test_editor_shows_schema_type_select(authed_client, db_session):
    r = authed_client.get("/dashboard/sites/new")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'name="schema_type"' in body
    assert "<optgroup" in body
    assert "HairSalon" in body
    # niente campi manuali lat/long nel flusso principale
    assert 'name="geo_lat"' not in body
