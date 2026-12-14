from fastapi import APIRouter, Depends

from app.integrations.llm.base import ChatMessage
from app.integrations.llm.dependencies import LLMDep
from app.modules.chats.dependencies import ChatServiceDep
from app.modules.chats.prompts import SYSTEM_PROMPT
from app.modules.chats.schemas import (
    AssistantResponse,
    ChatRequest,
    ChatResponse,
    ConversationRequest,
)
from app.modules.users.dependencies import (
    CurrentUserDep,
    get_current_user,
    require_admin,
)

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    dependencies=[Depends(get_current_user)],
)

admin_only = [Depends(require_admin)]


@router.get("/basic", dependencies=admin_only)
async def basic_call(llm: LLMDep) -> dict[str, str]:
    messages = [ChatMessage(role="user", content="Tell me a joke.")]
    reply = await llm.chat(system="", messages=messages)
    return {"reply": reply}


@router.post("/user", response_model=ChatResponse, dependencies=admin_only)
async def user_call(data: ChatRequest, llm: LLMDep) -> ChatResponse:
    messages = [ChatMessage(role="user", content=data.content)]
    reply = await llm.chat(system="", messages=messages)
    return ChatResponse(reply=reply)


@router.post("/system", response_model=ChatResponse, dependencies=admin_only)
async def system_call(data: ChatRequest, llm: LLMDep) -> ChatResponse:
    messages = [ChatMessage(role="user", content=data.content)]
    reply = await llm.chat(system=SYSTEM_PROMPT, messages=messages)
    return ChatResponse(reply=reply)


@router.post("/turns", response_model=ChatResponse, dependencies=admin_only)
async def turns_call(data: ConversationRequest, llm: LLMDep) -> ChatResponse:
    messages = [*data.history, ChatMessage(role="user", content=data.content)]
    reply = await llm.chat(system=SYSTEM_PROMPT, messages=messages)
    return ChatResponse(reply=reply)


@router.post("", response_model=AssistantResponse)
async def chat(data: ConversationRequest, service: ChatServiceDep, user: CurrentUserDep) -> AssistantResponse:
    return await service.reply(data, user)