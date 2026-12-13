from fastapi import APIRouter, Body, HTTPException

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["recovery"])


@router.post("/recovery/restore")
def restore(
    request: s.BackupRef = Body(examples=[{"backup_id": data.RESTORED.backup_id}]),
) -> s.BackupResult:
    if request.backup_id != data.RESTORED.backup_id:
        raise HTTPException(404, "Unknown sample backup")
    return data.RESTORED
