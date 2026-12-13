from fastapi import APIRouter

from app.api import (
    alerts,
    auth,
    backups,
    devices,
    events,
    incidents,
    network,
    recovery,
    reports,
    scenarios,
    simulation,
)

api_router = APIRouter(prefix="/api")
for module in (
    auth,
    devices,
    network,
    scenarios,
    simulation,
    events,
    alerts,
    incidents,
    backups,
    recovery,
    reports,
):
    api_router.include_router(module.router)
