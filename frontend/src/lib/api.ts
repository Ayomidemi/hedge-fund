export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type ApiRequestOptions = {
  signal?: AbortSignal;
  accessToken?: string;
  idempotencyKey?: string;
};

type ErrorResponse = {
  detail?: string | { msg?: string }[];
};

async function resolveAccessToken(
  explicit?: string,
): Promise<string | undefined> {
  if (explicit?.trim()) {
    return explicit;
  }

  if (typeof window === "undefined") {
    return undefined;
  }

  const { createClient, isSupabaseConfigured } = await import("@/lib/supabase/client");
  if (!isSupabaseConfigured()) {
    return undefined;
  }

  const supabase = createClient();
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token;
}

function buildAuthHeaders(accessToken?: string): HeadersInit {
  const headers: Record<string, string> = {};
  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }
  return headers;
}

async function errorMessageFromResponse(response: Response) {
  let detail = `Request failed (${response.status})`;
  try {
    const body = (await response.json()) as ErrorResponse;
    if (typeof body.detail === "string") {
      detail = body.detail;
    } else if (Array.isArray(body.detail) && body.detail[0]?.msg) {
      detail = body.detail[0].msg;
    }
  } catch {
    // keep default message
  }
  return detail;
}

async function fetchApi<T>(
  path: string,
  options?: ApiRequestOptions,
): Promise<T> {
  const accessToken = await resolveAccessToken(options?.accessToken);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    signal: options?.signal,
    headers: buildAuthHeaders(accessToken),
  });

  if (!response.ok) {
    throw new Error(await errorMessageFromResponse(response));
  }

  return response.json() as Promise<T>;
}

async function postApi<TResponse, TPayload>(
  path: string,
  payload: TPayload,
  options?: ApiRequestOptions,
): Promise<TResponse> {
  const accessToken = await resolveAccessToken(options?.accessToken);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAuthHeaders(accessToken),
      ...(options?.idempotencyKey
        ? { "Idempotency-Key": options.idempotencyKey }
        : {}),
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await errorMessageFromResponse(response));
  }

  return response.json() as Promise<TResponse>;
}

async function patchApi<TResponse, TPayload>(
  path: string,
  payload: TPayload,
  options?: ApiRequestOptions,
): Promise<TResponse> {
  const accessToken = await resolveAccessToken(options?.accessToken);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...buildAuthHeaders(accessToken),
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await errorMessageFromResponse(response));
  }

  return response.json() as Promise<TResponse>;
}

async function putApi<TResponse, TPayload>(
  path: string,
  payload: TPayload,
  options?: ApiRequestOptions,
): Promise<TResponse> {
  const accessToken = await resolveAccessToken(options?.accessToken);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      ...buildAuthHeaders(accessToken),
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await errorMessageFromResponse(response));
  }

  return response.json() as Promise<TResponse>;
}

async function deleteApi(path: string, options?: ApiRequestOptions): Promise<void> {
  const accessToken = await resolveAccessToken(options?.accessToken);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "DELETE",
    headers: buildAuthHeaders(accessToken),
  });

  if (!response.ok) {
    throw new Error(await errorMessageFromResponse(response));
  }
}

export type HealthResponse = {
  status: string;
};

export function getHealth(options?: ApiRequestOptions) {
  return fetchApi<HealthResponse>("/api/health", options);
}

export type PaperFundRun = {
  id: string;
  status: "running" | "paused" | "liquidating" | "completed" | "halted";
  starting_cash: string;
  cash_balance: string;
  reserved_cash: string;
  available_cash: string;
  equity: string;
  realized_pnl: string;
  unrealized_pnl: string;
  total_pnl: string;
  return_pct: string;
  max_drawdown_pct: string;
  fees_paid: string;
  started_at: string;
  ends_at: string;
  last_cycle_at: string | null;
  completed_at: string | null;
  halt_reason: string | null;
  gross_exposure?: string;
  net_exposure?: string;
  short_exposure?: string;
};

export type PaperFundOrder = {
  id: string;
  ticker: string;
  name: string;
  status: "pending" | "open" | "closed" | "cancelled" | "expired";
  quantity: number;
  limit_price: string;
  stop_price: string;
  target_price: string | null;
  entry_price: string | null;
  exit_price: string | null;
  mark_price: string | null;
  realized_pnl: string;
  fees_paid: string;
  created_at: string;
  expires_at: string;
  opened_at: string | null;
  closed_at: string | null;
  exit_reason: string | null;
  thesis: string;
};

export type PaperFundOverview = {
  generated_at: string;
  trading_mode: "manual" | "automatic";
  capital: OperatingCoreDashboard | null;
  run: PaperFundRun | null;
  orders: PaperFundOrder[];
  equity_history: Array<{
    recorded_at: string;
    equity: string;
    cash_balance: string;
    realized_pnl: string;
    unrealized_pnl: string;
    drawdown_pct: string;
  }>;
  blockers: string[];
  diagnostics?: {
    review_pnl?: string | null;
    review_return_pct?: string | null;
    invested_value?: string;
    cash_pct?: string | null;
    market_gap_count?: number;
    longest_market_gap_minutes?: number;
    profile_stock_cap_pct?: number;
    workers?: Array<{ name: string; status: string; last_completed_at: string | null }>;
    decisions_at?: string | null;
    last_decisions?: Array<{ ticker: string; signal_id: string; outcome: string; code: string; reason: string }>;
  };
  policy: {
    profile?: CapitalRiskProfile;
    max_etf_position_pct?: number;
    core_pct?: number;
    bills_pct?: number;
    max_stress_loss_pct?: number;
    max_aggregate_risk_pct?: number;
    max_daily_loss_pct?: number;
    max_position_pct: number;
    risk_per_trade_pct: number;
    max_positions: number;
    cash_reserve_pct: number;
    max_drawdown_pct: number;
    stop_loss_pct: number;
    take_profit_pct: number;
    slippage_bps: number;
    fee_bps: number;
    quote_max_age_seconds: number;
  };
  simulation_notice: string;
};

export function getPaperFund(options?: ApiRequestOptions) {
  return fetchApi<PaperFundOverview>("/api/paper-fund", options);
}

export type CapitalRiskProfile = "low" | "medium" | "high";
export type CapitalRiskSettings = {
  profile: CapitalRiskProfile;
  options: Record<CapitalRiskProfile, Record<string, number | string>>;
  notice: string;
};

export function getCapitalRiskSettings() {
  return fetchApi<CapitalRiskSettings>("/api/paper-fund/risk-settings");
}

export function saveCapitalRiskSettings(profile: CapitalRiskProfile, expected_profile: CapitalRiskProfile) {
  return postApi<CapitalRiskSettings, { profile: CapitalRiskProfile; expected_profile: CapitalRiskProfile }>(
    "/api/paper-fund/risk-settings", { profile, expected_profile },
  );
}

export function setCapitalTradingMode(mode: "manual" | "automatic", options?: ApiRequestOptions) {
  return postApi<PaperFundOverview, { mode: "manual" | "automatic" }>(
    "/api/operating-core/trading-mode", { mode }, options,
  );
}

export function startPaperFund(options?: ApiRequestOptions) {
  return postApi<PaperFundOverview, Record<string, never>>(
    "/api/paper-fund/start", {}, options,
  );
}

export function setPaperFundPaused(paused: boolean, options?: ApiRequestOptions) {
  return postApi<PaperFundOverview, Record<string, never>>(
    `/api/paper-fund/${paused ? "pause" : "resume"}`, {}, options,
  );
}

export function getApiInfo() {
  return fetchApi<{ message: string }>("/");
}

export type Instrument = {
  id: string;
  ticker: string;
  name: string;
  asset_class: string;
  exchange: string | null;
  currency: string;
  sector: string | null;
  industry: string | null;
};

export type Portfolio = {
  id: string;
  name: string;
  base_currency: string;
  mandate: string | null;
  initial_capital: string;
};

export type CashLedgerEntry = {
  id: string;
  portfolio_id: string;
  entry_date: string;
  amount: string;
  currency: string;
  entry_type: string;
  platform: string;
  description: string | null;
  source_reference: string | null;
};

export type Position = {
  exposure_side?: "long" | "short";
  id: string;
  instrument: Instrument;
  quantity: string;
  average_cost: string;
  market_value: string;
  unrealized_pnl: string;
};

export type Trade = {
  id: string;
  instrument: Instrument;
  trade_date: string;
  side: "buy" | "sell";
  status: string;
  quantity: string;
  executed_price: string | null;
  fees: string;
  rationale: string;
  risk_notes: string | null;
  pre_trade_check_id: string | null;
  risk_decision: string | null;
  risk_override_reason: string | null;
  broker_reference: string | null;
};

export type TradeJournalEntry = Trade & {
  notional_value: string;
  cash_impact: string;
  fees_in_base: string;
  fee_bps: string | null;
  has_risk_notes: boolean;
};

export type TradeJournalSummary = {
  total_trades: number;
  buy_count: number;
  sell_count: number;
  unique_tickers: number;
  gross_traded_value: string;
  net_cash_impact: string;
  total_fees: string;
  average_fee_bps: string | null;
  last_trade_at: string | null;
};

export type TradeJournal = {
  portfolio: Portfolio;
  summary: TradeJournalSummary;
  trades: TradeJournalEntry[];
};

export type OpportunityStatus =
  | "discovered"
  | "screening"
  | "research"
  | "parked"
  | "candidate"
  | "approved"
  | "active_position"
  | "exited"
  | "post_mortem"
  | "rejected";

export type OpportunityPriority = "low" | "medium" | "high" | "urgent";

export type OpportunityLinks = {
  memo: {
    id: string;
    memo_date: string;
    classification: string;
    executive_view: string;
  } | null;
  radar: {
    ticker: string;
    price: string | null;
    change_pct: string | null;
    flags: string[];
    scan_state: string | null;
    scan_delta_change_pct: string | null;
    as_of: string;
    carried_forward: boolean;
  } | null;
  pre_trade: {
    id: string;
    decision: string;
    risk_level: string;
    checked_at: string;
    linked: boolean;
  } | null;
  position: {
    quantity: string;
    average_cost: string;
    market_value: string;
    unrealized_pnl: string;
  } | null;
  last_trade: {
    id: string;
    side: string;
    quantity: string;
    executed_price: string | null;
    trade_date: string;
    status: string;
  } | null;
  tape: Array<Record<string, unknown>>;
  blockers: string[];
};

export type Opportunity = {
  id: string;
  instrument: Instrument;
  source_memo_id: string | null;
  source_recommendation_id: string | null;
  strategy_pod_id?: string | null;
  pre_trade_risk_check_id?: string | null;
  strategy_pod?: {
    id: string;
    code: string;
    name: string;
    pod_category: string;
  } | null;
  discovered_at: string;
  status: OpportunityStatus;
  priority: OpportunityPriority;
  thesis: string;
  research_question: string | null;
  next_action: string | null;
  time_horizon: string | null;
  conviction_score: string | null;
  expected_edge_pct: string | null;
  target_weight: string | null;
  review_by: string | null;
  closed_at: string | null;
  notes: string | null;
  discovery_evidence?: Record<string, unknown>;
  status_history: Record<string, unknown>[];
  latest_action: string | null;
  latest_composite_score: string | null;
  latest_confidence_score: string | null;
  links: OpportunityLinks;
  created_at: string;
  updated_at: string;
};

