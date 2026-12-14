from fastapi import Depends, FastAPI
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions.handlers import register_exception_handlers
from app.db.session import SessionDep

from contextlib import asynccontextmanager

from starlette.routing import Route
from app.modules.mcp.server import mcp_asgi_app, session_manager


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with session_manager.run():
        yield 
    
app = FastAPI(title=get_settings().APP_NAME, lifespan=lifespan)  # replaces your app = line
#app.router.routes.append(Route("/mcp", endpoint=mcp_asgi_app))
register_exception_handlers(app)
app.include_router(api_router)

#Frontend
from fastapi.middleware.cors import CORSMiddleware
# CORS Configuration
origins = [
    "http://localhost:5173",       # React + Vite
    "http://127.0.0.1:5173",
    "http://localhost:3000",       # React
    "http://127.0.0.1:3000",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/health/db")
async def health_db(session: SessionDep) -> dict[str, str]:
    result = await session.execute(text("SELECT version();"))
    version = result.scalar_one()

    ext = await session.execute(
        text("SELECT extname FROM pg_extension WHERE extname = 'vector';")
    )
    has_vector = ext.scalar_one_or_none() is not None

    return {
        "database": "connected",
        "version": version,
        "has_vector": "yes" if has_vector else "no",
    }