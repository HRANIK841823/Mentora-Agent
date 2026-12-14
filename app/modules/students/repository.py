import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import FeePayment
from app.modules.students.models import Student


def _paid_in(month: str):
    return (
        select(func.coalesce(func.sum(FeePayment.amount), 0))
        .where(FeePayment.student_id == Student.id, FeePayment.month == month)
        .scalar_subquery()
    )


class StudentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, student_id: uuid.UUID) -> Student | None:
        return await self.session.get(Student, student_id)

    async def get_by_roll(self, roll: int) -> Student | None:
        return await self.session.scalar(select(Student).where(Student.roll == roll))

    async def get_by_user_id(self, user_id: uuid.UUID) -> Student | None:
        return await self.session.scalar(select(Student).where(Student.user_id == user_id))

    async def next_roll(self) -> int:
        return (await self.session.scalar(select(func.max(Student.roll))) or 0) + 1

    async def get_all(
        self,
        name: str | None = None,
        class_level: str | None = None,
        fee_status: str | None = None,
        month: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Student]:
        query = select(Student)
        if name:
            query = query.where(Student.name.icontains(name, autoescape=True))
        if class_level:
            query = query.where(Student.class_level == class_level)
        if fee_status == "due":
            query = query.where(_paid_in(month) < Student.monthly_fee)
        elif fee_status == "paid":
            query = query.where(_paid_in(month) >= Student.monthly_fee)
        query = query.order_by(Student.roll).limit(limit).offset(offset)
        return list(await self.session.scalars(query))

    async def list_due(self, month: str) -> list[tuple[Student, Decimal]]:
        paid = _paid_in(month)
        query = select(Student, paid).where(paid < Student.monthly_fee).order_by(Student.roll)
        return list((await self.session.execute(query)).all())

    async def create(self, data: dict) -> Student:
        student = Student(**data)
        self.session.add(student)
        await self.session.flush()
        await self.session.refresh(student)
        return student

    async def update(self, student: Student, data: dict) -> Student:
        for field, value in data.items():
            setattr(student, field, value)
        await self.session.flush()
        await self.session.refresh(student)  
        return student

    async def delete(self, student: Student) -> None:
        await self.session.delete(student)
        await self.session.flush()
