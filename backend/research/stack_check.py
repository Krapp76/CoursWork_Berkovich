"""Test actual PostgreSQL migrations, Redis and an ARQ worker; upstream responses are mocked."""
import asyncio
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from research.local_services import isolated_services


def check():
    from arq.connections import create_pool, RedisSettings
    from arq.worker import Worker
    from fastapi.testclient import TestClient
    from redis import Redis
    from sqlalchemy import text
    from app.core.config import settings
    from app.core.database import SessionLocal, engine
    from app.main import app
    from app.models import User, Publication, ExternalReview
    from app.workers.collector import collect_discussions
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    metadata = dict(openalex_id="https://openalex.org/W987654321", doi="10.9999/isolated-test",
                    title="Synthetic Research for Stack Verification", authors=["Test"],
                    abstract="Synthetic metadata", publication_year=2025)
    barrier = threading.Barrier(2)
    async def work(_):
        await asyncio.to_thread(barrier.wait, 10)
        return metadata
    with TestClient(app) as client:
        assert client.post("/api/auth/register", json={"email":"test@example.com",
            "password":"test-password-123","full_name":"Stack Test"}).status_code in (200, 201)
        with SessionLocal() as db:
            db.query(User).filter_by(email="test@example.com").one().role="moderator"
            db.commit()
        auth = client.post("/api/auth/login", data={"username":"test@example.com","password":"test-password-123"})
        assert auth.status_code == 200, auth.text
        headers = {"Authorization":"Bearer "+auth.json()["access_token"]}
        def import_once(_):
            with TestClient(app) as c:
                resp=c.post("/api/publications/import/doi", params={"doi":metadata["doi"]},headers=headers)
                assert resp.status_code==200, resp.text
                return resp.json()["id"]
        with patch("app.api.publications.get_work", side_effect=work):
            with ThreadPoolExecutor(max_workers=2) as executor:
                ids=list(executor.map(import_once,range(2)))
        assert ids[0]==ids[1]
        with SessionLocal() as db:
            assert db.query(Publication).count()==1
        pub=ids[0]
        resp=client.post("/api/reviews",headers=headers,json={"publication_id":pub,
            "text":"Метод не полезный.","rating":2,"tags":[]})
        assert resp.status_code in (200, 201), resp.text
        review=resp.json()
        assert review["sentiment"]=="negative", review
        assert review["sentiment_method"]=="context_lexicon:v2"
        before=client.get("/api/analytics/summary").json()
        assert before["total_reviews"]==0
        resp=client.patch(f"/api/moderation/reviews/{review['id']}",headers=headers,json={"status":"approved"})
        assert resp.status_code==200, resp.text
        after=client.get("/api/analytics/summary").json()
        assert after["total_reviews"]==1, after
        assert client.get("/api/analytics/summary").json()==after
    fake=[dict(external_id="synthetic-comment",author="Synthetic external author",
              text="The study is useful and robust.",url="https://example.com/synthetic",
              created_at=datetime.now(timezone.utc))]
    async def run_worker():
        pool=await create_pool(RedisSettings.from_dsn(settings.redis_url))
        try:
            job=await pool.enqueue_job("collect_discussions")
            worker=Worker(functions=[collect_discussions],redis_pool=pool,burst=True,
                          handle_signals=False,poll_delay=.1)
            await worker.async_run()
            assert worker.jobs_complete==1 and worker.jobs_failed==0
            assert await job.result(timeout=3) is None
            await worker.close()
        finally:
            await pool.aclose()
    with patch("app.services.discussions.collect_hn",return_value=fake):
        asyncio.run(run_worker())
        asyncio.run(run_worker())
    with SessionLocal() as db:
        assert db.query(ExternalReview).count()==1
        assert db.get(Publication,pub).collected_at is not None
        assert db.query(ExternalReview).one().sentiment_method=="context_lexicon:v2"
        pg=db.execute(text("SHOW server_version")).scalar()
        migration=db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    redis=Redis.from_url(settings.redis_url)
    result={"postgresql":pg,"redis":redis.info("server")["redis_version"],"migration":migration,
            "concurrent_import_ids":ids,"publication_count":1,"review_sentiment":review["sentiment"],
            "review_method":review["sentiment_method"],"analytics_before_approval":before["total_reviews"],
            "analytics_after_approval":after["total_reviews"],"arq_completed_jobs":2,
            "external_reviews_after_duplicate":1,"upstream":"mocked","docker":"not executed"}
    Path("research/results/stack_check.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    engine.dispose()


if __name__=="__main__":
    with isolated_services(postgres=True):
        check()
