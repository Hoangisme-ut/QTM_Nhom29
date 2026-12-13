from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.main import api_router
from app.core.db import engine
from app.websocket.events import router as websocket_router

app = FastAPI(title="RansomShield Lab", version="0.1.0")
app.include_router(api_router)
app.include_router(websocket_router)


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "PostgreSQL unavailable") from exc
    return {"status": "ok"}
