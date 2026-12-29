"""OpenAlex metadata client; only trusted server endpoints are requested."""

import re
from urllib.parse import quote

import httpx
from app.core.config import settings

BASE = "https://api.openalex.org"


def normalize_doi(value: str | None) -> str | None:
    if not value:
        return None
    return (
        re.sub(
            r"^(https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(), flags=re.I
        ).lower()
        or None
    )


def reconstruct_abstract(inverted: dict | None) -> str | None:
    if not inverted:
        return None
    words = {
        position: word for word, positions in inverted.items() for position in positions
    }
    return " ".join(words[i] for i in sorted(words))


def _headers():
    return (
        {"Authorization": f"Bearer {settings.openalex_api_key}"}
        if settings.openalex_api_key
        else {}
    )


async def search_openalex(query: str, limit: int = 10) -> list[dict]:
    async with httpx.AsyncClient(timeout=15, headers=_headers()) as client:
        response = await client.get(
            f"{BASE}/works",
            params={"search": query, "per_page": min(max(limit, 1), 25)},
        )
        response.raise_for_status()
        return [normalize_work(item) for item in response.json().get("results", [])]


async def get_work(identifier: str) -> dict | None:
    if re.fullmatch(r"W\d+", identifier, flags=re.I):
        path = identifier.upper()
    else:
        doi = normalize_doi(identifier)
        if not doi or not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            return None
        path = "https://doi.org/" + quote(doi, safe="/")
    async with httpx.AsyncClient(timeout=15, headers=_headers()) as client:
        response = await client.get(f"{BASE}/works/{path}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return normalize_work(response.json())


get_work_by_doi = get_work


def normalize_work(item: dict) -> dict:
    location = item.get("primary_location") or {}
    return {
        "doi": normalize_doi(item.get("doi")),
        "openalex_id": item.get("id"),
        "title": (item.get("title") or "Без названия")[:1000],
        "authors": [
            a["author"]["display_name"]
            for a in (item.get("authorships") or [])
            if (a.get("author") or {}).get("display_name")
        ],
        "abstract": reconstruct_abstract(item.get("abstract_inverted_index")),
        "publication_year": item.get("publication_year"),
        "journal": ((location.get("source") or {}).get("display_name") or "")[:500]
        or None,
        "url": (location.get("landing_page_url") or item.get("doi") or "")[:1000]
        or None,
    }
