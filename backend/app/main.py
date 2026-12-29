import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal, init_db
from app.routers import admin, applications, auth, circulars, notifications, profile, scholarships
from app.services.seed import seed_initial_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scholarship-parser")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        init_db()
        db = SessionLocal()
        try:
            counts = seed_initial_data(db)
            logger.info("Database ready. Seed summary: %s", counts)
        finally:
            db.close()
    except Exception as exc:
        logger.warning(
            "Database initialization deferred (%s). Ensure MySQL is running and "
            "backend/.env DATABASE_URL is configured.",
            exc,
        )
    yield


app = FastAPI(
    title="Scholarship Circular Parser & Eligibility API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(circulars.router)
app.include_router(scholarships.router)
app.include_router(applications.router)
app.include_router(notifications.router)
app.include_router(admin.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "groq_configured": bool(settings.GROQ_API_KEY),
        "groq_model": settings.GROQ_MODEL,
        "db_dialect": settings.DATABASE_URL.split(":", 1)[0],
    }
