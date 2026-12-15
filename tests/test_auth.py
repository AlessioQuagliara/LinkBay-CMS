"""Flussi di autenticazione: registrazione con OTP, login 2FA, errori."""


def _register(client, email="new@example.com", password="testpass123"):
    return client.post(
        "/auth/register",
        data={"email": email, "password": password, "confirm_password": password},
    )


def test_register_requires_otp_then_lands_on_dashboard(client, db_session, monkeypatch):
    monkeypatch.setattr("app.auth.otp._generate_code", lambda: "123456")
    r = _register(client)
    assert r.status_code == 302
    assert "/auth/verify" in r.headers["Location"]

    r = client.post("/auth/verify", data={"code": "123456"})
    assert r.status_code == 302
    assert "/dashboard/" in r.headers["Location"]

    from app.models import User

    user = User.query.filter_by(email="new@example.com").one()
    assert user.email_verified is True
    assert user.check_password("testpass123")


def test_register_duplicate_email_shows_error_without_leaking(client):
    _register(client, email="dup@example.com")
    r = _register(client, email="dup@example.com")
    assert "already" in r.get_data(as_text=True).lower() or r.status_code == 200


def test_login_wrong_password_no_session(client, make_user, db_session):
    u = make_user()
    r = client.post("/auth/login", data={"email": u.email, "password": "wrong"})
    assert r.status_code == 200  # torna al form, nessun redirect
    assert client.get("/dashboard/").status_code == 302  # non autenticato


def test_login_full_flow(client, make_user, login):
    u = make_user()
    login(u)
    r = client.get("/dashboard/")
    assert r.status_code == 200
    assert u.email in r.get_data(as_text=True)


def test_otp_max_attempts_blocks_code(client, make_user, db_session, monkeypatch):
    monkeypatch.setattr("app.auth.otp._generate_code", lambda: "123456")
    u = make_user()
    client.post("/auth/login", data={"email": u.email, "password": "testpass123"})
    for _ in range(5):
        client.post("/auth/verify", data={"code": "000000"})
    r = client.post("/auth/verify", data={"code": "123456"})
    assert "Too many" in r.get_data(as_text=True) or client.get("/dashboard/").status_code == 302


def test_logout(client, make_user, login):
    login(make_user())
    assert client.get("/dashboard/").status_code == 200
    client.get("/auth/logout")
    assert client.get("/dashboard/").status_code == 302
