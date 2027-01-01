"""normalize track type constraint name

Revision ID: 8ee4494ab5c5
Revises: c7986ff0d5e8
Create Date: 2027-01-01 05:30:19.331327

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ee4494ab5c5'
down_revision: Union[str, Sequence[str], None] = 'c7986ff0d5e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute('ALTER TABLE academic.tracks RENAME CONSTRAINT ck_tracks_ck_tracks_track_type TO ck_tracks_track_type')


def downgrade() -> None:
    """Downgrade schema."""
    op.execute('ALTER TABLE academic.tracks RENAME CONSTRAINT ck_tracks_track_type TO ck_tracks_ck_tracks_track_type')
