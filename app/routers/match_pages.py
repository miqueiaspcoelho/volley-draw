from datetime import datetime
from urllib.parse import parse_qs

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, sessionmaker

from app.auth import require_auth
from app.db.session import get_db
from app.schemas.draw import DrawRequest
from app.services.draw_api import DrawApiError, DrawApiRejectedError
from app.services.draws import DrawPayloadError, draw_match_teams, latest_draw_for_match
from app.services.championship import delete_game, list_games, save_game, standings, teams_for_match
from app.models import ChampionshipRoom
from app.services.rooms import _acquire, close_room, create_room, publish_room, recover_stalled_creation, request as room_request, reserve_creation
from app.services.sharing import format_whatsapp_draw
from app.services.matches import (
    MatchNotFoundError,
    PlayerUnavailableError,
    create_match,
    get_match,
    list_active_players,
    list_matches,
    present_player_ids,
    set_all_attendance,
    set_attendance,
)

templates = Jinja2Templates(directory="app/templates")
router = APIRouter(prefix="/partidas", tags=["match-pages"], dependencies=[Depends(require_auth)])


@router.get("", response_class=HTMLResponse)
def matches_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    return _render_index(request, db)


@router.post("", response_class=HTMLResponse)
async def create_match_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    form = _last_form_values(await _urlencoded_form(request))
    try:
        scheduled_at = datetime.fromisoformat(form.get("scheduled_at", ""))
        match = create_match(db, scheduled_at=scheduled_at, notes=form.get("notes") or None, mode=form.get("mode", "casual"))
    except ValueError:
        return _render_index(request, db, error="Informe data e hora validas.", status_code=400)
    return RedirectResponse(f"/partidas/{match.id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{match_id}", response_class=HTMLResponse)
