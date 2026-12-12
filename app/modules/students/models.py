import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Student(Base, TimestampMixin):
    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Empty until the student gets a login account
    # user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), unique=True)
    roll: Mapped[int] = mapped_column(unique=True, index=True)
    name: Mapped[str] = mapped_column(String(length=100), index=True)
    class_level: Mapped[str] = mapped_column(String(length=10))  # SSC or HSC
    guardian_phone: Mapped[str] = mapped_column(String(length=20))
    monthly_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2))
