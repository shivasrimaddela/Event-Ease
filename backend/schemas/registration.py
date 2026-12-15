from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class RegistrationCreate(BaseModel):
    # name and email are taken from the logged-in account, not from the client.
    event_id: str
    college: Optional[str] = ""
    phone: Optional[str] = ""


class RegistrationOut(RegistrationCreate):
    id: str
    user_id: str
    name: str
    email: EmailStr
    created_at: datetime