def match_detail_page(match_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    return _render_detail(match_id, request, db)


@router.post("/{match_id}/jogos", response_class=HTMLResponse)
async def save_game_page(match_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> HTMLResponse:
    form = _last_form_values(await _urlencoded_form(request))
    try:
        save_game(db, match_id, form.get("team_a", ""), form.get("team_b", ""), int(form.get("score_a", "")), int(form.get("score_b", "")), int(form["game_id"]) if form.get("game_id") else None)
    except (MatchNotFoundError, ValueError):
        return _render_detail(match_id, request, db, error="Confira os times e placares; empates não são permitidos.", status_code=400)
    background_tasks.add_task(publish_room, sessionmaker(bind=db.get_bind()), match_id)
    return RedirectResponse(f"/partidas/{match_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{match_id}/jogos/{game_id}/excluir", response_class=HTMLResponse)
def delete_game_page(match_id: int, game_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> HTMLResponse:
    try:
        delete_game(db, match_id, game_id)
    except (MatchNotFoundError, ValueError):
        return _render_detail(match_id, request, db, error="Jogo não encontrado.", status_code=404)
    background_tasks.add_task(publish_room, sessionmaker(bind=db.get_bind()), match_id)
    return RedirectResponse(f"/partidas/{match_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{match_id}/sala/criar")
def create_room_page(match_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> HTMLResponse:
    try:
        reserve_creation(db, match_id)
    except (ValueError, MatchNotFoundError) as exc:
        db.rollback()
        return _render_detail(match_id, request, db, error=str(exc), status_code=400)
    background_tasks.add_task(create_room, sessionmaker(bind=db.get_bind()), match_id)
    return RedirectResponse(f"/partidas/{match_id}", status_code=303)


@router.post("/{match_id}/sala/publicar")
def publish_room_page(match_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> RedirectResponse:
    background_tasks.add_task(publish_room, sessionmaker(bind=db.get_bind()), match_id)
    return RedirectResponse(f"/partidas/{match_id}", status_code=303)


@router.post("/{match_id}/sala/encerrar")
def close_room_page(match_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> HTMLResponse:
    lease = _acquire(db, match_id, ["active", "closed"])
    if not lease:
        return _render_detail(match_id, request, db, error="Aguarde a conclusão da operação em andamento.", status_code=409)
    background_tasks.add_task(close_room, sessionmaker(bind=db.get_bind()), match_id, lease)
    return RedirectResponse(f"/partidas/{match_id}", status_code=303)


@router.get("/{match_id}/sala/consultar", response_class=HTMLResponse)
def inspect_room_page(match_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    room = db.get(ChampionshipRoom, match_id)
    if not room or not room.code:
        return _render_detail(match_id, request, db, error="Sala não encontrada.", status_code=404)
    code = room.code
    db.rollback()
    try:
        result = room_request("GET", f"/api/rooms/{code}")
        published = {key: result[key] for key in ("code", "status", "version", "snapshot", "created_at", "updated_at", "expires_at") if key in result}
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            room = db.get(ChampionshipRoom, match_id)
            if room:
                room.status = "expired"
                db.commit()
            return _render_detail(match_id, request, db, error="Sala expirada ou não encontrada.", status_code=404)
        return _render_detail(match_id, request, db, error="Não foi possível consultar a sala.", status_code=502)
    except (httpx.HTTPError, ValueError):
        return _render_detail(match_id, request, db, error="Não foi possível consultar a sala.", status_code=502)
    return templates.TemplateResponse(request, "matches/room_snapshot.html", {"app_name": "Volley Draw", "match_id": match_id, "published": published})


@router.get("/{match_id}/sala/status", response_class=HTMLResponse)
def room_status_page(match_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    recover_stalled_creation(db, match_id)
    match = get_match(db, match_id)
    return templates.TemplateResponse(request, "matches/_room.html", {"match": match, "room": db.get(ChampionshipRoom, match_id)})


@router.post("/{match_id}/presencas", response_class=HTMLResponse)
async def attendance_page(match_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    form = _last_form_values(await _urlencoded_form(request))
    try:
        set_attendance(
            db,
            match_id=match_id,
            player_id=int(form.get("player_id", "0")),
            present=form.get("present") == "true",
        )
    except (MatchNotFoundError, PlayerUnavailableError, ValueError):
        return _render_detail(match_id, request, db, error="Nao foi possivel atualizar presenca.", status_code=400)
    return RedirectResponse(f"/partidas/{match_id}", status_code=status.HTTP_303_SEE_OTHER)

@router.post("/{match_id}/presencas/todos", response_class=HTMLResponse)
async def all_attendance_page(match_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    form = _last_form_values(await _urlencoded_form(request))
    try:
        if latest_draw_for_match(db, match_id) is not None:
            return _render_detail(
                match_id,
                request,
                db,
                error="Partida ja sorteada nao permite alterar presencas em massa.",
                status_code=400,
            )
        set_all_attendance(db, match_id=match_id, present=form.get("present") == "true")
    except (MatchNotFoundError, ValueError):
        return _render_detail(match_id, request, db, error="Nao foi possivel atualizar presencas.", status_code=400)
    return RedirectResponse(f"/partidas/{match_id}", status_code=status.HTTP_303_SEE_OTHER)

@router.post("/{match_id}/sortear", response_class=HTMLResponse)
async def draw_match_page(match_id: int, request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> HTMLResponse:
    form_values = await _urlencoded_form(request)
    form = _last_form_values(form_values)
    try:
        force_together, force_apart = _advanced_groups(form_values)
        draw_match_teams(
            db,
            match_id=match_id,
            request=DrawRequest(
                players_per_team=_form_int(form.get("players_per_team"), 6),
                range=_form_int(form.get("range"), 2),
                force_together=force_together,
                force_apart=force_apart,
            ),
        )
    except MatchNotFoundError:
        return _render_index(request, db, error="Partida nao encontrada.", status_code=404)
    except DrawPayloadError as exc:
        message = "Marque pelo menos um jogador presente." if str(exc) == "match has no present players" else str(exc)
        return _render_detail(match_id, request, db, error=message, status_code=200)
    except DrawApiRejectedError as exc:
        return _render_detail(match_id, request, db, error=str(exc), status_code=200)
    except DrawApiError:
        return _render_detail(match_id, request, db, error="Nao foi possivel chamar a API externa de sorteio.", status_code=502)
    except ValueError:
        return _render_detail(match_id, request, db, error="Parametros de sorteio invalidos.", status_code=200)
    background_tasks.add_task(publish_room, sessionmaker(bind=db.get_bind()), match_id)
    return RedirectResponse(f"/partidas/{match_id}", status_code=status.HTTP_303_SEE_OTHER)

def _render_index(
    request: Request,
    db: Session,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "matches/index.html",
        {"app_name": "Volley Draw", "matches": list_matches(db), "error": error},
        status_code=status_code,
    )


def _render_detail(
    match_id: int,
    request: Request,
    db: Session,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    try:
        match = get_match(db, match_id)
    except MatchNotFoundError:
        return _render_index(request, db, error="Partida nao encontrada.", status_code=404)
    active_players = list_active_players(db)
    present_ids = present_player_ids(match)
    present_players = [player for player in active_players if player.id in present_ids]
    all_active_present = bool(active_players) and all(player.id in present_ids for player in active_players)
    suggested_players_per_team = min(6, len(present_ids)) if present_ids else 6
    latest_draw = latest_draw_for_match(db, match_id)
    teams = teams_for_match(db, match_id) if match.mode == "championship" else []
    games = list_games(db, match_id) if match.mode == "championship" else []
    return templates.TemplateResponse(
        request,
        "matches/detail.html",
        {
            "app_name": "Volley Draw",
            "match": match,
            "active_players": active_players,
            "present_ids": present_ids,
            "present_players": present_players,
            "all_active_present": all_active_present,
            "latest_draw": latest_draw,
            "championship_teams": teams,
            "championship_games": games,
            "championship_standings": standings(teams, games),
            "room": db.get(ChampionshipRoom, match_id) if match.mode == "championship" else None,
            "share_text": format_whatsapp_draw(match, latest_draw) if latest_draw else None,
            "suggested_players_per_team": suggested_players_per_team,
            "suggested_team_count": _team_count(len(present_ids), suggested_players_per_team),
            "error": error,
        },
        status_code=status_code,
    )


async def _urlencoded_form(request: Request) -> dict[str, list[str]]:
    body = (await request.body()).decode("utf-8")
    return parse_qs(body, keep_blank_values=True)


def _last_form_values(form: dict[str, list[str]]) -> dict[str, str]:
    return {key: values[-1] for key, values in form.items()}

def _form_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    parsed = float(value)
    if not parsed.is_integer():
        raise ValueError
    return int(parsed)


def _advanced_groups(form: dict[str, list[str]]) -> tuple[list[list[str]], list[list[str]]]:
    return (
        _groups_from_fields(form, "force_together_"),
        _groups_from_fields(form, "force_apart_"),
    )


def _groups_from_fields(form: dict[str, list[str]], prefix: str) -> list[list[str]]:
    groups: list[list[str]] = []
    for key in sorted(form):
        if not key.startswith(prefix):
            continue
        group = [value.strip() for value in form[key] if value.strip()]
        if len(group) >= 2:
            groups.append(group)
    return groups


def _team_count(player_count: int, players_per_team: int) -> int:
    if player_count <= 0:
        return 1
    return max(1, (player_count + players_per_team - 1) // players_per_team)




