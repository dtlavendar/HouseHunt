"""initial schema

Revision ID: 20260509_0001
Revises:
Create Date: 2026-05-09

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects import postgresql


revision: str = "20260509_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    op.create_table(
        "listings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("external_id", sa.Text()),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("listing_type", sa.Text(), nullable=False),
        sa.Column("title", sa.Text()),
        sa.Column("description", sa.Text()),
        sa.Column("address_raw", sa.Text()),
        sa.Column("street", sa.Text()),
        sa.Column("city", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("zip", sa.Text(), nullable=False),
        sa.Column("lat", sa.Numeric(9, 6)),
        sa.Column("lng", sa.Numeric(9, 6)),
        sa.Column("location", Geography(geometry_type="POINT", srid=4326)),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column("bedrooms", sa.SmallInteger()),
        sa.Column("bathrooms", sa.Numeric(3, 1)),
        sa.Column("sqft", sa.Integer()),
        sa.Column("amenities", postgresql.JSONB()),
        sa.Column("photos", postgresql.ARRAY(sa.Text())),
        sa.Column("contact_method", sa.Text()),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("is_moderated", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("listed_at", sa.DateTime(timezone=True)),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("price_score", sa.Numeric(5, 2)),
        sa.Column("price_score_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("external_id", "source", name="uq_listings_external_source"),
    )
    op.create_index("ix_listings_zip", "listings", ["zip"])
    op.create_index("ix_listings_city", "listings", ["city"])
    op.create_index("ix_listings_state", "listings", ["state"])
    op.create_index("ix_listings_listing_type", "listings", ["listing_type"])
    op.create_index("ix_listings_price", "listings", ["price"])
    op.create_index("ix_listings_bedrooms", "listings", ["bedrooms"])
    op.create_index("ix_listings_is_active", "listings", ["is_active"])
    op.create_index("ix_listings_expires_at", "listings", ["expires_at"])
    op.execute("CREATE INDEX ix_listings_location_gist ON listings USING GIST (location)")

    op.create_table(
        "price_comparables",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("zip", sa.Text(), nullable=False),
        sa.Column("listing_type", sa.Text(), nullable=False),
        sa.Column("bedrooms", sa.SmallInteger()),
        sa.Column("median_price", sa.Integer()),
        sa.Column("sample_size", sa.Integer()),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.UniqueConstraint("zip", "listing_type", "bedrooms", name="uq_price_comparables_zip_type_beds"),
    )
    op.create_index("ix_price_comparables_zip", "price_comparables", ["zip"])

    op.create_table(
        "moderation_queue",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("listings.id", ondelete="CASCADE")),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("rejection_reason", sa.Text()),
    )
    op.create_index("ix_moderation_queue_status", "moderation_queue", ["status"])

    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("listings.id", ondelete="CASCADE")),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("ip_hash", sa.Text()),
    )
    op.create_index("ix_reports_listing_id", "reports", ["listing_id"])


def downgrade() -> None:
    op.drop_index("ix_reports_listing_id", table_name="reports")
    op.drop_table("reports")
    op.drop_index("ix_moderation_queue_status", table_name="moderation_queue")
    op.drop_table("moderation_queue")
    op.drop_index("ix_price_comparables_zip", table_name="price_comparables")
    op.drop_table("price_comparables")
    op.execute("DROP INDEX IF EXISTS ix_listings_location_gist")
    op.drop_index("ix_listings_expires_at", table_name="listings")
    op.drop_index("ix_listings_is_active", table_name="listings")
    op.drop_index("ix_listings_bedrooms", table_name="listings")
    op.drop_index("ix_listings_price", table_name="listings")
    op.drop_index("ix_listings_listing_type", table_name="listings")
    op.drop_index("ix_listings_state", table_name="listings")
    op.drop_index("ix_listings_city", table_name="listings")
    op.drop_index("ix_listings_zip", table_name="listings")
    op.drop_table("listings")
