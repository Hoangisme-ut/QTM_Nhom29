from fastapi import APIRouter, Body

from app import sample_data as data
from app import schemas as s

router = APIRouter(tags=["events"])


@router.post("/events")
def receive_event(
    event: s.Event = Body(examples=[data.EVENTS[0].model_dump(mode="json")]),
) -> s.EventReceipt:
    return data.RECEIPT.model_copy(update={"event_id": event.event_id})
