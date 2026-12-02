"""Main FastAPI application entry point for RiskIA Platform."""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base
import app.models  # Ensure all SQLAlchemy models are registered in Base.metadata
from app.seeds.seed_data import seed
from app.routers import (
    auth_router, users_router, assets_router, catalogs_router,
    risks_router, assessments_router, treatments_router,
    analytics_router, reports_router, audit_router,
    experiments_router, configs_router, chat_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: Initialize DB tables and seed data on startup."""
    try:
        Base.metadata.create_all(bind=engine)
        seed()
    except Exception as e:
        print(f"Startup notice / DB sync: {str(e)}")
    yield


app = FastAPI(
    title="RiskIA — Plataforma Inteligente de Gestión de Riesgos de Ciberseguridad",
    description="API empresarial para la evaluación, tratamiento y monitoreo de riesgos asistidos por IA.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def audit_and_timing_middleware(request: Request, call_next):
    """Global HTTP middleware: adds response time header and logs requests."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f}s"
    response.headers["X-Platform"] = "RiskIA-Cybersecurity"
    return response


# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Error interno del servidor",
            "detail": str(exc),
            "path": request.url.path
        }
    )


# Healthcheck for Docker Compose
@app.get("/api/health", tags=["Salud"])
def healthcheck():
    """Healthcheck endpoint for container orchestration and reverse proxies."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT
    }


# Include Routers under /api
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(assets_router, prefix="/api")
app.include_router(catalogs_router, prefix="/api")
app.include_router(risks_router, prefix="/api")
app.include_router(assessments_router, prefix="/api")
app.include_router(treatments_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(audit_router, prefix="/api")
app.include_router(experiments_router, prefix="/api")
app.include_router(configs_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
