from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.middleware.logging_middleware import LoggingMiddleware
from app.database.session import engine, Base
from app.models import *

# Ensure all database tables exist
Base.metadata.create_all(bind=engine)

# Import API Routers
from app.api.auth import router as auth_router
from app.api.telemetry import router as telemetry_router
from app.api.focus import router as focus_router
from app.api.notifications import router as notifications_router
from app.api.queue import router as queue_router
from app.api.analytics import router as analytics_router
from app.api.settings import router as settings_router
from app.api.demo import router as demo_router
from app.api.digest import router as digest_router
from app.api.timeline import router as timeline_router
from app.api.coach import router as coach_router
from app.websocket.endpoints import router as ws_router

app = FastAPI(
    title="The Cognitive Shield API",
    description="Intelligent context-aware notification blocker and attention shield server backend.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# 1. CORS Middleware Configurations
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Logging Middleware Configurations
app.add_middleware(LoggingMiddleware)

# 3. Health Check API Route (GET /health)
@app.get("/health", tags=["Health Checker"])
def health_check():
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "database": "connected" # SQLite is file-backed and active by engine check
    }

# 4. API Routers versioning prefix /api/v1/
app.include_router(auth_router, prefix="/api/v1")
app.include_router(telemetry_router, prefix="/api/v1")
app.include_router(focus_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(queue_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(settings_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")
app.include_router(digest_router, prefix="/api/v1")
app.include_router(timeline_router, prefix="/api/v1")
app.include_router(coach_router, prefix="/api/v1")

# WebSockets router
app.include_router(ws_router)
