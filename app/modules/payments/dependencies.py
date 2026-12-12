from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.payments.repositorys import PaymentRepository


def get_repository(session: SessionDep) -> PaymentRepository:
    return PaymentRepository(session)


Repository = Annotated[PaymentRepository, Depends(get_repository)]
