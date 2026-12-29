"""One-off comparison: python -m research.compare 'A useful but flawed paper'."""
import argparse

from app.services.sentiment import analyze_lexicon
from app.services.sentiment_ml import analyze_ml
from app.services.sentiment_rules import context_lexicon


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", help="Review text")
    args = parser.parse_args()
    for name, predict in [
        ("lexicon", analyze_lexicon), ("context_lexicon", context_lexicon), ("tfidf", analyze_ml)
    ]:
        label, score = predict(args.text)
        print(f"{name:16s} {label:8s} score={score:.3f}")


if __name__ == "__main__":
    main()
