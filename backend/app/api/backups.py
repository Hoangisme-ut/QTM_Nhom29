from fastapi import APIRouter, Body, HTTPException

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["backups"])


@router.post("/backups")
def create_backup(
    request: s.FileRef = Body(examples=[{"file_id": data.BACKUP.file_id}]),
) -> s.BackupResult:
    if request.file_id != data.BACKUP.file_id:
        raise HTTPException(404, "Unknown sample backup asset")
    return data.BACKUP
