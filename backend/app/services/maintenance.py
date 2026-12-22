"""Retention for high-volume observations. Orders, trades and cash stay forever.

Radar writes about 40 MB a day, which fills a 500 MB database in two weeks.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from app.models import (
    Instrument, InvestManagedOrder, MarketPriceBar, PaperCycleEvent, PaperOrder, Position,
    RadarHistoryPreparation, RadarRun, RetailPosition, SystemLogEntry,
)
from app.services.strategy.core import STRATEGY_TICKERS

logger = logging.getLogger(__name__)
RADAR_DAYS = 3
CYCLE_EVENT_DAYS = 7
INFO_LOG_DAYS = 30
UNUSED_HISTORY_DAYS = 3
BATCH = 200


async def prune(session, *, now: datetime | None = None) -> dict[str, int]:
    now = now or datetime.now(timezone.utc)
    removed = {"radar_runs": 0}
    # Snapshots cascade with their run. Small batches keep each transaction short.
    while True:
        ids = list(await session.scalars(select(RadarRun.id)
            .where(RadarRun.started_at < now - timedelta(days=RADAR_DAYS)).limit(BATCH)))
        if not ids:
            break
        await session.execute(delete(RadarRun).where(RadarRun.id.in_(ids)).execution_options(synchronize_session=False))
        await session.commit()
        removed["radar_runs"] += len(ids)
    # A cycle that changed an order is part of the trading record, so it stays.
    result = await session.execute(delete(PaperCycleEvent).where(
        PaperCycleEvent.recorded_at < now - timedelta(days=CYCLE_EVENT_DAYS),
        func.jsonb_array_length(PaperCycleEvent.transitions) == 0).execution_options(synchronize_session=False))
    removed["cycle_events"] = result.rowcount
    result = await session.execute(delete(SystemLogEntry).where(
        SystemLogEntry.created_at < now - timedelta(days=INFO_LOG_DAYS),
        SystemLogEntry.level == "info", SystemLogEntry.category.in_(["market_data", "news", "radar"]),
    ).execution_options(synchronize_session=False))
    removed["info_logs"] = result.rowcount
    await session.commit()
    # Measured from the newest sighting, so a laptop that slept for a week keeps
    # its history. A name that returns is simply downloaded again.
    newest = await session.scalar(select(func.max(RadarHistoryPreparation.last_seen_at)))
    removed["price_bars"] = 0
    if newest is not None:
        used = (select(Position.instrument_id).union(
            select(RetailPosition.instrument_id), select(PaperOrder.instrument_id), select(InvestManagedOrder.instrument_id)))
        unused = list(await session.execute(select(RadarHistoryPreparation.ticker, Instrument.id)
            .join(Instrument, Instrument.ticker == RadarHistoryPreparation.ticker)
            .where(RadarHistoryPreparation.last_seen_at < newest - timedelta(days=UNUSED_HISTORY_DAYS),
                   Instrument.ticker.not_in(STRATEGY_TICKERS), Instrument.id.not_in(used)).limit(BATCH)))
        if unused:
            result = await session.execute(delete(MarketPriceBar).where(
                MarketPriceBar.instrument_id.in_([row[1] for row in unused])).execution_options(synchronize_session=False))
            removed["price_bars"] = result.rowcount
            await session.execute(delete(RadarHistoryPreparation).where(
                RadarHistoryPreparation.ticker.in_([row[0] for row in unused])).execution_options(synchronize_session=False))
            await session.commit()
    logger.info("data_retention_completed removed=%s", removed)
    return removed
