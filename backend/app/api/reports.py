from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["reports"])


@router.get("/reports/metrics")
def metrics() -> s.Metrics:
    return data.METRICS
