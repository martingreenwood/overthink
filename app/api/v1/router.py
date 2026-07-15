from fastapi import APIRouter

from app.decisions.router import router as decisions_router
from app.templates.router import router as templates_router

api_router = APIRouter()
api_router.include_router(decisions_router, prefix="/decisions", tags=["decisions"])
api_router.include_router(templates_router, prefix="/templates", tags=["templates"])
