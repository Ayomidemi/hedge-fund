import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.services.market_data.tiingo_stream import run_tiingo_streams
from app.services.realtime.connection_manager import connection_manager
from app.services.realtime.redis_bus import subscribe_events
from app.services.fx import FxError
from app.services.fx_automation import run_forever as run_fx_automation
from app.services.paper_fund.engine import PaperFundError
from app.services.portfolio.operating_core import CapitalValidationError, TradeRiskApprovalError

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s:%(message)s",
)

logger = logging.getLogger(__name__)


async def _forward_platform_events() -> None:
    """Relay Redis pub/sub events to connected WebSocket clients.

    Reconnects with backoff so the API stays healthy when Redis is down —
    the platform just isn't live until it returns.
    """
    while True:
        try:
            async for event in subscribe_events():
                await connection_manager.dispatch(event)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "platform_event_listener_reconnecting", extra={"error": str(exc)}
            )
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(_forward_platform_events())]
    if settings.tiingo_stream_enabled:
        logger.info("tiingo_streams_starting")
        tasks.append(asyncio.create_task(run_tiingo_streams()))
    if settings.tiingo_fx_stream_enabled:
        tasks.append(asyncio.create_task(run_fx_automation()))
    yield
    for task in tasks:
        task.cancel()
    for task in tasks:
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.exception_handler(FxError)
@app.exception_handler(CapitalValidationError)
@app.exception_handler(TradeRiskApprovalError)
@app.exception_handler(PaperFundError)
async def capital_validation_error(_request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": settings.app_name}
