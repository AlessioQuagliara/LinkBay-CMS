from flask_admin.contrib.sqla import ModelView

from app.extensions import AdminAuthMixin


class SecureModelView(AdminAuthMixin, ModelView):
    """Base per le viste Flask-Admin: dentro solo al team (`User.is_admin`)."""


class UserAdminView(SecureModelView):
    # Niente "Create" qui: User.password_hash è NOT NULL e questo form non
    # raccoglie una password, quindi un insert fallirebbe sempre con un
    # integrity error. Gli utenti si creano solo da /auth/register.
    can_create = False
    column_list = ("id", "email", "is_admin", "email_verified", "locale", "created_at")
    form_columns = ("email", "is_admin", "locale")
    column_searchable_list = ("email",)
    column_filters = ("is_admin", "email_verified")
    column_default_sort = ("created_at", True)


class SiteAdminView(SecureModelView):
    """L'editore principale dei dati è la dashboard; qui l'admin può sospendere
    un sito (status="suspended" → 404 pubblico) e vedere lo stato grezzo."""
    can_create = False
    column_list = ("id", "slug", "user", "status", "schema_version", "updated_at", "created_at")
    form_columns = ("slug", "status")
    column_searchable_list = ("slug",)
    column_filters = ("status",)
    column_default_sort = ("updated_at", True)
