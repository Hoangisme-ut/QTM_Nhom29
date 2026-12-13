from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["alerts"])


@router.get("/alerts")
def list_alerts() -> list[s.Alert]:
    return data.ALERTS
