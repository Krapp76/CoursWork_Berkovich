from typing import Literal
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import require_moderator
from app.models import Publication, ExternalReview, User
from app.services.discussions import collect

router = APIRouter(prefix="/external", tags=["Внешние обсуждения"])


@router.post("/{source}/{publication_id}")
def collect_external(
    source: Literal["hackernews", "reddit"],
    publication_id: int,
    user: User = Depends(require_moderator),
    db: Session = Depends(get_db),
):
    publication = db.get(Publication, publication_id)
    if not publication:
        raise HTTPException(404, "Публикация не найдена")
    try:
        return collect(db, publication, source)
    except ValueError as exc:
        raise HTTPException(503, str(exc))
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            raise HTTPException(429, "Лимит внешнего API исчерпан")
        raise HTTPException(502, "Источник временно недоступен")
    except httpx.HTTPError:
        raise HTTPException(502, "Источник временно недоступен")


@router.get("/{publication_id}")
def list_external(
    publication_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if not db.get(Publication, publication_id):
        raise HTTPException(404, "Публикация не найдена")
    rows = (
        db.query(ExternalReview)
        .filter_by(publication_id=publication_id)
        .order_by(ExternalReview.created_at.desc().nullslast())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": x.id,
            "source": x.source,
            "author": x.author,
            "text": x.text,
            "url": x.url,
            "created_at": x.created_at,
            "sentiment": x.sentiment,
            "sentiment_score": x.sentiment_score,
            "sentiment_method": x.sentiment_method,
        }
        for x in rows
    ]
