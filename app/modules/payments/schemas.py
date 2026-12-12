import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"  # example: 2026-12


class PaymentCreate(BaseModel):
    student_id: uuid.UUID
    month: str = Field(pattern=MONTH_PATTERN)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class PaymentUpdate(BaseModel):
    month: str | None = Field(default=None, pattern=MONTH_PATTERN)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    month: str
    amount: Decimal
    created_at: datetime
    updated_at: datetime
