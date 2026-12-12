from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.students.repositorys import StudentRepository


def get_repository(session: SessionDep) -> StudentRepository:
    return StudentRepository(session)


Repository = Annotated[StudentRepository, Depends(get_repository)]
