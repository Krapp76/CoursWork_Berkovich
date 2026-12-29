from app.services.openalex import reconstruct_abstract, normalize_work


def test_reconstruct_abstract():
    assert reconstruct_abstract({"world": [1], "hello": [0]}) == "hello world"


def test_normalize_work():
    item = {
        "id": "https://openalex.org/W1",
        "title": "Test",
        "authorships": [{"author": {"display_name": "A. Author"}}],
        "publication_year": 2024,
    }
    result = normalize_work(item)
    assert result["title"] == "Test"
    assert result["authors"] == ["A. Author"]


def test_null_metadata():
    result = normalize_work(
        {
            "id": "https://openalex.org/W1",
            "title": "Test",
            "doi": None,
            "primary_location": None,
        }
    )
    assert result["doi"] is None
    assert result["url"] is None
    assert result["journal"] is None
