"""Keep the database inside its plan by removing observations nothing reads."""
import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.locks import hold_job_lock
from app.db.session import engine_options
from app.services.maintenance import prune
from app.workers.celery_app import celery_app

MAINTENANCE_LOCK_KEY = 4_100_008


@celery_app.task(name="maintenance.prune", time_limit=170)
def run() -> None:
    asyncio.run(_run())


async def _run() -> None:
    engine = create_async_engine(settings.sqlalchemy_database_url, **engine_options)
    factory = async_sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        async with hold_job_lock(engine, MAINTENANCE_LOCK_KEY) as locked:
            if locked:
                async with asyncio.timeout(150):
                    async with factory() as session:
                        await prune(session)
    finally:
        await engine.dispose()
