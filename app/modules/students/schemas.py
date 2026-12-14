import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from app.modules.payments.schemas import MONTH_PATTERN

ClassLevel = Literal["SSC", "HSC"]


class StudentEnroll(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    class_level: ClassLevel
    guardian_phone: str = Field(min_length=11, max_length=20)

class MyPaymentCreate(BaseModel):
    month: str = Field(pattern=MONTH_PATTERN)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

class StudentCreate(BaseModel):
    roll: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=100)
    class_level: ClassLevel
    guardian_phone: str = Field(min_length=11, max_length=20)
    monthly_fee: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

class StudentUpdate(BaseModel):
    roll: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=2, max_length=100)
    class_level: ClassLevel | None = None
    guardian_phone: str | None = Field(default=None, min_length=11, max_length=20)
    monthly_fee: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    roll: int
    name: str
    class_level: str
    guardian_phone: str
    monthly_fee: Decimal
    created_at: datetime
    updated_at: datetime

class FeeStatus(BaseModel):
    roll: int
    name: str
    month: str
    monthly_fee: Decimal
    paid: Decimal
    due: Decimal
    status: Literal["paid", "due"]

class DueStudent(BaseModel):
    roll: int
    name: str
    class_level: str
    due: Decimal
