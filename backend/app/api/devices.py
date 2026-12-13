from fastapi import APIRouter, HTTPException

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["devices"])


def require_device(device_id: str) -> None:
    if not any(device.device_id == device_id for device in data.DEVICES):
        raise HTTPException(404, "Unknown sample device")


@router.get("/devices")
def list_devices() -> list[s.Device]:
    return data.DEVICES


@router.post("/devices/{id}/isolate")
def isolate(id: str) -> s.DeviceState:
    require_device(id)
    return data.ISOLATED.model_copy(update={"device_id": id})


@router.post("/devices/{id}/release")
def release(id: str) -> s.DeviceState:
    require_device(id)
    return data.RELEASED.model_copy(update={"device_id": id})
