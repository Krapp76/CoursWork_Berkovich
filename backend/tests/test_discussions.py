from types import SimpleNamespace
from app.services.discussions import clean_text, matches_publication, reddit_comments


def test_html_and_exact_matching():
    p = SimpleNamespace(title="Study of Stars", doi="10.1000/test")
    assert clean_text("<p>A &amp; B</p><p>Useful!</p>") == "A & B Useful!"
    assert matches_publication(p, "https://doi.org/10.1000/test")
    assert matches_publication(p, "STUDY OF STARS")
    assert not matches_publication(p, "Stars")


def test_reddit_nested_comments():
    items = [
        {
            "kind": "t1",
            "data": {
                "id": "a",
                "body": "Good",
                "replies": {
                    "data": {
                        "children": [
                            {"kind": "t1", "data": {"id": "b", "body": "Reply"}}
                        ]
                    }
                },
            },
        },
        {"kind": "t1", "data": {"id": "c", "body": "[deleted]"}},
    ]
    assert [x["external_id"] for x in reddit_comments(items)] == ["a", "b"]


def test_doi_boundary_and_short_title():
    from types import SimpleNamespace
    from app.services.discussions import matches_publication

    publication = SimpleNamespace(doi="10.1000/abc", title="A detailed scientific study")
    assert matches_publication(publication, "https://doi.org/10.1000/ABC?from=forum")
    assert not matches_publication(publication, "https://doi.org/10.1000/abcd")
    assert matches_publication(publication, "Discussion: A detailed scientific study")
    pub = SimpleNamespace(doi=None, title="Analysis")
    assert not matches_publication(pub, "Analysis of random data")
    assert matches_publication(pub, "Analysis")
