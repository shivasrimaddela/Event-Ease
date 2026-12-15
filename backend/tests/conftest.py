"""Test setup: an in-memory MongoDB (mongomock-motor) and a fixed JWT secret.

The environment and the Motor client are patched *before* the app is imported,
because config.py and database.py read them at import time.
"""
import asyncio
import inspect
import os
import sys
from pathlib import Path

import motor.motor_asyncio
import pytest
from mongomock_motor import AsyncMongoMockClient

os.environ["JWT_SECRET"] = "test-secret-" + "x" * 32
os.environ["GEMINI_API_KEY"] = ""
motor.motor_asyncio.AsyncIOMotorClient = AsyncMongoMockClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

import database  # noqa: E402
from main import app  # noqa: E402


def run(result):
    """mongomock-motor returns coroutines; run them to completion from sync tests."""
    return asyncio.run(result) if inspect.isawaitable(result) else result


@pytest.fixture(autouse=True)
def clean_db():
    """Give every test an empty database."""
    run(database.client.drop_database(database.DB_NAME))
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def signup(client, email, name="Test User", password="password123"):
    res = client.post("/auth/signup", json={"name": name, "email": email, "password": password})
    assert res.status_code == 200, res.text
    body = res.json()
    return body["user"], {"Authorization": f"Bearer {body['access_token']}"}


def set_roles(email, roles):
    """Change roles directly in the DB, as an admin script would."""
    run(database.db.users.update_one({"email": email}, {"$set": {"roles": roles}}))


@pytest.fixture
def participant(client):
    return signup(client, "p@example.com", name="Pat Participant")


@pytest.fixture
def organizer(client):
    user, headers = signup(client, "o@example.com", name="Olu Organizer")
    set_roles("o@example.com", ["organizer"])
    return user, headers


@pytest.fixture
def other_organizer(client):
    user, headers = signup(client, "o2@example.com", name="Other Organizer")
    set_roles("o2@example.com", ["organizer"])
    return user, headers


@pytest.fixture
def admin(client):
    user, headers = signup(client, "admin@example.com", name="Ada Admin")
    set_roles("admin@example.com", ["admin"])
    return user, headers


EVENT = {
    "title": "Robotics Workshop",
    "date": "2030-05-01T10:00:00",
    "venue": "Hall A",
    "description": "Build a line-following robot.",
    "schedule": "10:00 intro, 11:00 build",
    "rules": "Teams of two. Bring a laptop.",
    "contact": "robotics@example.com",
}


def create_event(client, headers, **overrides):
    res = client.post("/events/", json={**EVENT, **overrides}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()
