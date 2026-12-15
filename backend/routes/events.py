from typing import List

from fastapi import APIRouter, Depends, HTTPException

from database import db
from deps import ADMIN, ORGANIZER, parse_object_id, require_role
from models.helpers import event_helper
from schemas.event import EventCreate, EventOut

router = APIRouter()


async def get_owned_event(event_id: str, user: dict) -> dict:
    """Load an event the user may manage: its creator, or any admin."""
    event = await db.events.find_one({"_id": parse_object_id(event_id, "Event")})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.get("created_by") != user["id"] and ADMIN not in user["roles"]:
        raise HTTPException(status_code=403, detail="You can only manage events you created")
    return event


# -------------------
# Create Event (Organizer)
# -------------------
@router.post("/", response_model=EventOut)
async def create_event(event: EventCreate, user: dict = Depends(require_role(ORGANIZER))):
    doc = {**event.model_dump(), "created_by": user["id"]}
    result = await db.events.insert_one(doc)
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
# Events created by the current organizer
# (declared before /{event_id} so "mine" isn't parsed as an id)
# -------------------
@router.get("/mine", response_model=list[EventOut])
async def my_events(user: dict = Depends(require_role(ORGANIZER))):
    return [event_helper(e) async for e in db.events.find({"created_by": user["id"]})]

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
# Get participants of an event (Owner or admin)
# -------------------
@router.get("/{event_id}/participants", response_model=List[dict])
async def get_event_participants(event_id: str, user: dict = Depends(require_role(ORGANIZER))):
    await get_owned_event(event_id, user)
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
# Edit Event (Owner or admin)
# -------------------
@router.put("/{event_id}", response_model=EventOut)
async def edit_event(event_id: str, updated_event: EventCreate, user: dict = Depends(require_role(ORGANIZER))):
    event = await get_owned_event(event_id, user)
    await db.events.update_one({"_id": event["_id"]}, {"$set": updated_event.model_dump()})
    return event_helper(await db.events.find_one({"_id": event["_id"]}))

# -------------------
# Delete Event (Owner or admin)
# -------------------
@router.delete("/{event_id}")
async def delete_event(event_id: str, user: dict = Depends(require_role(ORGANIZER))):
    event = await get_owned_event(event_id, user)
    await db.events.delete_one({"_id": event["_id"]})
    await db.registrations.delete_many({"event_id": event_id})
    return {"detail": "Event deleted successfully"}
