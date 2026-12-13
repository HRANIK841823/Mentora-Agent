
"""Add demo data (run after migrations):
uv run python -m scripts.data.seed
"""

import asyncio
from datetime import date

from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.payments.models import FeePayment
from app.modules.students.models import Student
from app.modules.users.models import User  # noqa: F401


STUDENTS_DATA = [
    # roll, name, class_level, guardian_phone, monthly_fee, paid_amount
    (101, "Rafi Ahmed", "SSC", "01700000001", 1500, 1500),
    (102, "Nusrat Jahan", "HSC", "01700000002", 2000, 1000),
    (103, "Tanvir Hasan", "SSC", "01700000003", 1500, 0),
    (104, "Ayesha Rahman", "HSC", "01700000004", 2500, 2500),
    (105, "Sakib Hossain", "SSC", "01700000005", 1800, 500),
    (106, "Mim Akter", "HSC", "01700000006", 2200, 0),
    (107, "Fahim Ahmed", "SSC", "01700000007", 1500, 1500),
    (108, "Sumaiya Islam", "HSC", "01700000008", 3000, 2000),
    (109, "Rakib Hasan", "SSC", "01700000009", 1700, 0),
    (110, "Jannatul Ferdous", "HSC", "01700000010", 2500, 2500),
    (111, "Imran Hossain", "SSC", "01700000011", 2000, 1000),
    (112, "Tania Sultana", "HSC", "01700000012", 1800, 0),
    (113, "Mahmudul Hasan", "SSC", "01700000013", 1600, 800),
    (114, "Sadia Islam", "HSC", "01700000014", 2800, 2800),
    (115, "Arif Rahman", "SSC", "01700000015", 2000, 500),
]


async def main() -> None:
    async with SessionLocal() as session:

        existing = await session.scalar(select(Student).limit(1))

        if existing:
            print("Demo data already exists. Skipping seed.")
            return

        month = date.today().strftime("%Y-%m")

        students = []
        for roll, name, level, phone, fee, paid in STUDENTS_DATA:
            student = Student(
                roll=roll,
                name=name,
                class_level=level,
                guardian_phone=phone,
                monthly_fee=fee,
            )
            students.append((student, paid))

        session.add_all([student for student, _ in students])
        await session.flush()

        payments = []

        for student, paid_amount in students:
            if paid_amount > 0:
                payments.append(
                    FeePayment(
                        student_id=student.id,
                        month=month,
                        amount=paid_amount,
                    )
                )

        session.add_all(payments)
        await session.commit()

        print(f"Successfully added {len(students)} students.")
        print(f"Successfully added {len(payments)} payment records.")
        print(f"Payment month: {month}")


if __name__ == "__main__":
    asyncio.run(main())
