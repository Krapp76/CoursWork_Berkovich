from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from app.core.database import get_db
from app.core.security import get_current_user, require_moderator
from app.models import Review, Publication, User, Tag
from app.schemas import ReviewCreate, ReviewUpdate, ModerationIn
from app.services.sentiment import analyze_sentiment_with_method
from app.services.cache import invalidate_analytics

router = APIRouter(tags=["Отзывы"])


def serialize_review(review: Review):
    return {
        "id": review.id,
        "author": review.user.full_name,
        "publication_id": review.publication_id,
        "user_id": review.user_id,
        "rating": review.rating,
        "text": review.text,
        "sentiment": review.sentiment,
        "sentiment_score": review.sentiment_score,
        "sentiment_method": review.sentiment_method,
        "status": review.status,
        "created_at": review.created_at,
        "tags": [tag.name for tag in review.tags],
    }


@router.get("/publications/{publication_id}/reviews")
def list_reviews(
    publication_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if not db.get(Publication, publication_id):
        raise HTTPException(404, "Публикация не найдена")
    rows = (
        db.query(Review)
        .filter(Review.publication_id == publication_id, Review.status == "approved")
        .order_by(Review.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [serialize_review(row) for row in rows]


@router.get("/reviews/mine")
def my_reviews(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [
        serialize_review(x)
        for x in db.query(Review)
        .filter_by(user_id=user.id)
        .order_by(Review.created_at.desc())
        .all()
    ]


def assign_tags(db, review, names):
    review.tags.clear()
    for name in sorted({name.strip().lower()[:80] for name in names if name.strip()}):
        tag = db.query(Tag).filter_by(name=name).first()
        if not tag:
            if db.bind.dialect.name == "postgresql":
                db.execute(
                    insert(Tag)
                    .values(name=name)
                    .on_conflict_do_nothing(index_elements=["name"])
                )
                tag = db.query(Tag).filter_by(name=name).one()
            else:
                tag = Tag(name=name)
                db.add(tag)
                db.flush()
        review.tags.append(tag)


@router.post("/reviews", status_code=201)
def create_review(
    data: ReviewCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Publication, data.publication_id):
        raise HTTPException(404, "Публикация не найдена")
    sentiment, score, method = analyze_sentiment_with_method(data.text)
    review = Review(
        publication_id=data.publication_id,
        user_id=user.id,
        rating=data.rating,
        text=data.text,
        sentiment=sentiment,
        sentiment_score=score,
        sentiment_method=method,
        status="pending",
    )
    assign_tags(db, review, data.tags)
    db.add(review)
    db.commit()
    db.refresh(review)
    invalidate_analytics()
    return serialize_review(review)


@router.patch("/reviews/{review_id}")
def update_review(
    review_id: int,
    data: ReviewUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(404, "Отзыв не найден")
    if review.user_id != user.id:
        raise HTTPException(403, "Можно редактировать только собственный отзыв")
    for key, value in data.model_dump(exclude_unset=True).items():
        if key == "tags":
            assign_tags(db, review, value)
        else:
            setattr(review, key, value)
    if data.text:
        review.sentiment, review.sentiment_score, review.sentiment_method = analyze_sentiment_with_method(review.text)
    review.updated_at = datetime.now(timezone.utc)
    review.status = "pending"
    db.commit()
    db.refresh(review)
    invalidate_analytics()
    return serialize_review(review)


@router.delete("/reviews/{review_id}", status_code=204)
def delete_review(
    review_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(404, "Отзыв не найден")
    if review.user_id != user.id and user.role not in {"moderator", "admin"}:
        raise HTTPException(403, "Можно удалять только собственный отзыв")
    db.delete(review)
    db.commit()
    invalidate_analytics()
    return None


@router.get("/moderation/reviews")
def pending_reviews(
    user: User = Depends(require_moderator), db: Session = Depends(get_db)
):
    rows = (
        db.query(Review)
        .filter(Review.status == "pending")
        .order_by(Review.created_at)
        .all()
    )
    return [serialize_review(row) for row in rows]


@router.patch("/moderation/reviews/{review_id}")
def moderate_review(
    review_id: int,
    data: ModerationIn,
    user: User = Depends(require_moderator),
    db: Session = Depends(get_db),
):
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(404, "Отзыв не найден")
    review.status = data.status
    db.commit()
    db.refresh(review)
    invalidate_analytics()
    return serialize_review(review)
