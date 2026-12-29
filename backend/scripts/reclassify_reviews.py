"""Explicit offline operation; dry run by default, stop writers and back up first."""
import argparse
from app.core.database import SessionLocal
from app.models import Review, ExternalReview
from app.services.sentiment import analyze_sentiment_with_method
from app.services.cache import invalidate_analytics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit label, score and version changes")
    args = parser.parse_args()
    scanned = changed = 0
    with SessionLocal() as db:
        for cls in (Review, ExternalReview):
            for row in db.query(cls).yield_per(500):
                scanned += 1
                values = analyze_sentiment_with_method(row.text)
                if (row.sentiment, row.sentiment_score, row.sentiment_method) != values:
                    changed += 1
                    if args.apply:
                        row.sentiment, row.sentiment_score, row.sentiment_method = values
        if args.apply:
            db.commit()
        else:
            db.rollback()
    if args.apply and changed:
        invalidate_analytics()
    print(f"scanned={scanned}, changed={changed}, applied={args.apply}")


if __name__ == "__main__":
    main()
