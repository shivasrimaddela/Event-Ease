from datetime import datetime
from typing import List

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from database import db
from deps import PARTICIPANT, parse_object_id, require_role
from models.helpers import event_helper
from schemas.registration import RegistrationCreate, RegistrationOut

router = APIRouter()


def registration_helper(registration) -> dict:
    return {
        "id": str(registration["_id"]),
        "event_id": str(registration["event_id"]),
        "user_id": registration["user_id"],
        "name": registration["name"],
        "email": registration["email"],
        "college": registration.get("college", ""),
        "phone": registration.get("phone", ""),
        "created_at": registration["created_at"].isoformat(),
    }


# -------------------
# Register for an event
# -------------------
@router.post("/", response_model=RegistrationOut)
async def register_event(
    registration: RegistrationCreate, user: dict = Depends(require_role(PARTICIPANT))
):
    event_oid = parse_object_id(registration.event_id, "Event")
    if not await db.events.find_one({"_id": event_oid}, {"_id": 1}):
        raise HTTPException(status_code=404, detail="Event not found")

    existing = await db.registrations.find_one({
        "user_id": user["id"],
        "event_id": registration.event_id,
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already registered for this event")

    registration_dict = registration.dict()
    # Identity fields come from the authenticated account, never from the request body.
    registration_dict.update({
        "user_id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "created_at": datetime.utcnow(),
    })

    result = await db.registrations.insert_one(registration_dict)
    saved = await db.registrations.find_one({"_id": result.inserted_id})
    return registration_helper(saved)


@router.get("/me", response_model=List[dict])
async def my_registrations(user: dict = Depends(require_role(PARTICIPANT))):
    """Return the user's registrations joined with their events.

    Two queries instead of a $lookup pipeline: fetch the registrations, then
    fetch all their events in one $in query. Registrations whose event id is
    malformed or whose event was deleted are skipped instead of failing the
    whole request.
    """
    registrations = await db.registrations.find({"user_id": user["id"]}).to_list(length=None)

    event_ids = {ObjectId(r["event_id"]) for r in registrations if ObjectId.is_valid(r["event_id"])}
    events = {}
    if event_ids:
        async for event in db.events.find({"_id": {"$in": list(event_ids)}}):
            events[str(event["_id"])] = event_helper(event)

    results = []
    for r in registrations:
        event = events.get(r["event_id"])
        if event is None:
            continue
        results.append({
            "registration_id": str(r["_id"]),
            "event_id": r["event_id"],
            "name": r["name"],
            "email": r["email"],
            "college": r.get("college", ""),
            "phone": r.get("phone", ""),
            "created_at": r["created_at"],
            "event_details": event,
        })
    return results
