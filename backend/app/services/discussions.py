"""Collect discussion comments via approved Reddit access and HN search."""

from datetime import datetime, timezone
from html.parser import HTMLParser
import httpx
import re
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.models import ExternalReview
from app.services.sentiment import analyze_sentiment_with_method
from app.services.cache import invalidate_analytics


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in {"p", "br", "div", "li"}:
            self.parts.append(" ")


def clean_text(value):
    parser = PlainText()
    parser.feed(value or "")
    return " ".join("".join(parser.parts).split())[:10000]


def matches_publication(publication, text):
    haystack = " ".join((text or "").casefold().split())
    title = " ".join(publication.title.casefold().split())
    doi = (publication.doi or "").casefold()
    # Do not accept a DOI merely because it is a prefix of a different DOI.
    doi_match = bool(doi and re.search(
        r"(?<![\w.])" + re.escape(doi) + r"(?=$|[\s?#&<>\"',)]|[.!;:](?:\s|$))",
        haystack,
    ))
    title_match = bool(title and (
        title == haystack or (len(title.split()) >= 3 and re.search(
            r"(?<!\w)" + re.escape(title) + r"(?!\w)", haystack
        ))
    ))
    return doi_match or title_match


def as_date(value):
    return datetime.fromtimestamp(value, timezone.utc) if value else None


def collect_hn(publication):
    """Match story by DOI or title, then collect comments in that thread."""
    results = {}
    with httpx.Client(timeout=12) as client:
        for query in dict.fromkeys(filter(None, (publication.doi, publication.title))):
            response = client.get(
                "https://hn.algolia.com/api/v1/search",
                params={"query": query, "tags": "story", "hitsPerPage": 15},
            )
            response.raise_for_status()
            for item in response.json().get("hits", []):
                if matches_publication(
                    publication, f"{item.get('title') or ''} {item.get('url') or ''}"
                ):
                    results[str(item["objectID"])] = item
        comments = []
        for story_id in list(results)[:3]:
            response = client.get(
                "https://hn.algolia.com/api/v1/search",
                params={"tags": f"comment,story_{story_id}", "hitsPerPage": 30},
            )
            response.raise_for_status()
            for item in response.json().get("hits", []):
                if not item.get("objectID"):
                    continue
                comments.append(
                    dict(
                        external_id=str(item["objectID"]),
                        author=item.get("author"),
                        text=clean_text(item.get("comment_text")),
                        url=f"https://news.ycombinator.com/item?id={item['objectID']}",
                        created_at=as_date(item.get("created_at_i")),
                    )
                )
    return comments


def reddit_comments(children):
    for entry in children:
        if entry.get("kind") != "t1":
            continue
        data = entry.get("data") or {}
        body = data.get("body") or ""
        if data.get("id") and body not in {"[deleted]", "[removed]", ""}:
            yield dict(
                external_id=data["id"],
                author=data.get("author"),
                text=body[:10000],
                url="https://www.reddit.com" + (data.get("permalink") or ""),
                created_at=as_date(data.get("created_utc")),
            )
        replies = data.get("replies")
        if isinstance(replies, dict):
            yield from reddit_comments(replies.get("data", {}).get("children", []))


def reddit_configured():
    return bool(settings.reddit_client_id and settings.reddit_client_secret)


def collect_reddit(publication):
    if not reddit_configured():
        raise ValueError("Reddit Data API не настроен")
    headers = {"User-Agent": settings.reddit_user_agent}
    with httpx.Client(timeout=12, headers=headers) as client:
        token = client.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(settings.reddit_client_id, settings.reddit_client_secret),
            data={"grant_type": "client_credentials"},
        )
        token.raise_for_status()
        client.headers["Authorization"] = "Bearer " + token.json()["access_token"]
        matches = {}
        for query in dict.fromkeys(filter(None, (publication.doi, publication.title))):
            response = client.get(
                "https://oauth.reddit.com/search",
                params={"q": query, "sort": "relevance", "limit": 20, "type": "link"},
            )
            response.raise_for_status()
            for entry in response.json().get("data", {}).get("children", []):
                post = entry.get("data") or {}
                if post.get("id") and matches_publication(
                    publication,
                    " ".join(
                        str(post.get(k) or "") for k in ("title", "url", "selftext")
                    ),
                ):
                    matches[post["id"]] = post
        comments = []
        for post_id in list(matches)[:3]:
            response = client.get(
                f"https://oauth.reddit.com/comments/{post_id}",
                params={"limit": 30, "depth": 3, "sort": "top"},
            )
            response.raise_for_status()
            thread = response.json()
            if isinstance(thread, list) and len(thread) > 1:
                comments.extend(
                    reddit_comments(thread[1].get("data", {}).get("children", []))
                )
    return comments[:90]


def save_comments(db, publication, source, comments):
    added = 0
    for comment in comments:
        if not comment["text"].strip():
            continue
        if (
            db.query(ExternalReview)
            .filter_by(
                publication_id=publication.id,
                source=source,
                external_id=comment["external_id"],
            )
            .first()
        ):
            continue
        label, score, method = analyze_sentiment_with_method(comment["text"])
        try:
            # Savepoint isolates concurrent duplicate inserts.
            with db.begin_nested():
                db.add(
                    ExternalReview(
                        publication_id=publication.id,
                        source=source,
                        sentiment=label,
                        sentiment_score=score,
                        sentiment_method=method,
                        **comment,
                    )
                )
                db.flush()
            added += 1
        except IntegrityError:
            continue
    db.commit()
    if added:
        invalidate_analytics()
    return {"source": source, "found": len(comments), "added": added}


def collect(db, publication, source):
    collector = {"hackernews": collect_hn, "reddit": collect_reddit}[source]
    return save_comments(db, publication, source, collector(publication))
