from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, publications, reviews, analytics, external

app = FastAPI(
    title="Scientific Reviews API",
    version="1.0.0",
    description="Система сбора и анализа отзывов о научных публикациях",
)
origins = [x.strip() for x in settings.cors_origins.split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router, prefix="/api")
app.include_router(publications.router, prefix="/api")
app.include_router(reviews.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(external.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
