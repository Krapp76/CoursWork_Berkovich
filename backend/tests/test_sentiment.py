from app.services.sentiment import analyze_sentiment


def test_positive_russian_text():
    label, score = analyze_sentiment("Это полезный и интересный результат исследования")
    assert label == "positive"
    assert 0 <= score <= 1


def test_neutral_text():
    label, score = analyze_sentiment("Текст содержит описание метода и выборки")
    assert label == "neutral"
