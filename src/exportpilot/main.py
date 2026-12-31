from fastapi import FastAPI

from exportpilot.api.router import main_router
from exportpilot.core.config import settings


app = FastAPI(
    title=settings.app_name,
    description="AI-powered international buyer discovery platform",
    version="1.0.0",
)

app.include_router(main_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }