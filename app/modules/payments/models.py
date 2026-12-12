import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class FeePayment(Base, TimestampMixin):
    __tablename__ = "fee_payments"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True
    )
    month: Mapped[str] = mapped_column(String(length=7), index=True)  # "2026-12"
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
