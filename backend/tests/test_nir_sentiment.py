import pytest

from app.core.config import settings
from app.services.sentiment import analyze_lexicon, analyze_sentiment
from app.services.sentiment_ml import LABELS, TRAIN_PATH, analyze_ml, read_dataset
from app.services.sentiment_rules import context_lexicon


@pytest.mark.parametrize("text,label", [
    ("Не убедительный результат", "negative"),
    ("There are no errors", "positive"),
    ("Хороший подход, но результат слабый", "neutral"),
    ("This is not only good but useful", "positive"),
    ("В статье три таблицы", "neutral"),
    ("Ошибки при вычислении", "negative"),
])
def test_context_rules(text, label):
    assert context_lexicon(text)[0] == label


def test_baseline_kept():
    assert analyze_lexicon("не полезный")[0] == "positive"


def test_dispatch_context(monkeypatch):
    monkeypatch.setattr(settings, "sentiment_provider", "context_lexicon")
    assert analyze_sentiment("not convincing")[0] == "negative"


def test_ml_dispatch(monkeypatch):
    monkeypatch.setattr(settings, "sentiment_provider", "tfidf")
    text = "The experimental procedure is unclear."
    label, score = analyze_sentiment(text)
    assert label in LABELS and 0 <= score <= 1
    assert (label, score) == analyze_ml(text)


def test_train_data():
    rows = read_dataset(TRAIN_PATH)
    assert len(rows) == 144
    assert set(r["label"] for r in rows) == set(LABELS)


@pytest.mark.parametrize("text,label", [
    ("Метод не полезный", "negative"),
    ("Результаты полезны", "positive"),
    ("Метод полезный", "positive"),
    ("Плохой и слабый анализ", "negative"),
    ("Это интересный и полезный результат", "positive"),
])
def test_review_feedback_examples(text, label):
    assert context_lexicon(text)[0] == label


def test_normalized_evidence_score():
    assert context_lexicon("В статье три таблицы") == ("neutral", 0.0)
    assert context_lexicon("good bad") == ("neutral", 0.0)
    assert context_lexicon("good useful bad") == ("positive", 1 / 3)
    assert context_lexicon("good good good") == ("positive", 1.0)
    assert analyze_lexicon("good useful bad") == ("positive", 1 / 3)


def test_provider_provenance(monkeypatch):
    from app.services.sentiment import analyze_sentiment_with_method

    monkeypatch.setattr(settings, "sentiment_provider", "context_lexicon")
    assert analyze_sentiment_with_method("not convincing") == ("negative", 1.0, "context_lexicon:v2")
    monkeypatch.setattr(settings, "sentiment_provider", "lexicon")
    assert analyze_sentiment_with_method("good") == ("positive", 1.0, "lexicon:v2")
