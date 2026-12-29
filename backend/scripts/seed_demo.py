"""Opt-in synthetic dataset for offline demonstration; never real reviews."""

import os
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User, Publication, Review
from app.services.sentiment import analyze_sentiment_with_method
from app.services.cache import invalidate_analytics


def main():
    password = os.environ.get("DEMO_PASSWORD")
    if not password or len(password) < 8:
        raise SystemExit("Set DEMO_PASSWORD (at least 8 characters)")
    with SessionLocal() as db:
        for email, name, role in [
            ("moderator@example.com", "Демо-модератор", "moderator"),
            ("reader@example.com", "Демо-читатель", "user"),
        ]:
            if not db.query(User).filter_by(email=email).first():
                db.add(
                    User(
                        email=email,
                        full_name=name,
                        role=role,
                        password_hash=hash_password(password),
                    )
                )
        db.commit()
        user = db.query(User).filter_by(email="reader@example.com").one()
        for title, text, rating in [
            (
                "[ДЕМО] Анализ текстовых данных",
                "Интересный и полезный подход к обработке документов.",
                5,
            ),
            (
                "[ДЕМО] Моделирование научных процессов",
                "Описание метода содержит слабый и недостаточный анализ.",
                2,
            ),
            (
                "[ДЕМО] Системы обработки информации",
                "Рассмотрены этапы эксперимента и параметры выборки.",
                3,
            ),
        ]:
            publication = db.query(Publication).filter_by(title=title).first()
            if publication:
                continue
            publication = Publication(
                title=title,
                authors=["Учебный пример"],
                abstract="Искусственная публикация для демонстрации интерфейса. Не является научной статьёй.",
                publication_year=2025,
            )
            db.add(publication)
            db.flush()
            label, score, method = analyze_sentiment_with_method(text)
            db.add(
                Review(
                    publication_id=publication.id,
                    user_id=user.id,
                    text=text,
                    rating=rating,
                    sentiment=label,
                    sentiment_score=score,
                    sentiment_method=method,
                    status="approved",
                )
            )
        db.commit()
        invalidate_analytics()
    print(
        "Учебные данные созданы. Демо-аккаунты: reader@example.com, moderator@example.com."
    )


if __name__ == "__main__":
    main()
