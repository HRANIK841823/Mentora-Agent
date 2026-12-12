import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import FeePayment


class PaymentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, payment_id: uuid.UUID) -> FeePayment | None:
        return await self.session.get(FeePayment, payment_id)

    async def get_all(
        self,
        student_id: uuid.UUID | None = None,
        month: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[FeePayment]:
        query = select(FeePayment)
        if student_id:
            query = query.where(FeePayment.student_id == student_id)
        if month:
            query = query.where(FeePayment.month == month)
        query = query.order_by(FeePayment.created_at.desc()).limit(limit).offset(offset)
        return list(await self.session.scalars(query))

    async def total_paid(self, student_id: uuid.UUID, month: str) -> Decimal:
        query = select(func.coalesce(func.sum(FeePayment.amount), 0)).where(
            FeePayment.student_id == student_id, FeePayment.month == month
        )
        return await self.session.scalar(query)

    async def create(self, data: dict) -> FeePayment:
        payment = FeePayment(**data)
        self.session.add(payment)
        await self.session.flush()
        await self.session.refresh(payment)
        return payment

    async def update(self, payment: FeePayment, data: dict) -> FeePayment:
        for field, value in data.items():
            setattr(payment, field, value)
        await self.session.flush()
        await self.session.refresh(payment)
        return payment

    async def delete(self, payment: FeePayment) -> None:
        await self.session.delete(payment)
        await self.session.flush()
