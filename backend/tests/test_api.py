from datetime import datetime, timezone
from app.models import User, Publication
from app.services.discussions import save_comments
from app.api import publications


def login(client, factory, email, role="user"):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": email.split("@")[0],
            "password": "test-password",
        },
    )
    assert response.status_code == 201, response.text
    if role != "user":
        with factory() as db:
            db.query(User).filter_by(email=email).one().role = role
            db.commit()
    response = client.post(
        "/api/auth/login", data={"username": email, "password": "test-password"}
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def publication(client, headers):
    response = client.post(
        "/api/publications",
        json={
            "title": "Test study",
            "doi": "https://doi.org/10.1000/test",
            "authors": ["Scientist"],
            "publication_year": 2025,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["doi"] == "10.1000/test"
    return response.json()["id"]


def test_full_review_lifecycle(client_db):
    client, factory = client_db
    owner = login(client, factory, "reader@example.com")
    other = login(client, factory, "other@example.com")
    moderator = login(client, factory, "moderator@example.com", "moderator")
    pid = publication(client, owner)
    response = client.post(
        "/api/reviews",
        json={
            "publication_id": pid,
            "rating": 5,
            "text": "Это отличный и полезный результат",
            "tags": ["method", "Method", " method "],
        },
        headers=owner,
    )
    assert response.status_code == 201, response.text
    rid = response.json()["id"]
    assert response.json()["tags"] == ["method"]
    assert (
        client.get(
            f"/api/publications/{pid}/reviews", params={"status_filter": "pending"}
        ).json()
        == []
    )
    assert client.get("/api/analytics/summary").json()["total_reviews"] == 0
    assert (
        client.get("/api/reviews/mine", headers=owner).json()[0]["status"] == "pending"
    )
    assert (
        client.patch(
            f"/api/reviews/{rid}", json={"rating": 2}, headers=other
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/moderation/reviews/{rid}", json={"status": "approved"}, headers=owner
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/moderation/reviews/{rid}",
            json={"status": "approved"},
            headers=moderator,
        ).status_code
        == 200
    )
    assert client.get(f"/api/publications/{pid}/reviews").json()[0]["id"] == rid
    result = client.get("/api/analytics/summary").json()
    assert result["total_reviews"] == 1 and result["average_rating"] == 5
    assert (
        result["top_publications"][0]["id"] == pid
        and result["top_authors"][0]["name"] == "reader"
    )
    assert (
        client.get("/api/analytics/summary", params={"sentiment": "negative"}).json()[
            "top_publications"
        ]
        == []
    )
    assert (
        client.get("/api/analytics/summary", params={"author": "nobody"}).json()[
            "timeline"
        ]
        == []
    )
    today = datetime.now(timezone.utc).date().isoformat()
    assert (
        client.get(
            "/api/analytics/summary", params={"date_from": today, "date_to": today}
        ).json()["total_reviews"]
        == 1
    )
    assert (
        client.patch(
            f"/api/reviews/{rid}", json={"rating": None}, headers=owner
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/reviews/{rid}",
            json={"text": "Это слабый и недостаточный результат"},
            headers=owner,
        ).json()["status"]
        == "pending"
    )
    assert client.get("/api/analytics/summary").json()["total_reviews"] == 0
    assert client.delete(f"/api/reviews/{rid}", headers=owner).status_code == 204


def test_external_dedup_and_analytics(client_db):
    client, factory = client_db
    headers = login(client, factory, "reader@example.com")
    pid = publication(client, headers)
    with factory() as db:
        p = db.get(Publication, pid)
        comments = [
            dict(
                external_id="123",
                author="HN_user",
                text="A good useful contribution",
                url="https://news.ycombinator.com/item?id=123",
                created_at=datetime.now(timezone.utc),
            )
        ]
        assert save_comments(db, p, "hackernews", comments)["added"] == 1
        assert save_comments(db, p, "hackernews", comments)["added"] == 0
    data = client.get("/api/analytics/summary", params={"source": "hackernews"}).json()
    assert data["total_reviews"] == 1 and data["average_rating"] is None
    assert data["sentiment_distribution"] == [{"name": "positive", "value": 1}]
    assert client.get(f"/api/external/{pid}").json()[0]["source"] == "hackernews"
    assert (
        client.post(f"/api/external/hackernews/{pid}", headers=headers).status_code
        == 403
    )


def test_openalex_import_by_id(client_db, monkeypatch):
    client, factory = client_db
    headers = login(client, factory, "reader@example.com")

    async def work(_):
        return dict(
            openalex_id="https://openalex.org/W123",
            doi=None,
            title="A test paper",
            authors=[],
            abstract=None,
            publication_year=2025,
            journal=None,
            url=None,
        )

    monkeypatch.setattr(publications, "get_work", work)
    first = client.post(
        "/api/publications/import/openalex",
        params={"identifier": "W123"},
        headers=headers,
    )
    second = client.post(
        "/api/publications/import/openalex",
        params={"identifier": "W123"},
        headers=headers,
    )
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]


def test_validation(client_db):
    client, factory = client_db
    headers = login(client, factory, "reader@example.com")
    pid = publication(client, headers)
    assert (
        client.post(
            "/api/reviews",
            json={"publication_id": pid, "rating": 6, "text": "Invalid score."},
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/analytics/summary",
            params={"date_from": "2026-02-01", "date_to": "2026-01-01"},
        ).status_code
        == 422
    )
    assert client.get("/api/publications", params={"year": 2024}).json() == []
    assert (
        len(
            client.get(
                "/api/publications", params={"year": 2025, "author": "Scientist"}
            ).json()
        )
        == 1
    )


def test_nir_context_review_and_dashboard(client_db, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "sentiment_provider", "context_lexicon")
    client, factory = client_db
    owner = login(client, factory, "nir-reader@example.com")
    moderator = login(client, factory, "nir-moderator@example.com", "moderator")
    pid = publication(client, owner)
    response = client.post(
        "/api/reviews",
        json={"publication_id": pid, "rating": 2, "text": "Результат не убедительный", "tags": []},
        headers=owner,
    )
    assert response.status_code == 201
    assert response.json()["sentiment"] == "negative"
    rid = response.json()["id"]
    assert client.patch(f"/api/moderation/reviews/{rid}", json={"status": "approved"},
                        headers=moderator).status_code == 200
    assert client.get("/api/analytics/summary").json()["sentiment_distribution"] == [
        {"name": "negative", "value": 1}
    ]
    edited = client.patch(f"/api/reviews/{rid}", json={"text": "Очень полезный результат"},
                          headers=owner)
    assert edited.json()["sentiment"] == "positive"
    assert edited.json()["status"] == "pending"
    assert client.get("/api/analytics/summary").json()["total_reviews"] == 0


def test_rating_and_text_boundaries_and_delete_states(client_db, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "sentiment_provider", "context_lexicon")
    client, factory = client_db
    owner = login(client, factory, "boundary@example.com")
    moderator = login(client, factory, "boundary-moderator@example.com", "moderator")
    pid = publication(client, owner)
    payload = {"publication_id": pid, "rating": 1, "text": "a" * 10, "tags": []}
    for rating in (0, 6):
        assert client.post("/api/reviews", json={**payload, "rating": rating}, headers=owner).status_code == 422
    for length in (9, 10001):
        assert client.post("/api/reviews", json={**payload, "text": "a" * length}, headers=owner).status_code == 422
    for status in ("pending", "approved", "rejected"):
        response = client.post("/api/reviews", json={**payload, "rating": 5, "text": "а" * 10000 if status == "pending" else "Метод не полезный"}, headers=owner)
        assert response.status_code == 201
        assert response.json()["sentiment_method"] == "context_lexicon:v2"
        rid = response.json()["id"]
        if status != "pending":
            assert client.patch(f"/api/moderation/reviews/{rid}", json={"status": status}, headers=moderator).status_code == 200
        assert client.delete(f"/api/reviews/{rid}", headers=owner).status_code == 204
