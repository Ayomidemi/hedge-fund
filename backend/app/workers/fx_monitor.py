"""Independent paper FX watchdog and daily valuation. Never places orders."""
import asyncio
import logging
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.models import FxAccount, FxDailyMark, FxTrade
from app.services.fx import POLICY, profit
from app.services.fx_automation import NY, current
from app.services.fx_practice import observe
from app.services.fx_quotes import prices

LAGOS = ZoneInfo("Africa/Lagos")
logger = logging.getLogger(__name__)


def assess(account, trades, board, now):
    alerts = set()
    marks = {}
    managed = account.trading_mode == "automatic" or any(t.origin == "automatic" for t in trades)
    if managed and (not account.last_cycle_at or now-account.last_cycle_at > timedelta(seconds=60)):
        alerts.add("worker_overdue")
    local = now.astimezone(NY)
    weekend = (local.weekday() == 5 or (local.weekday() == 4 and local.hour >= 17)
               or (local.weekday() == 6 and local.hour < 17))
    if managed and not weekend and not any(current(q, now) for q in board.values()):
        alerts.add("feed_stale")
    for trade in trades:
        if trade.origin == "automatic" and now-trade.opened_at > timedelta(hours=POLICY["max_hours"], minutes=1):
            alerts.add("exit_overdue")
        q = board.get(trade.pair)
        if not current(q, now) or q.as_of < trade.entry_as_of:
            alerts.add("unpriced_position")
            continue
        marks[trade.pair] = dict(id=str(trade.id), as_of=q.as_of.isoformat(), bid=str(q.bid), ask=str(q.ask),
            usd_bid=str(q.usd_bid), usd_ask=str(q.usd_ask), pnl=str(profit(trade, q)),
            conversion_at=q.conversion_at.isoformat() if q.conversion_at else None)
    return alerts, marks


async def check(factory=AsyncSessionLocal):
    alerts = set()
    async with factory() as s:
        await s.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        at = await s.scalar(select(func.now()))
        accounts = list(await s.scalars(select(FxAccount)))
        opened = defaultdict(list)
        for trade in await s.scalars(select(FxTrade).where(FxTrade.closed_at.is_(None))):
            opened[trade.owner_id].append(trade)
        realized = dict((await s.execute(select(FxTrade.owner_id, func.sum(FxTrade.realized_usd))
            .where(FxTrade.closed_at.is_not(None)).group_by(FxTrade.owner_id))).all())
        board = await prices(s, stream_only=True)
        now = datetime.now(timezone.utc)
        for a in accounts:
            trades = opened[a.owner_id]
            issues, marks = assess(a, trades, board, now)
            alerts.update(issues)
            if len(marks) != len(trades):
                continue
            balance = a.starting_cash + realized.get(a.owner_id, 0)
            equity = balance + sum(profit(t, board[t.pair]) for t in trades)
            values = dict(as_of=at, balance=balance, equity=equity, marks=marks)
            stmt = insert(FxDailyMark).values(owner_id=a.owner_id, day=at.astimezone(LAGOS).date(), **values)
            await s.execute(stmt.on_conflict_do_update(index_elements=["owner_id","day"], set_=values,
                                                       where=FxDailyMark.as_of < at))
        await s.commit()
    return alerts


async def once():
    try:
        issues = await check()
        if issues:
            logger.error("FX ALERT %s", ", ".join(sorted(issues)))
        # Valuation is committed before the independent practice transaction.
        try:
            await asyncio.wait_for(observe(AsyncSessionLocal), timeout=10)
        except Exception:
            logger.exception("FX practice observation failed")
            return 1
        if issues:
            return 1
        logger.info("FX monitoring check passed")
        return 0
    finally:
        await engine.dispose()


def monitor():
    # A hung database driver must not suppress the watchdog itself.
    import subprocess
    while True:
        started = time.monotonic()
        try:
            result = subprocess.run([sys.executable, "-m", "app.workers.fx_monitor", "--once"], timeout=40)
            if result.returncode:
                logger.error("FX ALERT Check failed. Inspect worker and feed health.")
        except subprocess.TimeoutExpired:
            logger.error("FX ALERT Monitoring database timeout")
        time.sleep(max(1, 30 - (time.monotonic() - started)))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not settings.tiingo_fx_stream_enabled:
        logger.warning("FX stream is disabled")
        sys.exit(2 if "--once" in sys.argv else 0)
    if "--once" in sys.argv:
        sys.exit(asyncio.run(once()))
    monitor()
