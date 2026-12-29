"""Indexes and collection tracking."""

from alembic import op
import sqlalchemy as sa

revision = "0002_collection_indexes"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("publications", sa.Column("collected_at", sa.DateTime(timezone=True)))
    op.create_index("ix_reviews_status_created", "reviews", ["status", "created_at"])
    op.create_index("ix_reviews_publication_id", "reviews", ["publication_id"])
    op.create_index("ix_reviews_user_id", "reviews", ["user_id"])
    op.create_index(
        "ix_external_reviews_publication_id", "external_reviews", ["publication_id"]
    )
    op.create_check_constraint("ck_reviews_rating", "reviews", "rating BETWEEN 1 AND 5")
    op.drop_constraint("uq_external_source_id", "external_reviews", type_="unique")
    op.create_unique_constraint(
        "uq_external_publication_source_id",
        "external_reviews",
        ["publication_id", "source", "external_id"],
    )


def downgrade():
    op.drop_constraint(
        "uq_external_publication_source_id", "external_reviews", type_="unique"
    )
    # Downgrade requires removing duplicate cross-publication associations first.
    op.create_unique_constraint(
        "uq_external_source_id", "external_reviews", ["source", "external_id"]
    )
    op.drop_constraint("ck_reviews_rating", "reviews", type_="check")
    for table, name in [
        ("reviews", "ix_reviews_status_created"),
        ("reviews", "ix_reviews_publication_id"),
        ("reviews", "ix_reviews_user_id"),
        ("external_reviews", "ix_external_reviews_publication_id"),
    ]:
        op.drop_index(name, table_name=table)
    op.drop_column("publications", "collected_at")
