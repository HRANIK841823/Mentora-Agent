from fastapi.routing import APIRouter

from app.modules.chats.controllers import router as chat_router
api_router = APIRouter(prefix="/api/v1")

api_router.include_router(chat_router)