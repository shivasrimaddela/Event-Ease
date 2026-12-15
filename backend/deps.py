"""Shared FastAPI dependencies for authentication and authorization.

Every protected route goes through get_current_user, which verifies the JWT
signature and expiry and then loads the user from the database. Roles are read
from the database rather than from the token, so role changes and deleted
accounts take effect immediately instead of when the token expires.
"""
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from config import JWT_ALGORITHM, JWT_SECRET
from database import db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/signin")

ADMIN = "admin"
ORGANIZER = "organizer"
PARTICIPANT = "participant"
VALID_ROLES = {ADMIN, ORGANIZER, PARTICIPANT}


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def parse_object_id(value: str, what: str = "Resource") -> ObjectId:
    """Convert a path parameter to an ObjectId, answering 404 if it is malformed."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail=f"{what} not found")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError:
        raise _unauthorized("Invalid or expired token")

    user_id = payload.get("sub")
    try:
        oid = ObjectId(user_id)
    except (InvalidId, TypeError):
        raise _unauthorized("Invalid token subject")

    user = await db.users.find_one({"_id": oid})
    if not user:
        raise _unauthorized("User no longer exists")

    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "roles": user.get("roles", [PARTICIPANT]),
    }


def require_role(role: str):
    """Dependency factory: allow users with `role`; admins are always allowed."""

    async def checker(user: dict = Depends(get_current_user)) -> dict:
        if role not in user["roles"] and ADMIN not in user["roles"]:
            raise HTTPException(status_code=403, detail=f"Requires the {role} role")
        return user

    return checker
