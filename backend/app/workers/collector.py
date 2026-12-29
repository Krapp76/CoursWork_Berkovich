"""ARQ worker: process a bounded batch, oldest attempt first."""

import asyncio
import logging
from datetime import datetime, timezone
from arq import cron
from arq.connections import RedisSettings
from app.core.config import settings
from app.core.database import SessionLocal
from app.models import Publication
from app.services.discussions import collect, reddit_configured

logger = logging.getLogger(__name__)


def collect_batch():
    if not settings.collection_enabled:
        return
    with SessionLocal() as db:
        ids = [
            row.id
            for row in db.query(Publication.id)
            .filter(~Publication.title.startswith("[ДЕМО]"))
            .order_by(Publication.collected_at.asc().nullsfirst(), Publication.id)
            .limit(max(1, min(settings.collection_batch, 100)))
            .all()
        ]
    for publication_id in ids:
        with SessionLocal() as db:
            publication = db.get(Publication, publication_id)
            if not publication:
                continue
            for source in ["hackernews"] + (["reddit"] if reddit_configured() else []):
                try:
                    result = collect(db, publication, source)
                    logger.info("Publication %s: %s", publication_id, result)
                except Exception:
                    db.rollback()
                    logger.exception(
                        "Collection failed for %s / %s", publication_id, source
                    )
            publication.collected_at = datetime.now(timezone.utc)
            db.commit()


async def collect_discussions(ctx):
    await asyncio.to_thread(collect_batch)


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    cron_jobs = [
        cron(
            collect_discussions,
            minute=set(range(0, 60, settings.collection_interval_minutes)),
            run_at_startup=True,
            timeout=3600,
        )
    ]
    max_jobs = 1
    job_timeout = 3600
