import re
from typing import Any

from app.core.exceptions.errors import NotFoundError
from app.integrations.llm.base import ToolSpec
from app.modules.knowledge.schemas import SearchMode
from app.modules.knowledge.services import KnowledgeService
from app.modules.students.models import Student
from app.modules.students.services import StudentService

SEARCH_CENTER_INFO = ToolSpec(
    name="search_center_info",
    description="Search center rules: admission, schedule, syllabus, fees, refunds, exams.",
    parameters={
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
)

MONTH = {"type": "string", "description": "Month in YYYY-MM format, e.g. 2026-12."}

FIND_STUDENT = ToolSpec(
    name="find_student",
    description=(
        "Search students by full or partial name. Returns up to 10 students with roll, "
        "name and class. Use it to get the roll number."
    ),
    parameters={
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "required": ["name"],
    },
)

GET_FEE_STATUS = ToolSpec(
    name="get_fee_status",
    description="Fee, paid amount and due of one student for one month.",
    parameters={
        "type": "object",
        "properties": {"roll": {"type": "integer"}, "month": MONTH},
        "required": ["roll", "month"],
    },
)

LIST_DUE_STUDENTS = ToolSpec(
    name="list_due_students",
    description="All students who have not fully paid for a month, with the due amount.",
    parameters={
        "type": "object",
        "properties": {"month": MONTH},
        "required": ["month"],
    },
)

GET_MY_FEE_STATUS = ToolSpec(
    name="get_my_fee_status",
    description=(
        "The logged-in student's own fee, paid amount, due and status (paid or due) "
        "for one month. Takes no roll: it always answers for the person asking."
    ),
    parameters={
        "type": "object",
        "properties": {"month": MONTH},
        "required": ["month"],
    },
)

TOOLS = [FIND_STUDENT, GET_FEE_STATUS, LIST_DUE_STUDENTS, SEARCH_CENTER_INFO]
STUDENT_TOOLS = [GET_MY_FEE_STATUS, SEARCH_CENTER_INFO]


def tools_for(is_admin: bool) -> list[ToolSpec]:
    return TOOLS if is_admin else STUDENT_TOOLS


def _month(args: dict[str, Any]) -> str:
    month = str(args["month"])
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise ValueError("month must be in YYYY-MM format")
    return month


async def execute_tool(
    students: StudentService,
    knowledge: KnowledgeService,
    name: str,
    args: dict[str, Any],
    me: Student | None = None,
) -> dict[str, Any]:
    try:
        if name == "get_my_fee_status":
            if me is None:
                return {"error": "No student record is linked to your account."}
            status = await students.fee_status_of(me, _month(args))
            return status.model_dump(mode="json")
        if name == "search_center_info":
            hits = await knowledge.search(str(args["query"]), SearchMode.HYBRID, None, 3)
            return {"results": [h.model_dump() for h in hits]}
        if name == "find_student":
            found = await students.find_students(str(args["name"]))
            return {
                "students": [
                    {"roll": s.roll, "name": s.name, "class_level": s.class_level}
                    for s in found
                ]
            }
        if name == "get_fee_status":
            status = await students.get_fee_status(int(args["roll"]), _month(args))
            return status.model_dump(mode="json")
        if name == "list_due_students":
            due = await students.list_due_students(_month(args))
            return {"students": [d.model_dump(mode="json") for d in due]}
        return {"error": f"Unknown tool: {name}"}
    except (NotFoundError, KeyError, TypeError, ValueError) as exc:
        return {"error": str(exc)}