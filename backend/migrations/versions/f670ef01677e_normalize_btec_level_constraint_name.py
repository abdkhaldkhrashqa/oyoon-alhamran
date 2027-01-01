"""normalize btec level constraint name

Revision ID: f670ef01677e
Revises: a413400f0cbc
Create Date: 2027-01-01 05:38:56.270580

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f670ef01677e'
down_revision: Union[str, Sequence[str], None] = 'a413400f0cbc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute('ALTER TABLE academic.tracks RENAME CONSTRAINT ck_tracks_ck_tracks_btec_level TO ck_tracks_btec_level')


def downgrade() -> None:
    """Downgrade schema."""
    op.execute('ALTER TABLE academic.tracks RENAME CONSTRAINT ck_tracks_btec_level TO ck_tracks_ck_tracks_btec_level')
