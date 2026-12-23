"""FX paper prices. A configured stream never falls back to daily prices."""
import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR
from time import monotonic

from pydantic import BaseModel
from sqlalchemy import select

from app.core.config import settings
from app.core.fx_pairs import PAIRS
from app.models import FxRate
from app.services.market_data.fx_provider import fetch_usd_ngn_rate

DAILY_AGE = timedelta(hours=26)
STREAM_AGE = timedelta(seconds=60)
_refresh_lock = asyncio.Lock()
_cached_daily = None
_next_fetch = 0.0


class Quote(BaseModel):
    pair: str
    source: str
    as_of: datetime | None = None
    bid: Decimal | None = None
    ask: Decimal | None = None

    # USD received per unit of positive P/L or needed per unit of loss.
    usd_bid: Decimal = Decimal(1)
    usd_ask: Decimal = Decimal(1)
    conversion_at: datetime | None = None

    def usable(self, now):
        lifetime = STREAM_AGE if self.source == "stream" else DAILY_AGE
        return (self.bid is not None and self.ask is not None and self.as_of is not None
                and timedelta(0) <= now - self.as_of <= lifetime
                and (self.conversion_at is None or timedelta(0) <= now - self.conversion_at <= lifetime))


def _price(raw):
    try:
        price = Decimal(str(raw))
        return price if price.is_finite() and Decimal("0.0001") <= price <= 10000 else None
    except InvalidOperation:
        return None


def daily_quote(pair, payload, now):
    unavailable = Quote(pair=pair, source="daily")
    if not isinstance(payload, dict) or payload.get("base_code") != "USD" or payload.get("result") != "success":
        return unavailable
    try:
        at = datetime.fromtimestamp(int(payload["time_last_update_unix"]), timezone.utc)
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        return unavailable
    rates = payload.get("rates")
    if not isinstance(rates, dict) or not timedelta(0) <= now - at <= DAILY_AGE:
        return unavailable
    base = _price(rates.get(pair[:3])) if pair[:3] != "USD" else Decimal(1)
    counter = _price(rates.get(pair[3:])) if pair[3:] != "USD" else Decimal(1)
    if base is None or counter is None:
        return unavailable
    mid = counter / base
    # Daily reference rates have no executable spread. Model one bp per side.
    tick = Decimal("0.001") if pair.endswith("JPY") else Decimal("0.00001")
    bid = (mid * Decimal("0.9999")).quantize(tick, rounding=ROUND_FLOOR)
    ask = (mid * Decimal("1.0001")).quantize(tick, rounding=ROUND_CEILING)
    if bid <= 0:
        return unavailable
    return Quote(pair=pair, source="daily", as_of=at, bid=bid, ask=ask)


def stream_quote(pair, row, now):
    unavailable = Quote(pair=pair, source="stream")
    if row is None or row.source != "tiingo_stream" or row.is_stale:
        return unavailable
    message = row.raw_payload.get("message") if isinstance(row.raw_payload, dict) else None
    data = message.get("data") if isinstance(message, dict) else None
    if (not isinstance(data, list) or len(data) < 8 or data[0] != "Q"
            or str(data[1]).upper().replace("/", "") != pair
            or message.get("service") != "fx" or message.get("messageType") != "A"):
        return unavailable
    try:
        provider_at = datetime.fromisoformat(data[2])
    except (TypeError, ValueError, OverflowError):
        return unavailable
    if provider_at.tzinfo is None or provider_at != row.as_of:
        return unavailable
    bid, mid, ask = (_price(data[i]) for i in (4, 5, 7))
    if (bid is None or mid is None or ask is None or not bid <= mid <= ask
            or not isinstance(row.rate, Decimal) or not row.rate.is_finite()
            or abs(mid - row.rate) > Decimal("0.00000001")
            or abs((bid + ask) / 2 - row.rate) > max(Decimal("0.0000001"), row.rate * Decimal("0.00001"))):
        return unavailable
    quote = Quote(pair=pair, source="stream", as_of=row.as_of,
                  bid=bid.quantize(Decimal("0.00000001"), rounding=ROUND_FLOOR),
                  ask=ask.quantize(Decimal("0.00000001"), rounding=ROUND_CEILING))
    return quote if quote.usable(now) else unavailable


async def _daily_payload(stored):
    # The normal price refresh stores the complete USD rate table with USD/NGN.
    # Bootstrap on demand if that worker has not run. Bound retries across users.
    global _cached_daily, _next_fetch
    now = datetime.now(timezone.utc)
    if daily_quote(PAIRS[0], stored, now).usable(now):
        return stored
    async with _refresh_lock:
        if monotonic() >= _next_fetch:
            _next_fetch = monotonic() + 1200
            try:
                rate = await asyncio.wait_for(fetch_usd_ngn_rate(), 4)
            except TimeoutError:
                rate = None
            if rate:
                _cached_daily = rate.raw_payload
                _next_fetch = monotonic() + 3600
        return _cached_daily


def with_conversion(board, now):
    for pair, q in board.items():
        if not q.usable(now) or pair.endswith("USD"):
            continue
        counter = pair[3:]
        direct = board.get(counter + "USD")
        leg = direct or board.get("USD" + counter)
        if (not leg or not leg.usable(now) or leg.source != q.source
                or abs(leg.as_of - q.as_of) > timedelta(seconds=30)):
            board[pair] = Quote(pair=pair, source=q.source)
            continue
        q.usd_bid = leg.bid if direct else 1 / leg.ask
        q.usd_ask = leg.ask if direct else 1 / leg.bid
        q.conversion_at = leg.as_of
    return board


async def prices(session, *, stream_only=False):
    streams = {p.upper() for p in settings.tiingo_fx_pairs} if settings.hf_tiingo_fx_stream_enabled else set()
    need_daily = not stream_only and not streams.issuperset(PAIRS)
    requested = streams.intersection(PAIRS)
    if need_daily:
        requested.add("USDNGN")
    rows = {r.base_currency + r.quote_currency: r for r in await session.scalars(
        select(FxRate).where((FxRate.base_currency + FxRate.quote_currency).in_(requested))
        .execution_options(populate_existing=True)
    )}
    stored = rows.get("USDNGN")
    payload = None
    if need_daily:
        payload = await _daily_payload(stored.raw_payload if stored and not stored.is_stale else None)
    now = datetime.now(timezone.utc)
    board = {pair: stream_quote(pair, rows.get(pair), now) if pair in streams
             else daily_quote(pair, payload, now) for pair in PAIRS}
    return with_conversion(board, now)
