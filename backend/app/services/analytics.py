"""Pure aggregation: every chart consumes the same filtered review set."""

from collections import Counter
import re
from typing import Iterable

STOPWORDS = set(
    "the and that this with for from are was were have has not but can all into about they you your their our these those been being paper study article review research это как что для при или над без под его её ее они был была были есть так уже очень данной данной статья работа автор исследование".split()
)


def build_summary(rows: Iterable[dict]):
    rows = list(rows)
    ratings = [r["rating"] for r in rows if r.get("rating") is not None]
    sentiments = Counter(r.get("sentiment") or "unknown" for r in rows)
    timeline = Counter(r["date"].isoformat() for r in rows if r.get("date"))
    publications = Counter((r["publication_id"], r["title"]) for r in rows)
    authors = Counter((r.get("author") or "Не указан", r["source"]) for r in rows)
    tags = Counter(t for r in rows for t in r.get("tags", []))
    keywords = Counter(
        word
        for r in rows
        for word in re.findall(r"[a-zа-яё]{3,}", r["text"].casefold())
        if word not in STOPWORDS
    )
    sources = Counter(r["source"] for r in rows)
    return {
        "total_reviews": len(rows),
        "rated_reviews": len(ratings),
        "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        "sentiment_distribution": [
            {"name": k, "value": v} for k, v in sorted(sentiments.items())
        ],
        "top_publications": [
            {"id": i, "title": t, "count": n}
            for (i, t), n in publications.most_common(10)
        ],
        "top_authors": [
            {"name": a, "source": s, "count": n}
            for (a, s), n in authors.most_common(10)
        ],
        "timeline": [{"date": d, "count": n} for d, n in sorted(timeline.items())],
        "top_tags": [{"name": k, "count": v} for k, v in tags.most_common(20)],
        "keywords": [{"name": k, "count": v} for k, v in keywords.most_common(35)],
        "sources": [{"name": k, "count": v} for k, v in sources.items()],
    }
