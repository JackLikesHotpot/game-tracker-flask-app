import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    yield app.test_client()


USER = {"email": "a@b.com", "username": "minimal", "password": "password123"}


def test_register_and_login(client):
    assert client.post("/api/register", json=USER).status_code == 201
    r = client.post("/api/login", json={"email": USER["email"], "password": USER["password"]})
    assert r.status_code == 200


def test_duplicate_email(client):
    client.post("/api/register", json=USER)
    assert client.post("/api/register", json=USER).status_code == 409


def test_wrong_password(client):
    client.post("/api/register", json=USER)
    r = client.post("/api/login", json={"email": USER["email"], "password": "wrong"})
    assert r.status_code == 401


def test_empty_body(client):
    assert client.post("/api/login").status_code == 400

LOGIN = {"email": USER["email"], "password": USER["password"]}

def test_me_requires_login(client):
    assert client.get("/api/me").status_code == 401

def test_me_after_login(client):
    client.post("/api/register", json=USER)
    client.post("/api/login", json=LOGIN)
    r = client.get("/api/me")
    assert r.status_code == 200
    assert r.get_json()["username"] == "minimal"

def test_logout_ends_session(client):
    client.post("/api/register", json=USER)
    client.post("/api/login", json=LOGIN)
    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/me").status_code == 401