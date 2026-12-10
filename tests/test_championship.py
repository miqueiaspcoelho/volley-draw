from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import Draw
from app.schemas.draw import DrawRequest
from app.services.championship import delete_game, list_games, save_game, standings, teams_for_match
from app.services.draws import DrawPayloadError, draw_match_teams
from app.services.matches import create_match


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_results_update_standings_and_block_redraw(db):
    match = create_match(db, datetime(2026, 1, 1), mode="championship")
    db.add(Draw(match_id=match.id, request_params={}, request_payload={}, response_payload={}, normalized_result={"teams": [{"team_name": name} for name in ["A", "B", "C"]]}))
    db.commit()
    game = save_game(db, match.id, "A", "B", 25, 20)
    rows = standings(teams_for_match(db, match.id), list_games(db, match.id))
    assert [(r["name"], r["points"], r["balance"]) for r in rows] == [("A", 3, 5), ("C", 0, 0), ("B", 0, -5)]
    with pytest.raises(DrawPayloadError):
        draw_match_teams(db, match.id, DrawRequest())
    save_game(db, match.id, "A", "B", 19, 25, game.id)
    assert standings(teams_for_match(db, match.id), list_games(db, match.id))[0]["name"] == "B"
    with pytest.raises(ValueError):
        save_game(db, match.id, "A", "B", 20, 20)
    delete_game(db, match.id, game.id)
    assert all(row["played"] == 0 for row in standings(teams_for_match(db, match.id), list_games(db, match.id)))


def test_casual_cannot_record_results(db):
    match = create_match(db, datetime(2026, 1, 1))
    assert match.mode == "casual"
    with pytest.raises(ValueError):
        save_game(db, match.id, "A", "B", 1, 0)
