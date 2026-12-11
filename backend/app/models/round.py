from datetime import datetime

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Round(Base):
    __tablename__ = "rounds"

    __table_args__ = (
        UniqueConstraint("game_id", "round_number", name="uq_round_game_number"),
        CheckConstraint("round_number >= 1", name="ck_round_number_positive"),
        CheckConstraint("score BETWEEN 0 AND 5000", name="ck_round_score_range"),
        CheckConstraint(
            "(guessed_at IS NULL) = (score IS NULL)", name="ck_round_guess_complete"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    round_number: Mapped[int] = mapped_column()
    photo_id: Mapped[int] = mapped_column(ForeignKey("photos.id"), index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    guess_location: Mapped[WKBElement | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    distance_m: Mapped[float | None] = mapped_column()
    score: Mapped[int | None] = mapped_column()
    guessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
