import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SENTIMENT_PROVIDER"] = "lexicon"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base, get_db
from app.main import app
from app.services import cache
from app.services import discussions
from app.api import analytics, publications, reviews


@pytest.fixture
def client_db(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False)

    def dependency():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = dependency
    for module in (cache, analytics, publications):
        if hasattr(module, "cache_get"):
            monkeypatch.setattr(module, "cache_get", lambda *a: None)
        if hasattr(module, "cache_set"):
            monkeypatch.setattr(module, "cache_set", lambda *a: None)
    monkeypatch.setattr(analytics, "analytics_revision", lambda: None)
    monkeypatch.setattr(reviews, "invalidate_analytics", lambda: None)
    monkeypatch.setattr(discussions, "invalidate_analytics", lambda: None)
    with TestClient(app) as client:
        yield client, session_factory
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
