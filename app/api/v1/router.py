from fastapi.routing import APIRouter

from app.modules.chats.controllers import router as chat_router
from app.modules.students.controllers import router as student_router
from app.modules.payments.controllers import router as payment_router
from app.modules.knowledge.controllers import router as knowledge_router
from app.modules.users.controllers import router as auth_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(chat_router)
api_router.include_router(student_router)
api_router.include_router(payment_router)
api_router.include_router(auth_router)
api_router.include_router(knowledge_router)
