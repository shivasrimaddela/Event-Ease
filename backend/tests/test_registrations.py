import database
from conftest import create_event, run


def register(client, headers, event_id, **extra):
    return client.post("/registrations/", json={"event_id": event_id, "college": "MIT", "phone": "123", **extra}, headers=headers)


def test_register_and_list_my_registrations(client, organizer, participant):
    event = create_event(client, organizer[1])
    res = register(client, participant[1], event["id"])
    assert res.status_code == 200, res.text
    mine = client.get("/registrations/me", headers=participant[1]).json()
    assert [r["event_details"]["title"] for r in mine] == ["Robotics Workshop"]


def test_name_and_email_come_from_account_not_body(client, organizer, participant):
    event = create_event(client, organizer[1])
    res = register(client, participant[1], event["id"], name="Someone Else", email="victim@example.com")
    assert res.json()["name"] == "Pat Participant"
    assert res.json()["email"] == "p@example.com"


def test_duplicate_registration_rejected(client, organizer, participant):
    event = create_event(client, organizer[1])
    assert register(client, participant[1], event["id"]).status_code == 200
    assert register(client, participant[1], event["id"]).status_code == 400


def test_cannot_register_for_missing_or_malformed_event(client, participant):
    assert register(client, participant[1], "000000000000000000000000").status_code == 404
    assert register(client, participant[1], "abc").status_code == 404


def test_registration_requires_login(client, organizer):
    event = create_event(client, organizer[1])
    assert register(client, {}, event["id"]).status_code == 401


def test_organizer_only_account_cannot_register(client, organizer):
    event = create_event(client, organizer[1])
    assert register(client, organizer[1], event["id"]).status_code == 403


def test_my_registrations_survive_bad_legacy_rows(client, organizer, participant):
    """Rows written before validation existed must not break the page."""
    user, headers = participant
    event = create_event(client, organizer[1])
    register(client, headers, event["id"])
    run(database.db.registrations.insert_one({
        "event_id": "abc", "user_id": user["id"], "name": "x", "email": "p@example.com",
        "created_at": __import__("datetime").datetime.utcnow(),
    }))
    res = client.get("/registrations/me", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 1


def test_owner_sees_participants(client, organizer, participant):
    event = create_event(client, organizer[1])
    register(client, participant[1], event["id"])
    people = client.get(f"/events/{event['id']}/participants", headers=organizer[1]).json()
    assert people == [{"name": "Pat Participant", "email": "p@example.com", "phone": "123", "college": "MIT"}]
