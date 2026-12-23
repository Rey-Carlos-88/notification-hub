from fastapi import FastAPI

from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.notifications import router as notifications_router


app = FastAPI(
    title="Notification Hub API",
    description="Centralized event-driven notification platform",
    version="1.0.0",
)

# Health endpoints
app.include_router(health_router)

# Version 1 API endpoints
app.include_router(
    notifications_router,
    prefix="/v1"
)