"""Preserve classifier provenance; earlier records intentionally remain NULL."""
from alembic import op
import sqlalchemy as sa

revision = "0003_sentiment_method"
down_revision = "0002_collection_indexes"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("reviews", "external_reviews"):
        op.add_column(table, sa.Column("sentiment_method", sa.String(180), nullable=True))


def downgrade():
    for table in ("reviews", "external_reviews"):
        op.drop_column(table, "sentiment_method")
