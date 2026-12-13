from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.payments.repository import PaymentRepository
from app.modules.students.repository import StudentRepository
from app.modules.students.services import StudentService


def get_repository(session: SessionDep) -> StudentRepository:
    return StudentRepository(session)


def get_student_service(session: SessionDep) -> StudentService:
    return StudentService(StudentRepository(session), PaymentRepository(session))


Repository = Annotated[StudentRepository, Depends(get_repository)]
StudentServiceDep = Annotated[StudentService, Depends(get_student_service)]
