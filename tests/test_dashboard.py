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


# ---------------------------------------------------------------- UX batch 2026-12


def test_slug_invalid_shows_friendly_error_under_field(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form(slug="Alessio Quagliara"))
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "Lo slug può contenere solo lettere minuscole, numeri e trattini" in body
    # il form resta popolato con ciò che l'utente aveva scritto
    assert 'name="slug"' in body and "Alessio Quagliara" in body
    from app.models import Site

    assert Site.query.count() == 0


def test_slug_duplicate_specific_message(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    r = authed_client.post("/dashboard/sites/new", data=_site_form(slug="mioristorante"))
    body = r.get_data(as_text=True)
    assert "Questo indirizzo è già stato occupato. Scegline un altro." in body


def test_required_error_under_field_with_class(authed_client, db_session):
    r = authed_client.post("/dashboard/sites/new", data=_site_form(name=""))
    body = r.get_data(as_text=True)
    assert "Questo campo è obbligatorio." in body
    assert "input-error" in body  # bordo rosso sull'input incriminato


def test_new_uses_wizard_edit_uses_direct_tabs(authed_client, db_session):
    new = authed_client.get("/dashboard/sites/new").get_data(as_text=True)
    assert 'data-layout="wizard"' in new and 'id="wizard-steps"' in new

    authed_client.post("/dashboard/sites/new", data=_site_form())
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    body = authed_client.get(f"/dashboard/sites/{site.id}").get_data(as_text=True)
    assert 'data-layout="tabs"' in body           # niente stepper forzato
    assert "Salva modifiche" in body              # barra sticky di salvataggio
    assert 'id="wizard-steps"' not in body        # lo stepper esiste solo in creazione
    for tab in ("Identità & Aspetto", "Contatti & Orari", "Offerte & Prezzi", "FAQ & Social"):
        assert tab in body


def test_starter_endpoint_serves_category_template(authed_client):
    r = authed_client.get("/dashboard/starter/restaurant")
    assert r.status_code == 200
    st = r.get_json()
    assert len(st["offers"]) >= 4 and len(st["faqs"]) >= 3 and st["opening_hours"]
    assert "key" not in st and "label" not in st          # solo campi SiteData
    for offer in st["offers"]:
        assert {"name", "price", "price_value", "price_currency"} <= set(offer)
    assert authed_client.get("/dashboard/starter/inesistente").status_code == 404


def test_new_form_advertises_starters_and_color_picker(authed_client):
    body = authed_client.get("/dashboard/sites/new").get_data(as_text=True)
    assert 'data-starters=' in body and "data-starter-url=" in body
    assert 'type="color"' in body and 'name="primary_color"' in body
    assert 'data-tab-btn' not in body  # le tab appartengono solo alla modifica


def test_custom_accent_and_palette_in_public_page(authed_client, db_session, client):
    authed_client.post("/dashboard/sites/new", data=_site_form(primary_color="#7c3aed", palette="blu"))
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.data["accent"] == "#7c3aed"
    html = client.get("/", base_url="http://mioristorante.example.test").get_data(as_text=True)
    assert "--accent:#7c3aed" in html
    assert "--bg:#eff6ff" in html  # base blu preservata


def test_accent_without_palette_derives_base(authed_client, db_session):
    authed_client.post("/dashboard/sites/new", data=_site_form(primary_color="#10b981"))
    from app.models import Site

    site = Site.query.filter_by(slug="mioristorante").one()
    assert site.data["accent"] == "#10b981"
    assert site.data["palette"] == "verde"  # famiglia più vicina


def test_offer_price_display_fallback(authed_client, db_session, client):
    # Solo il prezzo numerico (per i bot): la pagina mostra comunque "[valuta] [prezzo]"
    form = _site_form()
    form["offer_0_price"] = ""
    authed_client.post("/dashboard/sites/new", data=form)
    html = client.get("/", base_url="http://mioristorante.example.test").get_data(as_text=True)
    assert "12 €" in html


def test_public_page_has_dynamic_navbar(authed_client, db_session, client):
    authed_client.post("/dashboard/sites/new", data=_site_form())
    html = client.get("/", base_url="http://mioristorante.example.test").get_data(as_text=True)
    assert "<nav" in html and 'class="nav-blur bd sticky top-0' in html
    assert 'href="#offerte"' in html and 'href="#faq"' in html
    assert "Chiama ora" in html  # CTA: telefono presente
    assert "scroll-behavior:smooth" in html


def test_navbar_cta_falls_back_to_email(authed_client, db_session, client):
    authed_client.post("/dashboard/sites/new", data=_site_form(phone=""))
    html = client.get("/", base_url="http://mioristorante.example.test").get_data(as_text=True)
    assert "Chiama ora" not in html and 'href="mailto:' in html and "Scrivici" in html


def test_stats_overview_and_sidebar_visibility(authed_client, db_session):
    # nessun sito: la voce Statistiche Bot non compare e /dashboard/stats reindirizza
    body = authed_client.get("/dashboard/").get_data(as_text=True)
    assert "Statistiche Bot" not in body
    assert authed_client.get("/dashboard/stats").status_code == 302

    authed_client.post("/dashboard/sites/new", data=_site_form())
    body = authed_client.get("/dashboard/").get_data(as_text=True)
    assert "Statistiche Bot" in body and "/dashboard/stats" in body
    r = authed_client.get("/dashboard/stats")
    assert r.status_code == 200
    # sui percorsi stats la voce resta attiva (pill nera persistente)
    assert "bg-base-content text-base-100" in r.get_data(as_text=True)
