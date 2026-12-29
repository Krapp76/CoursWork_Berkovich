from app.services.analytics import build_summary
from datetime import date


def test_summary_ignores_external_ratings():
    base = {
        "publication_id": 1,
        "title": "Test",
        "date": date(2025, 1, 1),
        "text": "Useful useful method",
        "author": "A",
        "sentiment": "positive",
    }
    rows = [
        dict(base, source="local", rating=5, tags=["method"]),
        dict(base, source="reddit", rating=None),
    ]
    result = build_summary(rows)
    assert result["average_rating"] == 5
    assert result["rated_reviews"] == 1
    assert result["total_reviews"] == 2
    assert result["timeline"] == [{"date": "2025-01-01", "count": 2}]
    assert result["keywords"][0] == {"name": "useful", "count": 4}
    assert build_summary([])["average_rating"] is None
