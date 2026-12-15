from conftest import signup


def test_signup_ignores_requested_role(client):
    res = client.post("/auth/signup", json={
        "name": "Mallory", "email": "m@example.com", "password": "password123", "roles": ["organizer"],
    })
    assert res.status_code == 200
    assert res.json()["user"]["roles"] == ["participant"]


def test_signup_rejects_short_password(client):
    res = client.post("/auth/signup", json={"name": "A", "email": "a@example.com", "password": "short"})
    assert res.status_code == 422


def test_signup_duplicate_email(client):
    signup(client, "dup@example.com")
    res = client.post("/auth/signup", json={"name": "B", "email": "dup@example.com", "password": "password123"})
    assert res.status_code == 400


def test_signin_wrong_password_and_unknown_email_look_the_same(client):
    signup(client, "u@example.com")
    wrong = client.post("/auth/signin", json={"email": "u@example.com", "password": "wrongpass1"})
    unknown = client.post("/auth/signin", json={"email": "nobody@example.com", "password": "wrongpass1"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_valid_token(client, participant):
    _, headers = participant
    assert client.get("/auth/me", headers=headers).json()["email"] == "p@example.com"
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_forged_token_with_old_default_secret_is_rejected(client, participant):
    from jose import jwt
    user, _ = participant
    forged = jwt.encode({"sub": user["id"]}, "supersecret", algorithm="HS256")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_deleted_user_token_stops_working(client, participant):
    import database
    from conftest import run
    _, headers = participant
    run(database.db.users.delete_many({}))
    assert client.get("/auth/me", headers=headers).status_code == 401
