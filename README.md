# Hedge Fund Platform

Monorepo for a quantitative trading and portfolio operations platform.

Capital has a **Manual / Automatic** trading toggle for the same account.
Automatic fills use its existing cash ledger, positions and trade journal;
execution is simulated for now. Switching modes never funds or resets the
account. See [Capital automatic trading](docs/capital-automatic-trading.md).

- **Backend:** Python + FastAPI
- **Frontend:** Next.js (App Router, TypeScript, Tailwind)

## FX paper trading

Open **New York practice** on the FX desk to compare the account's change in equity during 09:01–10:01 New York time with a simulated basket, doubled spreads and idle cash. Apply migration `202612230002` and run the existing FX monitor alongside the streaming API. In automatic mode the monitor collects the first fresh quotes it sees during the 09:01 minute on weekdays. It requires a fresh opening equity mark and 60 completed minutes from 08:00 for each eligible pair. The monitor records observations even when the browser is closed. Manual mode skips new sessions. Existing observations still finish. The journal never creates orders or reserves cash.

The rolling 12-week comparison requires 28 complete histories, fresh entry quotes, both account marks and timely exits. Flagged sessions stay in the journal and priced outcomes remain visible in the separate total. The daily loss guard uses the same UTC account floor as automatic trading. The monitor samples roughly every 30 seconds and uses the next valid price for missed exits. Keep the host awake. Weekly totals and drawdowns cover matched New York windows only. The full-week scorecard and announcement tags still require separate review.

