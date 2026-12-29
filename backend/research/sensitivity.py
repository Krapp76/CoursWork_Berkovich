"""One-factor-at-a-time parameter sensitivity on TRAIN only; not a tuning procedure."""
import json
from pathlib import Path
from sklearn.metrics import accuracy_score, f1_score
from app.services.sentiment_ml import TRAIN_PATH, read_dataset, LABELS
from app.services.sentiment_rules import context_lexicon

def main():
    data = read_dataset(TRAIN_PATH)
    true = [r["label"] for r in data]
    variants = [
        ("reference", {}), ("without_negation", {"window": 0}),
        ("window_1", {"window": 1}), ("window_5", {"window": 5}),
        ("no_contrast_discount", {"contrast": 1.0}),
        ("contrast_025", {"contrast": 0.25}),
        ("equal_intensity", {"boost": 1.0, "diminish": 1.0}),
        ("threshold_05", {"neutral_threshold": 0.5}),
        ("threshold_10", {"neutral_threshold": 1.0}),
    ]
    baseline = [context_lexicon(r["text"])[0] for r in data]
    out = []
    for name, cfg in variants:
        predicted = [context_lexicon(r["text"], **cfg)[0] for r in data]
        out.append({"variant": name, "parameters": cfg, "accuracy": float(accuracy_score(true, predicted)),
                    "macro_f1": float(f1_score(true, predicted, labels=LABELS, average="macro", zero_division=0)),
                    "changed_from_reference": sum(a != b for a,b in zip(predicted, baseline))})
    report = {"dataset": "train (synthetic)", "n": len(data), "purpose": "sensitivity, not independent evaluation", "variants": out}
    path = Path(__file__).parent / "results" / "sensitivity.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
