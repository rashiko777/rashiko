"""places and place_names: GeoNames cities for birth-place search (public reference data)

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "places",
        sa.Column("geonames_id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.Column("population", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_places_country_code", "places", ["country_code"])
    op.create_table(
        "place_names",
        sa.Column(
            "place_id",
            sa.Integer(),
            sa.ForeignKey("places.geonames_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("name_norm", sa.Text(), primary_key=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
    )
    op.create_index(
        "ix_place_names_prefix",
        "place_names",
        ["name_norm"],
        postgresql_ops={"name_norm": "text_pattern_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_place_names_prefix", table_name="place_names")
    op.drop_table("place_names")
    op.drop_index("ix_places_country_code", table_name="places")
    op.drop_table("places")
