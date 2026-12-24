from pathlib import Path
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from decimal import Decimal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.fx_pairs import PAIRS

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Hedge Fund API"
    app_env: str = "development"
    debug: bool = True

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    cors_origins: str = "http://localhost:3000"

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/hedge_fund"
    )
    hf_supabase_database_url: str | None = None
    hf_supabase_url: str | None = None
    hf_supabase_jwt_secret: str | None = None

    hf_market_data_provider: str = "disabled"
    hf_polygon_api_key: str | None = None
    hf_polygon_base_url: str = "https://api.massive.com"
    hf_ngnmarket_api_key: str | None = None
    hf_ngnmarket_base_url: str = "https://api.ngnmarket.com/v1"
    hf_fmp_api_key: str | None = None
    hf_fmp_base_url: str = "https://financialmodelingprep.com/api"
    hf_tiingo_api_key: str | None = None
    hf_tiingo_base_url: str = "https://api.tiingo.com"
    hf_tiingo_stream_enabled: bool = False
    hf_tiingo_stream_market_hours_only: bool = True
    hf_tiingo_equity_stream_url: str = "wss://api.tiingo.com/iex"
    hf_tiingo_equity_threshold_level: int = 6
    hf_fx_strategy: str = "baseline"
    hf_tiingo_fx_stream_enabled: bool = False
    hf_tiingo_fx_stream_url: str = "wss://api.tiingo.com/fx"
    hf_tiingo_fx_threshold_level: int = 5
    hf_tiingo_fx_pairs: str = ",".join(PAIRS).lower()
    hf_tiingo_stream_flush_seconds: int = 5
    hf_tiingo_stream_reconnect_seconds: int = 5
    hf_tiingo_stream_reconnect_max_seconds: int = 60
    hf_tiingo_stream_subscription_refresh_seconds: int = 300
    hf_tiingo_stream_max_tickers: int = 250
    hf_alpaca_broker_api_key: str | None = None
    hf_alpaca_broker_api_secret: str | None = None
    hf_alpaca_broker_base_url: str = "https://broker-api.alpaca.markets"
    hf_fmdq_api_key: str | None = None
    hf_fmdq_base_url: str = "https://api.fmdqgroup.com"
    hf_fmdq_fixed_income_path: str | None = None
    hf_fmdq_api_key_header: str = "Authorization"
    hf_fred_api_key: str | None = None
    hf_fred_base_url: str = "https://api.stlouisfed.org/fred"
    hf_fiscal_data_base_url: str = (
        "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
    )
    hf_cbn_base_url: str = "https://www.cbn.gov.ng"
    hf_dmo_base_url: str = "https://www.dmo.gov.ng"
    hf_sec_base_url: str = "https://data.sec.gov"
    hf_sec_user_agent: str = "Pease Capital research bot"
    hf_invest_fixed_income_sync_limit: int = 40
    hf_invest_fixed_income_sync_ttl_seconds: int = 43200
    hf_news_poll_interval_seconds: int = 300
    hf_news_poll_jurisdictions: str = "US"
    hf_news_ticker_refresh_ttl_seconds: int = 1800
    hf_news_retention_days: int = 50

    # Only timing knob for the live price platform. 300s on free API tiers,
    # drop to 10s when testing penny stocks. All other tuning lives in
    # app/core/market_constants.py.
    hf_price_refresh_interval_seconds: int = 300
    hf_redis_url: str = "redis://localhost:6379/0"

    hf_invest_paper_starting_cash: Decimal = Decimal("100000.00")

    hf_ai_provider: str = "disabled"
    hf_openai_api_key: str | None = None
    hf_openai_model: str = "gpt-5"
    hf_openai_base_url: str = "https://api.openai.com"
    hf_openai_reasoning_effort: str = "low"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "production", "prod"}:
                return False
            if normalized in {"debug", "development", "dev"}:
                return True

        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def sqlalchemy_database_url(self) -> str:
        database_url = self.hf_supabase_database_url or self.database_url
        database_url = self._encode_postgres_password(database_url)

        if database_url.startswith("postgresql+asyncpg://"):
            return self._with_pooler_options(database_url)

        if database_url.startswith("postgresql://"):
            return self._with_pooler_options(
                database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            )

        if database_url.startswith("postgres://"):
            return self._with_pooler_options(
                database_url.replace("postgres://", "postgresql+asyncpg://", 1)
            )

        return database_url

    @staticmethod
    def _encode_postgres_password(database_url: str) -> str:
        if "://" not in database_url or "@" not in database_url:
            return database_url

        scheme, remainder = database_url.split("://", 1)
        credentials, host_and_path = remainder.rsplit("@", 1)

        if ":" not in credentials:
            return database_url

        username, password = credentials.split(":", 1)
        encoded_password = quote(password, safe="")
        return f"{scheme}://{username}:{encoded_password}@{host_and_path}"

    @staticmethod
    def _with_pooler_options(database_url: str) -> str:
        parsed = urlsplit(database_url)
        if not Settings._uses_pooler_host(parsed.hostname):
            return database_url

        query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query_params.setdefault("prepared_statement_cache_size", "0")

        return urlunsplit(
            (
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                urlencode(query_params),
                parsed.fragment,
            )
        )

    @property
    def uses_database_pooler(self) -> bool:
        return self._uses_pooler_host(urlsplit(self.sqlalchemy_database_url).hostname)

    @property
    def market_data_provider(self) -> str:
        return self.hf_market_data_provider.strip().lower()

    @property
    def ai_provider(self) -> str:
        return self.hf_ai_provider.strip().lower()

    @property
    def openai_base_url(self) -> str:
        return self.hf_openai_base_url.strip().rstrip("/")

    @property
    def polygon_base_url(self) -> str:
        base_url = self.hf_polygon_base_url.strip().rstrip("/")
        if base_url in {"https://massive.com", "http://massive.com"}:
            return "https://api.massive.com"
        return base_url

    @property
    def ngnmarket_base_url(self) -> str:
        return self.hf_ngnmarket_base_url.strip().rstrip("/")

    @property
    def fmp_base_url(self) -> str:
        return self.hf_fmp_base_url.strip().rstrip("/")

    @property
    def tiingo_base_url(self) -> str:
        return self.hf_tiingo_base_url.strip().rstrip("/")

    @property
    def alpaca_broker_base_url(self) -> str:
        return self.hf_alpaca_broker_base_url.strip().rstrip("/")

    @property
    def fmdq_base_url(self) -> str:
        return self.hf_fmdq_base_url.strip().rstrip("/")

    @property
    def fmdq_fixed_income_path(self) -> str | None:
        if not self.hf_fmdq_fixed_income_path:
            return None
        return self.hf_fmdq_fixed_income_path.strip()

    @property
    def fmdq_api_key_header(self) -> str:
        return self.hf_fmdq_api_key_header.strip() or "Authorization"

    @property
    def fred_base_url(self) -> str:
        return self.hf_fred_base_url.strip().rstrip("/")

    @property
    def fiscal_data_base_url(self) -> str:
        return self.hf_fiscal_data_base_url.strip().rstrip("/")

    @property
    def cbn_base_url(self) -> str:
        return self.hf_cbn_base_url.strip().rstrip("/")

    @property
    def dmo_base_url(self) -> str:
        return self.hf_dmo_base_url.strip().rstrip("/")

    @property
    def tiingo_stream_enabled(self) -> bool:
        return bool(self.hf_tiingo_stream_enabled and self.hf_tiingo_api_key)

    @property
    def tiingo_fx_stream_enabled(self) -> bool:
        return bool(
            self.tiingo_stream_enabled
            and self.hf_tiingo_fx_stream_enabled
            and self.tiingo_fx_pairs
        )

    @property
    def tiingo_equity_stream_url(self) -> str:
        return self.hf_tiingo_equity_stream_url.strip()

    @property
    def tiingo_fx_stream_url(self) -> str:
        return self.hf_tiingo_fx_stream_url.strip()

    @property
    def tiingo_equity_threshold_level(self) -> int:
        return max(int(self.hf_tiingo_equity_threshold_level), 0)

    @property
    def tiingo_fx_threshold_level(self) -> int:
        return max(int(self.hf_tiingo_fx_threshold_level), 0)

    @property
    def tiingo_fx_pairs(self) -> tuple[str, ...]:
        pairs = []
        for item in self.hf_tiingo_fx_pairs.split(","):
            normalized = item.strip().lower().replace("/", "")
            if len(normalized) == 6:
                pairs.append(normalized)
        return tuple(dict.fromkeys(pairs))

    @property
    def tiingo_stream_flush_seconds(self) -> int:
        return max(int(self.hf_tiingo_stream_flush_seconds), 1)

    @property
    def tiingo_stream_reconnect_seconds(self) -> int:
        return max(int(self.hf_tiingo_stream_reconnect_seconds), 1)

    @property
    def tiingo_stream_reconnect_max_seconds(self) -> int:
        return max(
            int(self.hf_tiingo_stream_reconnect_max_seconds),
            self.tiingo_stream_reconnect_seconds,
        )

    @property
    def tiingo_stream_subscription_refresh_seconds(self) -> int:
        return max(int(self.hf_tiingo_stream_subscription_refresh_seconds), 60)

    @property
    def tiingo_stream_max_tickers(self) -> int:
        return max(int(self.hf_tiingo_stream_max_tickers), 1)

    @property
    def supabase_url(self) -> str | None:
        value = (self.hf_supabase_url or "").strip().rstrip("/")
        return value or None

    @property
    def price_refresh_interval_seconds(self) -> int:
        return max(int(self.hf_price_refresh_interval_seconds), 5)

    @property
    def news_poll_interval_seconds(self) -> int:
        return max(int(self.hf_news_poll_interval_seconds), 30)

    @property
    def news_poll_jurisdictions(self) -> tuple[str, ...]:
        values: list[str] = []
        for item in self.hf_news_poll_jurisdictions.split(","):
            normalized = item.strip().upper()
            if normalized == "ALL":
                values.extend(["US", "NG"])
            elif normalized in {"US", "NG"}:
                values.append(normalized)
        deduped = tuple(dict.fromkeys(values))
        return deduped or ("US",)

    @property
    def news_ticker_refresh_ttl_seconds(self) -> int:
        return max(int(self.hf_news_ticker_refresh_ttl_seconds), 60)

    @property
    def news_retention_days(self) -> int:
        return max(int(self.hf_news_retention_days), 1)

    @property
    def redis_url(self) -> str:
        return self.hf_redis_url.strip()

    @property
    def auth_enabled(self) -> bool:
        return bool(self.hf_supabase_jwt_secret or self.supabase_url)

    @property
    def invest_paper_starting_cash(self) -> Decimal:
        cash = Decimal(str(self.hf_invest_paper_starting_cash))
        if cash < Decimal("100.00"):
            return Decimal("100.00")
        return cash.quantize(Decimal("0.01"))

    @staticmethod
    def _uses_pooler_host(hostname: str | None) -> bool:
        return hostname is not None and "pooler.supabase.com" in hostname


settings = Settings()
