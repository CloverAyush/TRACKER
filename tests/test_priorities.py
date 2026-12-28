import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from auth import create_access_token
from database import Base, get_session
from main import app
from models import Priorities, Tasks, User


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    yield TestClient(app), session_factory
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def add_user(session_factory, username: str) -> tuple[User, str]:
    with session_factory() as session:
        user = User(username=username, hashed_password="test-password-hash")
        session.add(user)
        session.commit()
        session.refresh(user)
        return user, create_access_token({"sub": str(user.id)})


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_priority_crud_and_user_scoped_listing(client):
    api, session_factory = client
    user, token = add_user(session_factory, "alice")

    response = api.post("/priorities", json={"name": "Urgent", "rank": 1}, headers=auth_headers(token))
    assert response.status_code == 201
    priority = response.json()
    assert priority["name"] == "Urgent"
    assert priority["rank"] == 1

    response = api.get("/priorities", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.json() == [priority]

    response = api.patch(
        f"/priorities/{priority['id']}",
        json={"name": "Important", "rank": 2},
        headers=auth_headers(token),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Important"
    assert response.json()["rank"] == 2

    response = api.delete(f"/priorities/{priority['id']}", headers=auth_headers(token))
    assert response.status_code == 204


def test_priorities_require_authentication(client):
    api, _ = client
    assert api.get("/priorities").status_code == 401
    assert api.post("/priorities", json={"name": "Urgent", "rank": 1}).status_code == 401


def test_duplicate_name_and_rank_are_scoped_to_user(client):
    api, session_factory = client
    _, alice_token = add_user(session_factory, "alice")
    _, bob_token = add_user(session_factory, "bob")

    assert api.post("/priorities", json={"name": "Urgent", "rank": 1}, headers=auth_headers(alice_token)).status_code == 201
    assert api.post("/priorities", json={"name": "Urgent", "rank": 2}, headers=auth_headers(alice_token)).status_code == 409
    assert api.post("/priorities", json={"name": "Other", "rank": 1}, headers=auth_headers(alice_token)).status_code == 409
    assert api.post("/priorities", json={"name": "Urgent", "rank": 1}, headers=auth_headers(bob_token)).status_code == 201


def test_validation_and_authorization(client):
    api, session_factory = client
    _, alice_token = add_user(session_factory, "alice")
    _, bob_token = add_user(session_factory, "bob")
    priority = api.post("/priorities", json={"name": "Urgent", "rank": 1}, headers=auth_headers(alice_token)).json()

    assert api.post("/priorities", json={"name": " ", "rank": 2}, headers=auth_headers(alice_token)).status_code == 422
    assert api.post("/priorities", json={"name": "Low", "rank": 0}, headers=auth_headers(alice_token)).status_code == 422
    assert api.patch(f"/priorities/{priority['id']}", json={}, headers=auth_headers(alice_token)).status_code == 400
    assert api.get("/priorities", headers=auth_headers(bob_token)).json() == []
    assert api.patch(f"/priorities/{priority['id']}", json={"name": "Nope"}, headers=auth_headers(bob_token)).status_code == 404
    assert api.delete(f"/priorities/{priority['id']}", headers=auth_headers(bob_token)).status_code == 404


def test_delete_is_rejected_when_tasks_are_associated(client):
    api, session_factory = client
    user, token = add_user(session_factory, "alice")
    priority = api.post("/priorities", json={"name": "Urgent", "rank": 1}, headers=auth_headers(token)).json()
    with session_factory() as session:
        session.add(Tasks(user_id=user.id, p_id=priority["id"], title="Task"))
        session.commit()

    response = api.delete(f"/priorities/{priority['id']}", headers=auth_headers(token))
    assert response.status_code == 409
    with session_factory() as session:
        assert session.get(Priorities, priority["id"]) is not None
