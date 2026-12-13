from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["scenarios"])


@router.get("/scenarios")
def list_scenarios() -> list[s.Scenario]:
    return data.SCENARIOS
