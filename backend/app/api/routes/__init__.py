"""Version 1 API router aggregation."""

from fastapi import APIRouter

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.reliability import router as reliability_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(reliability_router, tags=["reliability"])
