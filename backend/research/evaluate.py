"""Run from backend: python -m research.evaluate [--out research/results]."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import platform
import random
from statistics import median
from time import perf_counter_ns

import numpy as np
import sklearn
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from app.services.sentiment import analyze_lexicon
from app.services.sentiment_ml import LABELS, TRAIN_PATH, predict_with, read_dataset, train_model
from app.services.sentiment_rules import context_lexicon

TEST_PATH = Path(__file__).parent / "data" / "sentiment_test.tsv"
ROUNDS = 10
SEED = 42


def summarize(true, pred):
    report = classification_report(true, pred, labels=LABELS, output_dict=True, zero_division=0)
    return {
        "accuracy": float(accuracy_score(true, pred)),
        "macro_precision": report["macro avg"]["precision"],
        "macro_recall": report["macro avg"]["recall"],
        "macro_f1": report["macro avg"]["f1-score"],
        "per_class": {label: report[label] for label in LABELS},
        "confusion_matrix": confusion_matrix(true, pred, labels=LABELS).tolist(),
        "correct": sum(a == b for a, b in zip(true, pred, strict=True)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    train, test = read_dataset(TRAIN_PATH), read_dataset(TEST_PATH)
    assert not {r["id"] for r in train} & {r["id"] for r in test}
    assert not {r["text"].casefold().strip() for r in train} & {r["text"].casefold().strip() for r in test}
    for rows, expected in ((train, 24), (test, 12)):
        assert Counter((r["language"], r["label"]) for r in rows) == {
            (lang, label): expected for lang in ("ru", "en") for label in LABELS}
    start = perf_counter_ns()
    model = train_model(train)
    fit_ms = (perf_counter_ns() - start) / 1e6
    methods = {
        "lexicon": analyze_lexicon,
        "context_lexicon": context_lexicon,
        "tfidf": lambda text: predict_with(model, text),
    }
    true = [r["label"] for r in test]
    predictions = {name: [fn(r["text"]) for r in test] for name, fn in methods.items()}
    for name in methods:
        assert all(label in LABELS and 0 <= score <= 1 for label, score in predictions[name])
    # Predictions above warm all classifiers. No data IO, fit or score aggregation in the timer.
    rng = random.Random(SEED)
    durations = {name: [] for name in methods}
    timing_rows = []
    for round_number in range(1, ROUNDS + 1):
        order = list(methods)
        rng.shuffle(order)
        permutation = list(range(len(test)))
        rng.shuffle(permutation)
        for name in order:
            fn = methods[name]
            for i in permutation:
                started = perf_counter_ns()
                label, score = fn(test[i]["text"])
                elapsed_us = (perf_counter_ns() - started) / 1000
                assert (label, score) == predictions[name][i]
                durations[name].append(elapsed_us)
                timing_rows.append((round_number, name, test[i]["id"], elapsed_us))
    result = {
        "dataset_kind": "synthetic, AI-authored, scenario labels; not real peer reviews",
        "train_n": len(train), "test_n": len(test), "labels": LABELS,
        "seed": SEED, "rounds": ROUNDS, "fit_ms": fit_ms,
        "feature_count": int(model.named_steps["classifier"].coef_.shape[1]),
        "environment": {"python": platform.python_version(), "scikit_learn": sklearn.__version__,
                        "numpy": np.__version__, "platform": platform.platform()},
        "sha256": {"train": hashlib.sha256(TRAIN_PATH.read_bytes()).hexdigest(),
                   "test": hashlib.sha256(TEST_PATH.read_bytes()).hexdigest()},
        "methods": {},
    }
    for name in methods:
        pred = [label for label, _score in predictions[name]]
        m = summarize(true, pred)
        m["by_language"] = {lang: summarize(
            [true[i] for i, row in enumerate(test) if row["language"] == lang],
            [pred[i] for i, row in enumerate(test) if row["language"] == lang],
        ) for lang in ("ru", "en")}
        times = sorted(durations[name])
        m["timing_us"] = {"n": len(times), "median": median(times),
                          "p95": times[int(np.ceil(0.95 * len(times))) - 1],
                          "mean": sum(times) / len(times), "min": times[0], "max": times[-1]}
        result["methods"][name] = m
    (args.out / "metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    with (args.out / "predictions.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "language", "label", "text"] + [f"{name}_{field}" for name in methods for field in ("label", "score")])
        for i, row in enumerate(test):
            writer.writerow([row[k] for k in ("id", "language", "label", "text")] +
                            [value for name in methods for value in predictions[name][i]])
    with (args.out / "timings.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["round", "method", "id", "latency_us"])
        writer.writerows(timing_rows)
    for name, m in result["methods"].items():
        print(f"{name:16s} accuracy={m['accuracy']:.4f} macro_F1={m['macro_f1']:.4f} "
              f"median={m['timing_us']['median']:.2f} us p95={m['timing_us']['p95']:.2f} us")
    print(f"Model fit: {fit_ms:.1f} ms; {result['feature_count']} features; results: {args.out}")


if __name__ == "__main__":
    main()
