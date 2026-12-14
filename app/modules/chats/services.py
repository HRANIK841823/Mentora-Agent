from typing import Any

from app.integrations.llm.base import ChatMessage, LLMProvider
from app.modules.chats.prompts import build_assistant_prompt
from app.modules.chats.schemas import AssistantResponse, ConversationRequest
from app.modules.chats.tools import execute_tool, tools_for
from app.modules.knowledge.services import KnowledgeService
from app.modules.students.services import StudentService
from app.modules.users.models import Role, User


class ChatService:
    def __init__(
        self, llm: LLMProvider, students: StudentService, knowledge: KnowledgeService
    ) -> None:
        self.llm = llm
        self.students = students
        self.knowledge = knowledge

    async def reply(self, data: ConversationRequest, user: User) -> AssistantResponse:
        is_admin = user.role == Role.ADMIN
        tools = tools_for(is_admin)
        allowed = {tool.name for tool in tools}
        # The caller's own student record: decided here from the login, never by the model
        me = None if is_admin else await self.students.get_by_user(user.id)

        # The provider calls this every time the model asks for a tool
        async def run_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
            if name not in allowed:
                return {"error": "You are not allowed to access this information."}
            return await execute_tool(self.students, self.knowledge, name, args, me=me)

        messages = [*data.history, ChatMessage(role="user", content=data.content)]
        result = await self.llm.chat_with_tools(
            system=build_assistant_prompt(is_admin=is_admin, student=me),
            messages=messages,
            tools=tools,
            run_tool=run_tool,
        )
        return AssistantResponse(reply=result.text, tool_calls=result.tool_calls)