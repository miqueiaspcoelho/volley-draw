from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attendance, ChampionshipGame, Draw, Match, Player
from app.schemas.draw import DrawPayload, DrawPlayerPayload, DrawRequest
from app.services.draw_api import DrawApiClient
from app.services.matches import MatchNotFoundError, get_match


class DrawPayloadError(ValueError):
    pass


def build_draw_payload(db: Session, match_id: int, request: DrawRequest) -> DrawPayload:
    match = get_match(db, match_id)
    if not match.attendances:
        raise DrawPayloadError("match has no present players")

    players_by_id = {
        player.id: player
        for player in db.scalars(
            select(Player).where(Player.id.in_([item.player_id for item in match.attendances]))
        )
    }
    players = [_attendance_payload(attendance, players_by_id) for attendance in match.attendances]
    _validate_advanced_groups(request, {player.name for player in players})
    return DrawPayload(players=players, **request.model_dump())


def draw_match_teams(
    db: Session,
    match_id: int,
    request: DrawRequest,
    client: DrawApiClient | None = None,
) -> Draw:
    if db.scalar(select(ChampionshipGame.id).where(ChampionshipGame.match_id == match_id).limit(1)) is not None:
        raise DrawPayloadError("Exclua os jogos registrados antes de realizar outro sorteio.")
    payload = build_draw_payload(db, match_id, request)
    db.commit()
    response = (client or DrawApiClient()).draw_teams(payload)
    db.scalar(select(Match.id).where(Match.id == match_id).with_for_update())
    if db.scalar(select(ChampionshipGame.id).where(ChampionshipGame.match_id == match_id).limit(1)) is not None:
        raise DrawPayloadError("Exclua os jogos registrados antes de realizar outro sorteio.")
    draw = Draw(
        match_id=match_id,
        request_params=request.model_dump(mode="json"),
        request_payload=payload.model_dump(mode="json"),
        response_payload=response,
        normalized_result=response.get("data", {}),
    )
    db.add(draw)
    from app.services.rooms import mark_changed
    mark_changed(db, match_id)
    db.commit()
    db.refresh(draw)
    return draw


def latest_draw_for_match(db: Session, match_id: int) -> Draw | None:
    return db.scalar(
        select(Draw)
        .where(Draw.match_id == match_id)
        .order_by(Draw.created_at.desc(), Draw.id.desc())
    )


def _attendance_payload(attendance: Attendance, players_by_id: dict[int, Player]) -> DrawPlayerPayload:
    player = players_by_id.get(attendance.player_id)
    if player is None:
        raise MatchNotFoundError("attendance player not found")
    return DrawPlayerPayload(
        name=player.name,
        serving=attendance.serving_snapshot,
        passing=attendance.passing_snapshot,
        setting=attendance.setting_snapshot,
        attacking=attendance.attacking_snapshot,
        blocking=attendance.blocking_snapshot,
    )


def _validate_advanced_groups(request: DrawRequest, present_names: set[str]) -> None:
    for field_name, groups in (
        ("force_together", request.force_together),
        ("force_apart", request.force_apart),
    ):
        for group in groups:
            if len(group) != len(set(group)):
                raise DrawPayloadError(f"{field_name} has duplicated players")
            missing = [name for name in group if name not in present_names]
            if missing:
                raise DrawPayloadError(f"{field_name} has players that are not present")
