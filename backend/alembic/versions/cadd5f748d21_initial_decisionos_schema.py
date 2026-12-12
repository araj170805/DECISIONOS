"""Compatibility link for the reconstructed 0edcd0956de9 schema.

Revision ID: cadd5f748d21
Revises: 0edcd0956de9
Create Date: 2026-12-11 23:01:55.478362

The missing 0edcd0956de9 revision is reconstructed by the migration with the
same revision ID. This migration is intentionally empty for existing databases
because all tables represented here already belong to that reconstructed schema.
"""
from typing import Sequence, Union

revision: str = "cadd5f748d21"
down_revision: Union[str, None] = "0edcd0956de9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
