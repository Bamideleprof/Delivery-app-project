"""
FastAPI application entry point.

Run with: `uvicorn app.main:app --reload`
"""
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from sqlalchemy import select

from fastapi import FastAPI, Request, status, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.database import check_database_connection, dispose_engine, AsyncSessionLocal # <-- Adjust AsyncSessionLocal if needed
from app.models.settings import PlatformSettings

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.riders import router as riders_router
from app.api.orders import router as orders_router
from app.api.wallet import router as wallet_router
from app.api.webhooks import router as webhooks_router
from app.api.chat import router as chat_router
from app.websockets.handlers import order_chat_websocket, support_chat_websocket
from app.api.support import router as support_router
from app.api.ai import router as ai_router
from app.api import users

from app.workers.scheduler import shutdown_scheduler, start_scheduler
# slowapi 
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Startup and shutdown hooks.
    """
    logger.info("Starting %s [%s]", settings.APP_NAME, settings.APP_ENV)
    logger.info("Coverage: %s State", settings.COVERAGE_STATE)

    if not await check_database_connection():
        logger.critical("Database unreachable at %s", settings.DATABASE_URL)
        raise RuntimeError("Database connection failed at startup")

    logger.info("Database connection verified")
    
    # --- NEW: Seed Platform Settings ---
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(PlatformSettings).where(PlatformSettings.id == 1))
            existing_settings = result.scalar_one_or_none()
            
            if not existing_settings:
                db.add(PlatformSettings(id=1))
                await db.commit()
                logger.info("Seeded default platform settings (Commission: 10%, Min Withdrawal: 2000)")
            else:
                logger.info("Platform settings already exist")
    except Exception as e:
        logger.error(f"Failed to seed platform settings: {e}")
    # -----------------------------------

    start_scheduler()

    yield
    
    shutdown_scheduler()
    await dispose_engine()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.API_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# ---------- Routers ----------
api_prefix: str = f"/{settings.API_VERSION}"

app.include_router(auth_router, prefix=api_prefix)
app.include_router(riders_router, prefix=api_prefix)
app.include_router(admin_router, prefix=api_prefix)
app.include_router(orders_router, prefix=api_prefix)
app.include_router(wallet_router, prefix=api_prefix)
app.include_router(webhooks_router)
app.include_router(chat_router, prefix=api_prefix)
app.include_router(support_router, prefix=api_prefix)
app.include_router(ai_router, prefix=api_prefix)
app.include_router(users.router, prefix="/api/v1")

# Initialize limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],         #settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler — translate AppError into JSON responses
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    logger.warning(
        "AppError: %s | code=%s | path=%s | context=%s",
        exc.message,
        exc.code,
        request.url.path,
        exc.context,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "context": exc.context,
            }
        },
    )

# ---------- Routes ----------

@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    """Basic app metadata."""
    return {
        "app": settings.APP_NAME,
        "version": settings.API_VERSION,
        "env": settings.APP_ENV,
        "status": "running",
    }

@app.get("/health", tags=["system"])
async def health() -> JSONResponse:
    """
    Health check. Returns 200 if API and database are reachable,
    503 otherwise.
    """
    db_ok = await check_database_connection()
    payload = {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
    }
    return JSONResponse(
        status_code=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )
    
# ---------- WebSocket routes ----------

@app.websocket("/ws/orders/{order_id}")
async def ws_order_chat(
    websocket: WebSocket,
    order_id: str,
    token: str = "",
) -> None:
    """WebSocket for order chat. Authenticates via `?token=<JWT>` query param."""
    await order_chat_websocket(websocket, order_id, token)
    
@app.websocket("/ws/support/{session_id}")
async def ws_support_chat(websocket: WebSocket, session_id: str) -> None:
    await support_chat_websocket(websocket, session_id)