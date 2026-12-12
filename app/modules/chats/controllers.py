from fastapi import APIRouter,Depends

from pydantic import BaseModel,Field

from app.integrations.llm.base import ChatMessage
from app.integrations.llm.dependencies import LLMDep
from app.modules.chats.prompts import SYSTEM_PROMPT


router=APIRouter(prefix="/chats",tags=["chats"])

@router.get('./basic')
async def basic_chat(llm: LLMDep)-> dict[str, str]:
    messages=[
        ChatMessage(role="user",content="Tell me a joke.")
    ]
    reply=await llm.chat(system="",messages=messages)
    return {"reply": reply}
