from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChampionshipGame, Match
from app.services.draws import latest_draw_for_match
from app.services.matches import get_match


def teams_for_match(db: Session, match_id: int) -> list[str]:
    draw = latest_draw_for_match(db, match_id)
    return [str(team.get("team_name") or "") for team in draw.normalized_result.get("teams", [])] if draw else []


def list_games(db: Session, match_id: int) -> list[ChampionshipGame]:
    return list(db.scalars(select(ChampionshipGame).where(ChampionshipGame.match_id == match_id).order_by(ChampionshipGame.id)))


def save_game(db: Session, match_id: int, team_a: str, team_b: str, score_a: int, score_b: int, game_id: int | None = None) -> ChampionshipGame:
    db.scalar(select(Match.id).where(Match.id == match_id).with_for_update())
    match = get_match(db, match_id)
    teams = teams_for_match(db, match_id)
    if match.mode != "championship" or team_a not in teams or team_b not in teams or team_a == team_b or min(score_a, score_b) < 0 or score_a == score_b:
        raise ValueError("Escolha times diferentes e informe placares válidos, sem empate.")
    game = db.get(ChampionshipGame, game_id) if game_id is not None else ChampionshipGame(match_id=match_id)
    if game is None or game.match_id != match_id:
        raise ValueError("Jogo não encontrado.")
    game.team_a, game.team_b, game.score_a, game.score_b = team_a, team_b, score_a, score_b
    db.add(game)
    from app.services.rooms import mark_changed
    mark_changed(db, match_id)
    db.commit()
    return game


def delete_game(db: Session, match_id: int, game_id: int) -> None:
    db.scalar(select(Match.id).where(Match.id == match_id).with_for_update())
    game = db.get(ChampionshipGame, game_id)
    if game is None or game.match_id != match_id or get_match(db, match_id).mode != "championship":
        raise ValueError("Jogo não encontrado.")
    db.delete(game)
    from app.services.rooms import mark_changed
    mark_changed(db, match_id)
    db.commit()


def standings(teams: list[str], games: list[ChampionshipGame]) -> list[dict]:
    rows = {name: {"name": name, "played": 0, "wins": 0, "losses": 0, "scored": 0, "conceded": 0, "balance": 0, "points": 0} for name in teams}
    for game in games:
        for team, scored, conceded in ((game.team_a, game.score_a, game.score_b), (game.team_b, game.score_b, game.score_a)):
            row = rows[team]
            row["played"] += 1
            row["scored"] += scored
            row["conceded"] += conceded
            row["balance"] += scored - conceded
            row["wins" if scored > conceded else "losses"] += 1
            row["points"] += 3 if scored > conceded else 0
    result = sorted(rows.values(), key=lambda row: (-row["points"], -row["balance"], -row["scored"], row["name"].casefold(), row["name"]))
    previous = None
    for index, row in enumerate(result, 1):
        criteria = (row["points"], row["balance"], row["scored"])
        if criteria != previous:
            position = index
            previous = criteria
        row["position"] = position
    return result
