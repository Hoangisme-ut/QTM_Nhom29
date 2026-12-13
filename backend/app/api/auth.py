from fastapi import APIRouter

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["auth"])


@router.post("/auth/login")
def login(credentials: s.Login) -> s.Token:
    return data.TOKEN
