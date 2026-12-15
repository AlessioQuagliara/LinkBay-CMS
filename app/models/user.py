from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(db.Model, UserMixin):
    """Un utente della dashboard che crea e gestisce i propri siti (vedi
    app/models/site.py). L'accesso è email + password + OTP via email."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Diventa True dopo che l'utente ha inserito il codice OTP ricevuto via
    # email in fase di registrazione. Il login richiede comunque un OTP ogni
    # volta (2FA email), a prescindere da questo flag.
    email_verified = db.Column(db.Boolean, nullable=False, default=False)

    # Non è RBAC: un solo flag per distinguere il team (accesso a Flask-Admin).
    # Si imposta con `flask make-admin <email>`.
    is_admin = db.Column(db.Boolean, nullable=False, default=False)

    # Lingua preferita ("en" | "it"), modificabile da Settings. Vedi
    # app/i18n.py::get_locale per come viene scelta a ogni richiesta.
    locale = db.Column(db.String(5), nullable=False, default="en")

    sites = db.relationship(
        "Site", back_populates="user", cascade="all, delete-orphan", lazy="selectin"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"