The [FX research and paper practice report](docs/fx-research.md) covers the execution audit, strategy results, practice scorecard and [watchdog setup](docs/fx-research.md#replay-instructions-and-monitoring). The baseline and all alternatives lost money in the validation period.

Run `alembic upgrade head` from `backend/` and open `/fx`. Each signed-in user has a separate $10,000 paper account. The 28 pairs cover every combination of USD, EUR, GBP, JPY, CHF, CAD, AUD and NZD. No broker orders, leverage, overnight financing or commissions are modeled.

- **Manual** starts with a ticket for whole units of the base currency. Open one long or short per pair and close the full position. Switching to Manual pauses new automatic entries. The worker keeps managing exits on existing automatic positions. Manual positions remain under your control in either mode.
- **Automatic** persists per account. Enable the two Tiingo switches below with a valid key and keep the API running. The API checks the book in the background with a ten-second delay between cycles, even with the browser closed. A database lock coordinates API replicas. The desk shows the last check, entry filters, positions and exits. New accounts start in Manual.
- The experimental strategy requires 15 consecutive completed minute samples per pair. Two mids must break the preceding 13-minute range in the same direction, followed by a confirming bid or ask. It ranks eligible pairs by price movement relative to stop distance and rejects wide spreads, excessive moves, rollover and weekend entries. Automatic decisions need streamed prices and conversion rates no older than 30 seconds.
- At entry the worker allows up to three positions, 60% gross exposure, 1–20% per new position and 40% per currency including manual positions. Planned loss at the stop is capped at 0.25% of equity. A loss of 1% of starting cash from UTC-day realized plus open P/L pauses new automatic entries until the next UTC day. Automatic exits check stops, twice-distance targets, a four-hour holding limit and Friday wind-down. A closed pair has a 60-minute automatic re-entry cooldown. These are sampled paper fills. Feed gaps, downtime and price jumps can delay exits and exceed planned losses.
- Streamed pairs require two-sided quotes up to 60 seconds old for manual orders and valuations. Unconfigured pairs can use [ExchangeRate-API daily reference rates](https://www.exchangerate-api.com) up to 26 hours old with a modeled spread of one basis point per side rounded outwards. Crosses require a matching USD conversion from the same source within 30 seconds of the pair quote. Missing marks block new exposure. Equity includes all realized and open P/L. Available equity deducts gross exposure. The desk shows the latest 50 closed trades.

## Project structure

```
hedge-fund/
├── backend/          # FastAPI API, services, strategies
├── frontend/         # Next.js web app
└── docker-compose.yml
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- Docker (optional, for Postgres + Redis)

## Quick start

### 1. Infrastructure (optional)

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

Database health: http://localhost:8000/api/health/db

For Supabase, set `HF_SUPABASE_DATABASE_URL` in the root `.env` or `backend/.env` to the Supabase Postgres pooler connection string. The backend accepts `postgresql://`, `postgres://`, or `postgresql+asyncpg://`, normalizes Postgres URLs for async SQLAlchemy, and applies Supabase pooler-safe connection options.

### 3. Live price platform

Prices are written centrally to `instrument_quotes`, applied to every open
position (mark-to-market), and pushed to the frontend over WebSocket
(`/api/ws`) via Redis pub/sub.

With `HF_TIINGO_STREAM_ENABLED=true`, US equity marks are streamed from Tiingo
into the internal cache. FX streaming is separately opt-in with
`HF_TIINGO_FX_STREAM_ENABLED=true` once the target pairs are confirmed on the
Tiingo plan. The Celery price refresh remains as a slower fallback/backfill path
and skips US tickers that already have a fresh stream quote. NGX names continue
through the NGN Market REST path until an upgraded NGX-capable stream/source is
available.

Start the full backend stack (Redis + API + Celery) with one command:

```bash
./scripts/dev-backend.sh
```

This starts a data worker on the `celery` queue and a separate worker on the
`execution` queue. Keep both workers and beat running: paper entries and exits
must remain independent of slow radar, news, or price-refresh jobs.

Stop API and Celery:

```bash
./scripts/stop-backend.sh
```

The key timing and News Centre knobs are in the root `.env`:

```env
HF_TIINGO_STREAM_ENABLED=true           # Stream US equity live marks from Tiingo when a key is configured
HF_TIINGO_STREAM_MARKET_HOURS_ONLY=true # Do not open US equity stream outside regular market hours
HF_TIINGO_STREAM_FLUSH_SECONDS=5        # Batch stream writes/events instead of writing every tick
HF_TIINGO_STREAM_RECONNECT_SECONDS=15   # Initial failed stream retry delay
HF_TIINGO_STREAM_RECONNECT_MAX_SECONDS=60 # Cap failed stream retry backoff
HF_TIINGO_FX_STREAM_ENABLED=true        # Run the paper FX worker and subscribe to Tiingo FX
# Leave HF_TIINGO_FX_PAIRS unset for all 28 pairs, or specify a comma-separated subset with USD legs.
HF_PRICE_REFRESH_INTERVAL_SECONDS=300   # Fallback/backfill cadence when stream data is stale/missing
HF_NEWS_POLL_INTERVAL_SECONDS=300       # 5 min default cadence for News Centre polling
HF_NEWS_POLL_JURISDICTIONS=US           # Scheduled News Centre scope; use US,NG only when desired
HF_NEWS_TICKER_REFRESH_TTL_SECONDS=1800 # 30 min cache guard for selected-ticker news refreshes
HF_NEWS_RETENTION_DAYS=50               # Stored news/poll audit retention window
```

All other tuning (batch size, market-hours gating, staleness threshold,
benchmark tickers, news provider caps) lives in backend constants/services.
Each refresh cycle is audited in `price_refresh_runs` and surfaced on the
Administration page.

### 4. Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

App: http://localhost:3000

## Backend layout

```
backend/app/
├── api/           # HTTP routes
├── core/          # Config, shared utilities
├── db/            # SQLAlchemy engine/session setup
├── models/        # Database models
├── services/      # Business logic
└── strategies/    # Quant / signal logic
```

## Initial data model

The first database migration establishes the system-of-record tables the fund will build on:

- instruments
- portfolios
- cash ledger entries
- positions
- trades
- model versions
- model recommendations
- risk limits and checks
- evidence snapshots
- ticker memos
- human-versus-model decisions

## Frontend layout

```
frontend/src/
├── app/           # Next.js pages & layouts
├── components/    # UI components
└── lib/           # API client, helpers
```
