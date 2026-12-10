from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChampionshipRoom(Base):
    __tablename__ = "championship_rooms"

    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), primary_key=True)
    code: Mapped[str | None] = mapped_column(String(6), unique=True)
    encrypted_token: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="creating")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    published_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=-1)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pending_snapshot: Mapped[dict | None] = mapped_column(JSON)
    pending_revision: Mapped[int | None] = mapped_column(Integer)
    last_published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creation_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_id: Mapped[str | None] = mapped_column(String(32))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(String(40))
