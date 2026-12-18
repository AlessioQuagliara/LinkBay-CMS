"""Headless GEO: sites.mode, external_domain, api_key, allowed_origins.

Le righe esistenti sono tutte standalone e restano tali; a ciascuna viene
generata una api_key (NOT NULL) prima di chiudere la colonna, così gli
endpoint /v1/geo funzionano anche per loro.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18
"""
import secrets
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sites",
        sa.Column("mode", sa.String(20), nullable=False, server_default="standalone"),
    )
    op.add_column("sites", sa.Column("external_domain", sa.String(255), nullable=True))
    # Aggiunta nullable + backfill: ALTER TABLE ... NOT NULL senza default
    # fallirebbe su un tavolo già popolato.
    op.add_column("sites", sa.Column("api_key", sa.String(64), nullable=True))
    op.add_column(
        "sites",
        sa.Column(
            "allowed_origins",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
    )

    # Il backfill richiede un DB reale (SELECT per riga): in modalità offline
    # (--sql) non è eseguibile; lo schema applicato dalla migrazione online è
    # comunque identico e questo è il flusso usato da gunicorn/deploy.
    if not context.is_offline_mode():
        bind = op.get_bind()
        for (site_id,) in bind.execute(sa.text("SELECT id FROM sites ORDER BY id")).fetchall():
            bind.execute(
                sa.text("UPDATE sites SET api_key = :k WHERE id = :i"),
                {"k": secrets.token_urlsafe(32), "i": site_id},
            )
    op.alter_column("sites", "api_key", existing_type=sa.String(64), nullable=False)

    op.create_index("ix_sites_api_key", "sites", ["api_key"], unique=True)
    op.create_index("ix_sites_external_domain", "sites", ["external_domain"])


def downgrade() -> None:
    op.drop_index("ix_sites_external_domain", table_name="sites")
    op.drop_index("ix_sites_api_key", table_name="sites")
    op.drop_column("sites", "allowed_origins")
    op.drop_column("sites", "api_key")
    op.drop_column("sites", "external_domain")
    op.drop_column("sites", "mode")
