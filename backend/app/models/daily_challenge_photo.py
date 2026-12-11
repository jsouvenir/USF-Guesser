from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DailyChallengePhoto(Base):
    __tablename__ = "daily_challenge_photos"
    __table_args__ = (
        CheckConstraint("round_number BETWEEN 1 AND 3", name="ck_round_number_range"),
        UniqueConstraint("daily_challenge_id", "photo_id", name="uq_challenge_photo"),
    )

    daily_challenge_id: Mapped[int] = mapped_column(
        ForeignKey("daily_challenges.id"), primary_key=True
    )
    round_number: Mapped[int] = mapped_column(primary_key=True)
    photo_id: Mapped[int] = mapped_column(ForeignKey("photos.id"), index=True)
