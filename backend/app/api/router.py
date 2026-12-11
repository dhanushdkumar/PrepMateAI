"""Root API router aggregating all feature route modules."""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.chat import router as chat_router
from app.api.routes.health import router as health_router
from app.api.routes.learning import router as learning_router
from app.api.routes.memory import router as memory_router
from app.api.routes.planning import router as planning_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(health_router)
api_router.include_router(chat_router)
api_router.include_router(planning_router)
api_router.include_router(memory_router)
api_router.include_router(learning_router)
