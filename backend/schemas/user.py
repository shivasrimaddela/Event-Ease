from typing import List

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    # No roles field: every new account is a participant. Organizer and admin
    # roles are granted by an admin (PUT /users/{id}/roles or scripts/set_roles.py).
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)  # bcrypt uses only 72 bytes


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    roles: List[str]
