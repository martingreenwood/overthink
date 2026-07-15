from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or get_settings()

    app = FastAPI(
        title=active_settings.app_name,
        version=active_settings.app_version,
        summary="A decision engine for choices that absolutely did not need this much analysis.",
    )

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app": active_settings.app_name,
            "version": active_settings.app_version,
            "environment": active_settings.environment,
        }

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
