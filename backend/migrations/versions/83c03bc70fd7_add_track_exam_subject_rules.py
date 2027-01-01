"""add track exam subject rules

Revision ID: 83c03bc70fd7
Revises: f670ef01677e
"""
from typing import Sequence, Union

from alembic import op


revision: str = "83c03bc70fd7"
down_revision: Union[str, Sequence[str], None] = "f670ef01677e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE academic.track_subjects
        ADD CONSTRAINT uq_track_subjects_id_track UNIQUE (id, track_id);

        CREATE TABLE academic.track_exam_subject_groups (
            id UUID NOT NULL,
            track_id UUID NOT NULL,
            code VARCHAR(50) NOT NULL,
            name_ar VARCHAR(150) NOT NULL,
            name_en VARCHAR(150) NOT NULL,
            selection_count SMALLINT NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT pk_track_exam_subject_groups PRIMARY KEY (id),
            CONSTRAINT fk_exam_groups_track
                FOREIGN KEY (track_id)
                REFERENCES academic.tracks (id) ON DELETE RESTRICT,
            CONSTRAINT uq_exam_groups_track_code UNIQUE (track_id, code),
            CONSTRAINT uq_exam_groups_id_track UNIQUE (id, track_id),
            CONSTRAINT ck_exam_groups_selection_count CHECK (selection_count > 0)
        );

        CREATE TABLE academic.track_exam_subjects (
            id UUID NOT NULL,
            track_id UUID NOT NULL,
            track_subject_id UUID NOT NULL,
            exam_type VARCHAR(20) NOT NULL,
            group_id UUID NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT pk_track_exam_subjects PRIMARY KEY (id),
            CONSTRAINT fk_exam_subject_track_subject
                FOREIGN KEY (track_subject_id, track_id)
                REFERENCES academic.track_subjects (id, track_id)
                ON DELETE RESTRICT,
            CONSTRAINT fk_exam_subject_group
                FOREIGN KEY (group_id, track_id)
                REFERENCES academic.track_exam_subject_groups (id, track_id)
                ON DELETE RESTRICT,
            CONSTRAINT uq_exam_subject_track_subject
                UNIQUE (track_id, track_subject_id),
            CONSTRAINT ck_exam_subject_type
                CHECK (
                    (exam_type = 'required' AND group_id IS NULL)
                    OR
                    (exam_type = 'choice' AND group_id IS NOT NULL)
                )
        );

        GRANT SELECT ON
            academic.track_exam_subject_groups,
            academic.track_exam_subjects
        TO oyoon_app;
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE academic.track_exam_subjects;
        DROP TABLE academic.track_exam_subject_groups;
        ALTER TABLE academic.track_subjects
        DROP CONSTRAINT uq_track_subjects_id_track;
    """)
