import enum
from datetime import datetime
from typing import Any

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, false, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Difficulty(enum.StrEnum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class PhotoStatus(enum.StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class PhotoSource(enum.StrEnum):
    admin = "admin"
    submission = "submission"


class Photo(Base):
    __tablename__ = "photos"

    __table_args__ = (
        CheckConstraint(
            "status != 'approved' OR difficulty IS NOT NULL",
            name="approved_has_difficulty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    campus_id: Mapped[int] = mapped_column(ForeignKey("campuses.id"), index=True)
    s3_key: Mapped[str] = mapped_column(String(500))
    location: Mapped[WKBElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    difficulty: Mapped[Difficulty | None] = mapped_column()
    status: Mapped[PhotoStatus] = mapped_column(server_default="pending", index=True)
    source: Mapped[PhotoSource] = mapped_column()
    unlimited_eligible: Mapped[bool] = mapped_column(server_default=false())
    submitted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    exif_location: Mapped[WKBElement | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    flags: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    reject_reason: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
