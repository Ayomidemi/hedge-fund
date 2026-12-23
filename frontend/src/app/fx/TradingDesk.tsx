"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  closeFxPosition, getFxDesk, openFxPosition, setFxMode,
  type FxDesk, type FxEntry, type FxExecution, type FxQuote, type FxTrade,
} from "@/lib/api";
import { buttonPrimaryClassName, buttonSecondaryClassName, inputClassName, theme } from "@/components/ui/theme";

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const money = (v: string | number | null) => v === null ? "—" : usd.format(Number(v));
const pairName = (p: string) => p.slice(0, 3) + "/" + p.slice(3);
const time = (v: string | null) => v ? new Date(v).toISOString().slice(0, 19).replace("T", " ") + " UTC" : "Unavailable";
const source = (v: FxQuote["source"]) => v === "daily" ? "Daily reference" : "Tiingo stream";
const rate = (v: string | null) => v ? v.replace(/(\.\d{3,}?)0+$/, "$1") : "—";

function Pnl({ value }: { value: string | null }) {
  return <span className={Number(value) > 0 ? theme.profit : Number(value) < 0 ? theme.loss : ""}>{money(value)}</span>;
}

type Review = { entry: FxEntry } | { trade: FxTrade; close: FxExecution };

export function TradingDesk({ initial }: { initial: FxDesk | null }) {
  const [desk, setDesk] = useState(initial);
  const [selected, select] = useState(initial?.quotes.find(q => q.ask)?.pair ?? "EURUSD");
  const [side, choose] = useState<FxTrade["side"]>("long");
  const [query, setQuery] = useState("");
  const [size, setSize] = useState("1000");
  const [review, setReview] = useState<Review | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const [offline, setOffline] = useState(false);
  const writing = useRef(false);
  const reading = useRef<AbortController | null>(null);
  const invalidate = useCallback(() => {
    reading.current?.abort();
    reading.current = null;
  }, []);
  const dialog = useRef<HTMLDialogElement>(null);
  const streamed = desk?.quotes.some(q => q.source === "stream");

  const refresh = useCallback(async () => {
    // Let a slow request finish. Starting a new poll every ten seconds used
    // to discard every response when the server took longer than the interval.
    if (writing.current || reading.current) return;
    const request = new AbortController();
    reading.current = request;
    const timer = window.setTimeout(() => request.abort(), 30000);
    try {
      const result = await getFxDesk({ signal: request.signal });
      if (reading.current === request) {
        setDesk(result);
        setOffline(false);
      }
    } catch {
      if (reading.current === request) setOffline(true);
    } finally {
      window.clearTimeout(timer);
      if (reading.current === request) reading.current = null;
    }
  }, []);

  useEffect(() => {
    const visible = () => { if (!document.hidden) void refresh(); };
    if (streamed === undefined) visible();
    const timer = window.setInterval(visible, streamed !== false ? 10000 : 60000);
    document.addEventListener("visibilitychange", visible);
    return () => {
      invalidate();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [invalidate, refresh, streamed]);

  async function changeMode(mode: FxDesk["trading_mode"]) {
    if (writing.current || mode === desk?.trading_mode) return;
    writing.current = true;
    invalidate();
    setPending(true);
    setError(null);
    setNotice("");
    try {
      setDesk(await setFxMode(mode));
      setOffline(false);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not confirm trading mode.");
      writing.current = false;
      await refresh();
    } finally {
      writing.current = false;
      setPending(false);
    }
  }

  function ask(order: Review) {
    setError(null);
    setNotice("");
    setReview(order);
    dialog.current?.showModal();
  }

  async function confirm() {
    if (!review || writing.current || offline) return;
    writing.current = true;
    invalidate();
    setPending(true);
    try {
      const entry = "entry" in review;
      const result = entry ? await openFxPosition(review.entry) : await closeFxPosition(review.trade.id, review.close);
      setDesk(result);
      setNotice(entry ? "Paper position opened." : "Paper position closed. The result is in trade history.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Check your positions before retrying.");
      writing.current = false;
      await refresh();
    } finally {
      writing.current = false;
      setPending(false);
      setReview(null);
      dialog.current?.close();
    }
  }

  if (!desk) return <div role="status" className="space-y-4">
    <p>{offline ? "The FX account could not be loaded." : "Loading FX prices and positions…"}</p>
    <button className={buttonSecondaryClassName} onClick={refresh}>Retry</button>
  </div>;

  const automatic = desk.trading_mode === "automatic";
  const { policy, diagnostics } = desk;
  const delayed = offline || !desk.last_cycle_at || Date.parse(desk.generated_at) - Date.parse(desk.last_cycle_at) > 60000;
  const filtered = desk.quotes.filter(q => q.pair.includes(query.toUpperCase().replaceAll("/", "").trim()));
  const quote = desk.quotes.find(q => q.pair === selected)!;
  const price = side === "long" ? quote.ask : quote.bid;
  const units = Number(size);
  const valid = Number.isInteger(units) && units > 0 && units <= 1000000;
  const usdBase = selected.startsWith("USD");
  const conversion = Number(quote.usd_ask);
  const amount = valid && price ? units * (usdBase ? 1 : Number(price) * conversion) : null;
  const spread = quote.ask && quote.bid && valid
    ? units * (Number(quote.ask) - Number(quote.bid)) * conversion : null;
  const occupied = desk.positions.some(p => p.pair === selected);
  const blocked = automatic || offline || pending || !price || !valid || occupied || desk.available === null;
  // A USD-base position retains its full USD notional after the spread.
  // For a short USD-quoted pair the cover price also increases gross exposure.
  const required = amount === null || spread === null ? null
    : amount + (usdBase ? spread : side === "short" ? 2 * spread : 0);
  const tooLarge = required !== null && desk.available !== null && Math.round(required * 100) > Math.round(Number(desk.available) * 100);
  const daily = desk.quotes.some(q => q.source === "daily");
  const action = review && ("entry" in review ? review.entry : review.trade);
  const reviewInvalid = review && ("entry" in review
    ? automatic || desk.positions.some(p => p.pair === review.entry.pair)
    : !desk.positions.some(p => p.id === review.trade.id && p.mark !== null));

  return <div className="mx-auto max-w-[1450px] space-y-8 tabular-nums">
    <section>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="pease-editorial text-3xl">FX account</h2>
          <p className="mt-1 text-sm text-muted">{money(desk.starting_cash)} starting balance · Separate from Capital and Invest</p></div>
        <div className="flex flex-wrap items-center gap-3">
          <div role="group" aria-label="FX trading mode" className="inline-flex rounded-lg border border-rule p-1">
            {(["manual", "automatic"] as const).map(mode => <button type="button" key={mode}
              aria-pressed={mode === desk.trading_mode} disabled={pending || mode === desk.trading_mode}
              onClick={() => void changeMode(mode)}
              className={`rounded-md px-4 py-2 text-sm capitalize ${mode === desk.trading_mode ? theme.navActive : theme.navIdle}`}>{mode}</button>)}
          </div>
          <button className={buttonSecondaryClassName} disabled={pending} onClick={refresh}>Refresh prices</button>
        </div>
      </div>
      <dl className="grid grid-cols-2 gap-5 border-y border-rule py-5 md:grid-cols-3 xl:grid-cols-6">
        {[
          ["Equity", money(desk.equity)], ["Available", money(desk.available)],
          ["Gross exposure", money(desk.exposure)], ["Balance", money(desk.balance)],
          ["Open P/L", <Pnl key="open" value={desk.unrealized} />],
          ["Realized P/L", <Pnl key="closed" value={desk.realized} />],
        ].map(([label, value]) => <div key={String(label)}><dt className="text-xs text-muted">{label}</dt>
          <dd className="mt-1 text-xl font-semibold">{value}</dd></div>)}
      </dl>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
        <p>{automatic ? "Automatic entries and exits use fresh Tiingo prices." : "New automatic entries are paused. Existing automatic positions keep their exit rules."}</p>
        {(automatic || desk.positions.some(p => p.origin === "automatic")) && <p className={delayed ? theme.caution : theme.muted}>
          {!desk.last_cycle_at ? "Waiting for the first check" : `${delayed ? "Worker delayed · " : ""}Last check ${time(desk.last_cycle_at)}`}
        </p>}
      </div>
      {offline && <p className="mt-3 text-caution" role="alert">Refresh failed. Showing the last snapshot. Manual orders are unavailable. The server may still run automatic trades.</p>}
      {desk.equity === null && <p className="mt-3 text-caution">Some positions have no current price. Equity and new entries are unavailable until the feed recovers.</p>}
      {error && <p role="alert" className="mt-3 text-loss">{error}</p>}
      <p role="status" className="mt-3 text-sm">{notice}</p>
    </section>

    <div className="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_320px]">
      <section className="min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="pease-editorial text-2xl">Currency pairs</h2>
          <input type="search" aria-label="Filter currency pairs" placeholder="Find a pair or currency"
            className="rounded-lg border border-rule bg-paper px-3 py-2 text-sm" value={query} onChange={e => setQuery(e.target.value)} />
        </div>
        <p className="mt-2 text-xs text-muted">{desk.quotes.filter(q => q.bid).length} of {desk.quotes.length} priced · {filtered.length} shown</p>
        <div className="mt-4 grid grid-cols-[1.1fr_1fr_1fr] px-3 pb-2 text-right text-xs text-muted sm:grid-cols-[1fr_1fr_1fr_1.6fr]">
          <span className="text-left">Pair</span><span>Bid · Sell</span><span>Ask · Buy</span><span className="hidden sm:block">Price updated</span>
        </div>
        <div className="max-h-[26rem] overflow-y-auto">
        {filtered.map(q => <button type="button" key={q.pair} aria-pressed={selected === q.pair}
          onClick={() => select(q.pair)}
          className={`grid w-full grid-cols-[1.1fr_1fr_1fr] items-center border-t border-rule px-3 py-3 text-right text-sm sm:grid-cols-[1fr_1fr_1fr_1.6fr] ${q.pair === selected ? theme.navActive : "hover:bg-hover"}`}>
          <span className="text-left font-semibold">{pairName(q.pair)}</span><span>{rate(q.bid)}</span><span>{rate(q.ask)}</span>
          <span className="hidden text-xs font-normal sm:block">{time(q.as_of)}{daily && streamed && <span className="block">{source(q.source)}</span>}</span>
        </button>)}
        {!filtered.length && <p className="p-3 text-muted">No matching pairs.</p>}
        </div>
        <div className="mt-4 space-y-1 text-xs leading-5 text-muted">
          {daily && <p>Daily reference prices include a simulated spread of one basis point per side, rounded outwards. <a className="underline" href="https://www.exchangerate-api.com">Rates By Exchange Rate API</a></p>}
          {streamed && <p>Tiingo pairs use streamed bids and asks up to 60 seconds old.</p>}
          <p>Paper fills only. No leverage, overnight financing or commissions.</p>
        </div>
      </section>

      {automatic ? <aside className={`${theme.card} space-y-4 p-5 text-sm`}>
        <h2 className="pease-editorial text-2xl">{policy.strategy}</h2>
        <p className="leading-5 text-muted">Two consecutive minutes beyond the prior range and a fresh confirming quote are required. The worker checks both long and short trades.</p>
        <div className="border-y border-rule py-3">
          <p className="font-semibold">{offline ? "Unable to check worker status" : !streamed ? "Tiingo streaming is disabled. Automatic orders are paused." : delayed ? "Waiting for worker" : diagnostics.paused ?? `${diagnostics.fresh ?? 0} fresh pairs · ${diagnostics.minutes ?? 0}/15 minutes`}</p>
          {!delayed && diagnostics.paused && <p className="mt-1 text-xs text-muted">{diagnostics.fresh ?? 0} of {desk.quotes.length} fresh pairs · {diagnostics.minutes ?? 0}/15 minutes</p>}
          {!delayed && Object.entries(diagnostics.reasons ?? {}).map(([reason, count]) =>
            <p key={reason} className="mt-2 flex justify-between gap-3 text-xs text-muted"><span>{reason}</span><span>{count}</span></p>)}
        </div>
        <h3 className="font-semibold">Risk limits</h3>
        <dl className="space-y-2">
          {[
            ["Positions", `${desk.positions.length} / ${policy.max_positions}`],
            ["Gross exposure", policy.max_gross_pct + "%"],
            ["Per position", `${policy.min_pair_pct}–${policy.max_pair_pct}%`],
            ["Per currency", policy.max_currency_pct + "%"],
            ["Maximum planned risk per entry", policy.risk_pct + "%"],
            ["Daily loss pause", policy.daily_loss_pct + "%"],
            ["Maximum spread", policy.max_spread_bps + " bps"],
            ["Re-entry cooldown", policy.cooldown_minutes + " min"],
          ].map(([label, value]) => <div key={label} className="flex justify-between gap-3"><dt className="text-muted">{label}</dt><dd>{value}</dd></div>)}
        </dl>
        <p className="text-xs leading-5 text-muted">Targets are twice the stop distance. Positions time out after {policy.max_hours} hours. Exits use the next qualifying quote and can fill beyond a stop.</p>
      </aside> : <form className={`${theme.card} space-y-5 p-5`} onSubmit={e => {
        e.preventDefault();
        if (!blocked && !tooLarge && price) ask({ entry: {
          pair: selected, units, price, source: quote.source, side, request_id: crypto.randomUUID(),
        } });
      }}>
        <div><h2 className="pease-editorial text-2xl">{pairName(selected)}</h2>
          <p className="mt-1 text-xs text-muted">{source(quote.source)} · {time(quote.as_of)}</p></div>
        <div className="grid grid-cols-2 gap-2">
          {(["short", "long"] as const).map(s => <button key={s} type="button" aria-pressed={s === side}
            onClick={() => choose(s)} className={`rounded-lg border border-rule py-3 text-sm ${s === side ? theme.navActive : theme.navIdle}`}>
            {s === "long" ? "Buy · Long" : "Sell · Short"}<span className="block text-lg">{rate(s === "long" ? quote.ask : quote.bid)}</span>
          </button>)}
        </div>
        <label className="block text-sm">Units of {selected.slice(0, 3)}
          <input className={inputClassName} type="number" min="1" max="1000000" required step="1"
            value={size} onChange={e => setSize(e.target.value)} />
        </label>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between"><dt>Trade value</dt><dd>{money(amount)}</dd></div>
          <div className="flex justify-between"><dt>Estimated spread cost</dt><dd>{money(spread)}</dd></div>
        </dl>
        {occupied ? <p className="text-sm text-muted">Close the open position in this pair to trade it again.</p>
          : !price ? <p className="text-sm text-caution">Waiting for a current {quote.source === "stream" ? "Tiingo quote" : "daily rate"}.</p>
          : tooLarge ? <p className="text-sm text-loss">This exceeds your available equity after the spread.</p> : null}
        <button className={`w-full ${buttonPrimaryClassName}`} disabled={blocked || tooLarge}>Review paper trade</button>
      </form>}
    </div>

    <section id="positions" className="scroll-mt-5">
      <h2 className="pease-editorial text-2xl">Open positions</h2>
      {!desk.positions.length && <p className="mt-3 text-sm text-muted">No open FX positions.</p>}
      {desk.positions.map(p => {
        const q = desk.quotes.find(row => row.pair === p.pair)!;
        return <div key={p.id} className="mt-3 grid grid-cols-2 items-center gap-4 border-t border-rule py-4 text-sm sm:grid-cols-3 xl:grid-cols-6">
          <div><strong>{pairName(p.pair)}</strong><p className="text-xs capitalize text-muted">{p.origin}</p><p className="capitalize">{p.side} · {p.units.toLocaleString("en-US")}</p></div>
          <div>Entry<p>{rate(p.entry)}</p>{p.stop_price && <p className="text-xs text-muted">Stop {rate(p.stop_price)}<br />Target {rate(p.target_price)}</p>}</div><div>Close price<p>{rate(p.mark)}</p></div>
          <div>Exposure<p>{money(p.exposure)}</p></div><div>Open P/L<p><Pnl value={p.pnl} /></p></div>
          <button className={buttonSecondaryClassName} disabled={!p.mark || pending || offline}
            onClick={() => p.mark && ask({ trade: p, close: { price: p.mark, source: q.source } })}>Close {pairName(p.pair)}</button>
        </div>;
      })}
    </section>
    <section id="history" className="scroll-mt-5">
      <h2 className="pease-editorial text-2xl">Trade history</h2>
      <p className="mt-2 text-sm text-muted">{desk.closed_count ? `Showing ${desk.history.length} of ${desk.closed_count} closed trades, most recent first.` : "Closed FX trades will appear here."}</p>
      {desk.history.map(p => <div key={p.id} className="mt-3 flex flex-wrap items-center justify-between gap-4 border-t border-rule py-3 text-sm">
        <div><strong>{pairName(p.pair)}</strong> · {p.side} · {p.units.toLocaleString("en-US")} units · {p.origin} · {p.exit_reason?.replaceAll("_", " ")}
          <p className="text-xs text-muted">{time(p.opened_at)} → {time(p.closed_at)}</p></div>
        <div>{rate(p.entry)} → {rate(p.exit_price)}<p className="text-xs text-muted">{source(p.entry_source)} → {p.exit_source && source(p.exit_source)}</p></div>
        <Pnl value={p.realized_usd} />
      </div>)}
    </section>
    <dialog ref={dialog} aria-labelledby="fx-confirm-title" className="fixed inset-0 m-auto w-[min(92vw,420px)] rounded-lg border border-rule bg-paper p-6 text-ink backdrop:bg-black/40"
      onCancel={e => { if (pending) e.preventDefault(); else setReview(null); }}>
      {review && action && <>
        <h2 id="fx-confirm-title" className="pease-editorial text-2xl">{"entry" in review ? "Open" : "Close"} {pairName(action.pair)} {action.side}</h2>
        <p className="my-4 text-sm">{action.units.toLocaleString("en-US")} {action.pair.slice(0, 3)} at {rate("entry" in review ? review.entry.price : review.close.price)} or better · {source("entry" in review ? review.entry.source : review.close.source)}</p>
        {"trade" in review && <p className="mb-4 text-sm">Estimated realized P/L <Pnl value={review.trade.pnl} /></p>}
        {offline && <p role="alert">Price refresh failed. Please retry.</p>}
        {reviewInvalid && <p role="alert">The trading mode or position has changed. Cancel and review the desk.</p>}
        <div className="flex gap-3">
          <button className={buttonSecondaryClassName} disabled={pending} onClick={() => { setReview(null); dialog.current?.close(); }}>Cancel</button>
          <button className={buttonPrimaryClassName} disabled={pending || offline || !!reviewInvalid} onClick={confirm}>{pending ? "Submitting…" : "entry" in review ? "Open paper position" : "Close paper position"}</button>
        </div>
      </>}
    </dialog>
  </div>;
}
