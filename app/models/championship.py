from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChampionshipGame(Base):
    __tablename__ = "championship_games"
    __table_args__ = (
        CheckConstraint("team_a != team_b", name="ck_championship_games_distinct_teams"),
        CheckConstraint("score_a >= 0 AND score_b >= 0 AND score_a != score_b", name="ck_championship_games_scores"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False, index=True)
    team_a: Mapped[str] = mapped_column(String(200), nullable=False)
    team_b: Mapped[str] = mapped_column(String(200), nullable=False)
    score_a: Mapped[int] = mapped_column(Integer, nullable=False)
    score_b: Mapped[int] = mapped_column(Integer, nullable=False)
