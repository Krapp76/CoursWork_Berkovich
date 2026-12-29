from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
import httpx
import re
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Publication, User
from app.schemas import PublicationIn, PublicationOut
from app.services.openalex import search_openalex, get_work, normalize_doi
from app.services.cache import cache_get, cache_set

router = APIRouter(prefix="/publications", tags=["Публикации"])


@router.get("", response_model=list[PublicationOut])
def list_publications(
    q: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    year: int | None = None,
    author: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Publication)
    if q:
        query = query.filter(
            or_(Publication.title.ilike(f"%{q}%"), Publication.doi.ilike(f"%{q}%"))
        )
    if year:
        query = query.filter(Publication.publication_year == year)
    if author:
        from sqlalchemy import cast, String

        query = query.filter(cast(Publication.authors, String).ilike(f"%{author}%"))
    return (
        query.order_by(Publication.created_at.desc()).offset(offset).limit(limit).all()
    )


@router.get("/search/openalex")
async def search_external(
    q: str = Query(min_length=2, max_length=500),
    limit: int = Query(10, ge=1, le=25),
    user: User = Depends(get_current_user),
):
    key = f"openalex:search:{q.lower()}:{limit}"
    cached = cache_get(key)
    if cached is not None:
        return {"items": cached, "cached": True}
    try:
        items = await search_openalex(q, limit)
        cache_set(key, items, 600)
        return {"items": items, "cached": False}
    except httpx.HTTPError as exc:
        raise upstream_error(exc)


def upstream_error(exc):
    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
        return HTTPException(429, "Лимит OpenAlex исчерпан. Повторите запрос позже.")
    return HTTPException(
        502, "OpenAlex временно недоступен. Локальный каталог работает."
    )


async def import_work(identifier: str, db: Session):
    if identifier.startswith("https://openalex.org/"):
        identifier = identifier.rsplit("/", 1)[-1]
    identifier = identifier.strip()
    doi = normalize_doi(identifier)
    lookup = (
        Publication.openalex_id == f"https://openalex.org/{identifier.upper()}"
        if re.fullmatch(r"W\d+", identifier, re.I)
        else Publication.doi == doi
    )
    if not identifier.strip():
        raise HTTPException(422, "Введите DOI или OpenAlex ID")
    existing = db.query(Publication).filter(lookup).first()
    if existing:
        return existing
    key = f"openalex:work:{identifier.lower()}"
    item = cache_get(key)
    if item is None:
        try:
            item = await get_work(identifier)
        except httpx.HTTPError as exc:
            raise upstream_error(exc)
        if not item:
            raise HTTPException(404, "Публикация не найдена")
        cache_set(key, item, 3600)
    conditions = [Publication.openalex_id == item["openalex_id"]]
    if not item["openalex_id"]:
        raise HTTPException(502, "OpenAlex не вернул идентификатор публикации")
    if item["doi"]:
        conditions.append(Publication.doi == item["doi"])
    existing = db.query(Publication).filter(or_(*conditions)).first()
    if existing:
        return existing
    publication = Publication(**item)
    db.add(publication)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(Publication).filter(or_(*conditions)).first()
        if existing:
            return existing
        raise
    db.refresh(publication)
    return publication


@router.post("/import/doi", response_model=PublicationOut)
async def import_doi(
    doi: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return await import_work(doi, db)


@router.post("/import/openalex", response_model=PublicationOut)
async def import_openalex(
    identifier: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await import_work(identifier, db)


@router.post("", response_model=PublicationOut, status_code=201)
def create_publication(
    data: PublicationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data.doi = normalize_doi(data.doi)
    if data.doi and db.query(Publication).filter(Publication.doi == data.doi).first():
        raise HTTPException(409, "Публикация с таким DOI уже существует")
    publication = Publication(**data.model_dump())
    db.add(publication)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Публикация с таким DOI уже существует")
    db.refresh(publication)
    return publication


@router.get("/{publication_id}", response_model=PublicationOut)
def get_publication(publication_id: int, db: Session = Depends(get_db)):
    publication = db.get(Publication, publication_id)
    if not publication:
        raise HTTPException(404, "Публикация не найдена")
    return publication
