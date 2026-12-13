import json
from typing import Any

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import (
    StreamableHTTPASGIApp,
    StreamableHTTPSessionManager,
)
from mcp.shared.exceptions import MCPError

import app.db.all_models  # noqa: F401  (loads all tables)
from app.db.session import SessionLocal
from app.integrations.embeddings.dependencies import get_embedding_client
from app.modules.chats.tools import TOOLS, execute_tool
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.services import KnowledgeService
from app.modules.payments.repository import PaymentRepository
from app.modules.students.repository import StudentRepository
from app.modules.students.services import StudentService

STUDENT_URI = "center://students/"


def student_service(session) -> StudentService:
    return StudentService(StudentRepository(session), PaymentRepository(session))


def student_data(s) -> dict[str, Any]:
    return {
        "roll": s.roll,
        "name": s.name,
        "class_level": s.class_level,
        "monthly_fee": str(s.monthly_fee),
    }


async def list_tools(ctx, params) -> types.ListToolsResult:
    tools = [
        types.Tool(
            name=spec.name,
            description=spec.description,
            input_schema=spec.parameters,
        )
        for spec in TOOLS
    ]
    return types.ListToolsResult(tools=tools)


async def call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
    async with SessionLocal() as session:
        knowledge = KnowledgeService(
            KnowledgeRepository(session), get_embedding_client()
        )
        result: dict[str, Any] = await execute_tool(
            student_service(session), knowledge, params.name, params.arguments or {}
        )
    return types.CallToolResult(
        content=[types.TextContent(text=json.dumps(result, ensure_ascii=False))],
        is_error="error" in result,
    )


async def list_resources(ctx, params) -> types.ListResourcesResult:
    async with SessionLocal() as session:
        students = await StudentRepository(session).get_all(limit=50)
    return types.ListResourcesResult(
        resources=[
            types.Resource(
                uri=f"{STUDENT_URI}{s.roll}",
                name=s.name,
                mime_type="application/json",
            )
            for s in students
        ]
    )


async def list_resource_templates(ctx, params) -> types.ListResourceTemplatesResult:
    template = types.ResourceTemplate(
        uri_template=f"{STUDENT_URI}{{roll}}",
        name="student",
        description="One student (roll, name, class, monthly fee) as JSON.",
        mime_type="application/json",
    )
    return types.ListResourceTemplatesResult(resource_templates=[template])


async def read_resource(
    ctx, params: types.ReadResourceRequestParams
) -> types.ReadResourceResult:
    roll = params.uri.removeprefix(STUDENT_URI)
    if not params.uri.startswith(STUDENT_URI) or not roll.isdecimal():
        raise MCPError(-32002, f"Unknown resource: {params.uri}")
    async with SessionLocal() as session:
        student = await StudentRepository(session).get_by_roll(int(roll))
    if student is None:
        raise MCPError(-32002, f"No student with roll {roll}")
    return types.ReadResourceResult(
        contents=[
            types.TextResourceContents(
                uri=params.uri,
                mime_type="application/json",
                text=json.dumps(student_data(student), ensure_ascii=False),
            )
        ]
    )


REMINDER_PROMPT = types.Prompt(
    name="fee_reminder_sms",
    description="Draft a fee reminder SMS in Bangla for a guardian.",
    arguments=[
        types.PromptArgument(name="roll", required=True),
        types.PromptArgument(name="month", required=True),
    ],
)


async def list_prompts(ctx, params) -> types.ListPromptsResult:
    return types.ListPromptsResult(prompts=[REMINDER_PROMPT])


async def get_prompt(
    ctx, params: types.GetPromptRequestParams
) -> types.GetPromptResult:
    if params.name != REMINDER_PROMPT.name:
        raise MCPError(-32602, f"Unknown prompt: {params.name}")
    args = params.arguments or {}
    if "roll" not in args or "month" not in args:
        raise MCPError(-32602, "Both roll and month are required")
    text = (
        f"Call get_fee_status for roll {args['roll']} and month {args['month']}. "
        "If there is a due, write a short, polite SMS in Bangla to the guardian "
        "with the student's name, the month and the due amount in BDT. "
        "If nothing is due, say that no reminder is needed."
    )
    return types.GetPromptResult(
        messages=[
            types.PromptMessage(role="user", content=types.TextContent(text=text))
        ]
    )


server = Server(
    "mentora",
    on_list_tools=list_tools,
    on_call_tool=call_tool,
    on_list_resources=list_resources,
    on_list_resource_templates=list_resource_templates,
    on_read_resource=read_resource,
    on_list_prompts=list_prompts,
    on_get_prompt=get_prompt,
)

session_manager = StreamableHTTPSessionManager(app=server)
mcp_asgi_app = StreamableHTTPASGIApp(session_manager)