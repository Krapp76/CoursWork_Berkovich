"""Train a reproducible local TF-IDF + logistic regression model, without pickle."""
import csv
from functools import lru_cache
from pathlib import Path

TRAIN_PATH = Path(__file__).resolve().parents[1] / "data" / "sentiment_train.tsv"
LABELS = ("negative", "neutral", "positive")


def read_dataset(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if not rows or any(
        not row.get("text", "").strip()
        or row.get("label") not in LABELS
        or row.get("language") not in ("ru", "en")
        or not row.get("id")
        for row in rows
    ):
        raise ValueError(f"Invalid dataset: {path}")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate IDs")
    if len({r["text"].casefold().strip() for r in rows}) != len(rows):
        raise ValueError("Duplicate texts")
    return rows


def train_model(rows: list[dict[str, str]]):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    estimator = Pipeline([
        ("features", FeatureUnion([
            ("words", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
        ])),
        ("classifier", LogisticRegression(C=4.0, max_iter=1000, random_state=42)),
    ])
    estimator.fit([r["text"] for r in rows], [r["label"] for r in rows])
    return estimator


@lru_cache(maxsize=1)
def _model():
    return train_model(read_dataset(TRAIN_PATH))


def predict_with(model, text: str) -> tuple[str, float]:
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    return str(model.classes_[index]), float(probabilities[index])


def analyze_ml(text: str) -> tuple[str, float]:
    return predict_with(_model(), text)
