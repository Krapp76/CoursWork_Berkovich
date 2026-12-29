from functools import lru_cache
import re
import logging

logger = logging.getLogger(__name__)
from app.core.config import settings

POSITIVE = {
    "excellent",
    "good",
    "great",
    "important",
    "novel",
    "useful",
    "strong",
    "хороший",
    "отличный",
    "важный",
    "полезный",
    "интересный",
    "убедительный",
    "качественный",
    "достоверный",
    "значимый",
}
NEGATIVE = {
    "bad",
    "poor",
    "weak",
    "wrong",
    "flawed",
    "unclear",
    "limited",
    "плохой",
    "слабый",
    "ошибка",
    "неверный",
    "непонятный",
    "сомнительный",
    "недостаточный",
    "неубедительный",
}


@lru_cache(maxsize=1)
def _pipeline():
    from transformers import pipeline

    return pipeline("sentiment-analysis", model=settings.sentiment_model)


def analyze_sentiment_with_method(text: str) -> tuple[str, float, str]:
    """Return label, method-specific score and actual version for auditability."""
    provider = settings.sentiment_provider
    if provider == "context_lexicon":
        from app.services.sentiment_rules import context_lexicon

        return (*context_lexicon(text), "context_lexicon:v2")
    if provider == "tfidf":
        from app.services.sentiment_ml import analyze_ml

        return (*analyze_ml(text), "tfidf:v1")
    if provider == "transformers":
        try:
            result = _pipeline()(text, truncation=True, max_length=512)[0]
            label = str(result["label"]).lower()
            score = float(result["score"])
            if "1" in label or "2" in label or "negative" in label:
                return "negative", score, "transformers:" + settings.sentiment_model[:150]
            if "4" in label or "5" in label or "positive" in label:
                return "positive", score, "transformers:" + settings.sentiment_model[:150]
            return "neutral", score, "transformers:" + settings.sentiment_model[:150]
        except Exception:
            logger.exception("Transformers unavailable, using context lexicon fallback")
            from app.services.sentiment_rules import context_lexicon

            return (*context_lexicon(text), "context_lexicon:v2")
    return (*analyze_lexicon(text), "lexicon:v2")


def analyze_sentiment(text: str) -> tuple[str, float]:
    label, score, _method = analyze_sentiment_with_method(text)
    return label, score


def analyze_lexicon(text: str) -> tuple[str, float]:
    words = set(re.findall(r"[a-zа-яё]+", text.casefold()))
    pos, neg = len(words & POSITIVE), len(words & NEGATIVE)
    if pos == neg:
        return "neutral", 0.0
    return ("positive" if pos > neg else "negative", abs(pos - neg) / (pos + neg))
