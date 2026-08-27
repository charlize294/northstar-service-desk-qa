from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from app.api import admin, auth, health, tickets, websocket
from app.config import Settings, get_settings
from app.database import SessionFactory, create_schema
from app.security import AuthenticationError
from app.services.auth import AuthorizationError, DuplicateUserError
from app.services.cache import MemoryCache, create_cache
from app.services.events import TicketEventManager
from app.services.seed import reset_demo_data, seed_demo_data
from app.services.tickets import TicketNotFoundError, UserNotFoundError
from app.web import routes as web_routes


def create_app(
    *,
    settings: Settings | None = None,
    session_factory: sessionmaker | None = None,
) -> FastAPI:
    runtime_settings = settings or get_settings()
    runtime_factory = session_factory or SessionFactory
    manages_database = session_factory is None

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.cache = await create_cache(runtime_settings.redis_url)
        try:
            if manages_database:
                create_schema()
                with runtime_factory() as session:
                    if runtime_settings.demo_data_reset_on_start:
                        reset_demo_data(session)
                    else:
                        with session.begin():
                            seed_demo_data(session)
            yield
        finally:
            await application.state.cache.close()

    application = FastAPI(
        title=runtime_settings.app_name,
        description="UI, API, contract, WebSocket, database, and CI automation portfolio.",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = runtime_settings
    application.state.session_factory = runtime_factory
    application.state.ticket_events = TicketEventManager()
    application.state.cache = MemoryCache()

    @application.exception_handler(AuthenticationError)
    async def authentication_error(_request: Request, exc: AuthenticationError):
        return JSONResponse(status_code=401, content={"detail": str(exc)})

    @application.exception_handler(AuthorizationError)
    async def authorization_error(_request: Request, exc: AuthorizationError):
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @application.exception_handler(DuplicateUserError)
    async def duplicate_user_error(_request: Request, exc: DuplicateUserError):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @application.exception_handler(TicketNotFoundError)
    async def ticket_not_found(_request: Request, exc: TicketNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(UserNotFoundError)
    async def user_not_found(_request: Request, exc: UserNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    application.include_router(health.router, prefix="/api")
    application.include_router(auth.router, prefix="/api")
    application.include_router(tickets.router, prefix="/api")
    application.include_router(admin.router, prefix="/api")
    application.include_router(websocket.router)
    application.mount(
        "/static",
        StaticFiles(directory=Path(__file__).resolve().parent / "static"),
        name="static",
    )
    application.include_router(web_routes.router)
    return application


app = create_app()
