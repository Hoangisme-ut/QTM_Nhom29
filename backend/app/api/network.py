from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["network"])


@router.get("/network/topology")
def topology() -> s.Topology:
    return data.TOPOLOGY
