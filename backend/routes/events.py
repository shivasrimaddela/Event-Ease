from typing import List

from fastapi import APIRouter, Depends, HTTPException

from database import db
from deps import ORGANIZER, parse_object_id, require_role
from models.helpers import event_helper
from schemas.event import EventCreate, EventOut

router = APIRouter()

# -------------------
# Create Event (Organizer Only)
# -------------------
@router.post("/", response_model=EventOut)
async def create_event(event: EventCreate, user: dict = Depends(require_role(ORGANIZER))):
    result = await db.events.insert_one(event.dict())
    return event_helper(await db.events.find_one({"_id": result.inserted_id}))

# -------------------
# List all events (Everyone)
# -------------------
@router.get("/", response_model=list[EventOut])
async def list_events():
    events = []
    async for event in db.events.find():
        events.append(event_helper(event))
    return events

# -------------------
# Get single event (Everyone)
# -------------------
@router.get("/{event_id}", response_model=EventOut)
async def get_event(event_id: str):
    oid = parse_object_id(event_id, "Event")
    event = await db.events.find_one({"_id": oid})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event_helper(event)

# -------------------
# Get participants of an event (Organizer Only)
# -------------------
@router.get("/{event_id}/participants", response_model=List[dict])
async def get_event_participants(event_id: str, user: dict = Depends(require_role(ORGANIZER))):
    parse_object_id(event_id, "Event")
    participants = []

    async for registration in db.registrations.find({"event_id": event_id}):
        participant_info = {
            "name": registration.get("name"),
            "email": registration.get("email"),
            "phone": registration.get("phone"),
            "college": registration.get("college")
        }
        participants.append(participant_info)
    
    return participants

# -------------------
# Edit Event (Organizer Only)
# -------------------
@router.put("/{event_id}", response_model=EventOut)
async def edit_event(event_id: str, updated_event: EventCreate, user: dict = Depends(require_role(ORGANIZER))):
    oid = parse_object_id(event_id, "Event")
    event = await db.events.find_one({"_id": oid})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    await db.events.update_one({"_id": oid}, {"$set": updated_event.dict()})
    updated = await db.events.find_one({"_id": oid})
    return event_helper(updated)

# -------------------
# Delete Event (Organizer Only)
# -------------------
@router.delete("/{event_id}")
async def delete_event(event_id: str, user: dict = Depends(require_role(ORGANIZER))):
    oid = parse_object_id(event_id, "Event")
    event = await db.events.find_one({"_id": oid})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    await db.events.delete_one({"_id": oid})
    # Optionally, delete related registrations
    await db.registrations.delete_many({"event_id": event_id})
    
    return {"detail": "Event deleted successfully"}
