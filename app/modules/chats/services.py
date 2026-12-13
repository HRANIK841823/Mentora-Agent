from datetime import date
from typing import Any

from app.integrations.llm.base import ChatMessage, LLMProvider
from app.modules.chats.prompts import ASSISTANT_PROMPT
from app.modules.chats.schemas import AssistantResponse, ConversationRequest
from app.modules.chats.tools import TOOLS, execute_tool
from app.modules.students.services import StudentService
from app.modules.knowledge.services import KnowledgeService
class ChatService:
    def __init__(self, llm: LLMProvider, students: StudentService, knowledge: KnowledgeService) -> None:
        self.llm = llm
        self.students = students
        self.knowledge = knowledge

    async def reply(self, data: ConversationRequest) -> AssistantResponse:
        messages = [*data.history, ChatMessage(role="user", content=data.content)]
        result = await self.llm.chat_with_tools(
            system=ASSISTANT_PROMPT.format(today=date.today()),
            messages=messages,
            tools=TOOLS,
            run_tool=self.run_tool,
        )
        return AssistantResponse(reply=result.text, tool_calls=result.tool_calls)

    # THE PROVIDER CALLS THIS EVERY TIME THE MODEL ASKS FOR A TOOL
    async def run_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        return await execute_tool(self.students, self.knowledge, name, args)
