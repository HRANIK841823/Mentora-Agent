import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.students.dependencies import Repository
from app.modules.students.models import Student
from app.modules.students.repository import StudentRepository
from app.modules.students.schemas import (
    ClassLevel,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
from app.modules.users.dependencies import get_current_user, require_admin

router = APIRouter(
    prefix="/students",
    tags=["students"],
    dependencies=[Depends(get_current_user)],  # every route needs login
)

admin_only = [Depends(require_admin)]


async def _get_or_404(repo: StudentRepository, student_id: uuid.UUID) -> Student:
    student = await repo.get(student_id)
    if student is None:
        raise NotFoundError("Student", str(student_id))
    return student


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


@router.get("", response_model=list[StudentResponse])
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


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(student_id: uuid.UUID, repo: Repository):
    return await _get_or_404(repo, student_id)


@router.patch(
    "/{student_id}", response_model=StudentResponse, dependencies=admin_only
)
async def update_student(
    student_id: uuid.UUID, payload: StudentUpdate, repo: Repository
):
    student = await _get_or_404(repo, student_id)
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "roll" in data and data["roll"] != student.roll:
        if await repo.get_by_roll(data["roll"]):
            raise ConflictError("Student roll", str(data["roll"]))
    return await repo.update(student, data)


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=admin_only,
)
async def delete_student(student_id: uuid.UUID, repo: Repository):
    await repo.delete(await _get_or_404(repo, student_id))