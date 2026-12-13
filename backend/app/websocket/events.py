import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.sample_data import EVENTS

router = APIRouter()


@router.websocket("/ws/events")
async def stream_events(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        for index, event in enumerate(EVENTS):
            if index:
                await asyncio.sleep(1)
            await websocket.send_json(event.model_dump(mode="json"))
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
    except WebSocketDisconnect:
        return
