"""messages.created_at microsecond precision

Revision ID: bd6ff37b0783
Revises: a854ce6a94fc
Create Date: 2026-10-14 08:30:42.726788

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = 'bd6ff37b0783'
down_revision: Union[str, Sequence[str], None] = 'a854ce6a94fc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Widen messages.created_at to DATETIME(6) so multiple messages
    posted within the same second can be ordered deterministically.
    """
    op.alter_column(
        'messages',
        'created_at',
        existing_type=mysql.DATETIME(),
        type_=mysql.DATETIME(fsp=6),
        existing_server_default=sa.text('CURRENT_TIMESTAMP'),
        server_default=sa.text('CURRENT_TIMESTAMP(6)'),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'messages',
        'created_at',
        existing_type=mysql.DATETIME(fsp=6),
        type_=mysql.DATETIME(),
        existing_server_default=sa.text('CURRENT_TIMESTAMP(6)'),
        server_default=sa.text('CURRENT_TIMESTAMP'),
        existing_nullable=False,
    )