"""Routers package."""
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.assets import router as assets_router
from app.routers.catalogs import router as catalogs_router
from app.routers.risks import router as risks_router
from app.routers.assessments import router as assessments_router
from app.routers.treatments import router as treatments_router
from app.routers.analytics import router as analytics_router
from app.routers.reports import router as reports_router
from app.routers.audit import router as audit_router
from app.routers.experiments import router as experiments_router
from app.routers.configs import router as configs_router
from app.routers.chat import router as chat_router

__all__ = [
    "auth_router", "users_router", "assets_router", "catalogs_router",
    "risks_router", "assessments_router", "treatments_router",
    "analytics_router", "reports_router", "audit_router",
    "experiments_router", "configs_router", "chat_router"
]
