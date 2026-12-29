"""Reproduce the 1500-review benchmark with fresh disposable SQLite and Redis."""
from research.local_services import isolated_services

def run():
    from pathlib import Path
    import os, json, statistics, time, hashlib
    from datetime import datetime, timedelta, timezone
    from fastapi.testclient import TestClient
    from redis import Redis
    from sqlalchemy import event
    from app.core.database import SessionLocal, Base, engine
    from app.core.security import hash_password
    from app.models import User, Publication, Review, ExternalReview, Tag
    from app.main import app
    from app.services.cache import analytics_revision
    from app.core.config import settings
    settings.analytics_cache_ttl = 60
    global SQL_COUNT
    SQL_COUNT=0
    @event.listens_for(engine,"before_cursor_execute")
    def count_sql(*args):
        global SQL_COUNT
        SQL_COUNT+=1
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        users=[User(email=f"bench{i}@example.com",full_name=f"Учебный автор {i}",password_hash=hash_password("bench-only-password") if i==0 else "not-a-login",role="moderator" if i==0 else "user") for i in range(20)]
        pubs=[Publication(title=f"[ДЕМО] Публикация {i}",authors=["Учебная запись"],publication_year=2025) for i in range(8)]
        tags=[Tag(name=x) for x in ["метод","данные","результаты","выборка"]]
        db.add_all(users+pubs+tags);db.flush()
        dt=datetime(2026,1,1,tzinfo=timezone.utc)
        kinds=["positive","neutral","negative"]
        texts=["Полезный и интересный метод анализа данных.","В работе приведено описание выборки и метода.","Слабый анализ результатов, заметна ошибка."]
        for i in range(1200):
            db.add(Review(publication_id=pubs[i%8].id,user_id=users[i%20].id,rating=i%5+1,text=texts[i%3],sentiment=kinds[i%3],sentiment_score=.7 if i%3!=1 else .5,status="approved",created_at=dt+timedelta(days=i%30),tags=[tags[i%4]]))
        for i in range(300):
            db.add(ExternalReview(publication_id=pubs[i%8].id,source=["reddit","hackernews"][i%2],external_id=f"synthetic-{i}",author=f"Учебный внешний автор {i%20}",text=texts[i%3],sentiment=kinds[i%3],sentiment_score=.7 if i%3!=1 else .5,created_at=dt+timedelta(days=i%30)))
        db.commit()
    r=Redis.from_url(os.environ["REDIS_URL"],decode_responses=True)
    r.ping()
    assert r.dbsize() == 0
    key=f"analytics:{analytics_revision()}:"+hashlib.sha256(json.dumps(["None","None",None,None,"all"]).encode()).hexdigest()
    raw={"cold":[],"warm":[]}
    sql_counts={"cold":[],"warm":[]}
    with TestClient(app) as client:
        path="/api/analytics/summary"
        reference=client.get(path).json()
        assert reference["total_reviews"]==1500 and reference["rated_reviews"]==1200 and reference["average_rating"]==3.0
        assert r.exists(key)
        for rep in range(5):
            for label in (["cold","warm"] if rep%2==0 else ["warm","cold"]):
                if label=="warm":
                    assert client.get(path).json()==reference
                    assert r.exists(key)
                for i in range(20):
                    if label=="cold":
                        r.delete(key)
                        assert not r.exists(key)
                    else:
                        assert r.exists(key)
                    before=SQL_COUNT
                    start=time.perf_counter_ns()
                    response=client.get(path)
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    raw[label].append(elapsed);sql_counts[label].append(SQL_COUNT-before)
                    assert response.status_code==200 and response.json()==reference
                    assert r.exists(key)
        # Check actual invalidation after moderator rejects an approved review.
        old_revision=analytics_revision()
        auth=client.post("/api/auth/login",data={"username":"bench0@example.com","password":"bench-only-password"})
        assert auth.status_code==200
        token=auth.json()["access_token"]
        resp=client.patch("/api/moderation/reviews/1",json={"status":"rejected"},headers={"Authorization":"Bearer "+token})
        assert resp.status_code==200
        new_revision=analytics_revision()
        after=client.get(path).json()
        assert new_revision!=old_revision and after["total_reviews"]==1499 and after["rated_reviews"]==1199
    def metric(x):
        ordered=sorted(x)
        return dict(n=len(x),median=statistics.median(x),mean=statistics.mean(x),p95=ordered[94],min=min(x),max=max(x))
    result={"redis":r.info("server")["redis_version"],"rows":{"local":1200,"external":300},"results":{k:metric(v) for k,v in raw.items()},"sql_counts":{k:sorted(set(v)) for k,v in sql_counts.items()},"invalidated":{"old":old_revision,"new":new_revision,"before":1500,"after":1499},"raw":raw}
    result["sql_counts_raw"] = sql_counts
    result["sqlite"] = __import__("sqlite3").sqlite_version
    result["analytics_cache_ttl"] = 60
    out=Path(__file__).parent / "results" / "cache_benchmark.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if not k.endswith("raw")},ensure_ascii=False,indent=2))

if __name__ == "__main__":
    with isolated_services():
        run()
