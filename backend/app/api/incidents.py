from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["incidents"])


@router.get("/incidents")
def list_incidents() -> list[s.Incident]:
    return data.INCIDENTS