export type OpportunityCandidate = {
  memo_id: string;
  recommendation_id: string | null;
  ticker: string;
  name: string;
  asset_class: string;
  memo_date: string;
  classification: string;
  executive_view: string;
  action: string | null;
  composite_score: string | null;
  confidence_score: string | null;
  suggested_strategy_pod_code?: string;
};

export type OpportunityQueueSummary = {
  total: number;
  active: number;
  high_priority: number;
  approved: number;
  candidates: number;
  next_review_by: string | null;
  status_counts: Record<string, number>;
};

export type OpportunityQueue = {
  generated_at: string;
  summary: OpportunityQueueSummary;
  opportunities: Opportunity[];
  candidates: OpportunityCandidate[];
  status_order: OpportunityStatus[];
  strategy_pods?: Array<{
    id: string;
    code: string;
    name: string;
    pod_category: string;
  }>;
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
};

export type OpportunityCreateInput = {
  source_memo_id?: string;
  instrument?: ManualTradeInput["instrument"];
  pre_trade_check_id?: string | null;
  strategy_pod_code?: string;
  status?: OpportunityStatus;
  priority?: OpportunityPriority;
  thesis?: string;
  research_question?: string;
  next_action?: string;
  time_horizon?: string;
  conviction_score?: string;
  expected_edge_pct?: string;
  target_weight?: string;
  review_by?: string;
  notes?: string;
  discovery_evidence?: Record<string, unknown>;
};

export type OpportunityUpdateInput = Partial<
  Omit<OpportunityCreateInput, "source_memo_id" | "instrument" | "discovery_evidence">
> & {
  override_reason?: string;
  entry_zone?: string;
  invalidation?: string;
  max_loss_pct_nav?: string;
  time_stop_sessions?: number;
  thesis_breaker?: string;
};

export type RiskLimit = {
  id: string;
  name: string;
  limit_type: string;
  threshold_value: string;
  unit: string;
  scope: string;
  severity: string;
  is_active: boolean;
  notes: string | null;
};

export type RiskCheck = {
  name: string;
  limit_type: string;
  observed_value: string;
  threshold_value: string;
  unit: string;
  passed: boolean;
  severity: string;
  message: string;
};

export type ExposureBucket = {
  name: string;
  exposure_pct: string;
};

export type OperatingCoreDashboard = {
  portfolio: Portfolio;
  prices_as_of: string | null;
  cash_balance: string;
  nav: string;
  invested_value: string;
  open_position_count: number;
  trade_count: number;
  positions: Position[];
  recent_cash_entries: CashLedgerEntry[];
  recent_trades: Trade[];
  risk_limits: RiskLimit[];
  risk_checks: RiskCheck[];
  asset_class_exposure: ExposureBucket[];
  sector_exposure: ExposureBucket[];
};

export type CashMovementInput = {
  amount: string;
  platform: string;
  description?: string;
};

export type CashLedgerEntryInput = CashMovementInput & {
  entry_type: string;
};

export function createCashDeposit(payload: CashMovementInput, options?: ApiRequestOptions) {
  return postApi<CashLedgerEntry, CashMovementInput>(
    "/api/operating-core/cash-ledger/deposits",
    payload,
    options,
  );
}

export function createCashWithdrawal(payload: CashMovementInput, options?: ApiRequestOptions) {
  return postApi<CashLedgerEntry, CashMovementInput>(
    "/api/operating-core/cash-ledger/withdrawals",
    payload,
    options,
  );
}

export function createCashAdjustment(
  payload: CashMovementInput & { description: string },
  options?: ApiRequestOptions,
) {
  return postApi<CashLedgerEntry, CashMovementInput & { description: string }>(
    "/api/operating-core/cash-ledger/adjustments",
    payload,
    options,
  );
}

export function createCashLedgerEntry(
  payload: CashLedgerEntryInput,
  options?: ApiRequestOptions,
) {
  return createCashDeposit(payload, options);
}

export type ManualTradeInput = {
  instrument: {
    ticker: string;
    name: string;
    asset_class: "equity" | "etf" | "bond" | "commodity" | "cash_equivalent" | "other";
    exchange?: string;
    currency: string;
    sector?: string;
    industry?: string;
  };
  side: "buy" | "sell";
  quantity: string;
  price: string;
  fees: string;
  trade_date?: string;
  rationale?: string;
  risk_notes?: string;
  pre_trade_check_id?: string;
  risk_override_reason?: string;
  broker_reference?: string;
};

export type TickerMetricsInput = {
  current_price?: string | null;
  market_cap_billion?: string | null;
  pe_ratio?: string | null;
  forward_pe?: string | null;
  revenue_growth_pct?: string | null;
  earnings_growth_pct?: string | null;
  free_cash_flow_yield_pct?: string | null;
  net_margin_pct?: string | null;
  debt_to_equity?: string | null;
  price_vs_200d_pct?: string | null;
  relative_strength_6m_pct?: string | null;
  volatility_30d_pct?: string | null;
};

export type TickerAnalysisInput = {
  instrument: {
    ticker: string;
    name: string;
    asset_class: "equity" | "etf" | "bond" | "commodity" | "cash_equivalent" | "other";
    exchange?: string;
    currency: string;
    sector?: string;
    industry?: string;
  };
  metrics: TickerMetricsInput;
  time_horizon: string;
  investment_question?: string;
  thesis: string;
  bull_case?: string;
  base_case?: string;
  bear_case?: string;
  thesis_breakers?: string;
  risk_notes?: string;
  source_reference?: string;
};

export type TickerResolvedInstrument = {
  ticker: string;
  name: string;
  asset_class: TickerAnalysisInput["instrument"]["asset_class"];
  exchange: string | null;
  currency: string;
  sector: string | null;
  industry: string | null;
};

export type TickerAIDraftInput = {
  instrument: TickerAnalysisInput["instrument"];
  metrics: TickerMetricsInput;
  time_horizon: string;
  source_reference?: string;
  source_warnings: string[];
  user_notes?: string;
};

export type TickerAIDraft = {
  prompt_version: string;
  model: string;
  investment_question: string;
  analyst_questions: string[];
  thesis: string;
  bull_case: string;
  base_case: string;
  bear_case: string;
  thesis_breakers: string;
  risk_notes: string;
  missing_data_warnings: string[];
  confidence_notes: string;
};

export type TickerScore = {
  name: string;
  score: string;
  weight: string;
  notes: string;
};

export type TickerMemo = {
  id: string;
  instrument: Instrument;
  recommendation_id: string | null;
  memo_date: string;
  classification: string;
  time_horizon: string | null;
  executive_view: string;
  thesis: string;
  bull_case: string | null;
  base_case: string | null;
  bear_case: string | null;
  thesis_breakers: string | null;
  risk_assessment: string | null;
  scores: Record<string, unknown>;
  data_timestamp: string;
  model_version_label: string | null;
};

export type TickerAnalysis = {
  memo: TickerMemo;
  action: string;
  confidence_score: string;
  conviction_score: string;
  recommended_weight: string;
  composite_score: string;
  classification: string;
  scorecard: TickerScore[];
  evidence_summary: string;
};

export type TickerMemoSummary = {
  id: string;
  ticker: string;
  name: string;
  asset_class: string;
  memo_date: string;
  classification: string;
  executive_view: string;
  composite_score: string | null;
  action: string | null;
  confidence_score: string | null;
};

export type TickerDesk = {
  ticker: string;
  name: string;
  asset_class: string;
  exchange: string | null;
  jurisdiction: string | null;
  on_watchlist: boolean;
  in_portfolio: boolean;
  radar: {
    change_pct: string | null;
    scan_state: string | null;
    scan_delta_change_pct: string | null;
    as_of: string | null;
    price: string | null;
    jurisdiction: string | null;
    sector: string | null;
    industry: string | null;
    flags: string[];
    radar_priority: string | null;
    move_scope: string | null;
    industry_status: string | null;
    price_return_zscore: string | null;
    sector_relative_return_pct: string | null;
    volume_ratio: string | null;
  } | null;
  opportunity: {
    id: string;
    status: OpportunityStatus;
    priority: OpportunityPriority;
    source_memo_id: string | null;
  } | null;
  news: {
    id: string;
    title: string;
    source_name: string | null;
    published_at: string | null;
    event_type: string | null;
    url: string | null;
  } | null;
  recent_headlines: Array<{
    id: string;
    title: string;
    source_name: string | null;
    published_at: string | null;
    event_type: string | null;
    url: string | null;
  }>;
  pre_trade: {
    id: string;
    decision: string;
    risk_level: string;
    checked_at: string;
  } | null;
  position: {
    quantity: string;
    average_cost: string;
  } | null;
  latest_triage: {
    id: string;
    generated_at: string;
    research_priority: "high" | "medium" | "low" | string;
    initial_view: string;
    triage_decision: "research" | "watch" | "reject" | "hard_pass" | "setup_invalid" | "candidate" | string;
    action_label: string;
    confidence_score: string;
    composite_score: string;
    capital_score: string | null;
    timing_score: string | null;
    capital_coverage: string | null;
    timing_coverage: string | null;
    hard_blockers: string[];
    setup_status: string | null;
    capital_blocked: boolean;
    entry_plan: TickerTriageEntryPlan | null;
    recommended_weight: string;
    next_action: string;
  } | null;
  decision_snapshot: {
    action: string;
    action_label: string;
    stance: string;
    summary: string;
    confidence_score: string | null;
    composite_score: string | null;
    capital_score: string | null;
    timing_score: string | null;
    recommended_weight: string | null;
    source_generated_at: string | null;
    position_context: "owned" | "not_owned" | string;
    blockers: string[];
    next_step: string;
    setup_status: string | null;
    capital_blocked: boolean;
  } | null;
  memos: TickerMemoSummary[];
};

export type TickerTriageEntryPlan = {
  status: string;
  capital_blocked: boolean;
  confirmed?: boolean;
  entry_zone: string | null;
  invalidation: string | null;
  max_loss_pct_nav: string | null;
  time_stop_sessions: number | null;
  thesis_breaker?: string | null;
  chase_note: string | null;
  notes: string[];
  confirmed_at?: string | null;
};

export type TickerTriageEntryPlanConfirmInput = {
  entry_zone: string;
  invalidation: string;
  max_loss_pct_nav: string;
  time_stop_sessions?: number;
  thesis_breaker?: string;
  chase_note?: string;
};

