def test_users_routes_reject_anonymous_and_non_admins(client, participant, organizer):
    for headers in ({}, participant[1], organizer[1]):
        assert client.get("/users/", headers=headers).status_code in (401, 403)
        assert client.delete(f"/users/{participant[0]['id']}", headers=headers).status_code in (401, 403)


def test_participant_cannot_promote_themselves(client, participant):
    user, headers = participant
    res = client.put(f"/users/{user['id']}", json={"name": "x", "roles": ["organizer"]}, headers=headers)
    assert res.status_code == 403
    assert client.get("/auth/me", headers=headers).json()["roles"] == ["participant"]


def test_admin_update_ignores_extra_fields(client, admin, participant):
    user, p_headers = participant
    res = client.put(f"/users/{user['id']}", json={"name": "Renamed", "roles": ["admin"]}, headers=admin[1])
    assert res.status_code == 200
    assert res.json()["name"] == "Renamed"
    assert res.json()["roles"] == ["participant"]


def test_admin_grants_organizer_and_it_applies_immediately(client, admin, participant):
    user, p_headers = participant
    assert client.post("/events/", json={"title": "t", "date": "2030-01-01"}, headers=p_headers).status_code == 403
    res = client.put(f"/users/{user['id']}/roles", json={"roles": ["participant", "organizer"]}, headers=admin[1])
    assert res.status_code == 200
    # Same token as before: roles are read from the DB, not the token.
    assert client.post("/events/", json={"title": "t", "date": "2030-01-01"}, headers=p_headers).status_code == 200


def test_admin_rejects_unknown_role(client, admin, participant):
    res = client.put(f"/users/{participant[0]['id']}/roles", json={"roles": ["superuser"]}, headers=admin[1])
    assert res.status_code == 422


def test_admin_bad_user_id_is_404(client, admin):
    assert client.get("/users/not-an-id", headers=admin[1]).status_code == 404
