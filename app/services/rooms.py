"""Room synchronization; database transactions never span external HTTP calls."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from uuid import uuid4

import httpx
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.models import ChampionshipRoom
from app.services.championship import list_games, standings
from app.services.draws import latest_draw_for_match
from app.services.matches import get_match


def cipher() -> Fernet:
    try:
        return Fernet(get_settings().room_token_encryption_key.encode("ascii"))
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Configure ROOM_TOKEN_ENCRYPTION_KEY com uma chave Fernet válida.") from exc


def mark_changed(db: Session, match_id: int) -> None:
    db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.status.in_(["active", "creating"])).values(revision=ChampionshipRoom.revision + 1))


def snapshot(db: Session, match_id: int, version: int) -> dict:
    match = get_match(db, match_id)
    draw = latest_draw_for_match(db, match_id)
    raw_teams = (draw.normalized_result or {}).get("teams", []) if draw else []
    teams = []
    for index, item in enumerate(raw_teams):
        players = []
        for player_index, player in enumerate(item.get("players", [])):
            name = player.get("name", "") if isinstance(player, dict) else str(player)
            players.append({"id": f"{draw.id}-{index}-{player_index}", "name": name})
        teams.append({"id": f"{draw.id}-{index}", "name": str(item.get("team_name") or ""), "players": players})
    names = [team["name"] for team in teams]
    if len(names) != len(set(names)) or any(not name for name in names):
        raise ValueError("Os nomes dos times precisam ser únicos e não vazios.")
    ids = {team["name"]: team["id"] for team in teams}
    games = list_games(db, match_id)
    rows = standings(names, games)
    return {
        "version": version,
        "championship": {"id": str(match.id), "name": (match.notes or f"Campeonato {match.id}")[:200]},
        "teams": teams,
        "matches": [{"id": str(game.id), "team_ids": [ids[game.team_a], ids[game.team_b]], "status": "finished", "result": {"scores": {ids[game.team_a]: game.score_a, ids[game.team_b]: game.score_b}}} for game in games],
        "standings": [{"team_id": ids[row["name"]], "position": row["position"], "points": row["points"], "played": row["played"], "wins": row["wins"], "losses": row["losses"], "scored": row["scored"], "conceded": row["conceded"], "balance": row["balance"]} for row in rows],
        "progress": {"stage": "Campeonato"},
    }


def request(method: str, path: str, token: str | None = None, payload: dict | None = None) -> dict:
    settings = get_settings()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    with httpx.Client(base_url=settings.room_api_base_url, timeout=settings.room_api_timeout, verify=settings.draw_api_verify_tls) as client:
        response = client.request(method, path, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("Resposta inválida")
        return result


def reserve_creation(db: Session, match_id: int) -> None:
    cipher()
    match = get_match(db, match_id)
    if match.mode != "championship":
        raise ValueError("Sala disponível apenas para campeonatos.")
    room = db.get(ChampionshipRoom, match_id)
    if room and room.status != "create_failed":
        raise ValueError("Já existe uma sala vinculada ao encontro.")
    if room is None:
        room = ChampionshipRoom(match_id=match_id, status="creating", revision=0, published_revision=-1, version=0)
        db.add(room)
    else:
        room.status, room.error = "creating", None
    room.creation_started_at = datetime.now(timezone.utc)
    db.commit()


def recover_stalled_creation(db: Session, match_id: int) -> None:
    now = datetime.now(timezone.utc)
    duration = max(180, int(get_settings().room_api_timeout * 4 + 30))
    db.execute(update(ChampionshipRoom).where(
        ChampionshipRoom.match_id == match_id, ChampionshipRoom.status == "creating",
        ChampionshipRoom.creation_started_at < now - timedelta(seconds=duration),
        or_(ChampionshipRoom.lease_until.is_(None), ChampionshipRoom.lease_until < now),
    ).values(status="create_failed", error="create_failed", lease_id=None, lease_until=None))
    db.execute(update(ChampionshipRoom).where(
        ChampionshipRoom.match_id == match_id, ChampionshipRoom.status.in_(["active", "closed"]),
        ChampionshipRoom.expires_at <= now,
    ).values(status="expired", lease_id=None, lease_until=None))
    db.execute(update(ChampionshipRoom).where(
        ChampionshipRoom.match_id == match_id, ChampionshipRoom.status == "active",
        ChampionshipRoom.lease_id.is_not(None), ChampionshipRoom.lease_until < now,
    ).values(lease_id=None, lease_until=None, error="communication"))
    db.commit()


def _expiry(result: dict) -> datetime | None:
    value = result.get("expires_at")
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            return parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None


def _acquire(db: Session, match_id: int, statuses: list[str]) -> str | None:
    lease = uuid4().hex
    now = datetime.now(timezone.utc)
    duration = max(180, int(get_settings().room_api_timeout * 4 + 30))
    result = db.execute(update(ChampionshipRoom).where(
        ChampionshipRoom.match_id == match_id, ChampionshipRoom.status.in_(statuses),
        or_(ChampionshipRoom.lease_id.is_(None), ChampionshipRoom.lease_until < now),
    ).values(lease_id=lease, lease_until=now + timedelta(seconds=duration)))
    db.commit()
    return lease if result.rowcount == 1 else None


def _error(db: Session, match_id: int, lease: str, error: str | None, status: str | None = None) -> None:
    values = {"error": error, "lease_id": None, "lease_until": None}
    if status:
        values["status"] = status
    db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease).values(**values))
    db.commit()


def create_room(factory: sessionmaker, match_id: int) -> None:
    with factory() as db:
        lease = _acquire(db, match_id, ["creating"])
        if not lease:
            return
        try:
            room = db.get(ChampionshipRoom, match_id)
            payload = snapshot(db, match_id, 1)
            revision = room.revision
            db.commit()
            result = request("POST", "/api/rooms", payload=payload)
            code, token = result["code"], result["owner_token"]
            if not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdigit() or not isinstance(token, str) or not token:
                raise ValueError("Resposta inválida")
            encrypted = cipher().encrypt(token.encode()).decode()
            db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease).values(
                code=code, encrypted_token=encrypted, status="active", version=1, published_revision=revision,
                last_published_at=datetime.now(timezone.utc), expires_at=_expiry(result), lease_id=None, lease_until=None, error=None))
            db.commit()
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            db.rollback()
            _error(db, match_id, lease, "create_failed", "create_failed")
            return
    publish_room(factory, match_id)


def publish_room(factory: sessionmaker, match_id: int) -> None:
    with factory() as db:
        lease = _acquire(db, match_id, ["active"])
        if not lease:
            return
        try:
            for _ in range(10):
                room = db.get(ChampionshipRoom, match_id, populate_existing=True)
                if room.lease_id != lease:
                    db.rollback()
                    return
                if room.pending_snapshot is None and room.revision == room.published_revision:
                    result = db.execute(update(ChampionshipRoom).where(
                        ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease,
                        ChampionshipRoom.revision == ChampionshipRoom.published_revision,
                    ).values(lease_id=None, lease_until=None, error=None))
                    db.commit()
                    if result.rowcount:
                        return
                    continue
                if room.pending_snapshot is None:
                    room.version += 1
                    room.pending_snapshot = snapshot(db, match_id, room.version)
                    room.pending_revision = room.revision
                    db.commit()
                payload, revision, code = room.pending_snapshot, room.pending_revision, room.code
                token = cipher().decrypt(room.encrypted_token.encode()).decode()
                db.commit()
                request("PUT", f"/api/rooms/{code}", token, payload)
                result = db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease, ChampionshipRoom.version == payload["version"]).values(
                    published_revision=revision, pending_snapshot=None, pending_revision=None,
                    last_published_at=datetime.now(timezone.utc), error=None))
                db.commit()
                if result.rowcount != 1:
                    return
            _error(db, match_id, lease, None)
        except httpx.HTTPStatusError as exc:
            db.rollback()
            if exc.response.status_code == 404:
                _error(db, match_id, lease, "expired", "expired")
            elif exc.response.status_code == 409:
                try:
                    remote = request("GET", f"/api/rooms/{code}")
                    remote_version = remote["version"]
                    if not isinstance(remote_version, int) or remote_version < 1:
                        raise ValueError("Versão inválida")
                    if remote.get("status") == "closed":
                        _error(db, match_id, lease, None, "closed")
                    else:
                        db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease).values(
                            version=max(payload["version"], remote_version), pending_snapshot=None, pending_revision=None,
                            error="conflict", lease_id=None, lease_until=None))
                        db.commit()
                except (httpx.HTTPError, KeyError, ValueError, TypeError):
                    db.rollback()
                    _error(db, match_id, lease, "communication")
            else:
                _error(db, match_id, lease, "communication")
        except (httpx.HTTPError, ValueError, InvalidToken, KeyError, TypeError):
            db.rollback()
            _error(db, match_id, lease, "communication")


def close_room(factory: sessionmaker, match_id: int, lease: str | None = None) -> None:
    with factory() as db:
        lease = lease or _acquire(db, match_id, ["active", "closed"])
        if not lease:
            return
        try:
            room = db.get(ChampionshipRoom, match_id)
            code = room.code
            token = cipher().decrypt(room.encrypted_token.encode()).decode()
            db.commit()
            result = request("POST", f"/api/rooms/{code}/close", token)
            db.execute(update(ChampionshipRoom).where(ChampionshipRoom.match_id == match_id, ChampionshipRoom.lease_id == lease).values(
                status="closed", expires_at=_expiry(result), error=None, lease_id=None, lease_until=None))
            db.commit()
        except httpx.HTTPStatusError as exc:
            db.rollback()
            _error(db, match_id, lease, "expired" if exc.response.status_code == 404 else "communication", "expired" if exc.response.status_code == 404 else None)
        except (httpx.HTTPError, ValueError, InvalidToken, TypeError):
            db.rollback()
            _error(db, match_id, lease, "communication")
