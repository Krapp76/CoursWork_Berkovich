"""Opt-in low-volume check of public upstream APIs, no persisted user content.
May use the configured OpenAlex key. Does not request Reddit without credentials.
Only prints status and counts, never API keys or returned discussion text.
"""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
import httpx
from app.services.openalex import get_work, search_openalex
from app.services.discussions import collect_hn


async def run():
    result = {}
    try:
        # DOI of a public 2017 machine-learning paper; no personal identifiers.
        item = await get_work("10.48550/arXiv.1706.03762")
        found = await search_openalex("Attention Is All You Need", limit=1)
        result["openalex"] = {"status": "ok", "doi_found": item is not None, "search_count": len(found)}
    except httpx.HTTPStatusError as exc:
        result["openalex"] = {"status": "http_error", "code": exc.response.status_code}
    except httpx.RequestError as exc:
        result["openalex"] = {"status": "network_error", "kind": type(exc).__name__}
    try:
        publication = SimpleNamespace(doi="10.48550/arxiv.1706.03762", title="Attention Is All You Need")
        comments = await asyncio.to_thread(collect_hn, publication)
        result["hackernews"] = {"status": "ok", "normalized_comment_count": len(comments)}
    except httpx.HTTPStatusError as exc:
        result["hackernews"] = {"status": "http_error", "code": exc.response.status_code}
    except httpx.RequestError as exc:
        result["hackernews"] = {"status": "network_error", "kind": type(exc).__name__}
    result["reddit"] = {"status": "not_attempted", "reason": "requires approved API credentials"}
    out = Path(__file__).parent / "results" / "external_smoke.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(run())