export type TickerVerdict = {
  triage_run_id: string | null;
  ticker: string;
  name: string;
  instrument: TickerResolvedInstrument;
  metrics: TickerMetricsInput;
  market: "US" | "NG" | string;
  generated_at: string;
  research_priority: "high" | "medium" | "low" | string;
  initial_view: string;
  triage_decision: "research" | "watch" | "reject" | "hard_pass" | "setup_invalid" | "candidate" | string;
  action_label: string;
  confidence_score: string;
  conviction_score: string;
  composite_score: string;
  capital_score: string | null;
  timing_score: string | null;
  capital_coverage: string;
  timing_coverage: string;
  hard_blockers: string[];
  setup_status: string | null;
  capital_blocked: boolean;
  entry_plan: TickerTriageEntryPlan | null;
  recommended_weight: string;
  top_drivers: string[];
  top_blockers: string[];
  why_now: string;
  next_action: string;
  warnings: string[];
  source_reference: string;
  provider: string;
  data_timestamp: string;
  context: {
    on_watchlist: boolean;
    has_position: boolean;
    opportunity_status: OpportunityStatus | string | null;
    opportunity_priority: OpportunityPriority | string | null;
    radar_change_pct: string | null;
    radar_state: string | null;
    latest_news_title: string | null;
    pre_trade_decision: string | null;
    pre_trade_risk_level: string | null;
    memo_count: number;
  };
  scorecard: TickerScore[];
};

export type TickerPrefill = {
  instrument: TickerResolvedInstrument;
  metrics: TickerMetricsInput;
  provider: string;
  source_reference: string;
  data_timestamp: string;
  source_warnings: string[];
  raw_sources: Record<string, unknown>;
};

export type TickerSuggestion = TickerPrefill["instrument"];

export type TickerPrefillScope = "identity" | "triage" | "analysis";

export type ComparativeMetric = {
  metric: string;
  value: string;
  history_percentile: string | null;
  sector_percentile: string | null;
  universe_percentile: string | null;
  peer_count: number;
};

export type TickerComparative = {
  ticker: string;
  as_of_date: string;
  feature_version: string;
  sector: string | null;
  metrics: ComparativeMetric[];
};

export type TickerPrediction = {
  ticker: string;
  model_version_id: string;
  model_version: string;
  as_of_date: string;
  horizon_days: number;
  expected_relative_return_pct: string;
  downside_p05_relative_return_pct: string;
  probability_outperform: string;
  confidence_score: string;
  feature_version: string;
  drivers: {
    feature: string;
    value_zscore: number;
    contribution_pct: number;
  }[];
};

export type PortfolioFit = {
  ticker: string;
  portfolio_fit_score: string;
  improves_portfolio: boolean;
  current_position_weight: string;
  proposed_weight: string;
  pro_forma_weight: string;
  concentration_after: string;
  sector_exposure_after: string;
  notes: string[];
};

export type ModelComparisonRow = {
  model_version_id: string;
  model_name: string;
  model_version: string;
  horizon_days: number | null;
  feature_version: string | null;
  training_rows: number | null;
  validation_rows: number | null;
  validation_mae: string | null;
  validation_r2: string | null;
  validation_directional_accuracy: string | null;
  residual_p05_pct: string | null;
  created_at: string;
};

export type TickerMLReport = {
  ticker: string;
  comparative: TickerComparative | null;
  prediction: TickerPrediction | null;
  portfolio_fit: PortfolioFit | null;
  model_comparison: ModelComparisonRow[];
  warnings: string[];
};

export type RegimeState = {
  state_id: number;
  label: string;
  probability: string;
  mean_return_pct: string;
  volatility_pct: string;
  observation_count: number;
};

export type RegimeModel = {
  model_version_id: string;
  model_name: string;
  model_version: string;
  ticker: string;
  as_of_date: string;
  current_regime: string;
  confidence_score: string;
  state_probabilities: RegimeState[];
  transition_matrix: string[][];
  warnings: string[];
};

export type BacktestPeriod = {
  as_of_date: string;
  selected_tickers: string[];
  strategy_return_pct: string;
  benchmark_return_pct: string | null;
  alpha_pct: string | null;
  turnover_pct: string;
  cost_drag_pct: string;
  regime: string | null;
  skipped_by_regime: boolean;
};

export type BacktestRunInput = {
  tickers: string[];
  benchmark_ticker?: string | null;
  horizon_days?: number;
  feature_version?: string;
  label_source?: string;
  top_n?: number;
  min_names_per_period?: number;
  transaction_cost_bps?: string;
  slippage_bps?: string;
  execution_lag_days?: number;
  regime_filter?: boolean;
};

export type BacktestRun = {
  backtest_id: string;
  name: string;
  start_date: string | null;
  end_date: string | null;
  horizon_days: number;
  rebalance_count: number;
  selected_count_avg: string;
  cumulative_return_pct: string;
  benchmark_return_pct: string | null;
  alpha_pct: string | null;
  annualized_return_pct: string;
  annualized_volatility_pct: string;
  sharpe_ratio: string;
  max_drawdown_pct: string;
  hit_rate_pct: string;
  turnover_pct: string;
  cost_drag_pct: string;
  regime_filter_applied: boolean;
  skipped_by_regime: number;
  periods: BacktestPeriod[];
  warnings: string[];
};

export type SavedBacktestRun = {
  id: string;
  name: string;
  status: string;
  engine_version: string;
  parameters: Record<string, unknown>;
  start_date: string | null;
  end_date: string | null;
  horizon_days: number;
  rebalance_count: number;
  cumulative_return_pct: string;
  benchmark_return_pct: string | null;
  alpha_pct: string | null;
  annualized_return_pct: string;
  annualized_volatility_pct: string;
  sharpe_ratio: string;
  max_drawdown_pct: string;
  hit_rate_pct: string;
  turnover_pct: string;
  cost_drag_pct: string;
  regime_filter_applied: boolean;
  skipped_by_regime: number;
  created_at: string;
  periods: BacktestPeriod[];
  warnings: string[];
};

export type ResearchExperimentRecord = {
  id: string;
  name: string;
  experiment_type: string;
  status: string;
  hypothesis: string;
  parameters: Record<string, unknown>;
  metrics: Record<string, unknown>;
  primary_metric: string | null;
  primary_value: string | null;
  model_version_id: string | null;
  backtest_run_id: string | null;
  created_at: string;
};

export type ResearchNote = {
  id: string;
  title: string;
  body: string;
  tags: string[];
  experiment_id: string | null;
  created_at: string;
  updated_at: string;
};

export type ResearchNoteInput = {
  title: string;
  body: string;
  tags?: string[];
  experiment_id?: string | null;
};

export type ReportKind = "daily" | "weekly" | "monthly" | "quarterly" | "annual";
export type ReportCenterView = "overview" | "attribution" | "research" | "archive";

export type ReportQueryParams = {
  kind?: ReportKind;
  year?: number;
  month?: number;
  quarter?: number;
  as_of?: string;
};

export type ReportMetric = {
  label: string;
  value: string;
};

export type ReportCompactSection = {
  title: string;
  items: ReportMetric[];
  note: string | null;
};

export type MonthlyReport = {
  report_kind: ReportKind;
  report_title: string;
  period_key: string;
  period_label: string;
  month: string;
  portfolio_id: string;
  period_start: string;
  period_end: string;
  reporting_mode: string;
  generated_at: string;
  portfolio_name: string;
  nav: string;
  cash_balance: string;
  invested_value: string;
  period_cash_flow: string;
  period_trade_count: number;
  period_memo_count: number;
  monthly_cash_flow: string;
  monthly_trade_count: number;
  monthly_memo_count: number;
  risk_warning_count: number;
  cumulative_return_pct: string | null;
  metrics: ReportMetric[];
  top_positions: {
    ticker: string;
    name: string;
    asset_class: string;
    market_value: string;
    portfolio_weight_pct: string;
    unrealized_pnl: string;
  }[];
  recent_memos: {
    ticker: string;
    memo_date: string;
    classification: string;
    action: string | null;
    composite_score: string | null;
  }[];
  risk_warnings: string[];
  model_registry_summary: ReportMetric[];
  research_summary: ReportMetric[];
  attribution: {
    net_pnl: string;
    total_return_pct: string;
    total_fees: string;
    turnover_pct: string;
    hit_rate_pct: string | null;
    top_contributors: MonthlyReportAttributionRow[];
    top_detractors: MonthlyReportAttributionRow[];
    notes: string[];
  } | null;
  attribution_detail: AttributionReport | null;
  benchmark_summary: {
    benchmark_symbol: string;
    benchmark_name: string;
    period_return_pct: string | null;
    cumulative_return_pct: string | null;
    relative_return_pct: string | null;
    status: string;
    notes: string[];
  } | null;
  ai_overview?: ReportCompactSection;
  portfolio_positioning: ReportCompactSection;
  market_commentary: ReportCompactSection;
  strategy_changes: ReportCompactSection;
  research_pipeline: ReportCompactSection;
  commentary: string;
};

export type MonthlyReportAttributionRow = {
  ticker: string;
  name: string;
  net_pnl: string;
  contribution_pct_nav: string;
  portfolio_weight_pct: string;
};

export type ReportSnapshot = {
  id: string;
  report_kind: ReportKind;
  period_label: string;
  period_start: string;
  period_end: string;
  title: string;
  nav: string | null;
  return_pct: string | null;
  created_at: string;
  updated_at: string;
  payload_version: number;
  payload: MonthlyReport | null;
};

export type AttributionSummary = {
  portfolio_id: string;
  portfolio_name: string;
  generated_at: string;
  period_start: string | null;
  period_end: string;
  nav: string;
  cash_balance: string;
  invested_value: string;
  net_external_flow: string;
  total_deposits: string;
  total_withdrawals: string;
  gross_traded_value: string;
  total_fees: string;
  gross_realized_pnl: string;
  unrealized_pnl: string;
  net_pnl: string;
  portfolio_pnl_from_nav: string;
  reconciliation_gap: string;
  total_return_pct: string;
  fee_drag_pct: string;
  turnover_pct: string;
  hit_rate_pct: string | null;
  profit_factor: string | null;
  trade_count: number;
  closed_trade_count: number;
  winning_trade_count: number;
  losing_trade_count: number;
};

export type AttributionRow = {
  instrument: Instrument;
  status: string;
  quantity: string;
  average_cost: string;
  market_value: string;
  portfolio_weight_pct: string;
  gross_buys: string;
  gross_sells: string;
  gross_realized_pnl: string;
  unrealized_pnl: string;
  fees: string;
  net_pnl: string;
  contribution_pct_nav: string;
  return_on_traded_capital_pct: string;
  trade_count: number;
  closed_trade_count: number;
  win_rate_pct: string | null;
};

export type AttributionBucket = {
  name: string;
  exposure_pct: string;
  market_value: string;
  gross_traded_value: string;
  gross_realized_pnl: string;
  unrealized_pnl: string;
  fees: string;
  net_pnl: string;
  contribution_pct_nav: string;
  instrument_count: number;
};

export type AttributionRealizedEvent = {
  trade_id: string;
  trade_date: string;
  instrument: Instrument;
  quantity: string;
  exit_price: string;
  average_cost: string;
  gross_realized_pnl: string;
  fees: string;
  net_realized_pnl: string;
  return_pct: string;
};

