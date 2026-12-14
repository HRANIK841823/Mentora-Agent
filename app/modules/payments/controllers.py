import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.exceptions.errors import NotFoundError
from app.modules.payments.dependencies import Repository
from app.modules.payments.models import FeePayment
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.schemas import (
    MONTH_PATTERN,
    PaymentCreate,
    PaymentResponse,
    PaymentUpdate,
)
from app.modules.students.repository import StudentRepository
from app.modules.users.dependencies import require_admin

router = APIRouter(
    prefix="/payments",
    tags=["payments"],
    dependencies=[Depends(require_admin)],  # every route is admin only
)


async def _get_or_404(repo: PaymentRepository, payment_id: uuid.UUID) -> FeePayment:
    payment = await repo.get(payment_id)
    if payment is None:
        raise NotFoundError("Payment", str(payment_id))
    return payment


@router.post("", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(payload: PaymentCreate, repo: Repository):
    if await StudentRepository(repo.session).get(payload.student_id) is None:
        raise NotFoundError("Student", str(payload.student_id))
    return await repo.create(payload.model_dump())


@router.get("", response_model=list[PaymentResponse])
async def list_payments(
    repo: Repository,
    student_id: uuid.UUID | None = None,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await repo.get_all(student_id, month, limit, offset)


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: uuid.UUID, repo: Repository):
    return await _get_or_404(repo, payment_id)


@router.patch("/{payment_id}", response_model=PaymentResponse)
async def update_payment(
    payment_id: uuid.UUID, payload: PaymentUpdate, repo: Repository
):
    payment = await _get_or_404(repo, payment_id)
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    return await repo.update(payment, data)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(payment_id: uuid.UUID, repo: Repository):
    await repo.delete(await _get_or_404(repo, payment_id))