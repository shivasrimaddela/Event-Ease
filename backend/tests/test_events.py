from conftest import EVENT, create_event


def test_anyone_can_list_and_view_events(client, organizer):
    event = create_event(client, organizer[1])
    assert client.get("/events/").json()[0]["title"] == EVENT["title"]
    assert client.get(f"/events/{event['id']}").status_code == 200


def test_bad_or_missing_event_id_is_404(client):
    assert client.get("/events/not-an-id").status_code == 404
    assert client.get("/events/000000000000000000000000").status_code == 404


def test_participant_cannot_create_event(client, participant):
    assert client.post("/events/", json=EVENT, headers=participant[1]).status_code == 403


def test_event_records_its_creator(client, organizer):
    event = create_event(client, organizer[1])
    assert event["created_by"] == organizer[0]["id"]


def test_mine_lists_only_own_events(client, organizer, other_organizer):
    create_event(client, organizer[1], title="Mine")
    create_event(client, other_organizer[1], title="Theirs")
    titles = [e["title"] for e in client.get("/events/mine", headers=organizer[1]).json()]
    assert titles == ["Mine"]


def test_organizer_cannot_touch_another_organizers_event(client, organizer, other_organizer):
    event = create_event(client, organizer[1])
    h = other_organizer[1]
    assert client.put(f"/events/{event['id']}", json={**EVENT, "title": "Hijacked"}, headers=h).status_code == 403
    assert client.delete(f"/events/{event['id']}", headers=h).status_code == 403
    assert client.get(f"/events/{event['id']}/participants", headers=h).status_code == 403
    assert client.get(f"/events/{event['id']}").json()["title"] == EVENT["title"]


def test_owner_can_edit_and_delete(client, organizer):
    event = create_event(client, organizer[1])
    res = client.put(f"/events/{event['id']}", json={**EVENT, "title": "Renamed"}, headers=organizer[1])
    assert res.status_code == 200 and res.json()["title"] == "Renamed"
    assert res.json()["created_by"] == organizer[0]["id"]
    assert client.delete(f"/events/{event['id']}", headers=organizer[1]).status_code == 200
    assert client.get(f"/events/{event['id']}").status_code == 404


def test_admin_can_manage_any_event(client, organizer, admin):
    event = create_event(client, organizer[1])
    assert client.get(f"/events/{event['id']}/participants", headers=admin[1]).status_code == 200
    assert client.delete(f"/events/{event['id']}", headers=admin[1]).status_code == 200


def test_deleting_event_removes_its_registrations(client, organizer, participant):
    event = create_event(client, organizer[1])
    client.post("/registrations/", json={"event_id": event["id"]}, headers=participant[1])
    client.delete(f"/events/{event['id']}", headers=organizer[1])
    assert client.get("/registrations/me", headers=participant[1]).json() == []
