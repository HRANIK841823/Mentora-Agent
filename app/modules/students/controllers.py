import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query, status
from app.core.exceptions.errors import ConflictError, ForbiddenError, NotFoundError
from app.modules.payments.dependencies import Repository as PaymentRepo
from app.modules.payments.schemas import PaymentResponse
from app.modules.students.dependencies import Repository
from app.modules.students.models import Student
from app.modules.students.repository import StudentRepository
from app.modules.students.schemas import (
    ClassLevel,
    MyPaymentCreate,
    StudentCreate,
    StudentEnroll,
    StudentResponse,
    StudentUpdate,
)
from app.modules.users.dependencies import (
    CurrentUserDep,
    get_current_user,
    require_admin,
)
from app.modules.users.models import Role
from app.modules.users.repository import UserRepository

#====================
#  AUTH DEPENENCY
#====================
router = APIRouter(
    prefix="/students",
    tags=["students"],
    dependencies=[Depends(get_current_user)], 
)

admin_only = [Depends(require_admin)]

FEES = {"SSC": Decimal("1500"), "HSC": Decimal("2000")} 


async def _get_or_404(repo: StudentRepository, student_id: uuid.UUID) -> Student:
    student = await repo.get(student_id)
    if student is None:
        raise NotFoundError("Student", str(student_id))
    return student


async def _my_student(user: CurrentUserDep, repo: Repository) -> Student:
    """The student record linked to the logged-in account."""
    student = await repo.get_by_user_id(user.id)
    if student is None:
        raise NotFoundError("Student record", user.email)
    return student


MyStudent = Annotated[Student, Depends(_my_student)]


#==================
# STUDENTS ROUTES
#==================



@router.post("/me", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def enroll(data: StudentEnroll, user: CurrentUserDep, repo: Repository):
    if user.role != Role.STUDENT:
        raise ForbiddenError("Only student accounts can enroll")
    if await repo.get_by_user_id(user.id):
        raise ConflictError("Student account", user.email)
    return await repo.create(
        {
            **data.model_dump(),
            "user_id": user.id,
            "roll": await repo.next_roll(),
            "monthly_fee": FEES[data.class_level],
        }
    )


@router.get("/me", response_model=StudentResponse)
async def my_profile(student: MyStudent):
    return student


@router.get("/me/payments", response_model=list[PaymentResponse])
async def my_payments(
    student: MyStudent,
    payments: PaymentRepo,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await payments.get_all(student.id, None, limit, offset)


@router.post(
    "/me/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED
)
async def pay_my_fee(data: MyPaymentCreate, student: MyStudent, payments: PaymentRepo):
    paid = await payments.total_paid(student.id, data.month)
    due = student.monthly_fee - paid
    if data.amount > due:
        raise ConflictError("Payment more than the due amount", f"due BDT {due}")
    return await payments.create(
        {"student_id": student.id, "month": data.month, "amount": data.amount}
    )

#==================
# ADMIN ROUTES
#==================
@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=admin_only,
)
async def create_student(payload: StudentCreate, repo: Repository):
    if await repo.get_by_roll(payload.roll):
        raise ConflictError("Student roll", str(payload.roll))
    return await repo.create(payload.model_dump())


@router.get("", response_model=list[StudentResponse], dependencies=admin_only)
async def list_students(
    repo: Repository,
    name: str | None = None,
    class_level: ClassLevel | None = None,
    fee_status: Literal["paid", "due"] | None = None,
    month: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    month = month or date.today().strftime("%Y-%m")
    return await repo.get_all(name, class_level, fee_status, month, limit, offset)


@router.get("/{student_id}", response_model=StudentResponse, dependencies=admin_only)
async def get_student(student_id: uuid.UUID, repo: Repository):
    return await _get_or_404(repo, student_id)


@router.patch("/{student_id}", response_model=StudentResponse, dependencies=admin_only)
async def update_student(
    student_id: uuid.UUID, payload: StudentUpdate, repo: Repository
):
    student = await _get_or_404(repo, student_id)
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "roll" in data and data["roll"] != student.roll:
        if await repo.get_by_roll(data["roll"]):
            raise ConflictError("Student roll", str(data["roll"]))
    return await repo.update(student, data)


@router.put(
    "/{student_id}/account",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=admin_only,
)
async def link_account(student_id: uuid.UUID, email: str, repo: Repository):
    student = await _get_or_404(repo, student_id)
    user = await UserRepository(repo.session).get_by_email(email.lower())
    if user is None:
        raise NotFoundError("User", email)
    owner = await repo.get_by_user_id(user.id)
    if owner and owner.id != student.id:
        raise ConflictError("Student account", email)
    await repo.update(student, {"user_id": user.id})


@router.delete(
    "/{student_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only
)
async def delete_student(student_id: uuid.UUID, repo: Repository):
    await repo.delete(await _get_or_404(repo, student_id))
