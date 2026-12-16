"""Site: colonne logo (base64) + logo_mime.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-16
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("sites", sa.Column("logo", sa.Text(), nullable=True))
    op.add_column("sites", sa.Column("logo_mime", sa.String(40), nullable=True))


def downgrade() -> None:
    op.drop_column("sites", "logo_mime")
    op.drop_column("sites", "logo")
