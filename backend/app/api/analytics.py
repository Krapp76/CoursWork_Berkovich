from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
import hashlib
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload, joinedload
from app.core.database import get_db
from app.core.config import settings
from app.models import Review, ExternalReview, User
from app.services.analytics import build_summary
from app.services.cache import analytics_revision, cache_get, cache_set

router = APIRouter(prefix="/analytics", tags=["Аналитика"])


@router.get("/summary")
def summary(
    date_from: date | None = None,
    date_to: date | None = None,
    author: str | None = Query(None, max_length=200),
    sentiment: Literal["positive", "neutral", "negative", "unknown"] | None = None,
    source: Literal["all", "local", "reddit", "hackernews"] = "all",
    db: Session = Depends(get_db),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Начальная дата позже конечной")
    if date_to == date.max:
        raise HTTPException(422, "Недопустимая конечная дата")
    revision = analytics_revision()
    digest = hashlib.sha256(
        json.dumps([str(date_from), str(date_to), author, sentiment, source]).encode()
    ).hexdigest()
    key = f"analytics:{revision}:{digest}"
    if revision is not None:
        cached = cache_get(key)
        if cached is not None:
            return cached

    def apply_filters(q, model):
        if date_from:
            q = q.filter(
                model.created_at
                >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
            )
        if date_to:
            q = q.filter(
                model.created_at
                < datetime.combine(
                    date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
                )
            )
        if sentiment:
            q = q.filter(
                model.sentiment.is_(None)
                if sentiment == "unknown"
                else model.sentiment == sentiment
            )
        return q

    rows = []
    if source in {"all", "local"}:
        q = (
            db.query(Review)
            .options(
                joinedload(Review.user),
                joinedload(Review.publication),
                selectinload(Review.tags),
            )
            .filter(Review.status == "approved")
        )
        if author:
            q = q.join(User).filter(User.full_name.ilike(f"%{author}%"))
        for r in apply_filters(q, Review).all():
            rows.append(
                dict(
                    publication_id=r.publication_id,
                    title=r.publication.title,
                    author=r.user.full_name,
                    source="local",
                    rating=r.rating,
                    sentiment=r.sentiment,
                    date=r.created_at.date(),
                    text=r.text,
                    tags=[t.name for t in r.tags],
                )
            )
    if source != "local":
        q = db.query(ExternalReview).options(joinedload(ExternalReview.publication))
        if source != "all":
            q = q.filter(ExternalReview.source == source)
        if author:
            q = q.filter(ExternalReview.author.ilike(f"%{author}%"))
        for r in apply_filters(q, ExternalReview).all():
            rows.append(
                dict(
                    publication_id=r.publication_id,
                    title=r.publication.title,
                    author=r.author,
                    source=r.source,
                    rating=None,
                    sentiment=r.sentiment,
                    date=r.created_at.date() if r.created_at else None,
                    text=r.text,
                )
            )
    result = build_summary(rows)
    if revision is not None:
        cache_set(key, result, settings.analytics_cache_ttl)
    return result
