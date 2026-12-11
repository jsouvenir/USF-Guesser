import enum
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GameMode(enum.StrEnum):
    daily = "daily"
    unlimited = "unlimited"


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint(
            "user_id IS NOT NULL OR guest_id IS NOT NULL", name="ck_game_has_player"
        ),
        CheckConstraint(
            "(mode = 'daily') = (daily_challenge_id IS NOT NULL)",
            name="ck_game_mode_challenge",
        ),
        UniqueConstraint("daily_challenge_id", "user_id", name="uq_game_daily_user"),
        UniqueConstraint("daily_challenge_id", "guest_id", name="uq_game_daily_guest"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    campus_id: Mapped[int] = mapped_column(ForeignKey("campuses.id"), index=True)
    mode: Mapped[GameMode] = mapped_column()
    daily_challenge_id: Mapped[int | None] = mapped_column(
        ForeignKey("daily_challenges.id")
    )
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    total_score: Mapped[int] = mapped_column(server_default="0")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
