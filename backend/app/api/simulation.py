from fastapi import APIRouter, Body, HTTPException

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["simulation"])


@router.post("/simulation/start")
def start(
    request: s.StartRun = Body(examples=[{"scenario_id": "SC04", "defense_level": 3}]),
) -> s.RunStarted:
    if not any(item.scenario_id == request.scenario_id for item in data.SCENARIOS):
        raise HTTPException(404, "Unknown sample scenario")
    return data.STARTED.model_copy(update=request.model_dump())


@router.post("/simulation/stop")
def stop(
    request: s.RunRef = Body(examples=[{"simulation_id": data.STOPPED.simulation_id}]),
) -> s.RunStopped:
    if request.simulation_id != data.STOPPED.simulation_id:
        raise HTTPException(404, "Unknown sample run")
    return data.STOPPED


@router.post("/simulation/reset")
def reset() -> s.ResetResult:
    return data.RESET