export type AttributionReport = {
  summary: AttributionSummary;
  by_ticker: AttributionRow[];
  by_asset_class: AttributionBucket[];
  by_sector: AttributionBucket[];
  realized_events: AttributionRealizedEvent[];
  notes: string[];
};

export type ResearchLabSummary = {
  portfolio_name: string;
  nav: string;
  research_memo_count: number;
  active_opportunity_count: number;
  dataset_count: number;
  feature_set_count: number;
  model_count: number;
  backtest_count: number;
  warning_count: number;
};

export type ResearchPipelineStage = {
  key: string;
  label: string;
  count: number;
  description: string;
};

export type ResearchDataset = {
  key: string;
  name: string;
  source: string;
  row_count: number;
  instrument_count: number;
  latest_observation: string | null;
  frequency: string;
  status: string;
  validation_summary: string;
};

export type ResearchFeatureSet = {
  feature_version: string;
  snapshot_count: number;
  instrument_count: number;
  feature_count: number;
  first_as_of_date: string | null;
  last_as_of_date: string | null;
  average_quality_score: string | null;
  status: string;
  notes: string;
};

export type ResearchNotebook = {
  id: string;
  title: string;
  ticker: string;
  classification: string;
  memo_date: string;
  status: string;
  linked_recommendation_id: string | null;
  summary: string;
};

export type ResearchExperiment = {
  id: string;
  name: string;
  experiment_type: string;
  status: string;
  hypothesis: string;
  feature_version: string | null;
  horizon_days: number | null;
  validation_metric: string | null;
  validation_value: string | null;
  created_at: string;
};

export type ResearchBacktest = {
  id: string;
  name: string;
  status: string;
  strategy: string;
  benchmark: string | null;
  cost_model: string;
  latest_run_at: string | null;
  primary_metric: string | null;
  notes: string;
};

export type ResearchModel = {
  model_version_id: string;
  model_name: string;
  model_version: string;
  purpose: string;
  feature_version: string | null;
  horizon_days: number | null;
  training_rows: number | null;
  validation_rows: number | null;
  validation_directional_accuracy: string | null;
  validation_r2: string | null;
  status: string;
  created_at: string;
};

export type ResearchValidationCheck = {
  key: string;
  label: string;
  status: string;
  detail: string;
};

export type ResearchActionItem = {
  key: string;
  label: string;
  priority: string;
  owner_area: string;
  detail: string;
  action_path: string | null;
};

export type ResearchLabOverview = {
  generated_at: string;
  summary: ResearchLabSummary;
  pipeline: ResearchPipelineStage[];
  datasets: ResearchDataset[];
  feature_sets: ResearchFeatureSet[];
  notebooks: ResearchNotebook[];
  experiments: ResearchExperiment[];
  backtests: ResearchBacktest[];
  models: ResearchModel[];
  validation_checks: ResearchValidationCheck[];
  action_items: ResearchActionItem[];
  notes: string[];
};

export type ResearchPipelineRunInput = {
  tickers: string[];
  benchmark_ticker?: string;
  start_date: string;
  end_date?: string;
  horizon_days?: number;
  source?: string;
  train_model?: boolean;
};

export type ResearchPipelineRunStep = {
  name: string;
  status: string;
  message: string;
  rows: number | null;
};

export type ResearchPipelineRun = {
  tickers: string[];
  benchmark_ticker: string;
  start_date: string;
  end_date: string;
  horizon_days: number;
  steps: ResearchPipelineRunStep[];
  model_version_id: string | null;
  warnings: string[];
};

export type RiskPolicyLimit = {
  key: string;
  label: string;
  threshold_value: string;
  unit: string;
  scope: string;
  severity: string;
  direction: string;
  description: string;
};

export type RiskPolicy = {
  name: string;
  version: string;
  status: string;
  hierarchy: string[];
  limits: RiskPolicyLimit[];
};

export type RiskPosition = {
  instrument_id: string | null;
  ticker: string;
  name: string;
  asset_class: string;
  sector: string | null;
  quantity: string;
  average_cost: string;
  market_value: string;
  unrealized_pnl: string;
  weight_pct: string;
  volatility_pct: string | null;
  beta_to_benchmark: string | null;
  liquidity_days: string | null;
};

export type RiskMeasurement = {
  key: string;
  name: string;
  measurement_type: string;
  value: string | null;
  unit: string;
  threshold_value: string | null;
  passed: boolean;
  severity: string;
  message: string;
};

export type RiskExposureBucket = {
  name: string;
  exposure_pct: string;
  market_value: string;
};

export type RiskSnapshot = {
  snapshot_id: string | null;
  portfolio_id: string;
  portfolio_name: string;
  calculated_at: string;
  as_of_date: string;
  nav: string;
  cash_balance: string;
  invested_value: string;
  cash_pct: string;
  gross_exposure_pct: string;
  net_exposure_pct: string;
  top_position_pct: string;
  top5_concentration_pct: string;
  portfolio_volatility_pct: string | null;
  beta_to_benchmark: string | null;
  max_drawdown_pct: string | null;
  var_95_pct: string | null;
  expected_shortfall_95_pct: string | null;
  liquidity_days: string | null;
  risk_level: string;
  risk_level_label: string;
};

export type StressTestResult = {
  scenario_name: string;
  scenario_type: string;
  nav_before: string;
  nav_after: string;
  nav_impact: string;
  nav_impact_pct: string;
  severity: string;
  worst_positions: {
    ticker: string;
    shock_pct: string;
    impact: string;
    impact_pct_nav: string;
  }[];
  notes: string[];
};

export type CorrelationPair = {
  ticker_a: string;
  ticker_b: string;
  correlation: string;
};

export type RiskCentreOverview = {
  snapshot: RiskSnapshot;
  policy: RiskPolicy;
  positions: RiskPosition[];
  measurements: RiskMeasurement[];
  stress_tests: StressTestResult[];
  correlation_pairs: CorrelationPair[];
  asset_class_exposure: RiskExposureBucket[];
  sector_exposure: RiskExposureBucket[];
  notes: string[];
};

export type RiskSnapshotCapture = {
  snapshot_id: string;
  captured_at: string;
  measurement_count: number;
  position_count: number;
  stress_result_count: number;
};

export type StressScenarioInput = {
  name: string;
  market_shock_pct: string;
  sector_shocks_pct?: Record<string, string>;
  ticker_shocks_pct?: Record<string, string>;
  cash_shock_pct?: string;
  notes?: string;
};

export type PreTradeRiskInput = {
  instrument: ManualTradeInput["instrument"];
  side: "buy" | "sell";
  quantity: string;
  price: string;
  fees: string;
  trade_date?: string;
  rationale?: string;
};

export type PreTradeRiskCheck = {
  id: string;
  decision: string;
  risk_level: string;
  cash_impact: string;
  pro_forma_snapshot: RiskSnapshot;
  checks: RiskMeasurement[];
  stress_tests: StressTestResult[];
  messages: string[];
};

export type StrategyPodSignal = {
  key: string;
  label: string;
  value: string;
  status: string;
  detail: string | null;
  as_of_date: string | null;
};

export type StrategyPodLatestSnapshot = {
  snapshot_id: string;
  captured_at: string;
  as_of_date: string;
  current_signal_score: string | null;
  model_confidence: string | null;
  risk_level: string;
  allocation_recommendation: string;
};

export type StrategyPod = {
  id: string;
  code: string;
  name: string;
  pod_category: "alpha" | "hedge" | "treasury" | string;
  live_scope: "yes" | "limited" | "paper" | "research" | string;
  mandate: string;
  status: string;
  lifecycle_stage: string;
  capital_allocation_pct: string;
  risk_budget_pct: string;
  volatility_target_pct: string | null;
  max_drawdown_pct: string | null;
  turnover_ceiling_pct: string | null;
  approved_instruments: string[];
  shutdown_criteria: string | null;
  notes: string | null;
  current_signals: Record<string, unknown>;
  evaluation: Record<string, unknown>;
  live_signals: StrategyPodSignal[];
  current_signal_score: string | null;
  model_confidence: string | null;
  risk_level: string;
  allocation_recommendation: string;
  open_risk_warnings: string[];
  latest_snapshot: StrategyPodLatestSnapshot | null;
};

export type StrategyPodsOverview = {
  generated_at: string;
  portfolio_name: string;
  nav: string;
  risk_level: string;
  cash_pct?: string | null;
  allocation_total_pct: string;
  alpha_allocation_total_pct: string;
  treasury_target_pct: string;
  risk_budget_total_pct: string;
  unallocated_pct: string;
  alpha_pods: StrategyPod[];
  hedge_pods: StrategyPod[];
  treasury_pods: StrategyPod[];
  pods: StrategyPod[];
  warnings: string[];
};

export type StrategyPodUpdateInput = {
  status?: string;
  lifecycle_stage?: string;
  capital_allocation_pct?: string;
  risk_budget_pct?: string;
  volatility_target_pct?: string | null;
  max_drawdown_pct?: string | null;
  turnover_ceiling_pct?: string | null;
  approved_instruments?: string[];
  shutdown_criteria?: string | null;
  notes?: string | null;
};

export type StrategyPodSnapshot = {
  snapshot_id: string;
  strategy_pod_id: string;
  code: string;
  captured_at: string;
  as_of_date: string;
  status: string;
  lifecycle_stage: string;
  capital_allocation_pct: string;
  risk_budget_pct: string;
  current_signal_score: string | null;
  model_confidence: string | null;
  risk_level: string;
  allocation_recommendation: string;
};

export function getOperatingCoreDashboard(options?: ApiRequestOptions) {
  return fetchApi<OperatingCoreDashboard>("/api/operating-core/dashboard", options);
}

export function getCashLedgerHistory(options?: ApiRequestOptions) {
  return fetchApi<CashLedgerEntry[]>("/api/operating-core/cash-ledger/history", options);
}

export function createManualTrade(payload: ManualTradeInput, options?: ApiRequestOptions) {
  return postApi<Trade, ManualTradeInput>("/api/operating-core/trades", payload, options);
}

export function updateManualTrade(
  tradeId: string,
  payload: ManualTradeInput,
  options?: ApiRequestOptions,
) {
  return patchApi<Trade, ManualTradeInput>(
    `/api/operating-core/trades/${encodeURIComponent(tradeId)}`,
    payload,
    options,
  );
}

export function getTradeJournal(options?: ApiRequestOptions) {
  return fetchApi<TradeJournal>("/api/operating-core/trades", options);
}

export function getOpportunityQueue(
  params?: {
    page?: number;
    page_size?: number;
    status?: string;
  } & ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  if (params?.status && params.status !== "all") search.set("status", params.status);
  const query = search.toString();
  return fetchApi<OpportunityQueue>(
    `/api/opportunity-queue${query ? `?${query}` : ""}`,
    { accessToken: params?.accessToken },
  );
}

export function createOpportunity(
  payload: OpportunityCreateInput,
  options?: ApiRequestOptions,
) {
  return postApi<Opportunity, OpportunityCreateInput>(
    "/api/opportunity-queue",
    payload,
    options,
  );
}

