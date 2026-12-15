"""User administration. Every route requires the admin role.

Before this, these routes had no authentication at all: anyone could list every
user's email, delete accounts, or PUT {"roles": ["organizer"]} on themselves.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import db
from deps import ADMIN, VALID_ROLES, parse_object_id, require_role
from models.helpers import user_helper
from schemas.user import UserOut

router = APIRouter(dependencies=[Depends(require_role(ADMIN))])


class UserUpdate(BaseModel):
    # Explicit allowlist of editable fields. Anything else in the body is ignored,
    # which prevents mass assignment of roles, email or password hashes.
    name: str = Field(min_length=1, max_length=100)


class RolesUpdate(BaseModel):
    roles: List[str] = Field(min_length=1)


@router.get("/", response_model=list[UserOut])
async def get_all_users():
    return [user_helper(u) async for u in db.users.find()]


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: str):
    user = await db.users.find_one({"_id": parse_object_id(user_id, "User")})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_helper(user)


@router.put("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, update: UserUpdate):
    oid = parse_object_id(user_id, "User")
    result = await db.users.update_one({"_id": oid}, {"$set": {"name": update.name}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return user_helper(await db.users.find_one({"_id": oid}))


@router.put("/{user_id}/roles", response_model=UserOut)
async def set_user_roles(user_id: str, update: RolesUpdate):
    invalid = set(update.roles) - VALID_ROLES
    if invalid:
        raise HTTPException(status_code=422, detail=f"Unknown roles: {sorted(invalid)}")
    oid = parse_object_id(user_id, "User")
    roles = sorted(set(update.roles))
    result = await db.users.update_one({"_id": oid}, {"$set": {"roles": roles}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return user_helper(await db.users.find_one({"_id": oid}))


@router.delete("/{user_id}")
async def delete_user(user_id: str):
    oid = parse_object_id(user_id, "User")
    result = await db.users.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    await db.registrations.delete_many({"user_id": user_id})
    return {"message": "User deleted successfully"}
