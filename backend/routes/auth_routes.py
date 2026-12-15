from fastapi import APIRouter, HTTPException, Depends
from database import db
from deps import PARTICIPANT, get_current_user
from schemas.user import UserCreate
from pydantic import BaseModel, EmailStr
from auth import hash_password, verify_password, create_access_token

router = APIRouter()

# -------------------
# Login schema (signin)
# -------------------
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# -------------------
# Signup
# -------------------
@router.post("/signup", response_model=dict)
async def signup(user: UserCreate):
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_dict = {
        "name": user.name,
        "email": user.email,
        "password": hash_password(user.password),
        "roles": [PARTICIPANT],  # never taken from the request
    }
    res = await db.users.insert_one(user_dict)

    user_info = {
        "id": str(res.inserted_id),
        "name": user.name,
        "email": user.email,
        "roles": user_dict["roles"],
    }

    token = create_access_token({"sub": str(res.inserted_id)})
    return {"user": user_info, "access_token": token, "token_type": "bearer"}


# -------------------
# Signin
# -------------------
@router.post("/signin", response_model=dict)
async def signin(user: UserLogin):
    db_user = await db.users.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_info = {
        "id": str(db_user["_id"]),
        "name": db_user["name"],
        "email": db_user["email"],
        "roles": db_user.get("roles", ["participant"])
    }

    token = create_access_token({"sub": str(db_user["_id"])})

    return {"user": user_info, "access_token": token, "token_type": "bearer"}


# -------------------
# Current user
# -------------------
@router.get("/me", response_model=dict)
async def me(user: dict = Depends(get_current_user)):
    return user
