import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.payments.repository import PaymentRepository
from app.modules.students.models import Student
from app.modules.students.repository import StudentRepository
from app.modules.students.schemas import DueStudent, FeeStatus


class StudentService:
    def __init__(self, students: StudentRepository, payments: PaymentRepository) -> None:
        self.students = students
        self.payments = payments

    async def find_students(self, name: str) -> list[Student]:
        return await self.students.get_all(name=name, limit=10)

    async def get_by_user(self, user_id: uuid.UUID) -> Student | None:
        return await self.students.get_by_user_id(user_id)

    async def get_fee_status(self, roll: int, month: str) -> FeeStatus:
        student = await self.students.get_by_roll(roll)
        if student is None:
            raise NotFoundError("Student roll", str(roll))
        return await self.fee_status_of(student, month)

    async def fee_status_of(self, student: Student, month: str) -> FeeStatus:
        paid = await self.payments.total_paid(student.id, month)
        due = max(student.monthly_fee - paid, 0)
        return FeeStatus(
            roll=student.roll,
            name=student.name,
            month=month,
            monthly_fee=student.monthly_fee,
            paid=paid,
            due=due,
            status="paid" if due == 0 else "due",
        )

    async def list_due_students(self, month: str) -> list[DueStudent]:
        rows = await self.students.list_due(month)
        return [
            DueStudent(
                roll=s.roll,
                name=s.name,
                class_level=s.class_level,
                due=s.monthly_fee - paid,
            )
            for s, paid in rows
        ]