export function updateOpportunity(
  opportunityId: string,
  payload: OpportunityUpdateInput,
  options?: ApiRequestOptions,
) {
  return patchApi<Opportunity, OpportunityUpdateInput>(
    `/api/opportunity-queue/${encodeURIComponent(opportunityId)}`,
    payload,
    options,
  );
}

export function getRecentTickerMemos(options?: ApiRequestOptions) {
  return fetchApi<TickerMemoSummary[]>("/api/ticker-intelligence/memos", options);
}

export function getTickerMemo(memoId: string, options?: ApiRequestOptions) {
  return fetchApi<TickerMemo>(
    `/api/ticker-intelligence/memos/${encodeURIComponent(memoId)}`,
    options,
  );
}

export function getTickerDesk(ticker: string, options?: ApiRequestOptions) {
  return fetchApi<TickerDesk>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/desk`,
    options,
  );
}

export function getTickerChart(
  ticker: string,
  range = "1d",
  options?: ApiRequestOptions,
) {
  return fetchApi<RadarWatchlistChart>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/chart?range=${encodeURIComponent(range)}`,
    options,
  );
}

export function getTickerVerdict(
  ticker: string,
  params?: { market?: string },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.market) search.set("market", params.market);
  const query = search.toString();
  return fetchApi<TickerVerdict>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/verdict${
      query ? `?${query}` : ""
    }`,
    options,
  );
}

export function createTickerTriage(
  ticker: string,
  params?: { market?: string },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.market) search.set("market", params.market);
  const query = search.toString();
  return postApi<TickerVerdict, Record<string, never>>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/triage${
      query ? `?${query}` : ""
    }`,
    {},
    options,
  );
}

