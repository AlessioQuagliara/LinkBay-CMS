from app.admin.views import SiteAdminView, UserAdminView
from app.extensions import admin, db
from app.models import Site, User


def init_admin():
    """Registra le viste CRUD di Flask-Admin. Chiamata da create_app().
    Minimo indispensabile per un servizio gratuito self-hosted: utenti e siti."""
    admin.add_view(UserAdminView(User, db, name="Users"))
    admin.add_view(SiteAdminView(Site, db, name="Sites"))
