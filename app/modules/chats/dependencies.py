from typing import Annotated

from fastapi import Depends

from app.integrations.llm.dependencies import LLMDep
from app.modules.chats.services import ChatService
from app.modules.students.dependencies import StudentServiceDep


def get_chat_service(llm: LLMDep, students: StudentServiceDep) -> ChatService:
    return ChatService(llm, students)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