export function confirmTickerTriageEntryPlan(
  ticker: string,
  triageRunId: string,
  payload: TickerTriageEntryPlanConfirmInput,
  options?: ApiRequestOptions,
) {
  return postApi<TickerVerdict, TickerTriageEntryPlanConfirmInput>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/triage/${encodeURIComponent(triageRunId)}/entry-plan`,
    payload,
    options,
  );
}

export function getTickerPrefill(
  ticker: string,
  market?: string,
  scope: TickerPrefillScope = "identity",
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams({ scope });
  if (market && market !== "auto") {
    search.set("market", market);
  }
  return fetchApi<TickerPrefill>(
    `/api/ticker-intelligence/${encodeURIComponent(ticker)}/prefill?${search.toString()}`,
    options,
  );
}

export function getTickerSuggestions(
  query: string,
  market = "US",
  limit = 8,
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams({ query, market, limit: String(limit) });
  return fetchApi<TickerSuggestion[]>(
    `/api/ticker-intelligence/suggestions?${search.toString()}`,
    options,
  );
}

export function createTickerAIDraft(
  payload: TickerAIDraftInput,
  options?: ApiRequestOptions,
) {
  return postApi<TickerAIDraft, TickerAIDraftInput>(
    "/api/ticker-intelligence/ai/draft",
    payload,
    options,
  );
}

export function createTickerAnalysis(
  payload: TickerAnalysisInput,
  options?: ApiRequestOptions,
) {
  return postApi<TickerAnalysis, TickerAnalysisInput>(
    "/api/ticker-intelligence/analyze",
    payload,
    options,
  );
}

export function getTickerMLReport(
  ticker: string,
  horizonDays = 63,
  options?: ApiRequestOptions,
) {
  return fetchApi<TickerMLReport>(
    `/api/ticker-intelligence/ml/report/${encodeURIComponent(ticker)}?horizon_days=${horizonDays}`,
    options,
  );
}

export function getPredictiveModelComparison(options?: ApiRequestOptions) {
  return fetchApi<ModelComparisonRow[]>("/api/ticker-intelligence/ml/models", options);
}

export function getLatestRegimeModel(options?: ApiRequestOptions) {
  return fetchApi<RegimeModel>("/api/ticker-intelligence/ml/regime/latest", options);
}

export function createFactorBacktest(payload: BacktestRunInput, options?: ApiRequestOptions) {
  return postApi<BacktestRun, BacktestRunInput>(
    "/api/ticker-intelligence/ml/backtests/factor",
    payload,
    options,
  );
}

export type RegimeModelFitInput = {
  ticker?: string;
  source?: string;
  state_count?: number;
  lookback_days?: number;
};

export function fitRegimeModel(payload: RegimeModelFitInput, options?: ApiRequestOptions) {
  return postApi<RegimeModel, RegimeModelFitInput>(
    "/api/ticker-intelligence/ml/regime/hmm",
    payload,
    options,
  );
}

export type YahooPriceBackfillInput = {
  ticker: string;
  start_date: string;
  end_date?: string;
  name?: string;
  asset_class?: string;
  exchange?: string;
  currency?: string;
  yahoo_symbol?: string;
};

export type PriceBackfillResult = {
  ticker: string;
  source: string;
  start_date: string;
  end_date: string;
  rows_fetched: number;
  rows_saved: number;
};

export type TrainingLabelGenerateInput = {
  ticker: string;
  benchmark_ticker?: string;
  horizons?: number[];
  source?: string;
};

export type TrainingLabelResult = {
  ticker: string;
  benchmark_ticker: string | null;
  horizons: number[];
  labels_generated: number;
  first_as_of_date: string | null;
  last_as_of_date: string | null;
};

export type PriceFeatureBuildInput = {
  tickers: string[];
  source?: string;
  feature_version?: string;
};

export type PriceFeatureBuildResult = {
  feature_version: string;
  source: string;
  tickers: string[];
  snapshots_saved: number;
  first_as_of_date: string | null;
  last_as_of_date: string | null;
};

export type PredictiveModelTrainInput = {
  tickers: string[];
  horizon_days?: number;
  benchmark_ticker?: string;
  feature_version?: string;
  label_source?: string;
  ridge_alpha?: string;
};

export type PredictiveModelTrainResult = {
  model_version_id: string;
  model_name: string;
  model_version: string;
  horizon_days: number;
  feature_version: string;
  training_rows: number;
  validation_rows: number;
  feature_names: string[];
  metrics: Record<string, unknown>;
};

export function backfillYahooPrices(
  payload: YahooPriceBackfillInput,
  options?: ApiRequestOptions,
) {
  return postApi<PriceBackfillResult, YahooPriceBackfillInput>(
    "/api/ticker-intelligence/ml/prices/yahoo/backfill",
    payload,
    options,
  );
}

export function generateTrainingLabels(
  payload: TrainingLabelGenerateInput,
  options?: ApiRequestOptions,
) {
  return postApi<TrainingLabelResult, TrainingLabelGenerateInput>(
    "/api/ticker-intelligence/ml/labels",
    payload,
    options,
  );
}

export function buildPriceFeatures(payload: PriceFeatureBuildInput, options?: ApiRequestOptions) {
  return postApi<PriceFeatureBuildResult, PriceFeatureBuildInput>(
    "/api/ticker-intelligence/ml/features/price",
    payload,
    options,
  );
}

export function trainPredictiveModel(
  payload: PredictiveModelTrainInput,
  options?: ApiRequestOptions,
) {
  return postApi<PredictiveModelTrainResult, PredictiveModelTrainInput>(
    "/api/ticker-intelligence/ml/train",
    payload,
    options,
  );
}

export function getCurrentMonthlyReport(
  params?: { year?: number; month?: number },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.year) search.set("year", String(params.year));
  if (params?.month) search.set("month", String(params.month));
  const query = search.toString();
  return fetchApi<MonthlyReport>(
    `/api/reports/monthly${query ? `?${query}` : ""}`,
    options,
  );
}

export function getReportOverview(
  params?: ReportQueryParams,
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.kind) search.set("kind", params.kind);
  if (params?.year) search.set("year", String(params.year));
  if (params?.month) search.set("month", String(params.month));
  if (params?.quarter) search.set("quarter", String(params.quarter));
  if (params?.as_of) search.set("as_of", params.as_of);
  const query = search.toString();
  return fetchApi<MonthlyReport>(
    `/api/reports/current${query ? `?${query}` : ""}`,
    options,
  );
}

export function getReportSnapshots(limit = 20, options?: ApiRequestOptions) {
  return fetchApi<ReportSnapshot[]>(`/api/reports/snapshots?limit=${limit}`, options);
}

export function getReportSnapshot(snapshotId: string, options?: ApiRequestOptions) {
  return fetchApi<ReportSnapshot>(
    `/api/reports/snapshots/${encodeURIComponent(snapshotId)}`,
    options,
  );
}

export function saveReportSnapshot(
  payload: ReportQueryParams,
  options?: ApiRequestOptions,
) {
  return postApi<
    ReportSnapshot,
    Omit<ReportQueryParams, "kind"> & { report_kind?: ReportKind }
  >("/api/reports/snapshots", { ...payload, report_kind: payload.kind }, options);
}

export function updateReportSnapshotTitle(
  snapshotId: string,
  title: string,
  options?: ApiRequestOptions,
) {
  return patchApi<ReportSnapshot, { title: string }>(
    `/api/reports/snapshots/${encodeURIComponent(snapshotId)}`,
    { title },
    options,
  );
}

export function deleteReportSnapshot(snapshotId: string, options?: ApiRequestOptions) {
  return deleteApi(`/api/reports/snapshots/${encodeURIComponent(snapshotId)}`, options);
}

export function getAttributionReport(options?: ApiRequestOptions) {
  return fetchApi<AttributionReport>("/api/attribution/overview", options);
}

export function getResearchLabOverview(options?: ApiRequestOptions) {
  return fetchApi<ResearchLabOverview>("/api/research-lab/overview", options);
}

export function getResearchExperiments(limit = 50, options?: ApiRequestOptions) {
  return fetchApi<ResearchExperimentRecord[]>(
    `/api/research-lab/experiments?limit=${limit}`,
    options,
  );
}

export function getSavedBacktests(limit = 25, options?: ApiRequestOptions) {
  return fetchApi<SavedBacktestRun[]>(
    `/api/research-lab/backtests?limit=${limit}`,
    options,
  );
}

export function getSavedBacktest(backtestId: string, options?: ApiRequestOptions) {
  return fetchApi<SavedBacktestRun>(
    `/api/research-lab/backtests/${backtestId}`,
    options,
  );
}

export function getResearchNotes(options?: ApiRequestOptions) {
  return fetchApi<ResearchNote[]>("/api/research-lab/notes", options);
}

export function createResearchNote(
  payload: ResearchNoteInput,
  options?: ApiRequestOptions,
) {
  return postApi<ResearchNote, ResearchNoteInput>(
    "/api/research-lab/notes",
    payload,
    options,
  );
}

export function deleteResearchNote(noteId: string, options?: ApiRequestOptions) {
  return deleteApi(`/api/research-lab/notes/${noteId}`, options);
}

export function runResearchDataPipeline(
  payload: ResearchPipelineRunInput,
  options?: ApiRequestOptions,
) {
  return postApi<ResearchPipelineRun, ResearchPipelineRunInput>(
    "/api/ticker-intelligence/ml/pipeline/run",
    payload,
    options,
  );
}

export function getRiskCentreOverview(options?: ApiRequestOptions) {
  return fetchApi<RiskCentreOverview>("/api/risk-centre/overview", options);
}

export function captureRiskSnapshot(options?: ApiRequestOptions) {
  return postApi<RiskSnapshotCapture, Record<string, never>>(
    "/api/risk-centre/snapshots",
    {},
    options,
  );
}

export function createCustomStressTest(
  payload: StressScenarioInput,
  options?: ApiRequestOptions,
) {
  return postApi<StressTestResult, StressScenarioInput>(
    "/api/risk-centre/stress-tests",
    payload,
    options,
  );
}

export function createPreTradeRiskCheck(
  payload: PreTradeRiskInput,
  options?: ApiRequestOptions,
) {
  return postApi<PreTradeRiskCheck, PreTradeRiskInput>(
    "/api/risk-centre/pre-trade-check",
    payload,
    options,
  );
}

export function getStrategyPods(options?: ApiRequestOptions) {
  return fetchApi<StrategyPodsOverview>("/api/strategy-pods", options);
}

export function getStrategyPod(code: string, options?: ApiRequestOptions) {
  return fetchApi<StrategyPod>(
    `/api/strategy-pods/${encodeURIComponent(code)}`,
    options,
  );
}

export function updateStrategyPod(
  code: string,
  payload: StrategyPodUpdateInput,
  options?: ApiRequestOptions,
) {
  return patchApi<StrategyPod, StrategyPodUpdateInput>(
    `/api/strategy-pods/${encodeURIComponent(code)}`,
    payload,
    options,
  );
}

export function getStrategyPodSnapshots(code: string, options?: ApiRequestOptions) {
  return fetchApi<StrategyPodSnapshot[]>(
    `/api/strategy-pods/${encodeURIComponent(code)}/snapshots`,
    options,
  );
}

export function captureStrategyPodSnapshot(code: string, options?: ApiRequestOptions) {
  return postApi<StrategyPodSnapshot, Record<string, never>>(
    `/api/strategy-pods/${encodeURIComponent(code)}/snapshots`,
    {},
    options,
  );
}

export type SystemLogEntry = {
  id: string;
  level: string;
  category: string;
  event: string;
  message: string;
  context: Record<string, unknown>;
  created_at: string;
};

export type AdministrationModelVersion = {
  id: string;
  name: string;
  version: string;
  pod: string;
  purpose: string;
  approved_use: string | null;
  shutdown_criteria: string | null;
  validation_status: string;
  created_at: string;
};

export type AdministrationDataVersion = {
  key: string;
  label: string;
  record_count: number;
  instrument_count: number;
  latest_as_of_date: string | null;
};

export type AdministrationPortfolioRule = {
  name: string;
  limit_type: string;
  threshold_value: string;
  unit: string;
  scope: string;
};

export type AdministrationRiskPolicy = {
  id: string;
  name: string;
  version: string;
  status: string;
  effective_at: string;
  limit_count: number;
  notes: string | null;
};

export type PriceRefreshRun = {
  id: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  ticker_count: number;
  success_count: number;
  failure_count: number;
  positions_marked: number;
  interval_seconds: number;
  errors: Array<{ ticker?: string; error: string }>;
};

export type FxRateSnapshot = {
  base_currency: string;
  quote_currency: string;
  rate: string;
  source: string;
  as_of: string;
  is_stale: boolean;
};

export type SystemLogList = {
  items: SystemLogEntry[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
};

export type AdministrationOverview = {
  generated_at: string;
  portfolio_name: string;
  system_logs: SystemLogEntry[];
  system_log_total: number;
  model_versions: AdministrationModelVersion[];
  data_versions: AdministrationDataVersion[];
  portfolio_rules: AdministrationPortfolioRule[];
  risk_policies: AdministrationRiskPolicy[];
};

export function getAdministrationOverview(
  params?: { log_limit?: number; log_category?: string },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.log_limit) search.set("log_limit", String(params.log_limit));
  if (params?.log_category && params.log_category !== "all") {
    search.set("log_category", params.log_category);
  }
  const query = search.toString();
  return fetchApi<AdministrationOverview>(
    `/api/administration/overview${query ? `?${query}` : ""}`,
    options,
  );
}

export function getAdministrationLogs(
  params?: { page?: number; page_size?: number; log_category?: string },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  if (params?.log_category && params.log_category !== "all") {
    search.set("log_category", params.log_category);
  }
  const query = search.toString();
  return fetchApi<SystemLogList>(
    `/api/administration/logs${query ? `?${query}` : ""}`,
    options,
  );
}

export type MarketRadarSession = {
  jurisdiction: string;
  is_open: boolean;
  in_post_close_window: boolean;
  allows_discovery: boolean;
  label: string;
  vendors: string[];
};

export type MarketRadarRun = {
  id: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  triggered_by_user_id: string | null;
  jurisdictions_requested: string[];
  jurisdictions_scanned: string[];
  jurisdictions_skipped: Array<{
    jurisdiction?: string;
    reason?: string;
    vendors_not_called?: string[];
  }>;
  vendor_calls: number;
  cache_hits: number;
  catalog_count: number;
  working_set_count: number;
  flagged_count: number;
  promoted_count: number;
  promotion_owner_ids: string[];
  notes: string[];
  errors: Array<{ error?: string }>;
};

export type MarketRadarName = {
  ticker: string;
  name: string;
  jurisdiction: string;
  sector: string | null;
  industry: string | null;
  asset_class: string;
  currency: string;
  source: string;
  always_watched: boolean;
  price: string | null;
  change_pct: string | null;
  volume: number | null;
  volume_ratio: string | null;
  anomaly_score: string;
  radar_priority?: string | null;
  priority_score?: string | null;
  auto_promote?: boolean;
  priority_reasons?: string[];
  flags: string[];
  evidence: Record<string, unknown>;
  sparkline: Array<Record<string, unknown>>;
  as_of: string;
  source_as_of: string | null;
  carried_forward: boolean;
  stale_reason: string | null;
  on_watchlist?: boolean;
  pinned_prior?: boolean;
  in_portfolio?: boolean;
  care_tier?: "position" | "watchlist" | "queue" | "universe";
};

export type MarketRadarIndustry = {
  name: string;
  jurisdiction: string;
  name_count: number;
  flagged_count: number;
  heat: string;
  status?: "quiet" | "isolated_names" | "industry_event" | "market_event";
  median_change_pct?: string | null;
  median_volume_ratio?: string | null;
  declining_count?: number;
  advancing_count?: number;
  names: MarketRadarName[];
};

export type RadarWatchlistItem = {
  ticker: string;
  name: string;
  jurisdiction: string;
  notes: string | null;
  added_at: string;
  on_watchlist: boolean;
  price: string | null;
  change_pct: string | null;
  volume: number | null;
  volume_ratio: string | null;
  anomaly_score: string | null;
  flags: string[];
  evidence: Record<string, unknown>;
  sparkline: Array<Record<string, unknown>>;
  as_of: string | null;
  source_as_of: string | null;
  carried_forward: boolean;
  scan_state: string | null;
  scan_delta_change_pct: string | null;
  scan_delta_price_pct: string | null;
};

export type RadarWatchlistClock = {
  label: string;
  change_pct?: string | null;
  price_return_zscore?: unknown;
  volume_zscore?: unknown;
  volatility_ratio?: unknown;
  scan_state?: unknown;
  scan_delta_change_pct?: unknown;
  scan_delta_price_pct?: unknown;
  scan_minutes_since_prior?: unknown;
};

export type RadarWatchlistDetail = RadarWatchlistItem & {
  clocks: Record<string, RadarWatchlistClock>;
};

export type RadarWatchlistChartPoint = {
  at: string | null;
  date: string | null;
  price: string | null;
  volume: number | null;
  change_pct: string | null;
  source: string | null;
};

export type RadarWatchlistChart = {
  ticker: string;
  range: string;
  source: string;
  filled_from_vendor: boolean;
  note: string | null;
  points: RadarWatchlistChartPoint[];
};

export type MarketRadarOverview = {
  generated_at: string;
  sessions: MarketRadarSession[];
  latest_run: MarketRadarRun | null;
  working_set_count: number;
  flagged_count: number;
  p0_count?: number;
  p1_count?: number;
  p2_count?: number;
  p3_count?: number;
  industries: MarketRadarIndustry[];
  working_set: MarketRadarName[];
  flagged: MarketRadarName[];
  queue_candidates?: MarketRadarName[];
  desk_alerts?: MarketRadarName[];
  watchlist: RadarWatchlistItem[];
  scan_changes: MarketRadarName[];
};

export function getMarketRadarOverview(
  jurisdiction = "all",
  options?: ApiRequestOptions,
) {
  const query = jurisdiction && jurisdiction !== "all" ? `?jurisdiction=${jurisdiction}` : "";
  return fetchApi<MarketRadarOverview>(`/api/market-radar/overview${query}`, options);
}

/** One copy of each displayed name; no chart payload or repeated focus lists. */
export function getMarketRadarDesk(options?: ApiRequestOptions) {
  return fetchApi<MarketRadarOverview>("/api/market-radar/overview?compact=true", options);
}

export type NewsItem = {
  id: string;
  provider: string;
  provider_id: string;
  source_name: string | null;
  title: string;
  summary: string | null;
  url: string | null;
  published_at: string | null;
  crawled_at: string | null;
  jurisdiction: string | null;
  event_type: string | null;
  sentiment_label: string | null;
  sentiment_score: string | null;
  tickers: string[];
  starred: boolean;
};

export type NewsPollRun = {
  id: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  trigger: string;
  target_scope: string | null;
  target_key: string | null;
  provider_calls: number;
  items_seen: number;
  items_created: number;
  items_updated: number;
  interval_seconds: number;
  cache_hit: boolean;
  provider_plan: string[];
  errors: Array<{ error?: string }>;
  notes: string[];
};

export type NewsPagination = {
  page: number;
  page_size: number;
  total: number;
  has_next: boolean;
  has_previous: boolean;
};

export type NewsOverview = {
  generated_at: string;
  latest_run: NewsPollRun | null;
  current: NewsItem[];
  current_page: NewsPagination;
  ticker: string | null;
  ticker_items: NewsItem[];
  ticker_page?: NewsPagination | null;
  watchlist_items: NewsItem[];
  saved_items: NewsItem[];
  provider_notes: string[];
};

export function getNewsOverview(
  params?: {
    ticker?: string;
    market?: "US" | "NG";
    jurisdiction?: "US" | "NG" | "all";
    page?: number;
    page_size?: number;
    ticker_page?: number;
    ticker_page_size?: number;
  },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.ticker) search.set("ticker", params.ticker);
  if (params?.market) search.set("market", params.market);
  if (params?.jurisdiction && params.jurisdiction !== "all") {
    search.set("jurisdiction", params.jurisdiction);
  }
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  if (params?.ticker_page) search.set("ticker_page", String(params.ticker_page));
  if (params?.ticker_page_size) {
    search.set("ticker_page_size", String(params.ticker_page_size));
  }
  const query = search.toString();
  return fetchApi<NewsOverview>(`/api/news/overview${query ? `?${query}` : ""}`, options);
}

export function pollNews(
  payload?: { jurisdiction?: "US" | "NG" | "all"; force?: boolean },
  options?: ApiRequestOptions,
) {
  return postApi<NewsPollRun, { jurisdiction?: "US" | "NG" | "all"; force?: boolean }>(
    "/api/news/poll",
    payload ?? {},
    options,
  );
}

export function refreshTickerNews(
  ticker: string,
  payload?: { market?: "US" | "NG"; force?: boolean },
  options?: ApiRequestOptions,
) {
  return postApi<NewsPollRun, { market?: "US" | "NG"; force?: boolean }>(
    `/api/news/ticker/${encodeURIComponent(ticker)}/refresh`,
    payload ?? {},
    options,
  );
}

export function setNewsStar(
  newsItemId: string,
  starred: boolean,
  options?: ApiRequestOptions,
) {
  return putApi<{ news_item_id: string; starred: boolean }, Record<string, never>>(
    `/api/news/items/${encodeURIComponent(newsItemId)}/star?starred=${String(starred)}`,
    {},
    options,
  );
}

export function runMarketRadarScan(
  payload?: { jurisdictions?: Array<"US" | "NG">; force?: boolean },
  options?: ApiRequestOptions,
) {
  return postApi<MarketRadarRun, { jurisdictions?: Array<"US" | "NG">; force?: boolean }>(
    "/api/market-radar/scan",
    payload ?? {},
    options,
  );
}

export function getRadarWatchlist(options?: ApiRequestOptions) {
  return fetchApi<{ items: RadarWatchlistItem[] }>("/api/market-radar/watchlist", options);
}

export function addRadarWatchlistItem(
  payload: { ticker: string; notes?: string; market?: "US" | "NG" },
  options?: ApiRequestOptions,
) {
  return postApi<RadarWatchlistItem, { ticker: string; notes?: string; market?: "US" | "NG" }>(
    "/api/market-radar/watchlist",
    payload,
    options,
  );
}

export function removeRadarWatchlistItem(ticker: string, options?: ApiRequestOptions) {
  return deleteApi(`/api/market-radar/watchlist/${encodeURIComponent(ticker)}`, options);
}

export function getRadarWatchlistTicker(ticker: string, options?: ApiRequestOptions) {
  return fetchApi<RadarWatchlistDetail>(
    `/api/market-radar/watchlist/${encodeURIComponent(ticker)}`,
    options,
  );
}

export function getRadarWatchlistChart(
  ticker: string,
  range = "1d",
  options?: ApiRequestOptions,
) {
  return fetchApi<RadarWatchlistChart>(
    `/api/market-radar/watchlist/${encodeURIComponent(ticker)}/chart?range=${encodeURIComponent(range)}`,
    options,
  );
}

export type InvestAccount = {
  id: string;
  account_number: string;
  broker_provider: string;
  status: string;
  base_currency: string;
  cash: string;
  buying_power: string;
  created_at: string;
};

export type InvestHolding = {
  ticker: string;
  name: string;
  asset_class: string | null;
  currency: string;
  quantity: string;
  average_cost: string;
  current_price: string | null;
  market_value: string;
  allocation_pct: string | null;
  unrealized_pnl: string;
  unrealized_pnl_pct: string | null;
  href: string | null;
};

export type InvestAllocationBucket = {
  name: string;
  value: string;
  allocation_pct: string;
};

export type InvestQuickAction = {
  title: string;
  detail: string;
  href: string;
};

export type InvestHome = {
  account: InvestAccount;
  portfolio_value: string;
  cash: string;
  invested: string;
  total_return: string;
  total_return_pct: string | null;
  today_change: string | null;
  today_change_pct: string | null;
  allocation: InvestAllocationBucket[];
  holdings: InvestHolding[];
  headlines: string[];
  quick_actions: InvestQuickAction[];
  trading_mode?: "manual" | "automatic";
  reserved_cash?: string;
  realized_pnl?: string;
  automation_status?: string;
  halt_reason?: string | null;
  automation_blockers?: string[];
  last_cycle_at?: string | null;
  pending_orders?: number;
  managed_positions?: number;
  gross_exposure?: string;
  net_exposure?: string;
  short_exposure?: string;
};

export type InvestOrder = {
  id: string;
  ticker: string;
  name: string;
  asset_class: string | null;
  currency: string;
  side: string;
  order_type: string;
  quantity: string | null;
  notional: string | null;
  limit_price?: string | null;
  expires_at?: string | null;
  status: string;
  submitted_at: string;
  filled_at: string | null;
  average_fill_price: string | null;
  filled_quantity: string | null;
  broker_provider: string | null;
  broker_order_id: string | null;
  warnings: string[];
};

export type InvestWatchlistItem = {
  id: string;
  ticker: string;
  name: string;
  asset_class: string | null;
  currency: string;
  href: string;
  notes: string | null;
  date_added: string;
  price: string | null;
  change_pct?: string | null;
  headline?: string | null;
  unusual?: boolean;
  unusual_label?: string | null;
};

export type InvestInstrument = {
  ticker: string;
  name: string;
  asset_class: string;
  exchange: string | null;
  currency: string;
  sector: string | null;
  industry: string | null;
  price: string | null;
};

export type InvestResearchMetric = {
  label: string;
  value: string;
  tone: string;
};

export type InvestResearchSection = {
  id: string;
  title: string;
  summary: string;
  metrics: InvestResearchMetric[];
  notes: string[];
};

export type InvestPeaseFactor = {
  id: string;
  label: string;
  score: string | null;
  notes: string;
  tone: string;
};

export type InvestPeaseView = {
  stance: string;
  stance_label: string;
  summary: string;
  coverage_pct: string;
  looks_good: string[];
  watch_outs: string[];
  factors: InvestPeaseFactor[];
  radar_note: string | null;
  source: string | null;
  warnings: string[];
};

export type InvestInstrumentResearch = {
  ticker: string;
  name: string;
  generated_at: string;
  overview: string;
  sections: InvestResearchSection[];
  pease_view?: InvestPeaseView | null;
  withheld_capital_signals: string[];
  news_href: string | null;
};

export type InvestRiskCheck = {
  code: string;
  level: string;
  message: string;
  passed: boolean;
};

export type InvestFixedIncomeCashflow = {
  payment_date: string;
  cashflow_type: string;
  amount_per_100: string;
  description: string;
};

export type InvestFixedIncomeProduct = {
  ticker: string;
  name: string;
  market: string;
  currency: string;
  issuer: string;
  instrument_type: string;
  tenor: string;
  maturity_date: string | null;
  indicative_yield_pct: string | null;
  coupon_rate_pct: string | null;
  settlement_date: string | null;
  days_to_maturity: number | null;
  clean_price: string | null;
  accrued_interest: string | null;
  dirty_price: string | null;
  yield_to_maturity_pct: string | null;
  next_coupon_date: string | null;
  face_value_increment: string | null;
  quote_status: string | null;
  quote_source: string | null;
  quote_provider: string | null;
  quote_provider_label: string | null;
  quote_quality: string | null;
  quote_quality_label: string | null;
  quote_type: string | null;
  quote_as_of: string | null;
  quote_stale_after: string | null;
  quote_is_live: boolean;
  quote_stale: boolean;
  bid_price: string | null;
  ask_price: string | null;
  mid_price: string | null;
  last_price: string | null;
  bid_yield_pct: string | null;
  ask_yield_pct: string | null;
  mid_yield_pct: string | null;
  last_yield_pct: string | null;
  minimum_order_amount: string;
  liquidity: string;
  risk_level: string;
  expected_payout: string;
  trade_status: string;
  proxy_ticker?: string | null;
  proxy_label?: string | null;
  retail_notes: string[];
  pricing_assumptions: string[];
  cashflows: InvestFixedIncomeCashflow[];
  risk_checks: InvestRiskCheck[];
};

export type InvestMarketQuote = {
  ticker: string;
  label: string;
  name: string;
  market: string;
  group: string;
  trade_status: string;
  currency: string;
  price: string | null;
  change_pct: string | null;
  as_of: string | null;
  quote_status: string;
  href: string;
};

export type InvestMarketBoard = {
  id: string;
  title: string;
  description: string;
  items: InvestMarketQuote[];
};

export type InvestMarkets = {
  generated_at: string;
  summary: string;
  sessions: { market: string; label: string; is_open: boolean }[];
  boards: InvestMarketBoard[];
  fixed_income: InvestFixedIncomeProduct[];
};

export type InvestDiscoverItem = {
  title: string;
  subtitle: string | null;
  badge: string | null;
  href: string | null;
  tone: string;
  metadata: string[];
};

export type InvestDiscoverSection = {
  id: string;
  title: string;
  description: string;
  items: InvestDiscoverItem[];
};

export type InvestDiscover = {
  generated_at: string;
  summary: string;
  narrative?: string | null;
  sections: InvestDiscoverSection[];
  next_actions: InvestDiscoverItem[];
};

export type InvestNewsItem = {
  id: string;
  provider: string;
  provider_id: string;
  source_name: string | null;
  title: string;
  summary: string | null;
  url: string | null;
  published_at: string | null;
  crawled_at: string | null;
  jurisdiction: string | null;
  event_type: string | null;
  sentiment_label: string | null;
  sentiment_score: string | null;
  tickers: string[];
  starred: boolean;
};

export type InvestNewsPagination = {
  page: number;
  page_size: number;
  total: number;
  has_next: boolean;
  has_previous: boolean;
};

export type InvestNewsOverview = {
  generated_at: string;
  summary: string;
  portfolio_tickers: string[];
  watchlist_tickers: string[];
  markets_tickers: string[];
  for_you: InvestNewsItem[];
  portfolio_items: InvestNewsItem[];
  watchlist_items: InvestNewsItem[];
  markets_items: InvestNewsItem[];
  income_tickers?: string[];
  income_items?: InvestNewsItem[];
  income_page?: InvestNewsPagination;
  headlines: InvestNewsItem[];
  headlines_page: InvestNewsPagination;
  for_you_page?: InvestNewsPagination;
  markets_page?: InvestNewsPagination;
  ticker: string | null;
  ticker_items: InvestNewsItem[];
  ticker_page?: InvestNewsPagination | null;
  saved_items: InvestNewsItem[];
  saved_page?: InvestNewsPagination;
};

export type InvestTransaction = {
  id: string;
  entry_type: string;
  amount: string;
  currency: string;
  ticker: string | null;
  occurred_at: string;
  description: string | null;
};

export type InvestProfilePermission = {
  code: string;
  label: string;
  enabled: boolean;
  description: string;
};

export type InvestProfileActivity = {
  event: string;
  message: string;
  occurred_at: string;
  level: string;
};

export type InvestProfile = {
  user_id: string;
  email: string | null;
  full_name: string | null;
  role: string | null;
  account: InvestAccount;
  permissions: InvestProfilePermission[];
  product_boundary: string[];
  notification_settings: string[];
  recent_activity: InvestProfileActivity[];
};

export type InvestSearchMarket = {
  code: string;
  label: string;
};

export type InvestSearchDefaults = {
  default_query: string;
  default_market: string;
  markets: InvestSearchMarket[];
};

export type InvestNewsUiSettings = {
  headlines_page_size: number;
  section_page_size: number;
  ticker_page_size: number;
  refresh_ms: number;
};

export type InvestConfig = {
  search: InvestSearchDefaults;
  news: InvestNewsUiSettings;
};

export function getInvestHome(options?: ApiRequestOptions) {
  return fetchApi<InvestHome>("/api/invest/home", options);
}

export function setInvestTradingMode(mode: "manual" | "automatic") {
  return postApi<{
    trading_mode: "manual" | "automatic";
    automation_status: string;
    halt_reason: string | null;
    reserved_cash: string;
    blockers: string[];
  }, { mode: "manual" | "automatic" }>("/api/invest/trading-mode", { mode });
}

export function getInvestConfig(options?: ApiRequestOptions) {
  return fetchApi<InvestConfig>("/api/invest/config", options);
}

export function getInvestAccount(options?: ApiRequestOptions) {
  return fetchApi<InvestAccount>("/api/invest/account", options);
}

export function getInvestProfile(options?: ApiRequestOptions) {
  return fetchApi<InvestProfile>("/api/invest/profile", options);
}

export function getInvestActivity(limit = 100, options?: ApiRequestOptions) {
  return fetchApi<InvestProfileActivity[]>(
    `/api/invest/activity?limit=${encodeURIComponent(String(limit))}`,
    options,
  );
}

export function getInvestOrders(options?: ApiRequestOptions) {
  return fetchApi<InvestOrder[]>("/api/invest/orders", options);
}

export function getInvestOrder(orderId: string, options?: ApiRequestOptions) {
  return fetchApi<InvestOrder>(
    `/api/invest/orders/${encodeURIComponent(orderId)}`,
    options,
  );
}

export function createInvestOrder(
  payload: {
    ticker: string;
    side: "BUY" | "SELL";
    order_type?: "market" | "limit";
    amount?: string;
    quantity?: string;
    limit_price?: string;
  },
  options?: ApiRequestOptions,
) {
  return postApi<InvestOrder, typeof payload>("/api/invest/orders", payload, options);
}

export function cancelInvestOrder(orderId: string, options?: ApiRequestOptions) {
  return postApi<InvestOrder, Record<string, never>>(
    `/api/invest/orders/${encodeURIComponent(orderId)}/cancel`,
    {},
    options,
  );
}

export function getInvestWatchlist(options?: ApiRequestOptions) {
  return fetchApi<InvestWatchlistItem[]>("/api/invest/watchlist", options);
}

export function addInvestWatchlistItem(
  payload: { ticker: string; notes?: string },
  options?: ApiRequestOptions,
) {
  return postApi<InvestWatchlistItem, typeof payload>("/api/invest/watchlist", payload, options);
}

export function removeInvestWatchlistItem(ticker: string, options?: ApiRequestOptions) {
  return deleteApi(`/api/invest/watchlist/${encodeURIComponent(ticker)}`, options);
}

export function searchInvestInstruments(query: string, market: string, options?: ApiRequestOptions) {
  const search = new URLSearchParams({ query, market });
  return fetchApi<InvestInstrument[]>(`/api/invest/instruments/search?${search.toString()}`, options);
}

export function getInvestInstrument(ticker: string, options?: ApiRequestOptions) {
  return fetchApi<InvestInstrument>(
    `/api/invest/instruments/${encodeURIComponent(ticker)}`,
    options,
  );
}

export function getInvestInstrumentResearch(ticker: string, options?: ApiRequestOptions) {
  return fetchApi<InvestInstrumentResearch>(
    `/api/invest/instruments/${encodeURIComponent(ticker)}/research`,
    options,
  );
}

export function getInvestInstrumentChart(
  ticker: string,
  range = "3m",
  options?: ApiRequestOptions,
) {
  return fetchApi<RadarWatchlistChart>(
    `/api/invest/instruments/${encodeURIComponent(ticker)}/chart?range=${encodeURIComponent(range)}`,
    options,
  );
}

export function getInvestMarkets(options?: ApiRequestOptions) {
  return fetchApi<InvestMarkets>("/api/invest/markets", options);
}

export function getInvestFixedIncomeProducts(
  params?: { query?: string; market?: string },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.query) {
    search.set("query", params.query);
  }
  if (params?.market) {
    search.set("market", params.market);
  }
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return fetchApi<InvestFixedIncomeProduct[]>(
    `/api/invest/fixed-income${suffix}`,
    options,
  );
}

export function getInvestFixedIncomeProduct(ticker: string, options?: ApiRequestOptions) {
  return fetchApi<InvestFixedIncomeProduct>(
    `/api/invest/fixed-income/${encodeURIComponent(ticker)}`,
    options,
  );
}

export function addInvestPaperCash(amount: string, options?: ApiRequestOptions) {
  return postApi<InvestAccount, { amount: string }>("/api/invest/paper/deposit", { amount }, options);
}

export function resetInvestPaperAccount(options?: ApiRequestOptions) {
  return postApi<InvestAccount, Record<string, never>>("/api/invest/paper/reset", {}, options);
}

export function getInvestTransactions(options?: ApiRequestOptions) {
  return fetchApi<InvestTransaction[]>("/api/invest/transactions", options);
}

export function getInvestDiscover(options?: ApiRequestOptions) {
  return fetchApi<InvestDiscover>("/api/invest/discover", options);
}

export function getInvestNews(
  params?: {
    ticker?: string;
    market?: "US" | "NG";
    jurisdiction?: "US" | "NG" | "all";
    page?: number;
    page_size?: number;
    ticker_page?: number;
    ticker_page_size?: number;
    income_page?: number;
    income_page_size?: number;
    for_you_page?: number;
    for_you_page_size?: number;
    markets_page?: number;
    markets_page_size?: number;
    saved_page?: number;
    saved_page_size?: number;
  },
  options?: ApiRequestOptions,
) {
  const search = new URLSearchParams();
  if (params?.ticker) search.set("ticker", params.ticker);
  if (params?.market) search.set("market", params.market);
  if (params?.jurisdiction && params.jurisdiction !== "all") {
    search.set("jurisdiction", params.jurisdiction);
  }
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  if (params?.ticker_page) search.set("ticker_page", String(params.ticker_page));
  if (params?.ticker_page_size) {
    search.set("ticker_page_size", String(params.ticker_page_size));
  }
  if (params?.income_page) search.set("income_page", String(params.income_page));
  if (params?.income_page_size) {
    search.set("income_page_size", String(params.income_page_size));
  }
  if (params?.for_you_page) search.set("for_you_page", String(params.for_you_page));
  if (params?.for_you_page_size) {
    search.set("for_you_page_size", String(params.for_you_page_size));
  }
  if (params?.markets_page) search.set("markets_page", String(params.markets_page));
  if (params?.markets_page_size) {
    search.set("markets_page_size", String(params.markets_page_size));
  }
  if (params?.saved_page) search.set("saved_page", String(params.saved_page));
  if (params?.saved_page_size) {
    search.set("saved_page_size", String(params.saved_page_size));
  }
  const query = search.toString();
  return fetchApi<InvestNewsOverview>(
    `/api/invest/news${query ? `?${query}` : ""}`,
    options,
  );
}

export type FxQuote = {
  usd_bid: string;
  usd_ask: string;
  pair: string;
  source: "daily" | "stream";
  as_of: string | null;
  bid: string | null;
  ask: string | null;
};

export type FxTrade = {
  origin: "manual" | "automatic";
  stop_price: string | null;
  target_price: string | null;
  exit_reason: string | null;
  id: string;
  pair: string;
  side: "long" | "short";
  units: number;
  entry: string;
  entry_source: FxQuote["source"];
  entry_as_of: string;
  opened_at: string;
  exit_price: string | null;
  exit_source: FxQuote["source"] | null;
  exit_as_of: string | null;
  closed_at: string | null;
  realized_usd: string | null;
  mark: string | null;
  pnl: string | null;
  exposure: string | null;
};

export type FxDesk = {
  last_valuation_at: string | null;
  trading_mode: "manual" | "automatic";
  last_cycle_at: string | null;
  diagnostics: {
    paused?: string | null;
    minutes?: number;
    fresh?: number;
    reasons?: Record<string, number>;
  };
  policy: {
    strategy: string;
    profile: string;
    max_positions: number;
    max_gross_pct: number;
    max_currency_pct: number;
    min_pair_pct: number;
    max_pair_pct: number;
    risk_pct: number;
    daily_loss_pct: number;
    max_hours: number;
    cooldown_minutes: number;
    max_spread_bps: number;
  };
  starting_cash: string;
  balance: string;
  realized: string;
  unrealized: string | null;
  equity: string | null;
  exposure: string | null;
  available: string | null;
  quotes: FxQuote[];
  positions: FxTrade[];
  history: FxTrade[];
  closed_count: number;
  generated_at: string;
};

export type FxExecution = { price: string; source: FxQuote["source"] };
export type FxEntry = FxExecution & Pick<FxTrade, "pair" | "side" | "units"> & { request_id: string };

export function setFxMode(mode: FxDesk["trading_mode"]) {
  return postApi<FxDesk, { mode: FxDesk["trading_mode"] }>("/api/fx/mode", { mode });
}

export function getFxDesk(options?: ApiRequestOptions) {
  return fetchApi<FxDesk>("/api/fx", options);
}

export function openFxPosition(order: FxEntry) {
  return postApi<FxDesk, FxEntry>("/api/fx/positions", order);
}

export function closeFxPosition(id: string, order: FxExecution) {
  return postApi<FxDesk, FxExecution>(`/api/fx/positions/${id}/close`, order);
}

export type FxPractice = {
  coverage: { day: string; minutes: number; expected: number; complete: number };
  sessions: {
    day: string; count: number; issues: string[]; finished: boolean;
    covered: number; touches: number; spread: string | null; delayed: string | null;
    account: string | null; shadow: string | null; stress: string | null;
  }[];
  weeks: { monday: string; count: number; account: string; shadow: string; stress: string }[];
  all_priced: string | null;
  without_best_three: string | null;
  drawdown: { account: string | null; shadow: string | null };
  matched: number;
  missed: string[];
  totals: { account: string | null; shadow: string | null; stress: string | null };
  latest: {
    opening: string;
    pairs: Record<string, {
      rank?: number; reason?: string; side?: string; units?: number; pnl?: string;
      entry?: FxQuote; exit?: FxQuote; late?: boolean;
    }>;
  } | null;
};

export function getFxPractice(options?: ApiRequestOptions) {
  return fetchApi<FxPractice>("/api/fx/practice", options);
}
