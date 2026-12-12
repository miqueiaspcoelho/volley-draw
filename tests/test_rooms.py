from datetime import datetime

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.base import Base
from app.auth import require_auth
from app.db.session import get_db
from app.main import create_app
from app.models import ChampionshipRoom, Draw
from app.services.championship import delete_game, save_game
from app.services.matches import create_match
from app.services import rooms


@pytest.fixture
def setup_room(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOM_TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    get_settings.cache_clear()
    engine = create_engine(f"sqlite:///{tmp_path / 'rooms.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        match = create_match(db, datetime(2026, 1, 1), mode="championship")
        db.add(Draw(match_id=match.id, request_params={}, request_payload={}, response_payload={}, normalized_result={"teams": [{"team_name": "A", "players": [{"name": "Ana"}]}, {"team_name": "B", "players": []}]}))
        db.commit()
        match_id = match.id
    yield factory, match_id
    get_settings.cache_clear()
    engine.dispose()


def test_create_publish_retry_and_close(setup_room, monkeypatch):
    factory, match_id = setup_room
    remote = {"calls": [], "fail": False}
    def api(method, path, token=None, payload=None):
        remote["calls"].append((method, path, token, payload))
        if method == "POST" and path == "/api/rooms":
            remote["snapshot"] = payload
            return {"code": "001234", "owner_token": "private-token"}
        if method == "PUT":
            remote["snapshot"] = payload
            if remote.pop("fail", False):
                raise httpx.ReadTimeout("lost response")
        return {"status": "active", "version": remote["snapshot"]["version"]}
    monkeypatch.setattr(rooms, "request", api)
    with factory() as db:
        rooms.reserve_creation(db, match_id)
    rooms.create_room(factory, match_id)
    with factory() as db:
        room = db.get(ChampionshipRoom, match_id)
        assert room.code == "001234" and "private-token" not in room.encrypted_token
        game = save_game(db, match_id, "A", "B", 25, 20)
        game_id = game.id
    remote["fail"] = True
    rooms.publish_room(factory, match_id)
    with factory() as db:
        room = db.get(ChampionshipRoom, match_id)
        assert room.error == "communication" and room.pending_snapshot["version"] == 2
        save_game(db, match_id, "A", "B", 15, 25, game_id)
    rooms.publish_room(factory, match_id)
    puts = [call[3] for call in remote["calls"] if call[0] == "PUT"]
    assert [item["version"] for item in puts] == [2, 2, 3]
    assert puts[0] == puts[1]
    assert puts[2]["standings"][0]["team_id"] == puts[2]["teams"][1]["id"]
    with factory() as db:
        delete_game(db, match_id, game_id)
    rooms.publish_room(factory, match_id)
    assert remote["snapshot"]["matches"] == []
    rooms.close_room(factory, match_id)
    with factory() as db:
        room = db.get(ChampionshipRoom, match_id)
        assert room.status == "closed" and room.revision == room.published_revision


def test_unavailable_creation_and_invalid_key(setup_room, monkeypatch):
    factory, match_id = setup_room
    monkeypatch.setenv("ROOM_TOKEN_ENCRYPTION_KEY", "invalid")
    get_settings.cache_clear()
    with factory() as db, pytest.raises(ValueError):
        rooms.reserve_creation(db, match_id)
    monkeypatch.setenv("ROOM_TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    get_settings.cache_clear()
    with factory() as db:
        rooms.reserve_creation(db, match_id)
    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(rooms, "request", unavailable)
    rooms.create_room(factory, match_id)
    with factory() as db:
        assert db.get(ChampionshipRoom, match_id).status == "create_failed"
        save_game(db, match_id, "A", "B", 25, 10)


def test_lease_excludes_competing_publishers(setup_room):
    factory, match_id = setup_room
    with factory() as db:
        rooms.reserve_creation(db, match_id)
        assert rooms._acquire(db, match_id, ["creating"])
    with factory() as db:
        assert rooms._acquire(db, match_id, ["creating"]) is None


def test_pages_create_and_publish_without_exposing_token(setup_room, monkeypatch):
    factory, match_id = setup_room
    calls = []
    def api(method, path, token=None, payload=None):
        calls.append((method, path, token, payload))
        if path == "/api/rooms":
            return {"code": "000123", "owner_token": "private-token"}
        return {"status": "active", "version": 2, "snapshot": payload or {}}
    monkeypatch.setattr(rooms, "request", api)
    app = create_app()
    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_auth] = lambda: None
    with TestClient(app) as client:
        created = client.post(f"/partidas/{match_id}/sala/criar", follow_redirects=True)
        assert created.status_code == 200 and "000123" in created.text
        assert "private-token" not in created.text
        response = client.post(f"/partidas/{match_id}/jogos", data={"team_a": "A", "team_b": "B", "score_a": "25", "score_b": "20"})
        assert response.status_code == 200
        assert any(call[0] == "PUT" and call[3]["matches"] for call in calls)
        assert "private-token" not in response.text
        with factory() as db:
            from app.services.championship import list_games
            game_id = list_games(db, match_id)[0].id
        client.post(f"/partidas/{match_id}/jogos", data={"game_id": game_id, "team_a": "A", "team_b": "B", "score_a": "20", "score_b": "25"})
        assert [call[3]["version"] for call in calls if call[0] == "PUT"] == [2, 3]
        client.post(f"/partidas/{match_id}/jogos/{game_id}/excluir")
        assert [call[3]["matches"] for call in calls if call[0] == "PUT"][-1] == []
        closed = client.post(f"/partidas/{match_id}/sala/encerrar")
        assert "Sala encerrada" in closed.text and "private-token" not in closed.text


def test_version_conflict_reconciles_then_republishes(setup_room, monkeypatch):
    factory, match_id = setup_room
    calls = []
    def api(method, path, token=None, payload=None):
        calls.append((method, payload))
        if method == "POST":
            return {"code": "123456", "owner_token": "secret"}
        if method == "GET":
            return {"status": "active", "version": 7}
        if payload["version"] == 2:
            raise httpx.HTTPStatusError("conflict", request=httpx.Request("PUT", "https://example.test"), response=httpx.Response(409))
        return {"status": "active"}
    monkeypatch.setattr(rooms, "request", api)
    with factory() as db:
        rooms.reserve_creation(db, match_id)
    rooms.create_room(factory, match_id)
    with factory() as db:
        save_game(db, match_id, "A", "B", 25, 20)
    rooms.publish_room(factory, match_id)
    with factory() as db:
        room = db.get(ChampionshipRoom, match_id)
        assert room.version == 7 and room.error == "conflict"
    rooms.publish_room(factory, match_id)
    with factory() as db:
        room = db.get(ChampionshipRoom, match_id)
        assert room.version == 8 and room.revision == room.published_revision


def test_external_calls_do_not_hold_database_transactions(setup_room, monkeypatch):
    factory, match_id = setup_room
    active = set()
    engine = factory.kw["bind"]
    event.listen(engine, "begin", lambda connection: active.add(id(connection)))
    event.listen(engine, "commit", lambda connection: active.discard(id(connection)))
    event.listen(engine, "rollback", lambda connection: active.discard(id(connection)))
    def api(method, path, token=None, payload=None):
        assert not active
        return {"code": "123456", "owner_token": "secret"} if path == "/api/rooms" else {"status": "active"}
    monkeypatch.setattr(rooms, "request", api)
    with factory() as db:
        rooms.reserve_creation(db, match_id)
    rooms.create_room(factory, match_id)
    with factory() as db:
        save_game(db, match_id, "A", "B", 25, 20)
    rooms.publish_room(factory, match_id)
    rooms.close_room(factory, match_id)


def test_snapshot_publishes_shared_positions(setup_room):
    factory, match_id = setup_room
    with factory() as db:
        result = rooms.snapshot(db, match_id, 1)
    assert [row["position"] for row in result["standings"]] == [1, 1]