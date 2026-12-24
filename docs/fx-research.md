# FX research and paper practice

**Research closed 23 December 2026 · $10,000 USD paper account · 28 currency pairs**

Keep the current automatic strategy as a benchmark. Observe the New York opening range in a separate calculation before considering any change to automatic orders. No strategy demonstrated a dependable advantage after costs. The observation journal is implemented. The formal evaluation has not started.

## Findings that guide practice

| Question | Evidence | Decision |
| --- | --- | --- |
| Can the paper account exit reliably? | Three of six December 22 entries closed more than 14 hours late. The six trades lost $15.67 in total. | Monitor the worker and quote feed separately. Reconcile open positions before judging performance. |
| Does the current breakout work? | All six profiles lost money in both replay periods. The baseline lost $288.59 in five weeks of validation at a modeled 1 bp spread. | Preserve the baseline for comparison. Keep exposure limits unchanged. |
| Should we add more simultaneous trades? | AUD/JPY and NZD/JPY hourly returns correlated at +0.883. Seven positions sometimes depended on one currency. | Count shared currency exposure across positions. |
| Does a longer signal help? | Four-week reversal averaged +$7.25 per weekly basket under exposure limits. The same selections lost $0.95 on average after four hours. | Research a weekly strategy separately if financing and weekend risk can be measured. |
| Can carry pay its costs? | A monthly rate portfolio averaged +$6.04 with estimated financing and −$0.74 under higher costs. | Record actual rollover rates before relying on carry. |
| Which intraday idea deserves observation? | The selected New York basket earned $31.19 in 13 weeks at 1 bp and lost $7.31 at 2 bp. Removing its three best days reduced the 1 bp result to −$8.49. | Freeze one rule and test it prospectively against cash and the baseline. |

One basis point (bp) equals 0.01% of the specified amount. On $10,000, one **account** bp is $1. A **trade** bp applies only to the position size. Results from different holding periods and overlapping datasets cannot be added together. Only the account review describes recorded paper trades. The other studies use historical simulations or reference prices.

## Contents

- [Price reliability and proposed architecture](#price-reliability-and-proposed-architecture)
- [Paper practice plan](#paper-practice-plan)
- [Intraday execution](#intraday-execution)
- [December 22 account review](#december-22-account-review)
- [Portfolio replay](#portfolio-replay)
- [Market conditions and trading costs](#market-conditions-and-trading-costs)
- [Currency signals and policy surprises](#currency-signals-and-policy-surprises)
- [Market regimes and risk limits](#market-regimes-and-risk-limits)
- [Institutional strategies](#institutional-strategies)
- [Replay instructions and monitoring](#replay-instructions-and-monitoring)
- [Data appendix](#data-appendix)

## Price reliability and proposed architecture

**Decision, 23 December 2026.** Retain the automatic paper strategy and its existing risk limits as the control. First establish whether the same quote history produces the same decision, whether the decision was possible on time, and whether a restart can repeat a trade. The following design is proposed. No deployment or feed change was made in this review.

### Evidence from the missed session

The New York 08:00–08:59 window was 13:00–13:59 UTC, or 14:00–14:59 Lagos. Stored minutes were absent across all 28 pairs at offsets 28, 29, 30, 31, 33 and 38. The other 54 minutes contained all pairs. Watchdog stale-feed and unpriced-position alerts overlapped each missing interval. The account worker can continue checking when its price source is stale. These records cannot attribute the incident to Tiingo, the network, the host or the database.

| Read-only comparison | Result |
| --- | --- |
| Expected and locally recorded pair-minute observations | 1,680 expected, 1,512 present |
| Tiingo historical closes retrieved later | All 1,680 present on each feed, including the missing 168 |
| Legacy and default close differences | 154 of 1,680 differed, maximum absolute difference 0.455 bp relative to default |
| Absolute difference between local samples and legacy closes | Median 0.231 bp, 95th percentile 0.998 bp, 75 of 1,512 above 1 bp |
| Complete legacy hour versus local samples with six legacy minutes inserted | 22 versus 23 breakout candidates. AUD/USD and AUD/JPY exchanged first and second place |

For reproduction, request each pair's Tiingo one-minute history for December 23, separately with legacy=true and with the default. Align by UTC minute. For available local marks calculate 10,000 times the absolute value of local midpoint divided by the legacy close minus one. Compare the two full windows using the original breakout score and alphabetical tie break. This is a one-hour diagnostic. Rankings precede sizing and exposure limits. It does not demonstrate different executed trades. Later retrieval cannot establish availability by the original decision deadline.

The stored WebSocket messages identified level 5 for all 28 pairs. [Tiingo's WebSocket specification](https://www.tiingo.com/documentation/websockets/forex) identifies level 5 as legacy and recommends level 4 for Interbank. [Tiingo's history documentation](https://www.tiingo.com/documentation/forex) describes the December 7 Interbank boundary and legacy fallback before it. The prior research used default REST history. Pin feed, symbol, time basis and bar definition in every study. Keep level 5 as the control while evaluating level 4 separately under the account's data permissions. Changing feeds alone cannot resolve the local sampling differences.

### Design choices

| Earlier proposal | Decision and reason |
| --- | --- |
| Always-on host | Run one supervised FX service independently of web reloads. Use a separate external health check. A managed service can [replace failed tasks](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs_services.html). A replacement must reconcile positions before taking ownership. |
| Redis cache | Initially use local memory for the current board, a bounded ordered event queue and PostgreSQL for durable decisions, bars and the ledger. A latest-price cache alone still discards excursions. [Redis Pub/Sub](https://redis.io/docs/latest/develop/pubsub/) loses messages on disconnection. Evaluate [Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/) only for measured queue or independent consumer requirements, with explicit persistence and recovery tests. |
| Price-driven execution | Check each accepted quote for relevant open positions, including conversion freshness. Run time exits and feed alarms on independent timers. Keep entry rules on completed bars. Test the new timing as a separate simulation before changing baseline behavior. |
| Backfill | Restore an interrupted local journal from recorded events if possible. For retrospective analysis, rebuild the entire window from one specified source and label it recovered. Never credit an unseen crossing or reopen a missed entry. Keep the original observed record immutable. |
| Backup source | Use a second provider initially for diagnosis only. [BIS research](https://www.bis.org/publications/fx-execution-algorithms-and-market-functioning) describes FX fragmentation. Even [OANDA's account stream](https://developer.oanda.com/rest-live-v20/pricing-ep/) can omit intermediate prices. Do not splice providers into one range or switch a held position's pricing silently. |
| Alerts and dashboard | Combine [external monitoring and internal measurements](https://sre.google/sre-book/monitoring-distributed-systems/). Distinguish provider silence, one stale pair, delayed USD conversion, stalled writes, a stopped evaluator and a missing watchdog. Escalate an unpriced position before a missing research signal. |

### Implementation and validation sequence

1. Record provider event time, receipt, validation, queue, persistence, decision and acknowledgement timestamps. Use UTC for cross-system records and a monotonic clock for local durations. Keep per-pair counters, rejection reasons, connection IDs and clock skew. Measure the proportion of whole, eligible sessions alongside quote age percentiles. An API health response cannot confirm a usable trading feed.
2. In a separate observer, construct UTC minute intervals from provider timestamps. Use the last valid midpoint before the next boundary. Freeze the 60 closes at the 09:01 ET deadline and preserve the exact input digest. Record late quotes separately. Compare against a full same-feed REST window and log whether all bars were actually available by decision time. Do not delay an entry to improve the data retrospectively.
3. Validate bid-side exits for longs and ask-side exits for shorts. Store the first qualifying quote and distinguish the trigger from the simulated fill. Block new entries when required data or durable account state is unavailable. Keep monitoring exits. On recovery reconcile open positions, mark overdue exits at the next valid quote and flag unknown intervals. Use unique decision IDs, transaction checks and [idempotent retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) to prevent duplicates. A failed writer must never silently discard a pending batch.
4. Inject a web restart, collector crash, database timeout, stale single pair, missing conversion, heartbeat-only feed, duplicate and out-of-order tick, queue overflow and a stop crossed and reversed within five seconds. Verify each alert, no fabricated fills, no duplicate ledger effects and exact replay of each accepted decision. Test daylight-saving boundaries. Keep the trading account unchanged throughout.
5. Suggested operational gate before the formal study: five consecutive eligible New York sessions with all 1,680 inputs recorded on time per session, no unexplained gaps, both account marks, and all positions reconciled. Require exact selection parity on identical inputs. Flag every stale held pair at the existing 30-second freshness boundary and test delivery of an independent alert within 60 seconds. Track failed attempts too. These are proposed engineering targets. Five days cannot establish returns. Keep the prospective 12-week evaluation separate.

## Paper practice plan

Use the [blank scorecard](#weekly-practice-scorecard) for 12 full weeks, January 4 through March 26, 2027, or shift the dates if recording starts later. These are suggested dates. The monitor collects observations on weekdays in automatic mode. Check operations after week one and evaluate the locked rules after week 12.

### Implementation audit · 23 December 2026

- **Verified.** Given the original minute closes and uniform tight quotes, the observer reproduced all 193 ranked selections in order across the 65 historical New York sessions. This verifies selection, not fill prices or profitability. The current worker samples midpoints during each minute and rounds position sizes down to whole units.
- **Coverage.** Only 54 of 60 minutes were present in the stored December 23 window. No simulated result was reconstructed. The desk now shows elapsed minutes and complete pair histories. A valid comparison needs all 28 histories, usable quotes, both account marks and timely monitoring. Flagged days remain visible separately, including losses. Never promote a rule based on the clean subset alone.
- **Scope.** The 12-week dashboard sums matched 09:01–10:01 ET windows. Drawdowns use cumulative results at session endpoints. The account includes any manual activity in the same window. The delayed quote and passive touch are sampled diagnostics. They do not represent additional fills.
- **Remaining evidence.** Establish reliable feed and monitor coverage and confirm actual captures before starting the formal study. Reconcile full-week equity and intraday drawdowns independently. Scheduled announcement tags, broker fills and actual fees are unavailable in this view. Keep the practice rule observational.

1. Preserve the automatic baseline and its existing history. Record opening marked equity and all open positions. Use the same opening reference equity for a zero-interest cash benchmark and a separate shadow calculation. The shadow calculation never sends orders or consumes account capacity.
2. Reuse the [New York breakout and ranking](#intraday-execution). Form the range and confirmation from completed midpoint minutes. Record the first fresh quote at or after 09:01 New York and exit at or after 10:01. Skip incomplete histories, stale conversion legs or quotes older than 30 seconds and spreads above 3 bp. Record missing exits as exceptions and mark at the next usable quote. Do not discard losses. Keep current exposure ceilings and pause new shadow entries after the 1% daily loss threshold. The fixed time test is observational only.
3. Log every pair including rejections, timestamps, bid, ask, conversion quote, spread, direction, rank and rejection reason. Simulate longs buying ask and selling bid, with shorts reversed. Stress the same positions at twice observed spreads. Charge the spread only once through fills. Capture one-minute delay and passive price touches separately. Count neither as additional trades. Tag scheduled announcements and outages.
4. Weekly net equals closing marked equity less opening equity and net deposits. Include unrealized changes and actual applicable fees. Measure drawdown from running equity peaks. Record flat sessions separately from coverage gaps. Compare returns over the same dates. If the app cannot capture these observations, leave fields unknown and delay the formal start.
5. Do not promote if results depend on three exceptional days, disappear under spread stress, fail to beat cash and baseline, or include unresolved valuation or exit gaps. Review losses by currency and week. A short positive sample alone cannot justify raising risk.

## Intraday execution

### Final intraday test

Tiingo one-minute reference opens and closes, September 21 through December 18, 2026. Tokyo starts at 09:00, London and New York at 08:00 local, using local daylight saving rules. These are research windows. Of 5,460 possible pair-session windows, 5,459 had all 122 observations. We reused the earlier 13 weeks. Signals overlap and share currency risk.

Use the first 30 minute closes for the high and low. At the end of minute 60, follow a close outside the range (break). If the second half first broke out and ended inside, take the opposite direction of its first break (failed). Independently test reversing the entire first-hour move (fade). Enter at minute offset 61 and exit at offset 121. No intraminute trade sequence is assumed.

| Rule | Observations | Tokyo | London | New York | All gross | After 1 bp |
|---|---:|---:|---:|---:|---:|---:|
| Break | 3,062 | −0.131 | −0.022 | +0.893 | +0.257 | −0.743 |
| Failed | 1,740 | −0.649 | +0.375 | −0.064 | −0.126 | −1.126 |
| Fade | 5,440 | +0.628 | +0.002 | −0.537 | +0.030 | −0.970 |

Means in bp of traded notional. Weight [window summaries](#intraday-windows) by n. Delay moves entry a further minute, keeping exit fixed. Exit15 closes after 15 minutes. Protect uses the first minute open hitting a stop of one opening range clamped to 25–80 bp, a target twice that distance, or the scheduled exit. These alternatives are gross. The New York breakout averaged +0.807 bp delayed, −0.180 at 15 minutes and +0.909 with protection.

About 48% of breakouts moved at least 1 bp against entry at a sampled open in the next five minutes. Those averaged −1.094 bp from original entry versus +1.497 bp for the rest. The touch column measures this adverse move. It cannot establish a passive limit fill. A limit may miss favorable moves and fill disproportionately during adverse ones. [BIS execution research](https://www.bis.org/publications/fx-execution-algorithms-and-market-functioning) discusses execution risks. The bars also cannot establish a liquidity sweep, queue depth or actual slippage.

[Tiingo](https://www.tiingo.com/products/forex-api) describes consolidated top-of-book quotes and an interbank history boundary on December 7. The exact feed used for every archived bar is unverified. Across sessions, breakout gross averaged −0.004 bp before that date and +1.572 afterward in only two weeks. Do not assign this change to the feed. The app reads streamed bid and ask but retains latest rates and minute midpoints. At 13:41 UTC December 23, 28 fresh quotes had a median full spread of 0.565 bp. One snapshot cannot establish session costs.

### Exposure check

After inspecting the sessions, select New York and rank qualifying pairs by distance beyond the boundary divided by range width, descending, alphabetical ties. Use a denominator floor of 1e−12. Greedily accept up to three pairs at 19.95% each with at most two touching a currency. [Daily baskets](#new-york-daily-baskets) include 193 positions over 65 dates. Values are account bp, approximately dollars at fixed $10,000. No compounding. No position rounding, real fills, commissions, exact USD conversion or other account activity.

| Total round-trip cost | 13-week result | Profitable weeks | Endpoint drawdown |
|---|---:|---:|---:|
| 0.5 bp | +$50.45 | 8 | $17.47 |
| 1 bp | +$31.19 | 8 | $18.66 |
| 2 bp | −$7.31 | 6 | $33.45 |

The one-bp result falls to −$8.49 without the three best days. Protective exits gave +$30.88 at one bp. Gross and protect columns exclude costs. Fixed exits are the primary research comparison. The selection came after reviewing the data. Neither result validates a trading edge.

## December 22 account review

All times are Lagos local time (UTC+1). The day runs from 21 December at 23:00 UTC to 22 December at 23:00 UTC, exclusive. The starting account value was $10,000.

### Reconciliation

| Measure | USD |
| --- | ---: |
| Realized on 22 December | −11.12 |
| Cash balance at midnight | 9,988.88 |
| Estimated open P/L at midnight | −0.53 |
| Estimated midnight equity | 9,988.35 |
| Realized on 23 December from the remaining three positions | −4.55 |
| Final P/L of all six entries | −15.67 |
| Balance after those six exits | 9,984.33 |

The estimated day return was −0.1165%. The six completed trades returned −0.1567% on starting capital. The latter includes the overnight change. Adding the midnight mark to the completed six-trade result would double-count it.

| Pair | Side | Units | Opened Dec 22 | Closed | Entry | Exit | Realized USD |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| GBP/USD | Long | 1,557 | 14:22:34 | Dec 22 18:22:38 | 1.28083 | 1.27805 | −4.33 |
| GBP/JPY | Long | 1,557 | 14:22:34 | Dec 22 18:22:38 | 207.005 | 206.619 | −3.72 |
| USD/CHF | Short | 1,994 | 14:22:34 | Dec 22 18:22:38 | 0.86368 | 0.86501 | −3.07 |
| EUR/CAD | Long | 1,862 | 18:24:14 | Dec 23 13:11:43 | 1.53559 | 1.53480 | −1.02 |
| EUR/AUD | Long | 1,862 | 18:25:18 | Dec 23 13:11:43 | 1.64700 | 1.64542 | −1.91 |
| NZD/CHF | Long | 3,702 | 18:33:12 | Dec 23 13:11:43 | 0.46567 | 0.46529 | −1.62 |

All six trades were automatic. The ledger recorded time-limit exits for all of them. Signed units times the change in price times the stored USD conversion rate matched the realized amounts to the cent. The simulation includes the bid/ask spread at execution and excludes financing and commissions.

### What went wrong

The last stored minute on 22 December was 20:07. The last recorded account check at 20:20:01 saw zero fresh pairs. Three positions were due to close between 22:24 and 22:33. The following day the feed had 28 fresh pairs while the account check was still stale. After the worker restarted, the normal exit rules closed them roughly 14 hours and 38–47 minutes late. The available records cannot establish the original cause or reconstruct the fills that would have occurred.

For the midnight estimate, Tiingo one-minute closes at 22:59 UTC supplied reference prices for EUR/CAD (1.535015), EUR/AUD (1.64633) and NZD/CHF (0.46591). The corresponding USD/CAD, AUD/USD and USD/CHF minute closes converted their P/L to USD. The three estimates were −$0.75, −$0.81 and +$1.03. A reference close does not establish an executable bid or ask.

### Concentration and exit timing

The first two entries bought GBP simultaneously. Their combined loss was $8.05, just over half the six-trade loss. Two later trades bought EUR within 64 seconds. The [portfolio replay](#portfolio-replay) tested sharing one budget across trades with the same directional exposure.

| Elapsed time | Hypothetical total P/L for the same six entries |
| --- | ---: |
| 15 minutes | −$3.21 |
| 30 minutes | −$3.59 |
| 60 minutes | −$2.44 |
| 120 minutes | −$4.02 |
| 240 minutes | −$12.53 |

The comparison uses recorded entries and sizes and the Tiingo minute close at each horizon, converted at the corresponding reference rate. None of the six pairs touched its stop or target in the historical minute highs and lows from the first full minute through the four-hour bar. Bid/ask extremes and intraminute order are unknown. The comparison omits exit spreads, new entries made possible by earlier exits and financing. It cannot isolate the dollar impact of the outage.

## Portfolio replay

Keep the strategy alternatives in research. Every profile lost money in both periods. The paper baseline also lost money and has no demonstrated edge. There is no justification for raising its limits or routing real orders.

### Results

Each replay starts flat at $10,000. Development covers September 21 through November 15 and validation covers November 16 through December 20, 2026, in UTC. The dataset contains 2,622,169 Tiingo minute bars across all 28 pairs. The December 22 trades did not enter the test.

| Profile | Development net | Validation net | Validation max drawdown | Closed trades | Validation net with double spread |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | −$150.31 | −$288.59 | 3.065% | 481 | −$184.24 |
| Trend alone | −$103.82 | −$105.18 | 1.378% | 467 | −$214.40 |
| Shared currency budget alone | −$146.37 | −$106.96 | 1.141% | 472 | −$278.85 |
| Failed breakout exit alone | −$516.80 | −$595.84 | 5.975% | 1,742 | −$752.45 |
| All three changes | −$373.52 | −$315.04 | 3.175% | 1,477 | −$521.18 |
| Trend and shared budget only | −$197.37 | −$90.97 | 1.009% | 459 | −$342.72 |

The last combination was added after inspecting the other results, so its validation is exploratory. The single trend filter reduced losses in both one-basis-point runs. At two basis points its validation result fell below baseline. The exit-only variant triggered 1,495 early exits in validation, freeing slots for many more entries and spread charges. A wider spread changes which signals pass, which alters the portfolio path. It can produce a smaller loss than the narrow-spread run without implying any benefit from paying more for the same trades.

### Definitions and limitations

- Baseline uses the existing 15-minute breakout. Trend requires the latest of two 15-minute averages to move in the breakout direction. It compares minutes 60–46 and 30–16 before the decision, excluding the breakout window, and requires 60 consecutive observations.
- Shared budgeting gives trades that buy the same currency, or sell the same currency, a combined 20% equity allocation in that direction. The original 40% gross currency cap still applies. The first qualifying trade gets priority.
- The failed breakout exit uses two completed post-entry closes back across the original boundary. It applies only to positions created with that rule and leaves protective exits intact.
- Tiingo minute opens are the first available decision prices after preceding minute closes. The model applies half of a fixed one- or two-basis-point full spread per side, including USD conversion legs. It samples exits at minute opens, omits commissions, financing and additional slippage, and cannot detect intraminute crossings. The running worker samples more frequently. This is a comparison of rules under assumptions, not a reconstruction of live fills.
- Missing conversion or position marks block entries. Equity and drawdown update only on fully valued observations. The baseline skipped 424 such incomplete minutes in validation. Portfolio net includes open P/L at the last complete mark. There were three open positions per profile at the end of one-basis-point validation. Development and validation start independently.
- Use an untouched period and recorded bid/ask spreads before promoting any profile. Compare against holding cash. Require positive net results after costs and examine losses across different sessions and currency groups.

## Market conditions and trading costs

### Can the breakout earn its spread?

Using 2,622,169 Tiingo minute bars from September 21 through December 20, 2026, we found 24,236 signals with complete four-hour follow-up. Each row below uses those same signals. One basis point (bp) is 0.01% of traded value. The cost columns deduct a fixed total round-trip cost from each signed return, keeping entries unchanged.

| Horizon | Gross bp | Positive gross | After 0.5 bp | After 1 bp | After 2 bp |
|---|---:|---:|---:|---:|---:|
| 15 minutes | −0.048 | 48.8% | −0.548 | −1.048 | −2.048 |
| 1 hour | −0.175 | 48.9% | −0.675 | −1.175 | −2.175 |
| 4 hours | −0.287 | 49.0% | −0.787 | −1.287 | −2.287 |

At four hours, 47.1% had returned to or through the breakout boundary. A price can remain beyond the boundary yet lose money relative to entry. The first eight weeks averaged −0.313 bp gross and the last five −0.246 bp. Reversing every signal would earn only 0.287 bp gross on this sample and lose 0.213 bp at a half-point cost. NZDJPY led the 28 pairs at +1.081 bp gross overall, but managed only +0.422 bp in the first eight weeks. Picking it after reviewing every pair risks selection bias.

**Method** — Sample every quarter hour, weekdays 00:00–16:45 UTC, requiring uninterrupted minute bars from 15 minutes before through 240 minutes after entry. Compare the last two completed closes and the current open against the maximum and minimum of the preceding 13 closes. All three must exceed the high for long or fall below the low for short. Measure direction times (future open / current open − 1) × 10,000. The final column in [pairs.csv](#pair-statistics) measures endpoint failure, not whether price crossed at any earlier time. A wider one-hour sample through 19:45 UTC with complete one-hour history yielded 28,424 signals and −0.166 bp gross.

Signals overlap across time and currencies. Using the 13 equal-weight weekly means gives −0.278 bp at four hours with a standard error of about 0.15 bp assuming independent weeks. Even the sign of the underlying gross effect is uncertain. This isolates the signal before ranking, position limits, stops, targets and bid/ask confirmation. See the [portfolio replay](#portfolio-replay) for portfolio outcomes including those constraints. Both analyses reuse the same minute history.

December 22 paper entry quotes had full spreads of 0.156 bp GBPUSD, 0.260 EURCAD, 0.364 EURAUD, 0.386 GBPJPY, 0.463 USDCHF and 1.074 NZDCHF, measured against the midpoint. These selected entries cannot establish average realized costs. Reference bars lack historical spread, depth, slippage, commissions and financing. Liquidity by session remains unverified.

### Does a longer trend help?

998,072 Tiingo hourly bars across 28 pairs from January 1, 2021 through September 20, 2026. Coverage ranged from 35,473 to 35,774 bars per pair. No filling of missing observations. At 00, 04, 08, 12 and 16 UTC weekdays, follow the sign of the prior open-to-open move for four hours. Require every hourly open from lookback through exit. Average signed returns across available pairs at each timestamp, then across timestamps. Independently checked each pair and period using direct array indexing.

| Lookback | 2021–2024 gross bp | 2025–Sep 20 2026 gross bp | Pairs above 1 bp in both |
|---|---:|---:|---:|
| 4 hours | −0.032 | −0.001 | 0 |
| 24 hours | +0.050 | −0.312 | 0 |

These fixed windows test short-horizon continuation. [BIS research on currency momentum](https://www.bis.org/publications/working-paper-366-currency-momentum-strategies) studies a different question involving relative winners and losers across currencies. The later split is a historical comparison. Reserve future data for independent validation.

### When does risk increase?

Mean absolute weekday hourly open-to-open returns, averaging pairs equally within each fixed UTC window, were 6.19 bp (00–07), 7.91 (07–12), 10.03 (12–16), 5.72 (16–21) and 4.06 (21–24). All pairs peaked at 12–16 UTC, or 13:00–17:00 Lagos. These windows do not adjust for daylight saving. Larger absolute moves say nothing about direction or execution quality.

[Events](#fed-decision-hours) use the [Federal Reserve calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) and [2 pm Eastern release time](https://www.federalreserve.gov/newsevents/pressreleases/monetary20130313a.htm). Average absolute moves across seven USD pairs from 2 to 3 pm New York time. Compare with the mean of that same local hour seven days before and after. Of 46 scheduled decisions, 44 had both comparison hours available. Median event movement was 27.97 bp versus 5.94 bp for controls. Events exceeded controls 39 times. This includes the press conference window and does not isolate causality or forecast direction.

[Correlations](#hourly-correlations) are pairwise Pearson correlations of concurrent weekday hourly returns. AUDJPY and NZDJPY reached +0.883, AUDUSD and NZDUSD +0.875. GBPUSD versus USDCHF measured −0.574, so buying the former and selling the latter reinforced exposure. GBPUSD versus GBPJPY measured +0.452 overall, varying from +0.14 to +0.75 at the 10th and 90th percentiles of rolling 480-clock-hour windows with at least 250 paired observations.

## Currency signals and policy surprises

### Weekly comparisons

Mean signed spot log returns in basis points per active week, before costs. Each cell includes the active week count. Tiingo hourly opens for all 28 pairs. First signal April 7, 2021. Last signal September 9, 2026. Split by signal date. See [weekly observations](#weekly-signals), where blanks indicate no usable basket.

| Column | Direction | Through 2024 | 2025 onward |
|---|---|---:|---:|
| policy13 | Buy the currency whose policy rate increased more over 13 weeks | −5.10 (155) | −1.35 (86) |
| higher_rate | Buy the higher policy rate currency | −0.67 (186) | −0.94 (86) |
| strength4 | Follow four-week relative strength | −13.28 (182) | −21.10 (84) |
| reverse1 | Fade one-week relative strength | −5.35 (182) | +19.33 (85) |
| tight_follow | Follow the last week after a narrow range | +1.70 (64) | −5.33 (57) |
| follow1 | Follow the last week across all pairs | +3.14 (184) | −6.79 (85) |

At 15:00 UTC each Wednesday, compute the signal and measure the return from 16:00 UTC to 16:00 the next Wednesday. No overlapping holding periods. Require all pair opens at signal, entry and exit. Use available prior history and exclude zero directions. Weight selected pairs equally and average across active weeks. These are diagnostic baskets without the fund’s position limits, stops, conversion costs or overnight financing. Requiring complete future marks can introduce selection bias.

Each currency gets the sum of its log moves versus the seven others divided by eight, using the inverse sign for quote currencies. Rank the 28 absolute base-minus-quote score differences and select the largest seven for relative strength tests. A narrow range means the log high-to-low ratio of hourly opens over seven days is at or below its prior 12-week lower quartile. Require at least 110 prices per range. This tests continuation after compression, without a separate breakout trigger.

[BIS daily policy rates](https://data.bis.org/topics/CBPOL) use Monday values, carrying observations forward up to seven days. These are revised historical series. The 13-week spread change measures realized divergence. Market expectations may move much sooner. The higher-rate basket’s indicative weekly interest differential was +2.95 and +3.57 bp respectively using the annual policy spread times 7/365. Adding that proxy to spot and subtracting 2 bp leaves roughly +0.28 and +0.63 bp. Actual carry requires executable forwards or broker swaps, including markups and holiday rolls. [BIS analysis of carry unwinds](https://www.bis.org/publications/bulletin-124-monetary-policy-transmission-exchange-rates-role-currency-carry-trades) documents positioning risk.

### Does a policy surprise predict a later move?

Use the [San Francisco Fed statement workbook](https://www.frbsf.org/research-and-insights/data-and-indicators/us-monetary-policy-event-study-database/) for 46 scheduled decisions from January 2021 through September 2026. UST2Y is the 30-minute change in two-year Treasury yield around the announcement. It proxies repricing and includes other information. [Event data](#yield-surprises) give yield changes and average USD log returns across seven pairs in bp, oriented to USD strength. Hour one begins at 14:00 New York time. The next two run from 15:00 to 17:00.

Correlation with yield changes was +0.490 during hour one and −0.126 afterward. For 45 nonzero changes, following the yield direction averaged +12.39 bp during the overlapping first hour and −1.50 bp in the subsequent two hours. The first figure uses information unavailable at entry. The second is hypothetical even before costs because the published database is historical. This leaves the broader question of real-time cross-country expected rates open. [Federal Reserve research](https://www.federalreserve.gov/econres/notes/feds-notes/monetary-policy-and-exchange-rates-during-the-global-tightening-20240510.html) examines two-year swap differentials and risk sentiment.

### Testing the opposite of four-week momentum

After observing strength4 losses, freeze the inverse direction with the same seven positions and one-hour delay. Recent figures equal negative strength4. Independent calculations from pair-by-pair currency sums reproduced all 266 weekly returns. Subtract fixed round-trip charges per position each active week, including repeated positions. All values in bp. A bp is 0.01% of notional.

| Source | Active weeks | Gross | Less 2 bp | Less 5 bp |
|---|---:|---:|---:|---:|
| Tiingo discovery, 2021–26 | 266 | +15.75 | +13.75 | +10.75 |
| [Tiingo earlier check](#earlier-tiingo-check), 2020 | 35 | −0.15 | −2.15 | −5.15 |
| [ECB earlier comparison](#earlier-ecb-comparison), 1999–2019 | 1,050 | +3.87 | +1.87 | −1.13 |
| [ECB recent comparison](#recent-ecb-comparison), 2021–26 | 272 | +8.52 | +6.52 | +3.52 |

Tiingo coverage began in 2020. The first usable signal was April 29, missing the early pandemic disruption. [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) generate synthetic crosses from EUR. Wednesday signals use Thursday-to-Thursday marks because intraday data are absent. Skip missing dates. The source and delay both differ, and these marks cannot establish fill quality.

Approximate 95% intervals for the mean after 2 bp were +5.68 to +21.32, −18.77 to +15.93, −5.65 to +9.26 and −1.97 to +14.48 respectively. Resample circular blocks of eight active weeks 10,000 times with seed 120. These descriptive intervals omit strategy selection and model uncertainty. Only 35 observations limit inference in 2020.

In discovery, 58.6% of weeks were positive after 2 bp. The worst week lost 231 bp after this charge. Peak-to-trough cumulative signed returns fell 589 bp. Removing the five best weeks left +10.69 bp gross. Excluding selected positions in one currency at a time and reweighting the remainder gave +11.58 to +19.76 bp gross. The largest net currency exposure averaged 67% of gross pair notional and reached 100%. Seven positions sometimes expressed one underlying bet.

## Market regimes and risk limits

### Market conditions at entry

Reused the [prior exploratory study](#currency-signals-and-policy-surprises). Rank all 28 pairs at Wednesday 15:00 UTC by absolute four-week relative currency strength. Take the opposite direction on the seven largest differences from 16:00 UTC. For currency scores sum signed log moves against seven peers and divide by eight. Compare the base score with the quote score. [Candidate data](#regime-observations) contain 1,862 rows from 266 dates between April 2021 and September 2026. A positive signed return means a move in the reversal direction, even if the previous move only partially unwound.

Mean gross one-week log returns per selected pair in basis points of notional. Counts in parentheses. Each comparison uses available data only.

| Condition | 2021–24 | 2025–26 |
|---|---:|---:|
| Volatility rising | 14.17 (554) | 21.26 (272) |
| Volatility falling | 12.07 (700) | 20.97 (316) |
| Previous nine weeks moved with latest four | 29.89 (524) | 13.42 (289) |
| Previous nine weeks moved against latest four | 2.30 (729) | 29.70 (278) |
| Policy change favored original move | 22.94 (391) | 27.42 (197) |
| No relative policy change | 9.36 (518) | 17.20 (200) |
| Policy change opposed original move | 8.48 (365) | 18.68 (191) |
| US inflation accelerating, USD pairs only | 9.89 (212) | 10.66 (110) |
| US inflation slowing, USD pairs only | 2.72 (205) | 18.66 (61) |

Volatility compares the standard deviation of 20 weekday log changes at 15:00 UTC against the preceding 60, requiring at least 16 and 48 observations. Trend compares the signs of consecutive nine-week and four-week relative moves. The [BIS policy rate](https://data.bis.org/topics/CBPOL) comparison measures 13-week changes in bilateral differentials at Monday values. The [US CPI series](https://fred.stlouisfed.org/series/CPIAUCNS) is unadjusted. Compare year-over-year inflation three calendar months before entry with the value six months before entry. Leave missing months unclassified. Historical series can contain revisions. This US-only proxy cannot isolate international inflation surprises or market expectations.

The policy grouping looks strongest until matching by date. For each Wednesday with both groups, subtract the mean reversal return of pairs where policy opposed the prior move from the mean where it favored that move. Equal-weighted differences were +5.03 bp across 85 early weeks and +1.43 bp across 41 later weeks. Approximate 95% circular block bootstrap intervals were −24.60 to +36.13 and −23.79 to +27.26 bp. Both include zero. Resample 10,000 times in eight-observation blocks with seed 120. This is descriptive given sparse dates and multiple comparisons.

Across all observations 56.2% moved in the reversal direction after one week. After four weeks 54.3% of 1,803 measurable outcomes reversed direction relative to the original signal, averaging +34.31 bp early and +2.78 bp later. These are endpoints, not evidence of an uninterrupted trend. Four-week windows overlap and pairs share currencies.

### Comparing the fund limits on the same dates

[Matched account results](#matched-risk-tests) cover 265 dates with complete marks. One additional week lacked a required hourly mark. Sort the seven signals by absolute score. Allocate up to three positions with 20% per pair, 40% gross per currency and 60% gross total. Retain the engine's 0.05 percentage point buffer on each allocation and skip residual slots below 1%. This gave three positions on 247 dates and two on 18. Average exposure was 58.49%. Subtract 2 bp round-trip per position. Account bp equal the sum of weighted position bp. On fixed $10,000 equity 1 account bp equals $1.

| Column | Holding and exit assumption | Mean account bp | Worst observation | Cumulative drawdown |
|---|---|---:|---:|---:|
| week | One week, exposure caps only | +7.25 | −156.85 | −449.89 |
| hour | Four hours, time exit only | −0.95 | −62.76 | −389.14 |
| protect | Four hours, hourly stop and target checks | −1.11 | −39.20 | −409.36 |
| target_capped | Same checks, cap favorable fills at target | −2.00 | −39.20 | −531.00 |

Weekly log returns approximate account P/L. Four-hour moves use signed simple returns. Drawdowns use cumulative noncompounded endpoint returns, missing intraperiod extremes. At 5 bp round-trip the weekly and four-hour time exits averaged +5.50 and −2.71 account bp. On the [35 available 2020 dates](#earlier-risk-tests), the weekly, four-hour and target-capped variants averaged +1.78, −0.16 and −1.45 account bp at 2 bp cost. That short period starts April 29 and was examined in the earlier study.

The weekly variant violates the current time and weekend rules and lacks protective exits. The four-hour proxy uses the minimum 25 bp stop and 50 bp target, sampling hourly opens. At 19.95% weight the planned stop risks about 0.05% of equity, below the 0.25% ceiling. The engine normally varies stop distance with minute ranges and spread. Hourly observations miss intervening crossings. On April 9, 2025 the three selected pairs jumped far beyond target between observations. Removing that date changed 2025–26 four-hour time-exit results from +1.28 to −1.57 account bp. The capped variant limits target gains while retaining adverse overshoot.

These are isolated Wednesday baskets. No existing positions, same-day reentries, cooldown conflicts or prior daily losses are simulated. No executable bid/ask, lot rounding, exact USD conversion, financing, live spread filter or continuous stop monitoring. This tests a replacement signal under selected constraints. It cannot establish actual performance of the running breakout engine. Independent pair selection and endpoint arithmetic matched all 265 weekly, four-hour and target-capped observations within 0.00001 account bp.

## Institutional strategies

### How institutional research translates to this fund

[Russell Investments](https://russellinvestments.com/content/dam/ri/files/us/en/institutions/research/Absolute-return-currency-strategy.pdf) studies carry, value and trend together. [Man Group](https://www.man.com/insights/factors) describes ranking currencies on rates, real exchange rates and momentum. Our tests use independently chosen proxies, weights and costs. They do not reproduce either firm's returns.

[Monthly research data](#monthly-portfolio-comparisons) contain 122 completed holding periods from October 3, 2016 through December 1, 2026. The common start reflects Japanese policy rate availability in the downloaded [BIS policy series](https://data.bis.org/topics/CBPOL). Universe AUD, CAD, CHF, EUR, GBP, JPY, NZD and USD. Form rankings before the first available [ECB reference rate](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) each month. Use that reference to the first of the next month. Buy three highest and sell three lowest, pairing opposite ends at 19.95% account notional per pair. Each currency appears once. Unallocated cash earns zero. This monthly horizon is incompatible with the current four-hour exit and weekend rules.

| Test | Spot | Modeled net | Higher costs | Worst net month | Net drawdown |
|---|---:|---:|---:|---:|---:|
| Higher policy rates | +1.57 | +6.04 | −0.74 | −252.49 | −776.98 |
| Value | +7.31 | −1.72 | −8.50 | −280.09 | −844.91 |
| Twelve-month trend | −6.90 | −12.50 | −19.28 | −299.72 | −1,656.93 |
| Leveraged fund positioning | −2.50 | −5.04 | −11.82 | −210.15 | −1,078.66 |
| Combined ranks | −0.18 | +0.37 | −6.41 | −252.49 | −964.19 |
| Combined ranks plus positioning | −4.40 | −4.28 | −11.07 | −247.03 | −1,409.88 |
| Equal capital split | +0.66 | −2.72 | −9.51 | −162.54 | −548.68 |

Means per month in account basis points, equivalent to approximate dollars at fixed $10,000. Worst month and peak-to-trough drawdown use monthly endpoints and noncompounded signed log returns. Intramonth losses may be larger. No live orders, leverage, new strategy code or settings changes.

### Assumptions and column guide

- Bare strategy columns hold spot contributions. Currency strength is minus the log of units per euro. The euro leg is zero. Balanced weights cancel the common base. No future quote is used to rank currencies.
- **rates** uses policy levels seven calendar days before month start, carrying forward up to seven days. **trend** ranks trailing one-year appreciation ending at the prior month end using available marks.
- **value** favors currencies below their own 60-month geometric average [BIS broad real effective exchange rate](https://data.bis.org/topics/EER), ending three months before the entry month. This is relative valuation. [OECD purchasing power parity](https://www.oecd.org/en/data/datasets/purchasing-power-parities.html) compares price levels across economies. Neither supplies an exact reversal date.
- **position** follows leveraged money longs minus shorts divided by open interest on seven standard CME currency contracts from [CFTC financial futures reports](https://publicreporting.cftc.gov/stories/s/TFF-Futures/98ig-3k9y/). USD score zero. Contract codes 090741, 092741, 096742, 097741, 099741, 232741 and 112741. Use latest common report date at least 90 days before month start due to [publication disruptions](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm). This conservative lag tests persistent positioning. A 21-day diagnostic averaged −16.14 bp but may use information unavailable on some dates. [BIS research](https://www.bis.org/publications/working-paper-405-information-flows-foreign-exchange-markets-dissecting-customer-currency-trades) distinguishes customer groups in dealer order flow. Futures holdings cannot substitute for those flows.
- **blend** sums equally weighted ordinal ranks of rates, value and trend. **plusCOT** adds positioning. Use average ranks for ties and alphabetical order for final selection, lower codes first in ascending score. Suffix ties flags an allocation boundary tie. Reversing the tie order moved blend from +0.37 to +2.57 bp and rates from +6.04 to +5.17 bp. Blend tied 52 times.
- **split** averages three standalone net or stressed results. It can require up to nine positions and is a diversification benchmark only. Standalone trend and value had −0.53 correlation. Split monthly standard deviation was 45.22 bp versus 93.38 for blended ranks. Lower volatility did not deliver positive average returns.
- **carry** suffix estimates signed policy differential times calendar days divided by 365, weighted by position size. **net** adds carry and subtracts 2 bp round trip plus 1% annual financing markup on 59.85% notional. **stress** uses 5 bp and 2%. Reset every month without turnover savings. Assumptions are illustrative. [OANDA's explanation](https://www.oanda.com/us-en/trading/financing-fees/) shows how overnight swaps and provider adjustments enter actual funding. No historical executable swaps, holiday rolls, slippage or actual broker terms were available.
- **usd** is next-month USD log appreciation in bp versus seven equally weighted currencies. **slope** is prior US two-year minus three-month Treasury yield and **change** the three-month change in the two-year yield, percentage points from [DGS2](https://fred.stlouisfed.org/series/DGS2) and [DGS3MO](https://fred.stlouisfed.org/series/DGS3MO). Correlations with usd were −0.102 and −0.012. [Treasury yields embed risk premiums](https://www.federalreserve.gov/data/three-factor-nominal-term-structure-model.htm). This US-only test leaves relative international rate expectations unresolved.
- **vix** is the last available [VIX close](https://fred.stlouisfed.org/series/VIXCLS/) before month start. Rates averaged +34.30 bp in 20 months starting at or above 25 versus +0.50 in 102 others. Standard deviations were 123.16 and 83.21 bp. Removing the three best high-VIX months left +7.20 bp. The small, volatile subset is exploratory.

### Account implications

The rate portfolio averaged +1.57 bp spot, +10.66 estimated financing before markup, −4.99 modeled markup and −1.20 trading cost. Ignoring financing entirely leaves +0.38 bp monthly. The base case is about $73 per year on fixed $10,000 before cash interest, not an earnings forecast. An illustrative 95% interval for mean monthly net using 10,000 circular six-month block bootstrap draws was −$7.06 to +$18.65. It excludes model selection and pricing uncertainty. Historical data may be revised. No untouched prospective test has occurred.

## Replay instructions and monitoring

### Reproduction

Run in the backend virtual environment. The replay reads local data only. Each uppercase pair has a gzip JSON file such as `EURUSD.gz` mapping UTC minutes like `2026-09-21T10:05` to numeric `[open, close]`. The historical source was Tiingo's FX prices endpoint with `resampleFreq=1min`, paginated by date. Use licensed local data. Raw vendor data stays out of source control.

```sh
python -m app.scripts.fx_replay "$FX_BARS" 2026-09-21 2026-11-16
python -m app.scripts.fx_replay "$FX_BARS" 2026-11-16 2026-12-21
python -m app.scripts.fx_replay "$FX_BARS" 2026-11-16 2026-12-21 --spread 2
```

`HF_FX_STRATEGY` defaults to `baseline`. The paper engine supports `trend`, `shared`, `failed`, `combined` and `filtered` (trend plus shared). Changing it takes effect on an API restart. Running the replay does not change account settings.

### Operations

Apply migration `202612230001`. The local backend launcher starts an independent watchdog. For the worker compose stack, opt into the `fx` profile and keep the streaming API running. Run `python -m app.workers.fx_monitor --once` for a single health check. The watchdog polls every 30 seconds, flags a worker older than 60 seconds, stale feed, unpriced positions and exits more than one minute overdue. A database timeout also raises an alert. Alerts go to the local watchdog log or standard error. No external recipients are configured.

`fx_daily_marks` retains the latest fully priced snapshot per owner and Lagos calendar day. Check its timestamp before treating it as a closing mark. Missing marks preserve the previous valid snapshot. The dashboard flags a valuation older than 90 seconds and lists overdue positions. Monitoring cannot run on a sleeping host. A separate always-on machine is needed for outage coverage when the laptop is off.

## Data appendix

Each fold contains a complete CSV. Copy the header and rows into a spreadsheet to work with the data. The scorecard is a blank template.

### Weekly practice scorecard

<details>
<summary>36 rows · scorecard.csv</summary>

```csv
monday,friday,book,opening_equity,closing_equity,deposits_minus_withdrawals,net_pnl,max_drawdown_usd,trades,planned_sessions,observed_sessions,stale_quotes,missed_exits,median_spread_bp,p95_spread_bp,stressed_pnl,notes
2027-01-04,2027-01-08,cash,,,,,,,,,,,,,,
2027-01-04,2027-01-08,automatic_baseline,,,,,,,,,,,,,,
2027-01-04,2027-01-08,NY_shadow,,,,,,,,,,,,,,
2027-01-11,2027-01-15,cash,,,,,,,,,,,,,,
2027-01-11,2027-01-15,automatic_baseline,,,,,,,,,,,,,,
2027-01-11,2027-01-15,NY_shadow,,,,,,,,,,,,,,
2027-01-18,2027-01-22,cash,,,,,,,,,,,,,,
2027-01-18,2027-01-22,automatic_baseline,,,,,,,,,,,,,,
2027-01-18,2027-01-22,NY_shadow,,,,,,,,,,,,,,
2027-01-25,2027-01-29,cash,,,,,,,,,,,,,,
2027-01-25,2027-01-29,automatic_baseline,,,,,,,,,,,,,,
2027-01-25,2027-01-29,NY_shadow,,,,,,,,,,,,,,
2027-02-01,2027-02-05,cash,,,,,,,,,,,,,,
2027-02-01,2027-02-05,automatic_baseline,,,,,,,,,,,,,,
2027-02-01,2027-02-05,NY_shadow,,,,,,,,,,,,,,
2027-02-08,2027-02-12,cash,,,,,,,,,,,,,,
2027-02-08,2027-02-12,automatic_baseline,,,,,,,,,,,,,,
2027-02-08,2027-02-12,NY_shadow,,,,,,,,,,,,,,
2027-02-15,2027-02-19,cash,,,,,,,,,,,,,,
2027-02-15,2027-02-19,automatic_baseline,,,,,,,,,,,,,,
2027-02-15,2027-02-19,NY_shadow,,,,,,,,,,,,,,
2027-02-22,2027-02-26,cash,,,,,,,,,,,,,,
2027-02-22,2027-02-26,automatic_baseline,,,,,,,,,,,,,,
2027-02-22,2027-02-26,NY_shadow,,,,,,,,,,,,,,
2027-03-01,2027-03-05,cash,,,,,,,,,,,,,,
2027-03-01,2027-03-05,automatic_baseline,,,,,,,,,,,,,,
2027-03-01,2027-03-05,NY_shadow,,,,,,,,,,,,,,
2027-03-08,2027-03-12,cash,,,,,,,,,,,,,,
2027-03-08,2027-03-12,automatic_baseline,,,,,,,,,,,,,,
2027-03-08,2027-03-12,NY_shadow,,,,,,,,,,,,,,
2027-03-15,2027-03-19,cash,,,,,,,,,,,,,,
2027-03-15,2027-03-19,automatic_baseline,,,,,,,,,,,,,,
2027-03-15,2027-03-19,NY_shadow,,,,,,,,,,,,,,
2027-03-22,2027-03-26,cash,,,,,,,,,,,,,,
2027-03-22,2027-03-26,automatic_baseline,,,,,,,,,,,,,,
2027-03-22,2027-03-26,NY_shadow,,,,,,,,,,,,,,
```

</details>

### New York daily baskets

<details>
<summary>65 rows · capped.csv</summary>

```csv
day,pairs,count,gross,protect,net_0.5,net_1,net_2
2026-09-21,GBPCAD EURCAD GBPUSD,3,1.563351,1.563351,1.264101,0.964851,0.366351
2026-09-22,EURUSD USDCHF AUDCHF,3,1.766327,1.766327,1.467077,1.167827,0.569327
2026-09-23,AUDJPY USDJPY USDCAD,3,-2.378840,-2.378840,-2.678090,-2.977340,-3.575840
2026-09-24,CADJPY GBPCAD GBPAUD,3,-0.782209,-0.782209,-1.081459,-1.380709,-1.979209
2026-09-25,NZDJPY AUDJPY GBPAUD,3,6.860169,6.860169,6.560919,6.261669,5.663169
2026-09-28,EURCAD EURCHF NZDJPY,3,1.521698,1.521698,1.222448,0.923198,0.324698
2026-09-29,GBPCAD EURCAD GBPUSD,3,-1.526228,-1.526228,-1.825478,-2.124728,-2.723228
2026-09-30,USDCAD GBPNZD GBPCAD,3,-3.893269,-3.893269,-4.192519,-4.491769,-5.090269
2026-10-01,EURCAD EURCHF NZDCAD,3,2.024556,2.024556,1.725306,1.426056,0.827556
2026-10-02,EURUSD GBPUSD EURCHF,3,7.170462,7.170462,6.871212,6.571962,5.973462
2026-10-05,EURNZD NZDCAD EURAUD,3,-7.242744,-7.242744,-7.541994,-7.841244,-8.439744
2026-10-06,EURCAD EURNZD GBPCAD,3,1.644276,1.644276,1.345026,1.045776,0.447276
2026-10-07,GBPCAD AUDCAD CHFJPY,3,-1.184537,-1.184537,-1.483787,-1.783037,-2.381537
2026-10-08,CHFJPY EURNZD NZDCHF,3,3.773387,3.773387,3.474137,3.174887,2.576387
2026-10-09,CADJPY USDCAD AUDUSD,3,-2.550040,-2.550040,-2.849290,-3.148540,-3.747040
2026-10-12,GBPAUD GBPNZD EURNZD,3,0.390312,0.390312,0.091062,-0.208188,-0.806688
2026-10-13,CHFJPY NZDCHF EURJPY,3,0.690989,0.690989,0.391739,0.092489,-0.506011
2026-10-14,GBPUSD EURUSD EURJPY,3,7.548000,7.548000,7.248750,6.949500,6.351000
2026-10-15,AUDCHF EURAUD USDCHF,3,10.088469,10.088469,9.789219,9.489969,8.891469
2026-10-16,NZDUSD GBPNZD AUDUSD,3,-4.652965,-4.652965,-4.952215,-5.251465,-5.849965
2026-10-19,CADCHF USDCAD USDJPY,3,0.874977,0.874977,0.575727,0.276477,-0.322023
2026-10-20,EURCHF AUDCHF AUDCAD,3,9.592906,9.592906,9.293656,8.994406,8.395906
2026-10-21,EURNZD AUDNZD AUDCAD,3,2.784176,2.784176,2.484926,2.185676,1.587176
2026-10-22,CHFJPY GBPCHF GBPNZD,3,1.767314,1.767314,1.468064,1.168814,0.570314
2026-10-23,USDJPY AUDJPY CADCHF,3,-13.708825,-13.409385,-14.008075,-14.307325,-14.905825
2026-10-26,EURGBP EURCHF CADCHF,3,-1.348168,-1.348168,-1.647418,-1.946668,-2.545168
2026-10-27,USDJPY EURJPY EURCHF,3,1.422878,1.422878,1.123628,0.824378,0.225878
2026-10-28,NZDCHF AUDUSD GBPCHF,3,1.806218,1.806218,1.506968,1.207718,0.609218
2026-10-29,EURCHF AUDNZD AUDCHF,3,3.803758,3.803758,3.504508,3.205258,2.606758
2026-10-30,GBPUSD EURUSD CHFJPY,3,11.203240,11.203240,10.903990,10.604740,10.006240
2026-11-02,CHFJPY CADJPY USDCAD,3,-5.166383,-5.166383,-5.465633,-5.764883,-6.363383
2026-11-03,EURNZD GBPNZD USDCAD,3,0.916943,0.916943,0.617693,0.318443,-0.280057
2026-11-04,AUDCAD USDCAD USDJPY,3,1.619503,1.619503,1.320253,1.021003,0.422503
2026-11-05,CADJPY NZDCAD EURJPY,3,9.456295,9.456295,9.157045,8.857795,8.259295
2026-11-06,USDCAD CADJPY USDCHF,3,-0.204164,-0.204164,-0.503414,-0.802664,-1.401164
2026-11-09,EURGBP EURJPY USDCAD,3,0.549278,0.549278,0.250028,-0.049222,-0.647722
2026-11-10,AUDUSD AUDJPY USDJPY,3,-4.552027,-4.552027,-4.851277,-5.150527,-5.749027
2026-11-11,CADCHF EURAUD CADJPY,3,5.405831,5.405831,5.106581,4.807331,4.208831
2026-11-12,GBPCHF GBPJPY EURCHF,3,-2.707663,-2.707663,-3.006913,-3.306163,-3.904663
2026-11-13,EURAUD AUDNZD EURCAD,3,-2.760383,-2.760383,-3.059633,-3.358883,-3.957383
2026-11-16,USDCAD EURCAD AUDNZD,3,-0.682659,-0.682659,-0.981909,-1.281159,-1.879659
2026-11-17,AUDNZD EURCAD GBPCHF,3,-0.987450,-0.987450,-1.286700,-1.585950,-2.184450
2026-11-18,CADJPY GBPCHF CADCHF,3,5.069279,5.069279,4.770029,4.470779,3.872279
2026-11-19,USDJPY USDCHF NZDCHF,3,-4.378248,-4.378248,-4.677498,-4.976748,-5.575248
2026-11-20,AUDNZD AUDCAD NZDCAD,3,1.150793,1.150793,0.851543,0.552293,-0.046207
2026-11-23,NZDCHF AUDCHF USDJPY,3,4.059510,4.059510,3.760260,3.461010,2.862510
2026-11-24,EURGBP,1,-0.726854,-0.726854,-0.826604,-0.926354,-1.125854
2026-11-25,NZDCAD CADCHF USDJPY,3,2.428015,2.428015,2.128765,1.829515,1.231015
2026-11-26,GBPUSD GBPAUD USDCHF,3,-3.581787,-3.581787,-3.881037,-4.180287,-4.778787
2026-11-27,EURCAD EURGBP AUDCAD,3,2.296809,2.296809,1.997559,1.698309,1.099809
2026-11-30,CADCHF GBPCAD GBPNZD,3,4.242360,4.242360,3.943110,3.643860,3.045360
2026-12-01,EURUSD EURNZD GBPUSD,3,3.295081,3.295081,2.995831,2.696581,2.098081
2026-12-02,EURAUD EURUSD AUDNZD,3,4.068758,4.068758,3.769508,3.470258,2.871758
2026-12-03,CHFJPY EURGBP USDCHF,3,-0.711412,-0.711412,-1.010662,-1.309912,-1.908412
2026-12-04,USDJPY USDCHF GBPCAD,3,-1.131993,-1.131993,-1.431243,-1.730493,-2.328993
2026-12-07,CADCHF EURCHF EURJPY,3,-12.023990,-12.639233,-12.323240,-12.622490,-13.220990
2026-12-08,GBPAUD AUDCHF CADCHF,3,-2.403236,-2.403236,-2.702486,-3.001736,-3.600236
2026-12-09,GBPJPY AUDJPY AUDUSD,3,0.734079,0.734079,0.434829,0.135579,-0.462921
2026-12-10,USDCAD AUDJPY AUDUSD,3,15.861364,15.861364,15.562114,15.262864,14.664364
2026-12-11,AUDJPY EURJPY AUDUSD,3,14.415602,14.415602,14.116352,13.817102,13.218602
2026-12-14,GBPCAD NZDCHF EURCHF,3,-2.772873,-2.772873,-3.072123,-3.371373,-3.969873
2026-12-15,EURNZD NZDJPY EURCHF,3,-1.955678,-1.955678,-2.254928,-2.554178,-3.152678
2026-12-16,EURCHF CHFJPY EURNZD,3,-0.812014,-0.812014,-1.111264,-1.410514,-2.009014
2026-12-17,GBPUSD USDCHF CHFJPY,3,4.401893,4.401893,4.102643,3.803393,3.204893
2026-12-18,EURGBP EURUSD GBPCHF,3,-1.743927,-1.743927,-2.043177,-2.342427,-2.940927
```

</details>

### Intraday windows

<details>
<summary>585 rows · windows.csv</summary>

```csv
day,session,rule,n,gross_bp,after_1bp,delay_bp,exit15_bp,protect_bp,touch_fraction
2026-09-21,London,break,23,1.667417,0.667417,1.741990,0.325632,1.667417,0.347826
2026-09-21,London,fade,27,-0.968842,-1.968842,-1.124902,0.097553,-0.968842,0.370370
2026-09-21,London,failed,3,0.491687,-0.508313,0.521671,-0.128174,0.491687,0.333333
2026-09-21,New_York,break,15,3.026791,2.026791,3.207745,-0.301434,3.026791,0.466667
2026-09-21,New_York,fade,28,-2.217354,-3.217354,-2.303327,-0.285722,-2.217354,0.464286
2026-09-21,New_York,failed,4,-2.111817,-3.111817,-1.990286,-0.390118,-2.111817,0.250000
2026-09-21,Tokyo,break,20,1.290881,0.290881,1.833302,2.115106,1.290881,0.500000
2026-09-21,Tokyo,fade,27,-1.144316,-2.144316,-1.682752,-1.972042,-1.144316,0.370370
2026-09-21,Tokyo,failed,8,2.480125,1.480125,2.240495,0.951758,2.480125,0.125000
2026-09-22,London,break,20,0.459424,-0.540576,0.217413,1.283225,0.966608,0.700000
2026-09-22,London,fade,28,1.627764,0.627764,1.641012,-1.250542,1.616016,0.464286
2026-09-22,London,failed,8,4.389896,3.389896,3.724570,-1.489162,6.363267,0.625000
2026-09-22,New_York,break,18,-2.765827,-3.765827,-1.652390,-2.625449,-2.765827,0.833333
2026-09-22,New_York,fade,28,3.993604,2.993604,3.528240,1.802709,3.993604,0.357143
2026-09-22,New_York,failed,10,5.349136,4.349136,5.529050,0.590437,5.349136,0.500000
2026-09-22,Tokyo,break,11,5.813676,4.813676,5.825731,5.210089,5.813676,0.181818
2026-09-22,Tokyo,fade,27,-1.396653,-2.396653,-1.449557,-4.476337,-1.716749,0.370370
2026-09-22,Tokyo,failed,13,1.540753,0.540753,1.853508,-5.874914,1.540753,0.384615
2026-09-23,London,break,17,-3.622765,-4.622765,-3.345293,2.226305,-3.622765,0.235294
2026-09-23,London,fade,28,2.291152,1.291152,2.004314,-2.081789,2.291152,0.714286
2026-09-23,London,failed,11,-0.115227,-1.115227,-0.319913,-0.698243,-0.115227,0.545455
2026-09-23,New_York,break,9,6.854793,5.854793,6.694631,2.839084,6.854793,0.111111
2026-09-23,New_York,fade,28,-6.882710,-7.882710,-6.663744,-2.514976,-7.640649,0.571429
2026-09-23,New_York,failed,15,-4.675015,-5.675015,-4.495308,-2.995693,-4.911915,0.666667
2026-09-23,Tokyo,break,18,-2.155559,-3.155559,-1.754144,-1.544848,-2.155559,0.444444
2026-09-23,Tokyo,fade,28,-0.077119,-1.077119,0.066015,-0.290116,-0.077119,0.392857
2026-09-23,Tokyo,failed,10,-1.623507,-2.623507,-0.885922,-2.068934,-1.623507,0.600000
2026-09-24,London,break,17,-8.222537,-9.222537,-8.535906,-6.059035,-8.222537,0.705882
2026-09-24,London,fade,28,6.906772,5.906772,7.882576,4.661303,6.906772,0.607143
2026-09-24,London,failed,10,5.606717,4.606717,7.786075,2.904576,5.606717,0.900000
2026-09-24,New_York,break,22,-2.641592,-3.641592,-3.368016,-1.312435,-2.641592,0.590909
2026-09-24,New_York,fade,28,1.849770,0.849770,2.601129,1.343323,1.849770,0.642857
2026-09-24,New_York,failed,5,-7.647703,-8.647703,-6.669246,-0.437509,-7.647703,1.000000
2026-09-24,Tokyo,break,24,2.844937,1.844937,1.874086,3.239606,2.844937,0.458333
2026-09-24,Tokyo,fade,27,-1.323500,-2.323500,-0.426025,-3.198655,-1.783985,0.370370
2026-09-24,Tokyo,failed,3,-1.172382,-2.172382,-1.482845,2.400706,-1.172382,0.666667
2026-09-25,London,break,14,-1.271106,-2.271106,-0.955838,2.243225,-1.271106,0.357143
2026-09-25,London,fade,28,0.653367,-0.346633,0.488222,-2.022426,0.653367,0.642857
2026-09-25,London,failed,8,3.309665,2.309665,3.413670,4.247237,3.309665,0.375000
2026-09-25,New_York,break,16,4.927369,3.927369,4.613625,-0.961498,4.927369,0.687500
2026-09-25,New_York,fade,28,-3.676673,-4.676673,-3.288070,0.764714,-4.112099,0.642857
2026-09-25,New_York,failed,6,7.984422,6.984422,7.749577,2.751639,7.984422,0.333333
2026-09-25,Tokyo,break,10,3.323962,2.323962,2.514625,0.368164,3.323962,0.500000
2026-09-25,Tokyo,fade,28,-1.000319,-2.000319,-0.487294,-1.525085,-1.000319,0.785714
2026-09-25,Tokyo,failed,16,-1.361421,-2.361421,-1.145922,-0.549105,-1.361421,0.500000
2026-09-28,London,break,22,3.805570,2.805570,1.177226,5.457275,3.805570,0.181818
2026-09-28,London,fade,27,-4.033225,-5.033225,-2.137324,-4.432162,-6.753607,0.666667
2026-09-28,London,failed,2,1.327526,0.327526,-3.650600,6.858512,1.327526,0.000000
2026-09-28,New_York,break,19,0.380140,-0.619860,1.108581,0.750851,0.380140,0.684211
2026-09-28,New_York,fade,28,0.041380,-0.958620,-0.589802,0.019703,0.041380,0.357143
2026-09-28,New_York,failed,5,1.093658,0.093658,2.245143,-0.279949,1.093658,1.000000
2026-09-28,Tokyo,break,22,-0.486431,-1.486431,0.391477,-2.558601,-0.486431,0.772727
2026-09-28,Tokyo,fade,28,0.676545,-0.323455,-0.173652,2.494110,0.676545,0.178571
2026-09-28,Tokyo,failed,4,2.029882,1.029882,1.826563,1.689535,2.029882,0.250000
2026-09-29,London,break,6,1.603247,0.603247,1.708948,0.632979,1.603247,0.666667
2026-09-29,London,fade,28,1.198581,0.198581,0.924057,0.131969,1.198581,0.392857
2026-09-29,London,failed,17,1.033995,0.033995,0.392040,0.393259,1.033995,0.352941
2026-09-29,New_York,break,18,-1.015529,-2.015529,-1.598397,1.501436,-1.015529,0.111111
2026-09-29,New_York,fade,28,1.073019,0.073019,1.473390,-1.015427,1.073019,0.714286
2026-09-29,New_York,failed,8,1.151457,0.151457,0.905418,1.376831,1.151457,0.375000
2026-09-29,Tokyo,break,10,-6.676827,-7.676827,-4.953153,2.492075,-6.676827,0.900000
2026-09-29,Tokyo,fade,28,3.736473,2.736473,2.912328,-0.416639,3.736473,0.321429
2026-09-29,Tokyo,failed,10,0.067398,-0.932602,0.175987,0.877131,0.067398,0.600000
2026-09-30,London,break,10,-5.416439,-6.416439,-3.058404,-0.172831,-5.416439,0.900000
2026-09-30,London,fade,27,0.805683,-0.194317,0.634110,1.971962,0.805683,0.481481
2026-09-30,London,failed,8,3.404489,2.404489,2.625452,1.011404,3.404489,0.375000
2026-09-30,New_York,break,16,-6.081980,-7.081980,-5.967501,-3.087381,-6.198494,0.812500
2026-09-30,New_York,fade,28,1.406176,0.406176,1.439653,0.351265,1.304930,0.464286
2026-09-30,New_York,failed,12,8.441761,7.441761,7.995670,3.129298,8.441761,0.166667
2026-09-30,Tokyo,break,14,4.204875,3.204875,4.855847,3.910758,5.358604,0.285714
2026-09-30,Tokyo,fade,28,-5.019129,-6.019129,-5.387648,-1.264522,-4.104339,0.607143
2026-09-30,Tokyo,failed,13,-2.979339,-3.979339,-3.709898,0.812094,-2.979339,0.230769
2026-10-01,London,break,16,-0.437262,-1.437262,-0.475578,0.679734,-0.730132,0.312500
2026-10-01,London,fade,28,-0.047544,-1.047544,-0.087666,1.153930,-0.047544,0.678571
2026-10-01,London,failed,6,-9.246675,-10.246675,-8.454073,-0.480975,-9.246675,0.833333
2026-10-01,New_York,break,16,-0.676729,-1.676729,-0.415187,1.128386,-0.676729,0.625000
2026-10-01,New_York,fade,28,-1.054425,-2.054425,-1.180565,-0.988956,-1.054425,0.714286
2026-10-01,New_York,failed,10,7.255678,6.255678,7.485332,-0.167886,7.255678,0.500000
2026-10-01,Tokyo,break,16,2.696105,1.696105,1.847834,1.807879,2.696105,0.312500
2026-10-01,Tokyo,fade,28,-0.845808,-1.845808,-0.507789,-1.001421,-0.845808,0.500000
2026-10-01,Tokyo,failed,10,0.493603,-0.506397,0.060462,0.185931,0.493603,0.300000
2026-10-02,London,break,19,-0.594281,-1.594281,-1.602682,-1.575916,-0.594281,0.052632
2026-10-02,London,fade,28,0.673887,-0.326113,1.381110,0.927095,0.673887,0.857143
2026-10-02,London,failed,6,1.251010,0.251010,1.118928,0.068416,1.251010,0.833333
2026-10-02,New_York,break,22,1.291643,0.291643,0.437908,-8.228908,1.020356,0.636364
2026-10-02,New_York,fade,28,0.596796,-0.403204,1.243548,6.482315,0.735434,0.714286
2026-10-02,New_York,failed,6,20.674003,19.674003,23.230030,1.528135,20.674003,1.000000
2026-10-02,Tokyo,break,12,-1.059037,-2.059037,-1.246583,0.803294,-1.059037,0.333333
2026-10-02,Tokyo,fade,28,3.105167,2.105167,3.377805,0.217668,3.105167,0.571429
2026-10-02,Tokyo,failed,13,3.080042,2.080042,2.872075,0.176443,3.080042,0.615385
2026-10-05,London,break,19,4.394624,3.394624,3.951921,3.464473,4.394624,0.421053
2026-10-05,London,fade,28,-4.305071,-5.305071,-4.599377,-2.224840,-4.496866,0.607143
2026-10-05,London,failed,7,-2.589841,-3.589841,-3.183595,2.969331,-2.964567,0.285714
2026-10-05,New_York,break,17,-6.917709,-7.917709,-5.912386,-1.109313,-6.698906,0.764706
2026-10-05,New_York,fade,28,2.588687,1.588687,2.176523,-0.034760,2.620269,0.464286
2026-10-05,New_York,failed,9,5.434046,4.434046,5.045675,1.650221,5.434046,0.222222
2026-10-05,Tokyo,break,17,4.325094,3.325094,4.637898,1.384110,4.325094,0.294118
2026-10-05,Tokyo,fade,28,-4.938734,-5.938734,-5.275677,-3.378832,-4.938734,0.892857
2026-10-05,Tokyo,failed,9,-1.463986,-2.463986,-1.418585,0.192337,-1.463986,0.888889
2026-10-06,London,break,24,2.364783,1.364783,0.971572,-2.302651,2.364783,0.500000
2026-10-06,London,fade,28,-1.599833,-2.599833,-0.509943,2.069233,-1.599833,0.678571
2026-10-06,London,failed,4,2.989864,1.989864,2.259832,0.668730,2.989864,0.500000
2026-10-06,New_York,break,15,2.742510,1.742510,2.844451,2.618356,2.742510,0.200000
2026-10-06,New_York,fade,28,-1.612148,-2.612148,-1.509367,-1.718415,-1.612148,0.714286
2026-10-06,New_York,failed,8,-6.488942,-7.488942,-6.331974,1.312032,-6.488942,0.375000
2026-10-06,Tokyo,break,22,-1.823932,-2.823932,-1.663417,-1.615495,-1.823932,0.545455
2026-10-06,Tokyo,fade,28,1.889207,0.889207,1.503652,1.465322,1.889207,0.214286
2026-10-06,Tokyo,failed,5,-1.522290,-2.522290,-0.309938,-1.104953,-1.522290,1.000000
2026-10-07,London,break,25,-4.423245,-5.423245,-5.757487,3.398694,-4.423245,0.600000
2026-10-07,London,fade,28,3.666428,2.666428,5.188423,-3.361402,3.666428,0.821429
2026-10-07,London,failed,3,3.115941,2.115941,2.408144,-1.586049,3.115941,0.666667
2026-10-07,New_York,break,13,-1.265287,-2.265287,-1.353294,-4.256972,-1.265287,0.461538
2026-10-07,New_York,fade,28,1.915995,0.915995,1.454635,2.696123,1.915995,0.428571
2026-10-07,New_York,failed,10,-2.404339,-3.404339,-2.893224,2.951484,-2.404339,0.200000
2026-10-07,Tokyo,break,14,3.092840,2.092840,3.117844,-1.919256,3.092840,0.642857
2026-10-07,Tokyo,fade,27,-0.536836,-1.536836,-0.200676,0.373955,-0.536836,0.444444
2026-10-07,Tokyo,failed,7,1.706306,0.706306,1.356061,2.817300,1.706306,0.000000
2026-10-08,London,break,1,-8.158501,-9.158501,-7.656055,-3.137885,-8.158501,1.000000
2026-10-08,London,fade,28,0.321575,-0.678425,1.018381,-1.533634,0.321575,0.750000
2026-10-08,London,failed,15,-3.237567,-4.237567,-2.396359,-2.894622,-3.237567,0.800000
2026-10-08,New_York,break,8,5.016663,4.016663,3.857603,2.094812,5.016663,0.125000
2026-10-08,New_York,fade,28,-6.029806,-7.029806,-6.099063,-3.005465,-6.029806,0.678571
2026-10-08,New_York,failed,6,-0.665743,-1.665743,-0.560560,1.470213,-0.665743,0.333333
2026-10-08,Tokyo,break,9,-4.109395,-5.109395,-4.334190,-0.615503,-4.109395,0.222222
2026-10-08,Tokyo,fade,28,4.971575,3.971575,5.156586,0.505689,4.971575,0.571429
2026-10-08,Tokyo,failed,17,1.609424,0.609424,1.394702,0.200658,1.609424,0.470588
2026-10-09,London,break,19,-8.214120,-9.214120,-8.234982,-1.527333,-8.431885,0.631579
2026-10-09,London,fade,28,7.614631,6.614631,7.718240,1.130680,7.614631,0.392857
2026-10-09,London,failed,6,2.070146,1.070146,2.109733,0.422951,2.070146,0.666667
2026-10-09,New_York,break,23,-1.036760,-2.036760,-1.130218,0.413224,-1.036760,0.173913
2026-10-09,New_York,fade,27,1.123306,0.123306,1.233856,-0.285108,1.123306,0.703704
2026-10-09,New_York,failed,4,7.977476,6.977476,7.977266,1.017500,7.977476,1.000000
2026-10-09,Tokyo,break,14,1.314278,0.314278,1.593574,0.283322,1.314278,0.642857
2026-10-09,Tokyo,fade,27,-1.000205,-2.000205,-1.181387,0.048084,-1.000205,0.259259
2026-10-09,Tokyo,failed,13,4.031460,3.031460,3.197003,2.362245,4.031460,0.153846
2026-10-12,London,break,5,2.623965,1.623965,3.412507,1.059214,2.623965,0.400000
2026-10-12,London,fade,28,-0.816292,-1.816292,-1.092075,-0.422491,-0.816292,0.428571
2026-10-12,London,failed,16,-1.379687,-2.379687,-1.144621,-2.331509,-1.379687,0.687500
2026-10-12,New_York,break,15,1.305516,0.305516,0.977948,-0.199040,1.305516,0.333333
2026-10-12,New_York,fade,28,-0.599814,-1.599814,-0.283791,0.612331,-0.599814,0.535714
2026-10-12,New_York,failed,10,-0.150392,-1.150392,-0.090534,-0.678072,-0.150392,0.200000
2026-10-12,Tokyo,break,12,-0.763319,-1.763319,-0.586796,0.547623,-0.763319,0.500000
2026-10-12,Tokyo,fade,28,0.467407,-0.532593,0.503073,-0.116832,0.467407,0.321429
2026-10-12,Tokyo,failed,13,-0.145932,-1.145932,-0.496919,0.899523,-0.145932,0.230769
2026-10-13,London,break,11,-7.006526,-8.006526,-6.933191,-0.459725,-7.699819,0.545455
2026-10-13,London,fade,28,4.689178,3.689178,4.503444,0.325210,4.689178,0.107143
2026-10-13,London,failed,9,-0.584974,-1.584974,-0.607942,-0.823487,-0.584974,0.111111
2026-10-13,New_York,break,17,-0.416887,-1.416887,-0.692869,2.193790,-0.416887,0.470588
2026-10-13,New_York,fade,28,1.109625,0.109625,1.170196,-0.835770,1.109625,0.357143
2026-10-13,New_York,failed,8,1.590769,0.590769,1.517986,2.342542,1.590769,0.625000
2026-10-13,Tokyo,break,14,-1.005295,-2.005295,-1.172225,-1.826456,-1.005295,0.500000
2026-10-13,Tokyo,fade,28,-1.680826,-2.680826,-2.016322,1.326769,-1.680826,0.464286
2026-10-13,Tokyo,failed,14,-2.631652,-3.631652,-3.087183,1.819614,-2.631652,0.500000
2026-10-14,London,break,13,5.565608,4.565608,5.572481,0.310315,5.565608,0.230769
2026-10-14,London,fade,28,-3.981695,-4.981695,-3.934052,-0.707507,-3.981695,0.500000
2026-10-14,London,failed,11,-2.406593,-3.406593,-2.384789,-1.395984,-2.406593,0.636364
2026-10-14,New_York,break,24,5.490912,4.490912,3.850456,-0.411553,5.490912,0.250000
2026-10-14,New_York,fade,28,-3.585819,-4.585819,-2.198054,0.686512,-3.585819,0.750000
2026-10-14,New_York,failed,4,-2.191788,-3.191788,-2.914656,3.665062,-2.191788,0.250000
2026-10-14,Tokyo,break,25,0.382599,-0.617401,0.098204,-1.106884,0.382599,0.120000
2026-10-14,Tokyo,fade,28,-0.552317,-1.552317,-0.273132,0.947769,-0.552317,0.464286
2026-10-14,Tokyo,failed,2,-0.217637,-1.217637,-0.164096,0.183351,-0.217637,0.000000
2026-10-15,London,break,11,0.455587,-0.544413,1.494264,0.325742,0.455587,0.727273
2026-10-15,London,fade,28,-2.817023,-3.817023,-3.047154,-4.326602,-3.360039,0.642857
2026-10-15,London,failed,9,-3.930585,-4.930585,-3.693277,-2.149260,-3.930585,0.666667
2026-10-15,New_York,break,21,9.329677,8.329677,10.096937,0.203362,9.329677,0.904762
2026-10-15,New_York,fade,28,-7.671806,-8.671806,-8.162772,-0.317687,-7.811428,0.214286
2026-10-15,New_York,failed,6,2.681881,1.681881,2.369407,0.460359,2.681881,0.666667
2026-10-15,Tokyo,break,18,4.833366,3.833366,3.685183,5.194245,4.833366,0.277778
2026-10-15,Tokyo,fade,28,-3.006431,-4.006431,-2.178927,-3.918734,-4.099617,0.714286
2026-10-15,Tokyo,failed,10,-0.776710,-1.776710,-0.232414,-1.753744,-0.776710,0.600000
2026-10-16,London,break,17,-0.141838,-1.141838,-0.146176,0.174544,-0.141838,0.588235
2026-10-16,London,fade,28,-2.107753,-3.107753,-1.665411,-0.538760,-2.107753,0.571429
2026-10-16,London,failed,6,-3.248251,-4.248251,-2.648356,0.525972,-3.248251,0.333333
2026-10-16,New_York,break,21,-5.500364,-6.500364,-5.524866,-2.046553,-5.387791,0.809524
2026-10-16,New_York,fade,28,6.918116,5.918116,7.166669,0.941187,6.918116,0.357143
2026-10-16,New_York,failed,6,3.795589,2.795589,4.247603,-2.174450,3.795589,0.500000
2026-10-16,Tokyo,break,16,0.749711,-0.250289,-0.619959,2.546929,0.749711,0.125000
2026-10-16,Tokyo,fade,28,0.639845,-0.360155,1.981211,-0.960799,0.639845,0.607143
2026-10-16,Tokyo,failed,6,-2.395265,-3.395265,-2.438968,-1.720234,-2.395265,0.666667
2026-10-19,London,break,20,-7.842910,-8.842910,-7.474908,-3.800550,-7.842910,0.700000
2026-10-19,London,fade,27,6.845135,5.845135,6.545906,2.989967,6.845135,0.407407
2026-10-19,London,failed,3,-7.551593,-8.551593,-7.463365,-1.314895,-7.551593,0.666667
2026-10-19,New_York,break,17,-0.441980,-1.441980,-0.471641,-1.664304,-0.441980,0.411765
2026-10-19,New_York,fade,28,0.329254,-0.670746,0.295957,0.889222,0.329254,0.535714
2026-10-19,New_York,failed,6,-1.325731,-2.325731,-2.703536,2.964576,-1.325731,0.166667
2026-10-19,Tokyo,break,10,3.680930,2.680930,3.706516,-0.171494,3.680930,0.800000
2026-10-19,Tokyo,fade,28,1.063061,0.063061,1.127665,0.609860,1.063061,0.250000
2026-10-19,Tokyo,failed,14,0.240447,-0.759553,0.278404,-0.062841,0.240447,0.214286
2026-10-20,London,break,11,0.871748,-0.128252,0.589421,0.433502,0.871748,0.363636
2026-10-20,London,fade,28,-0.121555,-1.121555,-0.015696,0.389661,-0.121555,0.250000
2026-10-20,London,failed,13,-0.947862,-1.947862,-0.927903,-2.920298,-0.947862,0.461538
2026-10-20,New_York,break,12,12.323907,11.323907,13.781845,1.048010,12.323907,0.750000
2026-10-20,New_York,fade,28,-8.030937,-9.030937,-8.532424,-1.613801,-8.030937,0.714286
2026-10-20,New_York,failed,15,-1.028202,-2.028202,-0.399053,-1.336768,-1.028202,0.733333
2026-10-20,Tokyo,break,16,-0.843889,-1.843889,-0.858795,2.980821,-0.843889,0.125000
2026-10-20,Tokyo,fade,28,0.128930,-0.871070,0.181180,-3.052380,0.128930,0.392857
2026-10-20,Tokyo,failed,5,-1.031671,-2.031671,-0.622690,-3.574450,-1.031671,0.200000
2026-10-21,London,break,19,0.776868,-0.223132,0.718408,-0.110433,0.776868,0.105263
2026-10-21,London,fade,28,-0.046618,-1.046618,0.052084,-0.127817,-0.046618,0.571429
2026-10-21,London,failed,6,3.864836,2.864836,3.497421,-0.919004,3.864836,0.166667
2026-10-21,New_York,break,12,3.383481,2.383481,2.961954,-2.255532,3.383481,0.750000
2026-10-21,New_York,fade,28,-1.517156,-2.517156,-1.216340,1.071344,-1.517156,0.464286
2026-10-21,New_York,failed,15,-3.092515,-4.092515,-2.388384,-2.760726,-3.092515,0.800000
2026-10-21,Tokyo,break,12,-1.519520,-2.519520,-2.172577,-3.318414,-1.519520,0.416667
2026-10-21,Tokyo,fade,27,-1.586294,-2.586294,-1.171856,1.544894,-1.586294,0.518519
2026-10-21,Tokyo,failed,9,-4.049786,-5.049786,-2.864778,1.359992,-4.049786,0.777778
2026-10-22,London,break,14,-0.263633,-1.263633,-0.154995,2.736630,-0.263633,0.571429
2026-10-22,London,fade,28,0.456725,-0.543275,-0.176390,0.407510,0.127882,0.535714
2026-10-22,London,failed,8,3.434237,2.434237,4.298580,-3.617596,3.434237,1.000000
2026-10-22,New_York,break,11,3.346458,2.346458,3.370991,1.055227,3.346458,0.454545
2026-10-22,New_York,fade,28,-3.035339,-4.035339,-2.555110,-0.758557,-3.268984,0.607143
2026-10-22,New_York,failed,15,-6.750036,-7.750036,-6.626804,-1.278679,-7.186174,0.533333
2026-10-22,Tokyo,break,6,2.701176,1.701176,2.921031,0.043672,2.701176,0.666667
2026-10-22,Tokyo,fade,28,10.054837,9.054837,9.584699,2.025074,10.054837,0.178571
2026-10-22,Tokyo,failed,13,-6.725317,-7.725317,-6.156591,-0.318691,-6.922476,0.538462
2026-10-23,London,break,7,8.715936,7.715936,9.803454,-3.569071,8.715936,0.857143
2026-10-23,London,fade,27,-4.950969,-5.950969,-5.189371,2.551824,-4.950969,0.222222
2026-10-23,London,failed,10,-2.391092,-3.391092,-1.814694,1.125356,-2.391092,0.500000
2026-10-23,New_York,break,21,-12.128111,-13.128111,-10.535308,0.431537,-12.056637,0.761905
2026-10-23,New_York,fade,28,8.412787,7.412787,7.196384,-0.879584,8.412787,0.357143
2026-10-23,New_York,failed,5,1.944087,0.944087,1.630352,-3.466834,1.944087,0.600000
2026-10-23,Tokyo,break,21,6.409095,5.409095,7.504626,-3.521621,6.409095,0.619048
2026-10-23,Tokyo,fade,27,0.112105,-0.887895,0.238453,-0.934700,0.239039,0.481481
2026-10-23,Tokyo,failed,5,2.605766,1.605766,2.869140,-2.272671,2.605766,0.400000
2026-10-26,London,break,20,4.299393,3.299393,3.986055,2.086353,4.299393,0.200000
2026-10-26,London,fade,28,-2.811243,-3.811243,-2.669816,-1.513079,-2.811243,0.607143
2026-10-26,London,failed,4,-0.973780,-1.973780,-0.944331,2.242937,-0.973780,0.250000
2026-10-26,New_York,break,20,-2.208604,-3.208604,-2.260974,-3.553542,-2.208604,0.750000
2026-10-26,New_York,fade,28,0.403866,-0.596134,0.452862,2.257888,0.403866,0.428571
2026-10-26,New_York,failed,4,6.136316,5.136316,5.829289,2.933893,6.136316,0.250000
2026-10-26,Tokyo,break,14,-6.771288,-7.771288,-7.138712,-2.189093,-6.771288,0.500000
2026-10-26,Tokyo,fade,27,6.323325,5.323325,6.418112,3.264769,6.323325,0.407407
2026-10-26,Tokyo,failed,5,12.685308,11.685308,12.180890,8.463683,12.685308,0.400000
2026-10-27,London,break,17,2.998067,1.998067,2.821913,1.585037,2.998067,0.117647
2026-10-27,London,fade,28,-2.621182,-3.621182,-2.498219,-2.101358,-2.621182,0.642857
2026-10-27,London,failed,7,-6.083095,-7.083095,-6.624763,-5.557727,-6.083095,1.000000
2026-10-27,New_York,break,13,-1.905552,-2.905552,-1.346079,-2.809493,-1.905552,0.769231
2026-10-27,New_York,fade,28,3.159872,2.159872,2.839041,2.210299,3.159872,0.357143
2026-10-27,New_York,failed,9,0.703857,-0.296143,1.340763,1.407811,0.703857,0.777778
2026-10-27,Tokyo,break,16,2.088308,1.088308,2.394869,0.801298,2.088308,0.687500
2026-10-27,Tokyo,fade,28,0.176212,-0.823788,-0.155195,0.491563,0.176212,0.214286
2026-10-27,Tokyo,failed,7,0.977228,-0.022772,0.635383,2.096155,0.977228,0.142857
2026-10-28,London,break,6,2.682120,1.682120,2.587407,-0.908265,2.682120,0.333333
2026-10-28,London,fade,28,-0.918282,-1.918282,-0.694460,1.361380,-0.918282,0.500000
2026-10-28,London,failed,14,2.660892,1.660892,2.244899,-0.502773,2.660892,0.571429
2026-10-28,New_York,break,20,0.917726,-0.082274,-0.118420,1.577236,0.917726,0.050000
2026-10-28,New_York,fade,28,-1.444622,-2.444622,-0.594622,-1.060465,-1.444622,0.571429
2026-10-28,New_York,failed,5,-5.963234,-6.963234,-5.621200,-1.308575,-5.963234,0.600000
2026-10-28,Tokyo,break,22,0.983737,-0.016263,-1.158736,6.470894,0.983737,0.409091
2026-10-28,Tokyo,fade,28,-0.440674,-1.440674,1.593421,-7.221521,-10.615620,0.607143
2026-10-28,Tokyo,failed,6,-6.422565,-7.422565,-5.082160,8.890478,-8.074202,0.500000
2026-10-29,London,break,15,-0.908358,-1.908358,-1.860326,2.110706,-0.908358,0.200000
2026-10-29,London,fade,28,2.335665,1.335665,2.830617,-1.241703,2.335665,0.678571
2026-10-29,London,failed,11,-5.673841,-6.673841,-4.651800,-2.487271,-5.673841,0.727273
2026-10-29,New_York,break,16,6.749602,5.749602,6.941309,0.227001,6.749602,0.625000
2026-10-29,New_York,fade,28,-2.768091,-3.768091,-2.623579,0.677902,-3.874523,0.392857
2026-10-29,New_York,failed,12,-0.223850,-1.223850,-0.739770,-1.862340,-0.223850,0.416667
2026-10-29,Tokyo,break,8,-0.623659,-1.623659,-0.788125,-2.296389,-0.623659,0.500000
2026-10-29,Tokyo,fade,28,2.546297,1.546297,3.343080,-0.165366,2.546297,0.821429
2026-10-29,Tokyo,failed,16,1.806187,0.806187,2.663658,-0.457748,1.806187,0.875000
2026-10-30,London,break,11,-3.458297,-4.458297,-4.623450,-0.464246,-3.458297,0.181818
2026-10-30,London,fade,28,1.937970,0.937970,2.135490,1.148361,1.937970,0.607143
2026-10-30,London,failed,12,1.471236,0.471236,1.575978,1.859938,1.471236,0.500000
2026-10-30,New_York,break,20,12.156570,11.156570,12.783838,1.880059,12.156570,0.750000
2026-10-30,New_York,fade,28,-10.922663,-11.922663,-11.350396,-1.696493,-11.458747,0.642857
2026-10-30,New_York,failed,6,5.886377,4.886377,5.490135,-1.334019,5.886377,0.500000
2026-10-30,Tokyo,break,23,-10.939736,-11.939736,-11.021987,5.787564,-11.112814,0.217391
2026-10-30,Tokyo,fade,28,10.381023,9.381023,10.605894,-5.190140,10.381023,0.857143
2026-10-30,Tokyo,failed,5,0.103932,-0.896068,-0.558393,4.061398,0.103932,0.400000
2026-11-02,London,break,24,-1.674470,-2.674470,-4.268807,4.031962,-1.674470,0.125000
2026-11-02,London,fade,28,1.585134,0.585134,3.988137,-3.685591,1.585134,0.928571
2026-11-02,London,failed,3,0.695524,-0.304476,1.958451,-1.615671,0.695524,1.000000
2026-11-02,New_York,break,16,-6.381246,-7.381246,-5.580233,0.492042,-6.381246,0.687500
2026-11-02,New_York,fade,28,7.259630,6.259630,6.551317,-0.045028,7.259630,0.250000
2026-11-02,New_York,failed,11,7.705171,6.705171,7.886139,-1.464447,7.705171,0.636364
2026-11-02,Tokyo,break,7,3.338910,2.338910,3.893629,2.943951,3.338910,0.285714
2026-11-02,Tokyo,fade,28,-1.169528,-2.169528,-1.358055,-0.783877,-1.169528,0.428571
2026-11-02,Tokyo,failed,11,-2.697053,-3.697053,-1.846364,-0.847772,-2.697053,0.636364
2026-11-03,London,break,21,-5.290969,-6.290969,-5.919837,0.198462,-5.073379,0.523810
2026-11-03,London,fade,28,4.389880,3.389880,4.855282,0.018237,4.389880,0.571429
2026-11-03,London,failed,7,0.886697,-0.113303,2.131202,-1.802327,0.886697,0.714286
2026-11-03,New_York,break,15,-4.116428,-5.116428,-3.506740,-3.421574,-4.116428,0.533333
2026-11-03,New_York,fade,28,2.524878,1.524878,1.764326,2.679410,2.524878,0.285714
2026-11-03,New_York,failed,13,3.933941,2.933941,3.087201,1.774956,3.933941,0.230769
2026-11-03,Tokyo,break,15,3.519779,2.519779,3.010494,1.954268,3.519779,0.333333
2026-11-03,Tokyo,fade,28,-2.051356,-3.051356,-1.885005,-1.360798,-2.051356,0.357143
2026-11-03,Tokyo,failed,11,-1.449642,-2.449642,-1.381810,0.557344,-1.449642,0.545455
2026-11-04,London,break,13,13.841079,12.841079,15.429013,6.770627,13.841079,0.538462
2026-11-04,London,fade,28,-13.054184,-14.054184,-14.052596,-5.810103,-12.747816,0.642857
2026-11-04,London,failed,12,6.153376,5.153376,6.353917,2.028578,6.153376,0.750000
2026-11-04,New_York,break,20,0.123402,-0.876598,0.758122,0.118449,0.123402,0.650000
2026-11-04,New_York,fade,28,2.250675,1.250675,1.296852,0.502609,2.250675,0.357143
2026-11-04,New_York,failed,7,3.949311,2.949311,1.975579,2.064124,3.949311,0.428571
2026-11-04,Tokyo,break,5,-10.825885,-11.825885,-11.190796,2.225423,-9.060688,0.600000
2026-11-04,Tokyo,fade,27,-1.591556,-2.591556,-0.664618,-5.366477,-3.473786,0.814815
2026-11-04,Tokyo,failed,22,-17.528123,-18.528123,-17.271586,-9.527602,-15.814002,0.863636
2026-11-05,London,break,6,-4.498637,-5.498637,-3.192860,-4.492057,-4.498637,0.833333
2026-11-05,London,fade,28,0.018815,-0.981185,-0.576591,2.970751,0.018815,0.250000
2026-11-05,London,failed,12,-4.536801,-5.536801,-5.471280,3.592853,-4.536801,0.083333
2026-11-05,New_York,break,15,-3.132489,-4.132489,-3.825298,1.230428,-1.593751,0.133333
2026-11-05,New_York,fade,28,6.804677,5.804677,6.892396,-0.350934,6.236510,0.500000
2026-11-05,New_York,failed,12,22.917485,21.917485,23.148449,-1.060006,22.341413,0.583333
2026-11-05,Tokyo,break,22,2.675234,1.675234,3.694928,0.579050,2.675234,0.590909
2026-11-05,Tokyo,fade,28,-2.308914,-3.308914,-3.174550,0.084101,-2.308914,0.285714
2026-11-05,Tokyo,failed,4,3.453843,2.453843,3.430771,3.257950,3.453843,0.250000
2026-11-06,London,break,19,2.151564,1.151564,1.365337,1.989477,2.151564,0.473684
2026-11-06,London,fade,28,-0.762074,-1.762074,-0.442912,0.275864,-0.762074,0.500000
2026-11-06,London,failed,7,2.717326,1.717326,2.860747,2.379056,2.717326,0.285714
2026-11-06,New_York,break,20,-1.084618,-2.084618,-2.665358,4.842565,-0.621337,0.350000
2026-11-06,New_York,fade,28,-5.096081,-6.096081,-4.270290,-2.285891,-4.039723,0.464286
2026-11-06,New_York,failed,7,-14.331431,-15.331431,-14.903548,3.627488,-12.172910,0.285714
2026-11-06,Tokyo,break,15,2.456490,1.456490,2.926991,-0.153990,2.456490,0.733333
2026-11-06,Tokyo,fade,28,-0.849688,-1.849688,-1.763161,0.331786,-0.849688,0.357143
2026-11-06,Tokyo,failed,10,1.470536,0.470536,-0.787278,0.343683,1.470536,0.100000
2026-11-09,London,break,20,4.705250,3.705250,3.898945,-0.433087,4.705250,0.450000
2026-11-09,London,fade,28,-1.140082,-2.140082,-0.595662,1.127346,-1.140082,0.500000
2026-11-09,London,failed,3,0.459761,-0.540239,0.444724,0.736141,0.459761,0.333333
2026-11-09,New_York,break,10,3.049583,2.049583,2.559605,-1.327139,3.049583,0.600000
2026-11-09,New_York,fade,28,4.824860,3.824860,5.284706,1.220230,5.131684,0.535714
2026-11-09,New_York,failed,14,-12.067328,-13.067328,-12.199206,-3.188536,-11.502252,0.714286
2026-11-09,Tokyo,break,22,0.869088,-0.130912,0.733199,-1.341557,0.869088,0.136364
2026-11-09,Tokyo,fade,28,-1.487213,-2.487213,-1.139569,0.098652,-1.487213,0.821429
2026-11-09,Tokyo,failed,5,-0.654937,-1.654937,-0.885108,1.034408,-0.654937,0.200000
2026-11-10,London,break,17,-1.862381,-2.862381,-0.700036,-0.525568,-1.862381,0.823529
2026-11-10,London,fade,28,1.752071,0.752071,0.731649,0.329128,1.752071,0.464286
2026-11-10,London,failed,7,5.609676,4.609676,3.967562,2.967165,5.609676,0.285714
2026-11-10,New_York,break,23,-3.632110,-4.632110,-2.479105,-0.566957,-3.524497,0.739130
2026-11-10,New_York,fade,28,2.838515,1.838515,1.989879,-0.252056,2.838515,0.607143
2026-11-10,New_York,failed,5,-4.634630,-5.634630,-4.095776,-6.252525,-4.634630,0.600000
2026-11-10,Tokyo,break,18,-5.868806,-6.868806,-3.788321,-6.440648,-5.868806,0.944444
2026-11-10,Tokyo,fade,28,3.702585,2.702585,2.407176,5.033604,3.702585,0.250000
2026-11-10,Tokyo,failed,9,1.176345,0.176345,1.264293,2.236684,1.176345,0.444444
2026-11-11,London,break,4,4.425864,3.425864,4.505970,3.676897,4.425864,0.250000
2026-11-11,London,fade,28,-0.635091,-1.635091,-0.612031,-0.739903,-0.635091,0.500000
2026-11-11,London,failed,15,7.098177,6.098177,7.364292,3.449548,7.098177,0.266667
2026-11-11,New_York,break,21,6.545424,5.545424,6.253180,1.721118,6.545424,0.571429
2026-11-11,New_York,fade,28,-5.325373,-6.325373,-5.010180,-1.406200,-5.325373,0.500000
2026-11-11,New_York,failed,7,-2.613845,-3.613845,-2.651073,1.070840,-2.613845,0.142857
2026-11-11,Tokyo,break,16,6.471110,5.471110,6.612330,4.111379,6.471110,0.375000
2026-11-11,Tokyo,fade,28,-5.138102,-6.138102,-5.389364,-3.360205,-5.138102,0.642857
2026-11-11,Tokyo,failed,7,-1.325966,-2.325966,-1.596056,-3.050470,-1.325966,0.714286
2026-11-12,London,break,9,-0.406292,-1.406292,0.367271,-0.670642,-0.406292,0.666667
2026-11-12,London,fade,28,-0.044829,-1.044829,-0.609439,0.818420,-0.044829,0.357143
2026-11-12,London,failed,15,0.025930,-0.974070,-0.613042,0.899886,0.025930,0.333333
2026-11-12,New_York,break,11,-3.835062,-4.835062,-3.985447,-1.217442,-3.835062,0.545455
2026-11-12,New_York,fade,28,2.226896,1.226896,2.472968,2.498081,2.226896,0.464286
2026-11-12,New_York,failed,11,5.193251,4.193251,5.252604,6.231582,5.193251,0.363636
2026-11-12,Tokyo,break,5,-3.415071,-4.415071,-3.090675,-0.292162,-3.415071,0.400000
2026-11-12,Tokyo,fade,28,4.414299,3.414299,4.793481,2.366410,4.414299,0.678571
2026-11-12,Tokyo,failed,11,8.220346,7.220346,8.507957,8.170290,8.220346,0.545455
2026-11-13,London,break,10,2.792924,1.792924,2.375056,-0.316567,2.792924,0.400000
2026-11-13,London,fade,28,0.817877,-0.182123,0.897120,-0.128435,0.817877,0.607143
2026-11-13,London,failed,15,0.105042,-0.894958,0.169414,-0.515268,0.105042,0.466667
2026-11-13,New_York,break,16,-1.796315,-2.796315,-1.761145,0.527653,-1.796315,0.937500
2026-11-13,New_York,fade,28,0.403978,-0.596022,0.451662,-0.075638,0.403978,0.321429
2026-11-13,New_York,failed,12,-7.246175,-8.246175,-6.153936,-0.463648,-7.246175,0.416667
2026-11-13,Tokyo,break,19,-1.794786,-2.794786,-2.444924,-3.606067,-1.794786,0.368421
2026-11-13,Tokyo,fade,28,2.372904,1.372904,2.801980,3.153808,2.372904,0.535714
2026-11-13,Tokyo,failed,7,3.902243,2.902243,3.733106,2.122810,3.902243,0.428571
2026-11-16,London,break,17,-8.875111,-9.875111,-9.779509,-2.289631,-8.875111,0.352941
2026-11-16,London,fade,28,5.916699,4.916699,5.947515,1.441783,5.916699,0.535714
2026-11-16,London,failed,10,-1.895644,-2.895644,-2.194764,-0.210502,-1.895644,0.500000
2026-11-16,New_York,break,11,1.816162,0.816162,1.660964,-1.616366,1.816162,0.181818
2026-11-16,New_York,fade,28,-1.744526,-2.744526,-1.502140,0.438204,-1.744526,0.428571
2026-11-16,New_York,failed,12,-6.572458,-7.572458,-6.507018,-0.291140,-6.572458,0.583333
2026-11-16,Tokyo,break,4,-4.496851,-5.496851,-3.529551,-1.266243,-4.496851,1.000000
2026-11-16,Tokyo,fade,28,-0.298725,-1.298725,-1.046471,-1.379479,-0.298725,0.250000
2026-11-16,Tokyo,failed,16,0.446671,-0.553329,-0.067032,-1.061375,0.446671,0.250000
2026-11-17,London,break,9,4.162458,3.162458,2.189080,4.701534,4.162458,0.111111
2026-11-17,London,fade,28,-3.020206,-4.020206,-2.031626,-3.102932,-3.020206,0.785714
2026-11-17,London,failed,15,-0.553350,-1.553350,-1.702217,-0.906901,-0.553350,0.533333
2026-11-17,New_York,break,15,-4.563772,-5.563772,-3.901130,-3.181757,-4.563772,1.000000
2026-11-17,New_York,fade,28,2.941294,1.941294,3.032806,2.427503,2.941294,0.464286
2026-11-17,New_York,failed,13,6.028294,5.028294,7.139623,2.648206,6.028294,0.615385
2026-11-17,Tokyo,break,13,1.996224,0.996224,0.761558,1.269519,1.996224,0.076923
2026-11-17,Tokyo,fade,28,0.368002,-0.631998,0.488154,0.845779,0.368002,0.464286
2026-11-17,Tokyo,failed,9,-1.350001,-2.350001,-0.323248,-3.324208,-1.350001,0.888889
2026-11-18,London,break,14,-10.307135,-11.307135,-9.936392,-1.553471,-10.307135,0.357143
2026-11-18,London,fade,28,9.411427,8.411427,9.053349,1.641849,9.411427,0.464286
2026-11-18,London,failed,9,8.424599,7.424599,7.925305,1.893936,8.424599,0.444444
2026-11-18,New_York,break,10,3.171228,2.171228,3.042951,-2.648289,3.171228,0.400000
2026-11-18,New_York,fade,28,-0.999519,-1.999519,-1.106181,3.139757,-0.999519,0.321429
2026-11-18,New_York,failed,18,0.477338,-0.522662,0.155037,2.172932,0.477338,0.222222
2026-11-18,Tokyo,break,9,-12.327138,-13.327138,-15.033680,-0.104858,-12.051187,0.000000
2026-11-18,Tokyo,fade,28,-0.845498,-1.845498,-0.494086,0.290072,-0.681667,0.535714
2026-11-18,Tokyo,failed,17,-4.333391,-5.333391,-5.120341,1.122355,-4.333391,0.176471
2026-11-19,London,break,15,6.850828,5.850828,5.751861,3.499494,6.850828,0.066667
2026-11-19,London,fade,28,-5.412841,-6.412841,-5.164228,-1.802001,-5.412841,0.642857
2026-11-19,London,failed,6,-2.980601,-3.980601,-3.633139,0.303531,-2.980601,0.333333
2026-11-19,New_York,break,16,-2.612953,-3.612953,-2.146550,-4.634740,-2.612953,0.625000
2026-11-19,New_York,fade,28,-1.766959,-2.766959,-1.885172,3.899527,-1.766959,0.464286
2026-11-19,New_York,failed,8,5.365822,4.365822,4.889502,0.648299,5.365822,0.625000
2026-11-19,Tokyo,break,24,-0.837086,-1.837086,-0.174926,-2.943257,-0.837086,0.750000
2026-11-19,Tokyo,fade,28,0.835534,-0.164466,0.287744,2.506932,0.544208,0.535714
2026-11-19,Tokyo,failed,4,-1.757928,-2.757928,-0.833303,-0.021131,-1.757928,0.750000
2026-11-20,London,break,17,2.643734,1.643734,2.503652,-0.742907,2.643734,0.470588
2026-11-20,London,fade,28,-7.334011,-8.334011,-7.035001,-1.284536,-6.852817,0.678571
2026-11-20,London,failed,8,-1.082974,-2.082974,-0.911862,0.200634,-1.082974,0.500000
2026-11-20,New_York,break,10,1.150995,0.150995,0.912753,0.446896,1.150995,0.400000
2026-11-20,New_York,fade,28,0.923977,-0.076023,1.114636,1.849994,0.923977,0.464286
2026-11-20,New_York,failed,11,2.169600,1.169600,2.817728,-0.399375,2.169600,0.727273
2026-11-20,Tokyo,break,20,-0.604202,-1.604202,-0.689412,-1.143464,-0.604202,0.400000
2026-11-20,Tokyo,fade,28,1.365774,0.365774,1.439612,1.576258,1.365774,0.571429
2026-11-20,Tokyo,failed,6,-1.699632,-2.699632,-1.772408,6.719298,-1.699632,0.166667
2026-11-23,London,break,19,-5.557620,-6.557620,-6.414539,-0.554307,-5.557620,0.315789
2026-11-23,London,fade,28,4.046969,3.046969,4.586499,0.135580,4.046969,0.500000
2026-11-23,London,failed,8,8.194083,7.194083,8.075082,4.441687,8.194083,0.125000
2026-11-23,New_York,break,26,4.713868,3.713868,3.575455,2.705908,4.713868,0.384615
2026-11-23,New_York,fade,28,-4.620926,-5.620926,-3.704550,-2.680717,-7.463216,0.892857
2026-11-23,New_York,failed,2,3.412684,2.412684,5.382793,2.353226,3.412684,0.500000
2026-11-23,Tokyo,break,13,-3.398782,-4.398782,-2.491827,-0.140239,-3.398782,0.615385
2026-11-23,Tokyo,fade,28,1.015153,0.015153,-0.041238,0.699065,1.015153,0.464286
2026-11-23,Tokyo,failed,10,0.542448,-0.457552,2.902374,-1.860664,0.542448,0.800000
2026-11-24,London,break,13,10.238398,9.238398,10.135631,0.018803,10.238398,0.461538
2026-11-24,London,fade,28,-8.146239,-9.146239,-8.073817,0.031102,-8.222795,0.428571
2026-11-24,London,failed,8,-2.815525,-3.815525,-2.581197,-1.386290,-2.815525,0.500000
2026-11-24,New_York,break,1,-3.643379,-4.643379,-1.792158,3.583651,-3.643379,1.000000
2026-11-24,New_York,fade,28,3.443397,2.443397,2.058979,0.856393,3.593286,0.535714
2026-11-24,New_York,failed,9,-6.990807,-7.990807,-7.216706,-1.870218,-6.900167,0.555556
2026-11-24,Tokyo,break,18,-3.962590,-4.962590,-4.570064,1.246230,-3.962590,0.444444
2026-11-24,Tokyo,fade,28,1.346271,0.346271,1.315254,-1.052948,1.346271,0.357143
2026-11-24,Tokyo,failed,9,2.576583,1.576583,2.551987,0.332013,2.576583,0.555556
2026-11-25,London,break,13,-9.346560,-10.346560,-8.576207,-2.558751,-9.346560,1.000000
2026-11-25,London,fade,28,5.547078,4.547078,5.312635,1.324071,5.547078,0.392857
2026-11-25,London,failed,13,2.657910,1.657910,3.021195,0.247279,2.657910,0.846154
2026-11-25,New_York,break,10,3.221462,2.221462,2.354221,-0.044330,3.221462,0.400000
2026-11-25,New_York,fade,28,-1.887724,-2.887724,-1.556393,-0.979183,-2.752115,0.714286
2026-11-25,New_York,failed,11,3.270082,2.270082,3.493350,-4.791538,3.270082,0.636364
2026-11-25,Tokyo,break,17,-14.240987,-15.240987,-13.835058,-6.480839,-13.264928,0.823529
2026-11-25,Tokyo,fade,28,9.070559,8.070559,8.743759,4.163101,9.070559,0.142857
2026-11-25,Tokyo,failed,11,0.333599,-0.666401,-0.259633,1.570574,0.333599,0.090909
2026-11-26,London,break,18,-5.224126,-6.224126,-4.644963,-5.668012,-5.224126,0.777778
2026-11-26,London,fade,28,3.522667,2.522667,3.037289,4.045580,3.522667,0.214286
2026-11-26,London,failed,8,0.981633,-0.018367,0.648228,1.251524,0.981633,0.375000
2026-11-26,New_York,break,22,-1.862388,-2.862388,-2.180873,-0.983822,-1.862388,0.090909
2026-11-26,New_York,fade,28,1.429287,0.429287,1.688309,1.563553,1.429287,0.642857
2026-11-26,New_York,failed,6,-1.815114,-2.815114,-2.089809,1.449192,-1.815114,0.333333
2026-11-26,Tokyo,break,21,-3.135020,-4.135020,-3.512163,0.754662,-3.135020,0.857143
2026-11-26,Tokyo,fade,27,2.987403,1.987403,3.375785,-0.285567,2.987403,0.518519
2026-11-26,Tokyo,failed,5,0.101480,-0.898520,0.380753,1.320976,0.101480,0.600000
2026-11-27,London,break,18,-4.228985,-5.228985,-3.735784,0.900801,-4.228985,0.555556
2026-11-27,London,fade,28,2.612614,1.612614,2.312604,-1.108014,2.612614,0.357143
2026-11-27,London,failed,3,-0.287557,-1.287557,-0.021990,-1.036142,-0.287557,0.666667
2026-11-27,New_York,break,11,4.274408,3.274408,4.560904,-0.859442,4.274408,0.636364
2026-11-27,New_York,fade,28,-8.261231,-9.261231,-8.552386,-2.074533,-8.249469,0.571429
2026-11-27,New_York,failed,12,-11.108005,-12.108005,-11.723164,-2.445723,-11.080561,0.416667
2026-11-27,Tokyo,break,8,-4.729672,-5.729672,-5.095367,-0.596486,-4.729672,0.125000
2026-11-27,Tokyo,fade,28,12.543059,11.543059,13.967838,5.056513,12.718506,0.571429
2026-11-27,Tokyo,failed,9,0.571536,-0.428464,1.063040,1.105913,3.963958,0.333333
2026-11-30,London,break,14,1.504284,0.504284,1.457898,3.461878,1.504284,0.714286
2026-11-30,London,fade,28,0.133825,-0.866175,-0.084155,-3.180381,0.133825,0.714286
2026-11-30,London,failed,9,2.856190,1.856190,2.712422,-4.990665,2.856190,0.777778
2026-11-30,New_York,break,18,8.679366,7.679366,8.553728,1.963321,8.679366,0.500000
2026-11-30,New_York,fade,28,-6.763845,-7.763845,-6.525744,-1.827734,-7.660741,0.642857
2026-11-30,New_York,failed,10,3.079297,2.079297,3.930000,2.190951,3.079297,0.600000
2026-11-30,Tokyo,break,20,4.563940,3.563940,3.808176,1.637212,4.563940,0.100000
2026-11-30,Tokyo,fade,28,-4.891558,-5.891558,-4.252326,-3.187147,-5.509008,0.642857
2026-11-30,Tokyo,failed,8,-6.045988,-7.045988,-5.520374,-7.422078,-8.207066,0.625000
2026-12-01,London,break,12,-6.079432,-7.079432,-6.565010,-1.103580,-6.079432,0.416667
2026-12-01,London,fade,28,1.568892,0.568892,1.783305,1.208763,1.568892,0.500000
2026-12-01,London,failed,13,-0.920777,-1.920777,-1.169688,-0.600057,-0.920777,0.307692
2026-12-01,New_York,break,18,9.981462,8.981462,10.193448,0.742314,9.981462,0.388889
2026-12-01,New_York,fade,28,-6.020053,-7.020053,-6.545600,-0.420342,-5.673166,0.464286
2026-12-01,New_York,failed,9,-10.696545,-11.696545,-11.553399,-3.058562,-10.979479,0.333333
2026-12-01,Tokyo,break,16,-3.592269,-4.592269,-3.549527,-0.778470,-3.592269,0.500000
2026-12-01,Tokyo,fade,28,4.101608,3.101608,3.982025,1.212122,4.101608,0.250000
2026-12-01,Tokyo,failed,12,7.907090,6.907090,7.666211,1.898761,7.907090,0.166667
2026-12-02,London,break,7,8.896805,7.896805,7.364170,1.450892,8.896805,0.000000
2026-12-02,London,fade,28,-5.006456,-6.006456,-4.216023,-0.931373,-5.006456,0.535714
2026-12-02,London,failed,10,-4.106852,-5.106852,-4.627712,-0.888724,-4.106852,0.200000
2026-12-02,New_York,break,19,1.578567,0.578567,2.499904,0.519220,1.578567,0.789474
2026-12-02,New_York,fade,28,0.962075,-0.037925,0.370968,0.083942,0.879163,0.607143
2026-12-02,New_York,failed,3,-19.122772,-20.122772,-18.922061,-3.686412,-16.064163,1.000000
2026-12-02,Tokyo,break,17,4.294408,3.294408,3.812677,0.060627,4.294408,0.411765
2026-12-02,Tokyo,fade,28,-1.928900,-2.928900,-1.743351,0.526454,-1.928900,0.535714
2026-12-02,Tokyo,failed,10,-0.155883,-1.155883,-0.260778,-0.090664,-0.155883,0.200000
2026-12-03,London,break,22,9.927775,8.927775,10.303754,-1.583507,9.927775,0.772727
2026-12-03,London,fade,28,-6.114356,-7.114356,-6.399673,0.231853,-6.038753,0.464286
2026-12-03,London,failed,2,-1.955866,-2.955866,-2.141189,-1.387822,-1.955866,0.500000
2026-12-03,New_York,break,15,3.389827,2.389827,3.566341,1.601973,3.389827,0.400000
2026-12-03,New_York,fade,28,-0.143915,-1.143915,-0.193077,-1.286598,-0.143915,0.607143
2026-12-03,New_York,failed,5,-0.705556,-1.705556,-0.461473,-1.462804,-0.705556,0.800000
2026-12-03,Tokyo,break,20,0.639619,-0.360381,0.141068,0.863086,0.639619,0.350000
2026-12-03,Tokyo,fade,28,-1.870183,-2.870183,-1.412237,-1.353691,-1.870183,0.500000
2026-12-03,Tokyo,failed,7,-2.389571,-3.389571,-2.442420,-0.714320,-2.389571,0.428571
2026-12-04,London,break,18,-6.265367,-7.265367,-5.096809,-4.036480,-5.867609,0.500000
2026-12-04,London,fade,28,5.553967,4.553967,4.643876,2.959947,5.455062,0.464286
2026-12-04,London,failed,9,13.835562,12.835562,13.730335,2.524103,13.835562,0.333333
2026-12-04,New_York,break,20,-2.177439,-3.177439,-2.618901,-1.154484,-2.177439,0.700000
2026-12-04,New_York,fade,28,1.017241,0.017241,1.388247,1.163704,1.017241,0.392857
2026-12-04,New_York,failed,8,-0.145657,-1.145657,0.857741,-0.838642,-0.145657,0.750000
2026-12-04,Tokyo,break,12,-7.487292,-8.487292,-7.055013,-1.251738,-7.487292,0.500000
2026-12-04,Tokyo,fade,28,8.331180,7.331180,8.032296,1.884644,8.331180,0.428571
2026-12-04,Tokyo,failed,11,4.755850,3.755850,4.849901,0.977320,4.755850,0.636364
2026-12-07,London,break,9,3.906745,2.906745,3.347329,2.747137,3.906745,0.111111
2026-12-07,London,fade,28,0.810766,-0.189234,1.301195,0.041878,0.810766,0.642857
2026-12-07,London,failed,14,2.301735,1.301735,2.698020,0.984372,2.301735,0.571429
2026-12-07,New_York,break,11,-12.926530,-13.926530,-13.307541,-2.969102,-14.430985,0.636364
2026-12-07,New_York,fade,27,6.514428,5.514428,6.723262,1.813091,6.514428,0.296296
2026-12-07,New_York,failed,15,0.952403,-0.047597,0.987054,1.273479,0.952403,0.200000
2026-12-07,Tokyo,break,18,-3.004580,-4.004580,-2.874120,3.366230,-3.004580,0.611111
2026-12-07,Tokyo,fade,28,3.158527,2.158527,3.994635,-2.777420,3.158527,0.821429
2026-12-07,Tokyo,failed,8,1.189255,0.189255,0.857528,-2.162136,1.189255,0.500000
2026-12-08,London,break,15,5.165849,4.165849,4.424222,2.302532,5.165849,0.066667
2026-12-08,London,fade,28,-1.478957,-2.478957,-1.566920,-1.410725,-1.478957,0.750000
2026-12-08,London,failed,8,1.678249,0.678249,0.846567,-0.462541,1.678249,0.625000
2026-12-08,New_York,break,17,-1.276851,-2.276851,-1.759702,3.963554,-1.276851,0.176471
2026-12-08,New_York,fade,27,0.950527,-0.049473,1.206861,-2.574245,0.950527,0.592593
2026-12-08,New_York,failed,9,-1.417693,-2.417693,-0.964899,-2.133146,-1.417693,0.666667
2026-12-08,Tokyo,break,24,-5.162537,-6.162537,-6.911159,-3.068409,-5.162537,0.458333
2026-12-08,Tokyo,fade,28,4.450318,3.450318,5.638452,3.794700,4.450318,0.535714
2026-12-08,Tokyo,failed,4,-3.366928,-4.366928,-3.270430,-2.750636,-3.366928,0.500000
2026-12-09,London,break,15,0.334400,-0.665600,1.016121,-1.221754,0.334400,0.666667
2026-12-09,London,fade,28,-0.090107,-1.090107,-0.339353,1.180921,-0.090107,0.357143
2026-12-09,London,failed,8,-0.604166,-1.604166,-2.045997,-1.063164,-0.604166,0.125000
2026-12-09,New_York,break,14,-1.076868,-2.076868,-1.561631,-0.671208,-0.893977,0.357143
2026-12-09,New_York,fade,28,1.862262,0.862262,2.207688,0.919531,2.103738,0.392857
2026-12-09,New_York,failed,12,3.039620,2.039620,3.278302,-0.381050,3.826266,0.500000
2026-12-09,Tokyo,break,22,17.517143,16.517143,9.072129,8.141789,17.517143,0.181818
2026-12-09,Tokyo,fade,27,-13.406693,-14.406693,-6.554903,-6.445653,-11.898013,0.814815
2026-12-09,Tokyo,failed,5,1.033434,0.033434,0.629848,-2.257831,1.033434,0.400000
2026-12-10,London,break,20,7.498259,6.498259,6.870671,-0.971766,7.498259,0.550000
2026-12-10,London,fade,28,-4.191757,-5.191757,-3.891059,1.450704,-4.201209,0.678571
2026-12-10,London,failed,4,7.847583,6.847583,6.448956,0.411238,7.847583,0.250000
2026-12-10,New_York,break,20,15.394112,14.394112,12.340239,5.977574,15.394112,0.150000
2026-12-10,New_York,fade,28,-10.880276,-11.880276,-8.799857,-3.804207,-9.858629,0.714286
2026-12-10,New_York,failed,8,-6.127745,-7.127745,-4.813171,-1.928020,-6.127745,0.875000
2026-12-10,Tokyo,break,11,7.336327,6.336327,6.381503,9.018185,7.336327,0.181818
2026-12-10,Tokyo,fade,28,-5.883043,-6.883043,-5.005418,-6.525034,-9.622611,0.821429
2026-12-10,Tokyo,failed,17,-3.881421,-4.881421,-3.101945,-3.809209,-7.787499,0.705882
2026-12-11,London,break,18,4.045744,3.045744,3.893094,-3.056104,4.045744,0.500000
2026-12-11,London,fade,28,-3.917848,-4.917848,-4.003808,2.974301,-3.917848,0.607143
2026-12-11,London,failed,5,-6.635253,-7.635253,-6.121081,0.766554,-6.635253,0.600000
2026-12-11,New_York,break,13,17.670704,16.670704,17.586037,0.902443,17.670704,0.538462
2026-12-11,New_York,fade,28,-6.962011,-7.962011,-6.403884,-1.380118,-6.490627,0.750000
2026-12-11,New_York,failed,9,6.624896,5.624896,7.663189,-2.312221,6.624896,0.888889
2026-12-11,Tokyo,break,21,-1.698694,-2.698694,-0.677759,-1.861843,-1.698694,0.666667
2026-12-11,Tokyo,fade,28,1.055186,0.055186,-0.078226,1.624639,1.055186,0.500000
2026-12-11,Tokyo,failed,7,-6.825057,-7.825057,-7.111008,-1.644877,-6.825057,0.714286
2026-12-14,London,break,15,-1.736813,-2.736813,-1.025263,-0.748933,-1.736813,0.600000
2026-12-14,London,fade,28,0.661996,-0.338004,0.223298,-0.203951,0.661996,0.392857
2026-12-14,London,failed,7,-4.010041,-5.010041,-4.308147,-1.401632,-4.010041,0.571429
2026-12-14,New_York,break,17,-4.121728,-5.121728,-4.131999,-0.320790,-4.121728,0.647059
2026-12-14,New_York,fade,28,-0.807726,-1.807726,-0.755884,0.536569,-0.428494,0.464286
2026-12-14,New_York,failed,11,-8.727098,-9.727098,-7.389075,2.199250,-7.761779,0.636364
2026-12-14,Tokyo,break,17,-1.301668,-2.301668,-2.448898,-0.651465,-1.315631,0.352941
2026-12-14,Tokyo,fade,28,0.277965,-0.722035,0.880986,0.523137,0.277965,0.535714
2026-12-14,Tokyo,failed,8,-2.417055,-3.417055,-3.579201,0.434279,-2.417055,0.375000
2026-12-15,London,break,12,-1.458745,-2.458745,-1.068992,-0.454169,-1.458745,0.500000
2026-12-15,London,fade,28,2.172884,1.172884,1.795088,0.366180,2.172884,0.357143
2026-12-15,London,failed,9,-4.035137,-5.035137,-4.589509,1.741462,-4.035137,0.111111
2026-12-15,New_York,break,20,-2.420964,-3.420964,-1.905394,-2.600952,-2.598639,0.600000
2026-12-15,New_York,fade,28,0.044085,-0.955915,-0.309469,0.974020,0.044085,0.607143
2026-12-15,New_York,failed,8,-1.873927,-2.873927,-2.430319,-1.661357,-1.873927,0.625000
2026-12-15,Tokyo,break,19,-2.340649,-3.340649,-2.330473,-0.699139,-2.340649,0.473684
2026-12-15,Tokyo,fade,28,2.168771,1.168771,2.286237,0.507874,2.168771,0.678571
2026-12-15,Tokyo,failed,9,0.946568,-0.053432,1.420212,0.336499,0.946568,0.777778
2026-12-16,London,break,16,-3.395547,-4.395547,-3.599573,2.721044,-3.395547,0.187500
2026-12-16,London,fade,28,2.532594,1.532594,2.449198,-2.353809,2.532594,0.821429
2026-12-16,London,failed,7,-6.290330,-7.290330,-5.298349,-1.705226,-6.290330,0.571429
2026-12-16,New_York,break,11,-2.432625,-3.432625,-2.296228,-1.653259,-2.432625,0.363636
2026-12-16,New_York,fade,28,1.829022,0.829022,1.684871,0.194454,1.829022,0.321429
2026-12-16,New_York,failed,13,-0.242040,-1.242040,-0.343289,0.302752,-0.242040,0.615385
2026-12-16,Tokyo,break,21,-5.627182,-6.627182,-6.143108,-2.305895,-5.627182,0.238095
2026-12-16,Tokyo,fade,28,3.553553,2.553553,3.849399,1.282911,3.553553,0.464286
2026-12-16,Tokyo,failed,7,5.380544,4.380544,5.751964,1.025981,5.380544,0.428571
2026-12-17,London,break,23,5.372695,4.372695,4.980689,-2.341050,5.372695,0.782609
2026-12-17,London,fade,28,-4.605711,-5.605711,-4.156700,1.960715,-4.605711,0.357143
2026-12-17,London,failed,5,4.027812,3.027812,2.950934,-0.441261,4.027812,0.400000
2026-12-17,New_York,break,16,6.850971,5.850971,5.550017,2.956099,6.850971,0.125000
2026-12-17,New_York,fade,28,-1.999083,-2.999083,-0.675445,-2.263004,-1.999083,0.857143
2026-12-17,New_York,failed,7,-1.098246,-2.098246,-0.983562,-2.422403,-1.098246,0.571429
2026-12-17,Tokyo,break,18,0.873500,-0.126500,0.461924,-3.349605,0.873500,0.277778
2026-12-17,Tokyo,fade,27,-0.227632,-1.227632,0.199553,2.111044,-0.227632,0.481481
2026-12-17,Tokyo,failed,10,1.354906,0.354906,0.388206,1.421723,1.354906,0.000000
2026-12-18,London,break,14,-2.003081,-3.003081,-1.866282,-0.241732,-2.003081,0.642857
2026-12-18,London,fade,28,2.057529,1.057529,2.125118,0.978765,2.057529,0.464286
2026-12-18,London,failed,11,-4.615596,-5.615596,-5.079101,-0.085748,-4.615596,0.363636
2026-12-18,New_York,break,20,-2.337671,-3.337671,-2.439840,-0.817560,-2.337671,0.850000
2026-12-18,New_York,fade,28,3.815753,2.815753,4.135787,1.670555,3.815753,0.321429
2026-12-18,New_York,failed,7,-8.064571,-9.064571,-8.365632,-0.066282,-8.064571,0.142857
2026-12-18,Tokyo,break,19,5.132392,4.132392,5.599959,-0.319498,5.132392,0.736842
2026-12-18,Tokyo,fade,28,-4.793867,-5.793867,-5.160353,-0.123489,-4.793867,0.285714
2026-12-18,Tokyo,failed,6,-4.344102,-5.344102,-4.522871,0.947876,-4.344102,0.333333
```

</details>

### Pair statistics

<details>
<summary>28 rows · pairs.csv</summary>

```csv
pair,hourly_bars,mean_abs_hourly_bp,abs_00_07_utc,abs_07_12_utc,abs_12_16_utc,abs_16_21_utc,abs_21_24_utc,follow4_early_bp,follow4_later_bp,follow24_early_bp,follow24_later_bp,signals,gross15m_bp,gross1h_bp,gross4h_bp,back_across_fraction_4h
AUDCAD,35603,6.3865,6.2940,6.3319,9.6040,5.2692,3.7003,0.1822,-0.2837,-0.3900,-0.1142,839,-0.1338,-0.1171,-0.6196,0.4827
AUDCHF,35653,7.9805,7.7419,9.1346,10.7345,6.3429,5.0495,-0.0886,-0.1332,0.2446,-0.9582,879,0.0152,0.0344,-0.2862,0.4505
AUDJPY,35646,9.3616,10.1532,9.5368,12.2498,7.5047,5.6943,0.6609,-0.6518,0.5144,-0.3515,907,-0.2160,-0.1997,0.2152,0.4531
AUDNZD,35709,4.5301,5.1541,4.5916,5.1775,3.3282,3.9541,-0.1368,-0.1450,0.3780,0.1376,850,-0.1360,-0.2504,-1.0121,0.4988
AUDUSD,35705,8.9120,8.8052,9.0068,13.3105,7.6117,4.3914,0.4589,-0.1926,-0.3816,-0.9101,897,-0.3782,-0.3546,-0.2868,0.4604
CADCHF,35652,6.5137,4.3390,7.9098,10.5823,6.0775,4.0821,-0.2128,-0.2258,-0.0028,-0.8885,800,0.0423,0.0531,-0.6286,0.4850
CADJPY,35601,8.1190,7.5270,8.3526,12.1343,7.0573,4.8598,0.1801,0.3554,0.4900,-0.4828,828,0.0123,-0.1654,-0.3083,0.4771
CHFJPY,35647,6.8734,6.2187,8.5228,9.3852,5.2905,4.4061,-0.1193,0.1642,-0.1341,0.2867,869,0.0415,0.0021,-1.1755,0.4971
EURAUD,35558,6.8516,6.9864,7.5410,9.7255,5.2006,3.5794,-0.0377,-0.1471,-0.1604,-0.0064,891,0.0029,-0.3221,-1.1740,0.4972
EURCAD,35599,5.4896,3.6324,6.5221,9.4380,5.2129,2.7686,0.0033,-0.1261,-0.2891,-0.4432,837,0.0776,-0.0623,0.6920,0.4432
EURCHF,35603,4.6205,3.1264,6.5843,7.0250,3.8543,2.4628,-0.3228,-0.6270,-0.0534,-0.3066,859,-0.0950,0.1180,-0.4057,0.4645
EURGBP,35656,4.6052,3.0386,6.7394,7.1086,3.7831,2.2590,-0.2673,-0.1200,-0.4349,-0.4878,771,-0.0353,-0.1108,-0.4704,0.4877
EURJPY,35652,7.1896,6.8438,8.8109,9.9635,5.3685,3.8868,-0.6382,0.4394,0.0549,0.0427,863,0.0730,0.1398,0.6921,0.4403
EURNZD,35609,6.9559,6.9240,7.8203,9.2451,5.3266,4.7585,-0.1031,0.0359,-0.2086,0.2522,907,-0.2398,-0.4422,-0.5970,0.4851
EURUSD,35722,6.1960,4.5709,7.4944,10.1890,5.6001,2.8297,-0.3009,-0.5633,-0.2042,0.2137,934,0.2298,0.1302,0.5863,0.4636
GBPAUD,35631,6.6437,6.6256,7.7546,9.1303,4.9621,3.6886,-0.5472,-0.0938,-0.0521,-0.2567,859,0.1338,-0.4316,-1.2921,0.4796
GBPCAD,35596,5.7212,3.6799,7.2409,9.6141,5.2538,2.9192,-0.7135,0.1764,-0.0244,-0.3133,879,0.0049,-0.2418,-0.2100,0.4516
GBPCHF,35473,6.0503,4.0902,8.8428,9.0407,5.0173,2.9669,-0.1648,-0.1940,-0.0025,-0.6395,822,-0.3239,-0.4276,-1.0636,0.4854
GBPJPY,35692,7.8776,7.1589,9.7600,10.9116,6.2027,4.4407,0.2591,0.4667,0.9926,-0.9854,879,-0.1458,-0.3904,-0.9497,0.4892
GBPNZD,35639,6.7764,6.6142,7.8959,8.8777,5.1618,4.6787,-0.2410,0.3538,-0.0099,-0.3300,888,-0.0794,-0.2195,-0.6646,0.4977
GBPUSD,35713,6.9470,5.0574,8.7502,11.1900,6.1200,3.3566,-0.2900,0.0091,-0.4377,0.3117,931,0.0676,-0.4382,-0.1434,0.4705
NZDCAD,35595,6.8409,6.5438,6.9729,9.9704,5.6819,4.5719,0.3023,0.4067,0.0464,-0.2693,868,-0.1672,-0.3156,-0.2790,0.4689
NZDCHF,35680,7.8989,7.5388,9.0753,10.1302,6.3247,6.0040,0.1821,0.1595,0.0639,-1.1382,839,0.0419,0.1759,-0.2503,0.4779
NZDJPY,35683,9.2296,9.8378,9.5441,11.5658,7.4623,6.5320,0.2764,0.4988,0.7952,-0.0203,870,-0.0564,-0.1368,1.0813,0.4345
NZDUSD,35672,9.1452,8.8144,9.4340,13.3484,7.7669,5.3426,-0.3451,0.2685,-0.0636,-0.3768,866,-0.1477,-0.2379,0.3105,0.4677
USDCAD,35650,5.4096,3.9970,5.4641,9.2420,5.6496,2.5690,-0.1370,-0.2773,-0.5687,0.2406,845,0.1570,0.1620,0.4159,0.4473
USDCHF,35659,6.7230,4.7522,8.2930,11.1095,5.9839,3.4299,0.0764,-0.1995,-0.0994,-0.2006,912,0.0085,-0.3423,-0.1967,0.4671
USDJPY,35774,7.3560,7.2577,7.6184,10.9085,5.6998,4.5670,0.1222,0.5957,0.4177,0.3004,847,-0.0938,-0.4421,-0.1214,0.4746
```

</details>

### Hourly correlations

<details>
<summary>28 rows · correlations.csv</summary>

```csv
,AUDCAD,AUDCHF,AUDJPY,AUDNZD,AUDUSD,CADCHF,CADJPY,CHFJPY,EURAUD,EURCAD,EURCHF,EURGBP,EURJPY,EURNZD,EURUSD,GBPAUD,GBPCAD,GBPCHF,GBPJPY,GBPNZD,GBPUSD,NZDCAD,NZDCHF,NZDJPY,NZDUSD,USDCAD,USDCHF,USDJPY
AUDCAD,1.0000,0.5919,0.4946,0.2725,0.7908,-0.2370,-0.1745,0.0122,-0.6293,0.3473,0.0784,-0.1120,0.0619,-0.4542,0.4188,-0.5625,0.4100,0.1471,0.1233,-0.3795,0.4348,0.7568,0.4516,0.3830,0.6483,-0.1533,-0.3467,-0.2823
AUDCHF,0.5919,1.0000,0.6899,0.3452,0.6652,0.6349,0.3446,-0.1711,-0.7809,-0.2861,0.5106,-0.2443,0.1712,-0.5609,0.0946,-0.6186,-0.0689,0.5776,0.3017,-0.3890,0.2384,0.3274,0.8264,0.5500,0.4893,-0.4062,0.2716,0.0815
AUDJPY,0.4946,0.6899,1.0000,0.3250,0.6193,0.3592,0.7660,0.5898,-0.6108,-0.1891,0.2642,-0.1377,0.7101,-0.4036,0.2076,-0.5233,-0.0650,0.3076,0.7339,-0.3081,0.2689,0.2503,0.5246,0.8832,0.4537,-0.4424,-0.0133,0.4951
AUDNZD,0.2725,0.3452,0.3250,1.0000,0.2306,0.1536,0.1654,0.0561,-0.3477,-0.1166,0.0727,-0.0190,0.0985,0.2933,-0.0471,-0.3419,-0.0951,0.0701,0.1016,0.3122,-0.0278,-0.4040,-0.2214,-0.1400,-0.2579,-0.0634,0.0960,0.1271
AUDUSD,0.7908,0.6652,0.6193,0.2306,1.0000,0.0472,0.1181,0.0993,-0.6872,0.0490,0.1177,-0.1569,0.1668,-0.5410,0.6395,-0.5865,0.1703,0.2116,0.2456,-0.4331,0.6552,0.5917,0.5512,0.5343,0.8755,-0.7216,-0.5325,-0.3637
CADCHF,-0.2370,0.6349,0.3592,0.1536,0.0472,1.0000,0.5837,-0.2185,-0.3413,-0.6776,0.5413,-0.1882,0.1479,-0.2435,-0.2848,-0.2090,-0.4759,0.5577,0.2470,-0.1081,-0.1260,-0.3276,0.5672,0.2991,-0.0282,-0.3444,0.6587,0.3684
CADJPY,-0.1745,0.3446,0.7660,0.1654,0.1181,0.5837,1.0000,0.6599,-0.2275,-0.4711,0.2416,-0.0727,0.7598,-0.1214,-0.0730,-0.1781,-0.3768,0.2406,0.7406,-0.0694,-0.0156,-0.2759,0.2608,0.7196,0.0356,-0.3895,0.2403,0.7693
CHFJPY,0.0122,-0.1711,0.5898,0.0561,0.0993,-0.2185,0.6599,1.0000,0.0417,0.0639,-0.2117,0.0876,0.7776,0.0781,0.1765,-0.0222,-0.0121,-0.2271,0.6628,0.0137,0.0978,-0.0250,-0.2084,0.5892,0.0713,-0.1487,-0.3225,0.5833
EURAUD,-0.6293,-0.7809,-0.6108,-0.3477,-0.6872,-0.3413,-0.2275,0.0417,1.0000,0.5040,0.1233,0.3918,0.1181,0.7782,0.0954,0.7297,0.1514,-0.2075,-0.1231,0.4995,-0.1698,-0.3619,-0.6048,-0.4679,-0.5098,0.3997,-0.0024,0.0336
EURCAD,0.3473,-0.2861,-0.1891,-0.1166,0.0490,-0.6776,-0.4711,0.0639,0.5040,1.0000,0.2362,0.3482,0.2106,0.4343,0.5810,0.2554,0.6395,-0.0871,-0.0131,0.1803,0.2781,0.4064,-0.2294,-0.1406,0.1068,0.3119,-0.3918,-0.2759
EURCHF,0.0784,0.5106,0.2642,0.0727,0.1177,0.5413,0.2416,-0.2117,0.1233,0.2362,1.0000,0.1465,0.4408,0.1731,0.2851,0.0177,0.0989,0.6425,0.3172,0.0662,0.1513,0.0252,0.4866,0.2398,0.0821,-0.1025,0.4298,0.1797
EURGBP,-0.1120,-0.2443,-0.1377,-0.0190,-0.1569,-0.1882,-0.0727,0.0876,0.3918,0.3482,0.1465,1.0000,0.1750,0.3848,0.1879,-0.3341,-0.4823,-0.6486,-0.4240,-0.3482,-0.4733,-0.0935,-0.2446,-0.1337,-0.1468,0.1269,-0.0762,0.0100
EURJPY,0.0619,0.1712,0.7101,0.0985,0.1668,0.1479,0.7598,0.7776,0.1181,0.2106,0.4408,0.1750,1.0000,0.1841,0.3457,-0.0098,0.0521,0.2019,0.8125,0.0560,0.1870,-0.0061,0.1209,0.6939,0.1184,-0.2015,-0.0206,0.6504
EURNZD,-0.4542,-0.5609,-0.4036,0.2933,-0.5410,-0.2435,-0.1214,0.0781,0.7782,0.4343,0.1731,0.3848,0.1841,1.0000,0.0660,0.5095,0.0907,-0.1638,-0.0586,0.7183,-0.1904,-0.6276,-0.7558,-0.5635,-0.6814,0.3615,0.0591,0.1154
EURUSD,0.4188,0.0946,0.2076,-0.0471,0.6395,-0.2848,-0.0730,0.1765,0.0954,0.5810,0.2851,0.1879,0.3457,0.0660,1.0000,-0.0428,0.3838,0.0753,0.2055,-0.0729,0.7139,0.4272,0.1254,0.2403,0.6560,-0.5628,-0.7178,-0.4527
GBPAUD,-0.5625,-0.6186,-0.5233,-0.3419,-0.5865,-0.2090,-0.1781,-0.0222,0.7297,0.2554,0.0177,-0.3341,-0.0098,0.5095,-0.0428,1.0000,0.5144,0.2722,0.1902,0.7715,0.1787,-0.3012,-0.4382,-0.3800,-0.4119,0.3129,0.0544,0.0270
GBPCAD,0.4100,-0.0689,-0.0650,-0.0951,0.1703,-0.4759,-0.3768,-0.0121,0.1514,0.6395,0.0989,-0.4823,0.0521,0.0907,0.3838,0.5144,1.0000,0.4503,0.3358,0.4566,0.6431,0.4527,-0.0150,-0.0224,0.2160,0.1877,-0.2992,-0.2619
GBPCHF,0.1471,0.5776,0.3076,0.0701,0.2116,0.5577,0.2406,-0.2271,-0.2075,-0.0871,0.6425,-0.6486,0.2019,-0.1638,0.0753,0.2722,0.4503,1.0000,0.5699,0.3202,0.4815,0.0923,0.5580,0.2851,0.1774,-0.1776,0.3812,0.1266
GBPJPY,0.1233,0.3017,0.7339,0.1016,0.2456,0.2470,0.7406,0.6628,-0.1231,-0.0131,0.3172,-0.4240,0.8125,-0.0586,0.2055,0.1902,0.3358,0.5699,1.0000,0.2582,0.4521,0.0509,0.2551,0.7160,0.1955,-0.2591,0.0256,0.5910
GBPNZD,-0.3795,-0.3890,-0.3081,0.3122,-0.4331,-0.1081,-0.0694,0.0137,0.4995,0.1803,0.0662,-0.3482,0.0560,0.7183,-0.0729,0.7715,0.4566,0.3202,0.2582,1.0000,0.1616,-0.5694,-0.5859,-0.4732,-0.5833,0.2726,0.1179,0.1100
GBPUSD,0.4348,0.2384,0.2689,-0.0278,0.6552,-0.1260,-0.0156,0.0978,-0.1698,0.2781,0.1513,-0.4733,0.1870,-0.1904,0.7139,0.1787,0.6431,0.4815,0.4521,0.1616,1.0000,0.4297,0.2637,0.2948,0.6632,-0.5696,-0.5744,-0.3665
NZDCAD,0.7568,0.3274,0.2503,-0.4040,0.5917,-0.3276,-0.2759,-0.0250,-0.3619,0.4064,0.0252,-0.0935,-0.0061,-0.6276,0.4272,-0.3012,0.4527,0.0923,0.0509,-0.5694,0.4297,1.0000,0.5763,0.4572,0.7876,-0.1022,-0.3933,-0.3516
NZDCHF,0.4516,0.8264,0.5246,-0.2214,0.5512,0.5672,0.2608,-0.2084,-0.6048,-0.2294,0.4866,-0.2446,0.1209,-0.7558,0.1254,-0.4382,-0.0150,0.5580,0.2551,-0.5859,0.2637,0.5763,1.0000,0.6569,0.6569,-0.3817,0.2263,0.0129
NZDJPY,0.3830,0.5500,0.8832,-0.1400,0.5343,0.2991,0.7196,0.5892,-0.4679,-0.1406,0.2398,-0.1337,0.6939,-0.5635,0.2403,-0.3800,-0.0224,0.2851,0.7160,-0.4732,0.2948,0.4572,0.6569,1.0000,0.5993,-0.4315,-0.0627,0.4532
NZDUSD,0.6483,0.4893,0.4537,-0.2579,0.8755,-0.0282,0.0356,0.0713,-0.5098,0.1068,0.0821,-0.1468,0.1184,-0.6814,0.6560,-0.4119,0.2160,0.1774,0.1955,-0.5833,0.6632,0.7876,0.6569,0.5993,1.0000,-0.6848,-0.5754,-0.4230
USDCAD,-0.1533,-0.4062,-0.4424,-0.0634,-0.7216,-0.3444,-0.3895,-0.1487,0.3997,0.3119,-0.1025,0.1269,-0.2015,0.3615,-0.5628,0.3129,0.1877,-0.1776,-0.2591,0.2726,-0.5696,-0.1022,-0.3817,-0.4315,-0.6848,1.0000,0.4710,0.2698
USDCHF,-0.3467,0.2716,-0.0133,0.0960,-0.5325,0.6587,0.2403,-0.3225,-0.0024,-0.3918,0.4298,-0.0762,-0.0206,0.0591,-0.7178,0.0544,-0.2992,0.3812,0.0256,0.1179,-0.5744,-0.3933,0.2263,-0.0627,-0.5754,0.4710,1.0000,0.5642
USDJPY,-0.2823,0.0815,0.4951,0.1271,-0.3637,0.3684,0.7693,0.5833,0.0336,-0.2759,0.1797,0.0100,0.6504,0.1154,-0.4527,0.0270,-0.2619,0.1266,0.5910,0.1100,-0.3665,-0.3516,0.0129,0.4532,-0.4230,0.2698,0.5642,1.0000
```

</details>

### Fed decision hours

<details>
<summary>44 rows · events.csv</summary>

```csv
UTC,FOMC_abs_bp,control_abs_bp
2021-01-27 19:00:00,24.1492,5.0609
2021-03-17 18:00:00,71.4615,9.0113
2021-04-28 18:00:00,27.5293,2.6016
2021-06-16 18:00:00,66.2501,3.2332
2021-07-28 18:00:00,19.7495,3.4491
2021-09-22 18:00:00,28.6896,5.1502
2021-11-03 18:00:00,19.5719,8.9997
2021-12-15 19:00:00,16.6535,4.0356
2022-01-26 19:00:00,30.3281,3.7847
2022-03-16 18:00:00,15.4787,6.3208
2022-05-04 18:00:00,81.4717,14.3418
2022-06-15 18:00:00,19.4617,8.0303
2022-07-27 18:00:00,71.6926,8.5479
2022-09-21 18:00:00,33.9480,9.8575
2022-11-02 18:00:00,4.9068,7.5765
2022-12-14 19:00:00,29.0373,3.7714
2023-02-01 19:00:00,60.3929,6.7592
2023-03-22 18:00:00,58.8880,14.5224
2023-05-03 18:00:00,8.0197,10.6108
2023-06-14 18:00:00,13.1181,4.9956
2023-07-26 18:00:00,44.5873,3.7604
2023-09-20 18:00:00,38.0535,11.8956
2023-11-01 18:00:00,12.9397,5.7711
2023-12-13 19:00:00,94.2496,14.5752
2024-01-31 19:00:00,5.2744,3.9581
2024-03-20 18:00:00,52.6212,6.1094
2024-05-01 18:00:00,49.9312,3.6784
2024-06-12 18:00:00,26.4520,3.5746
2024-07-31 18:00:00,14.7676,9.9179
2024-09-18 18:00:00,28.4176,4.4644
2024-11-07 19:00:00,5.8705,6.4669
2025-01-29 19:00:00,3.9520,4.7305
2025-03-19 18:00:00,41.9769,6.4067
2025-05-07 18:00:00,6.2736,8.6386
2025-06-18 18:00:00,18.2895,10.0662
2025-07-30 18:00:00,39.1201,7.8447
2025-09-17 18:00:00,19.3988,2.5970
2025-10-29 18:00:00,39.0987,4.5317
2025-12-10 19:00:00,22.6099,1.9604
2026-01-28 19:00:00,20.2878,9.7018
2026-03-18 18:00:00,31.8469,7.6360
2026-04-29 18:00:00,15.4504,3.7419
2026-06-17 18:00:00,43.7844,4.7936
2026-07-29 18:00:00,51.1365,1.6043
```

</details>

### Yield surprises

<details>
<summary>46 rows · surprises.csv</summary>

```csv
Date,yield_bp,hour1,next2
2021-01-27 19:00:00,-0.19000,24.16844,-14.39309
2021-03-17 18:00:00,-1.41000,-71.27817,-5.56277
2021-04-28 18:00:00,-0.39000,-27.51597,-1.90470
2021-06-16 18:00:00,2.60000,66.35953,13.69724
2021-07-28 18:00:00,0.29000,-19.74617,-7.81537
2021-09-22 18:00:00,0.20000,28.69785,-5.54249
2021-11-03 18:00:00,0.59000,-19.56193,-0.46194
2021-12-15 19:00:00,2.83000,-13.95312,-21.52701
2022-01-26 19:00:00,-0.19000,30.34554,10.45225
2022-03-16 18:00:00,10.90000,-13.84973,-23.73292
2022-05-04 18:00:00,-4.70000,-81.41454,-21.31339
2022-06-15 18:00:00,5.05000,-19.45227,-35.76896
2022-07-27 18:00:00,0.20000,-71.53403,0.73589
2022-09-21 18:00:00,9.39000,-33.93837,68.37251
2022-11-02 18:00:00,-8.72000,-3.22315,67.71674
2022-12-14 19:00:00,8.58000,29.04585,-16.10774
2023-02-01 19:00:00,1.97000,-60.33497,-9.73483
2023-03-22 18:00:00,-8.41000,-58.88448,28.65717
2023-05-03 18:00:00,0.00000,-5.26422,-0.07825
2023-06-14 18:00:00,11.77500,13.11805,10.73932
2023-07-26 18:00:00,0.42000,-44.54686,18.78768
2023-09-20 18:00:00,6.52500,38.10392,22.60847
2023-11-01 18:00:00,-1.46000,-12.93216,-16.44502
2023-12-13 19:00:00,-13.85000,-94.15085,12.78790
2024-01-31 19:00:00,1.44000,2.91891,31.39166
2024-03-20 18:00:00,-2.77000,-52.58377,0.24941
2024-05-01 18:00:00,-1.04000,-49.87362,-10.48952
2024-06-12 18:00:00,1.68000,26.45073,7.20482
2024-07-31 18:00:00,1.03000,-14.76864,-3.61773
2024-09-18 18:00:00,-8.58000,-28.42476,38.66499
2024-11-07 19:00:00,1.25000,5.62513,-13.11549
2024-12-18 19:00:00,9.08000,87.58039,27.25286
2025-01-29 19:00:00,2.90000,2.76286,-1.34529
2025-03-19 18:00:00,-5.10000,-41.96993,0.67467
2025-05-07 18:00:00,-3.10000,5.95562,26.99298
2025-06-18 18:00:00,-2.40000,18.29705,-3.61667
2025-07-30 18:00:00,-1.00000,39.16317,4.25336
2025-09-17 18:00:00,-5.55000,19.39953,6.20292
2025-10-29 18:00:00,0.70000,39.11808,-5.01914
2025-12-10 19:00:00,-2.20000,-22.58698,-14.17060
2026-01-28 19:00:00,0.15000,-20.28168,-15.49111
2026-03-18 18:00:00,-0.90000,31.88361,19.43416
2026-04-29 18:00:00,2.10000,15.45851,-4.28626
2026-06-17 18:00:00,7.10000,43.82792,27.97760
2026-07-29 18:00:00,-4.50000,-51.07152,8.91817
2026-09-16 18:00:00,5.50000,63.84110,4.49951
```

</details>

### Weekly signals

<details>
<summary>272 rows · weekly.csv</summary>

```csv
,policy13,higher_rate,strength4,reverse1,tight_follow,follow1
2021-04-07 15:00:00,,24.07365,-90.70911,-20.92151,,9.87109
2021-04-14 15:00:00,,-11.88378,-17.11679,-23.25174,,3.93167
2021-04-21 15:00:00,,27.39725,35.97694,17.02820,,-17.82616
2021-04-28 15:00:00,,26.24978,-38.89374,-40.69712,,14.20729
2021-05-19 15:00:00,,27.39175,-28.08889,,,
2021-05-26 15:00:00,,7.00020,32.35189,72.45815,,-10.79125
2021-06-02 15:00:00,,-35.97958,-17.00672,-0.60706,,1.69789
2021-06-09 15:00:00,,-2.45969,,-14.62114,,3.98548
2021-06-16 15:00:00,,36.71080,-14.77807,-29.96319,,32.45803
2021-06-23 15:00:00,,-11.01564,74.37821,-64.50325,,40.18104
2021-06-30 15:00:00,,-10.88145,12.19382,-22.64508,,-0.37659
2021-07-07 15:00:00,,-39.77293,-12.58976,-55.85296,,20.59943
2021-07-14 15:00:00,,-8.59594,50.62881,-8.18561,,8.44316
2021-07-21 15:00:00,,-33.33937,12.89526,39.10243,,-10.30957
2021-07-28 15:00:00,,4.33788,3.76608,35.23942,,-22.90438
2021-08-04 15:00:00,,80.20541,-103.63366,-47.42334,,-30.17021
2021-08-11 15:00:00,,-91.31532,18.44806,144.47940,,-78.32242
2021-08-18 15:00:00,,11.52793,-65.65835,62.37334,,-27.56738
2021-08-25 15:00:00,,29.11544,-59.91140,-110.76044,,57.39796
2021-09-01 15:00:00,,26.86469,58.87124,-60.37362,,25.28582
2021-09-08 15:00:00,,-14.82418,-18.19595,24.62459,,-11.55176
2021-09-15 15:00:00,,-19.62050,-50.40486,-30.65928,,-2.72917
2021-09-22 15:00:00,,27.64984,-115.15139,-80.06901,,42.14091
2021-09-29 15:00:00,,20.70216,-34.92408,3.96958,,-0.21938
2021-10-06 15:00:00,,73.46569,14.52709,-24.95436,,57.80283
2021-10-13 15:00:00,276.88196,95.56039,54.19213,-194.27431,,113.93181
2021-10-20 15:00:00,-27.72537,-18.49834,-44.33786,46.33284,,-21.75075
2021-10-27 15:00:00,-24.45543,-37.17484,-65.76526,-42.12598,,29.15960
2021-11-03 15:00:00,-21.85198,-5.79057,-74.75200,-29.82160,,22.47307
2021-11-10 15:00:00,-31.41946,13.96006,-54.12398,60.01673,,0.82880
2021-11-17 15:00:00,-116.20318,-18.07683,96.91416,-73.69606,,33.42014
2021-11-24 15:00:00,-82.58182,-117.05946,79.92151,-57.70972,,61.15385
2021-12-01 15:00:00,-49.23232,19.50486,-28.17415,66.27798,,-38.98248
2021-12-08 15:00:00,-58.98669,-47.64647,45.45914,131.42304,,-45.12563
2021-12-15 15:00:00,67.80865,24.24042,-87.30196,-12.28669,,-23.37420
2021-12-22 15:00:00,34.56896,14.91437,-18.80058,-92.21787,,45.06573
2021-12-29 15:00:00,20.68649,37.46479,51.83231,-87.76632,,35.77247
2022-01-05 15:00:00,-5.05460,16.90203,-26.37318,-44.89639,,21.27039
2022-01-12 15:00:00,-38.98220,-21.18226,-63.30206,-8.69685,,2.84528
2022-01-19 15:00:00,-75.75311,-44.43937,-38.08780,-57.57715,,31.35317
2022-01-26 15:00:00,-14.27727,-24.18354,6.54564,-38.91680,,19.90153
2022-02-02 15:00:00,28.58836,33.16267,-98.64726,16.19298,,-18.25831
2022-02-09 15:00:00,5.90521,-5.41852,10.90856,47.83934,-6.27526,-27.96072
2022-02-16 15:00:00,39.21691,18.83895,-111.17463,13.61690,6.83173,-34.04147
2022-02-23 15:00:00,-68.27044,7.10319,-73.04850,-64.65521,37.62658,42.85706
2022-03-02 15:00:00,3.18401,16.29530,169.97974,-65.10446,,29.09365
2022-03-23 15:00:00,-45.69537,-27.17870,20.31497,,,-31.60182
2022-03-30 15:00:00,59.75095,47.91914,87.19086,23.70694,,-26.48845
2022-04-06 15:00:00,23.43063,-25.51382,74.16921,19.10761,,-2.60908
2022-04-13 15:00:00,77.74867,83.14586,,49.06714,,-25.90021
2022-04-20 15:00:00,-53.53444,-76.89201,-238.38299,231.07028,-41.20602,-130.90929
2022-04-27 15:00:00,0.63588,17.28894,80.03995,6.37055,,-20.17413
2022-05-04 15:00:00,-36.51446,-43.97377,122.90973,6.84036,,-1.16018
2022-05-11 15:00:00,-7.35748,-6.20405,-22.86824,-18.46563,-197.52993,-3.34911
2022-05-18 15:00:00,-67.50121,-35.94037,-147.51978,74.79111,-99.45941,-41.48385
2022-05-25 15:00:00,78.14170,53.61490,-94.15619,46.02148,,-41.67645
2022-06-01 15:00:00,86.29668,99.46359,42.24238,-283.32457,,111.27255
2022-06-08 15:00:00,-45.67944,-72.96152,-325.78237,246.89942,-24.09332,-110.23342
2022-06-15 15:00:00,-81.00357,-56.59277,171.69685,121.51717,115.64497,-21.14786
2022-07-06 15:00:00,72.45898,62.96416,-40.54636,,,5.57041
2022-07-13 15:00:00,33.71276,23.72606,-43.24148,-73.27589,,30.64800
2022-07-20 15:00:00,5.55376,-32.75017,71.85314,58.03103,,-35.90979
2022-07-27 15:00:00,-61.84350,-34.17643,,-41.03605,,30.62068
2022-08-03 15:00:00,-40.59315,-20.27040,29.92688,35.37028,,-21.13465
2022-08-10 15:00:00,10.64656,4.87151,-189.01356,179.24205,,-83.73461
2022-08-17 15:00:00,77.75103,50.98935,-55.41419,-102.12974,,13.61501
2022-08-24 15:00:00,-2.16994,-1.62694,-3.40237,17.70507,,1.89489
2022-08-31 15:00:00,73.22859,45.79664,141.07391,-63.36324,15.66668,75.03264
2022-09-07 15:00:00,-62.72471,-82.57906,-31.49229,51.76806,21.33520,8.41229
2022-09-14 15:00:00,-27.57425,-44.27056,85.57240,-70.52525,-88.23824,27.44242
2022-09-21 15:00:00,-50.48534,-45.43561,187.32490,-258.09234,154.32884,160.19411
2022-09-28 15:00:00,-12.13709,-14.25823,-129.46108,284.73989,,-116.47651
2022-10-05 15:00:00,0.91539,32.98003,99.65932,19.87087,146.73443,18.12796
2022-10-12 15:00:00,69.97221,75.13676,-92.91355,24.28619,7.50744,-44.00150
2022-10-19 15:00:00,-13.42493,-15.16752,-138.50372,-39.16063,1.28722,86.29939
2022-10-26 15:00:00,-11.73327,55.74683,-71.49915,90.13812,,-50.68757
2022-11-02 15:00:00,-20.08475,-17.70502,-77.37200,57.41189,,-21.74989
2022-11-09 15:00:00,-161.91962,-167.95718,229.06297,-78.26807,,19.89436
2022-11-16 15:00:00,1.90725,19.79078,49.73941,-28.33267,,5.26536
2022-11-23 15:00:00,-20.40438,-7.40401,-19.10351,31.29955,,-7.10617
2022-11-30 15:00:00,-26.71421,-30.27210,197.60389,-119.43533,,46.39203
2022-12-07 15:00:00,-51.78327,-45.09981,122.00431,-85.27447,,41.23462
2022-12-14 15:00:00,-64.46189,-108.40895,-88.64961,104.44685,,-60.38625
2022-12-21 15:00:00,25.17932,51.96981,-152.35215,129.94212,,-54.21711
2022-12-28 15:00:00,-79.61434,-42.32814,47.81928,101.43421,,-1.29066
2023-01-04 15:00:00,56.32418,19.66196,-84.90958,84.90958,,-34.03557
2023-01-11 15:00:00,-100.35465,-94.76255,-64.93093,143.97004,,-69.64455
2023-01-18 15:00:00,32.76520,23.90253,35.02907,43.59441,,-20.77573
2023-01-25 15:00:00,-16.25451,-16.30569,-15.34003,15.49845,8.44008,-4.37901
2023-02-01 15:00:00,14.44297,31.91855,-144.17949,-59.84624,-9.35923,37.87837
2023-02-08 15:00:00,62.77941,62.40715,-46.35342,-71.86583,-136.27306,22.72799
2023-02-15 15:00:00,26.82506,2.51173,-36.09935,-8.09448,20.20094,2.56837
2023-02-22 15:00:00,62.63169,38.09792,10.91172,13.69908,14.53947,13.17870
2023-03-01 15:00:00,0.36232,-39.49102,80.70153,56.58440,-13.09160,-29.82082
2023-03-08 15:00:00,-91.38631,-72.54125,-60.48419,-64.84478,66.98511,26.06906
2023-03-15 15:00:00,78.88720,-6.67054,-36.25565,76.99166,-112.74738,-45.32776
2023-03-22 15:00:00,-3.10259,4.05041,-7.34689,-13.11117,17.77934,11.38460
2023-03-29 15:00:00,-4.76004,-26.50423,34.09773,1.49777,35.83294,22.30398
2023-04-05 15:00:00,73.02388,-12.35995,-33.99070,28.94072,36.89261,-24.22303
2023-04-12 15:00:00,19.31257,29.68761,26.82895,-68.06785,-16.20406,13.54078
2023-04-19 15:00:00,-0.02732,-80.12452,-19.82834,102.37708,-112.05356,-113.02366
2023-04-26 15:00:00,78.37734,63.64747,-31.19722,120.50499,,-61.21569
2023-05-03 15:00:00,-29.39465,63.63662,-98.20867,-77.56176,,30.21588
2023-05-10 15:00:00,-4.75229,35.92743,6.08554,51.15456,,-22.71131
2023-05-17 15:00:00,-35.76620,-14.13515,-14.36386,-111.47828,,65.90320
2023-05-24 15:00:00,-72.31820,-5.08107,22.77861,-131.15735,,42.75016
2023-05-31 15:00:00,-5.28125,18.68588,20.13969,57.68432,,-34.10836
2023-06-07 15:00:00,102.28418,35.81442,-128.85762,-102.68284,,77.11467
2023-06-14 15:00:00,54.91758,29.02264,41.57884,25.87389,,0.22214
2023-06-21 15:00:00,28.47059,6.11326,7.44814,-132.78219,,71.79237
2023-06-28 15:00:00,61.42349,52.74134,54.69616,64.91914,,-48.84358
2023-07-05 15:00:00,-48.06434,-135.60565,-275.72572,64.76301,,-12.31019
2023-07-12 15:00:00,20.82197,-21.10826,101.04059,18.05083,,-0.78081
2023-07-19 15:00:00,6.15482,14.77037,-21.92710,40.52801,,-9.54390
2023-07-26 15:00:00,6.92357,37.47521,-159.88108,9.04601,6.42927,15.01987
2023-08-02 15:00:00,11.28129,-18.27598,42.28422,-14.40511,58.98751,9.09105
2023-08-09 15:00:00,64.18075,17.49811,125.20911,-78.87293,42.21656,50.66256
2023-08-16 15:00:00,-52.31060,-16.96180,-54.66159,71.05235,-47.59655,-36.04020
2023-08-23 15:00:00,32.37284,18.19279,-2.48692,85.44903,-35.43905,-35.02210
2023-08-30 15:00:00,-5.59209,17.25367,-21.00995,72.58287,,-59.17306
2023-09-06 15:00:00,-12.84920,9.30326,-36.17592,13.52817,,9.06773
2023-09-13 15:00:00,-72.41996,17.71705,100.01444,-123.04475,,67.83858
2023-09-20 15:00:00,-33.74007,61.18543,82.45066,-61.88488,,52.79132
2023-09-27 15:00:00,-26.54433,-19.08156,-101.09880,43.60667,,-30.70251
2023-10-04 15:00:00,-21.07448,19.37812,-41.03495,57.56569,,-35.39051
2023-10-11 15:00:00,27.25547,-63.46999,-221.33699,83.24783,,-52.86696
2023-10-18 15:00:00,32.88782,-24.52736,30.17519,-58.19426,,21.72266
2023-10-25 15:00:00,25.28092,42.60160,-108.93816,34.10248,,-32.22437
2023-11-01 15:00:00,68.87560,14.88238,48.31009,3.52068,,16.44323
2023-11-08 15:00:00,45.37605,16.17058,-7.17320,-153.22008,,75.39587
2023-11-15 15:00:00,5.83868,-32.13649,-44.36844,53.14217,,-19.47087
2023-11-22 15:00:00,-20.45770,6.23749,111.00570,-41.80639,,27.65118
2023-11-29 15:00:00,-110.60212,-0.41215,-45.68583,-6.16758,17.82907,12.82492
2023-12-06 15:00:00,5.22801,-50.31452,-13.82949,-32.14408,58.25246,36.91202
2023-12-13 15:00:00,82.52560,-6.98177,-67.81344,67.81344,-118.93808,-64.08794
2023-12-20 15:00:00,28.39956,-40.79826,44.10945,-87.13441,36.44038,25.55858
2023-12-27 15:00:00,-93.10263,3.79198,-102.07023,109.09323,,-36.29580
2024-01-03 15:00:00,-23.02794,41.86227,-107.35453,50.77159,,-13.41836
2024-01-10 15:00:00,-126.32603,49.20092,-88.83356,-58.59158,,64.29602
2024-01-17 15:00:00,59.71672,-26.67335,-52.56253,58.49338,,-31.38878
2024-01-24 15:00:00,-15.34079,-10.83942,-51.01538,-1.88721,,-7.07712
2024-01-31 15:00:00,-38.73613,45.74029,31.59715,48.85467,,-23.27241
2024-02-07 15:00:00,13.34487,61.73233,70.49018,-81.96279,,25.53171
2024-02-14 15:00:00,,12.59892,-2.88819,-18.98327,,-5.99273
2024-02-21 15:00:00,,-16.24928,-76.09397,96.41392,,-33.84401
2024-02-28 15:00:00,,-10.04318,-9.68507,34.96420,,-18.46209
2024-03-06 15:00:00,,-27.88462,-14.33019,-42.66311,,32.52087
2024-03-13 15:00:00,,50.14860,-120.16673,151.87362,,-81.25401
2024-03-20 15:00:00,,2.30939,24.15001,-1.27989,,5.57278
2024-03-27 15:00:00,-24.94275,-0.73435,2.43373,10.43128,,-1.48758
2024-04-03 15:00:00,9.40397,28.02205,1.73034,53.00176,-10.58233,-14.09829
2024-04-10 15:00:00,-63.71537,0.83416,-26.59483,25.04550,-56.76918,-15.40747
2024-04-17 15:00:00,-5.27403,8.80858,-25.47074,44.91467,-38.95147,-32.29358
2024-04-24 15:00:00,-56.46540,45.70773,104.72703,-47.60647,59.52938,36.15244
2024-05-01 15:00:00,7.54615,-31.26119,-65.12820,65.12820,-46.91219,-58.16541
2024-05-08 15:00:00,-7.53316,25.43733,53.56428,-53.03710,39.97730,27.92076
2024-05-15 15:00:00,7.32336,56.43947,27.11434,-59.50138,0.84037,26.82068
2024-05-22 15:00:00,-41.32602,22.40737,35.02633,-20.83258,4.49572,13.17749
2024-05-29 15:00:00,-67.52731,-34.49283,41.93891,-21.79096,27.48623,36.80116
2024-06-05 15:00:00,-2.15494,1.46658,33.51625,4.20631,-16.46310,3.87388
2024-06-12 15:00:00,-101.91385,-19.92523,-9.62163,42.05218,19.00095,-12.61911
2024-06-19 15:00:00,-31.22411,46.60497,-88.76950,-35.26539,27.21615,30.70073
2024-06-26 15:00:00,3.44132,31.98136,-10.16373,-105.21626,-25.03493,33.83480
2024-07-03 15:00:00,-9.59082,-8.42076,48.37342,-38.11579,-2.71726,19.46908
2024-07-10 15:00:00,11.49768,-113.08384,-235.91361,-30.82545,-60.98008,-3.75331
2024-07-17 15:00:00,-6.23221,-99.83440,69.42279,-237.99030,88.17076,118.49679
2024-07-24 15:00:00,6.14834,-58.14409,121.40024,-197.70619,-32.00948,77.98718
2024-07-31 15:00:00,-42.17691,-71.46743,151.67548,-163.19583,-8.62858,81.46334
2024-08-07 15:00:00,-9.41666,-10.08671,-25.96020,37.56700,,-20.18923
2024-08-14 15:00:00,10.90568,6.55815,-23.70130,-87.59754,83.06591,42.43495
2024-08-21 15:00:00,-35.35765,3.81018,39.13962,-92.69158,127.86453,33.85583
2024-08-28 15:00:00,23.13384,-0.75893,-49.65641,42.33133,-8.54521,-20.55716
2024-09-04 15:00:00,87.24892,-63.82200,-33.20650,-206.34277,-12.01745,82.51892
2024-09-11 15:00:00,-10.42362,32.77203,-95.44627,95.44627,-9.47989,-70.34434
2024-09-18 15:00:00,-94.19888,81.50773,-233.93824,-181.04103,71.11886,96.37569
2024-09-25 15:00:00,7.51129,30.60443,-10.98038,-82.49380,,39.29659
2024-10-02 15:00:00,-89.13159,-30.85598,-107.98347,-23.01423,45.91755,14.55871
2024-10-16 15:00:00,-27.46759,45.75433,157.43673,,,
2024-10-23 15:00:00,-23.46226,5.44049,-1.35618,-17.85587,11.79946,7.98518
2024-10-30 15:00:00,3.32197,20.03588,5.31014,80.58526,-37.94577,-43.35375
2024-11-06 15:00:00,-2.85639,-2.11713,,-92.26559,,51.05411
2024-11-13 15:00:00,9.74395,-2.79657,35.99900,-36.35359,,18.89392
2024-11-20 15:00:00,63.05253,-72.10206,-76.47502,77.03130,,-31.94328
2024-11-27 15:00:00,6.82516,-15.58304,65.60819,-80.43439,,0.96783
2024-12-04 15:00:00,-13.57733,31.84102,-58.25144,-76.85109,,22.58498
2024-12-11 15:00:00,-21.28821,25.16260,9.91251,-42.09147,,32.30644
2025-01-08 15:00:00,16.28419,-46.87117,-31.47425,,,
2025-01-15 15:00:00,11.94736,3.95630,-33.50538,38.43782,,-3.75481
2025-01-22 15:00:00,35.58578,-6.34365,,-21.06735,,-9.92428
2025-01-29 15:00:00,46.48360,-28.76894,,-10.39846,,6.73404
2025-02-05 15:00:00,-25.68500,45.77723,-92.51975,57.81759,,-18.41149
2025-02-12 15:00:00,40.62265,-24.41725,88.79839,99.36415,,-52.97855
2025-02-19 15:00:00,37.41101,-43.22146,86.19738,-75.77256,,41.14358
2025-02-26 15:00:00,9.18094,-14.87509,17.61923,-111.72692,,55.06313
2025-03-05 15:00:00,-10.15530,-17.53969,101.55411,-117.15363,,56.27315
2025-03-12 15:00:00,-59.29514,29.68784,-63.43142,54.14241,,-41.02050
2025-03-19 15:00:00,3.32188,4.03851,-79.72758,0.78697,,7.93736
2025-03-26 15:00:00,9.89775,-5.28463,57.61893,73.74692,,-37.95753
2025-04-02 15:00:00,115.16204,-299.20161,-65.41013,-378.69161,-21.31034,197.04062
2025-04-09 15:00:00,-148.55243,26.30008,-323.55100,323.55100,,-154.58833
2025-04-16 15:00:00,-20.17077,45.52057,-121.79866,-22.60395,,19.14573
2025-04-23 15:00:00,11.58412,3.37897,-4.84915,35.10740,3.38832,-10.03141
2025-04-30 15:00:00,-32.64203,19.03050,-25.03108,77.04879,-4.68712,-22.41581
2025-05-07 15:00:00,4.18605,97.38148,66.36442,-100.54814,-58.98067,21.56455
2025-05-14 15:00:00,0.27079,-70.47833,-122.45392,137.52524,-17.44027,-75.94411
2025-05-21 15:00:00,-7.13149,23.24540,26.27276,32.39149,-35.12261,-17.99566
2025-05-28 15:00:00,-22.14641,-39.46066,-52.17268,53.31066,-23.57081,-22.68040
2025-06-04 15:00:00,-44.53420,19.59924,1.80517,1.70740,-12.41693,-4.50889
2025-06-11 15:00:00,-6.04373,-19.62001,4.31683,-1.46401,12.31442,16.70408
2025-06-18 15:00:00,-61.61129,-16.44660,70.62834,110.88216,5.57515,29.79528
2025-06-25 15:00:00,-23.21242,-67.75746,78.45531,-0.55569,-7.99290,-9.35214
2025-07-02 15:00:00,5.32868,38.10024,14.49112,80.48997,-2.87811,-28.45039
2025-07-09 15:00:00,30.85876,19.23684,-12.55334,-46.62653,-3.93866,15.59241
2025-07-30 15:00:00,-20.10607,-37.31344,-81.40335,84.79572,4.94534,-33.03529
2025-08-06 15:00:00,-62.66619,29.12079,-103.80536,-1.30699,-11.00169,-8.31931
2025-08-13 15:00:00,56.82034,-36.53769,-46.40531,86.24426,-106.44360,-71.38025
2025-08-20 15:00:00,-42.56575,21.93127,-73.56630,69.19902,-26.88334,-41.37421
2025-08-27 15:00:00,-31.26972,2.42814,-37.63593,-56.41087,20.84378,21.71236
2025-09-03 15:00:00,-83.13803,4.12689,7.44549,-59.36657,65.23205,28.08399
2025-09-10 15:00:00,-40.98417,-37.80647,36.90866,-30.19631,-3.24908,5.43954
2025-09-17 15:00:00,75.68604,15.89934,-68.22823,23.20581,-25.45269,-0.96238
2025-09-24 15:00:00,15.93463,0.96396,-30.40607,24.07776,-53.25994,-29.48542
2025-10-01 15:00:00,-140.72290,71.16541,-117.77956,328.62866,-12.79092,-100.96011
2025-10-08 15:00:00,112.42685,-47.45216,-45.67420,122.46416,-40.86514,-45.77522
2025-10-15 15:00:00,-29.92310,-0.11145,-12.72040,39.16163,6.35438,-21.60147
2025-10-22 15:00:00,-33.70717,-2.75110,-60.22835,35.00549,-16.15670,-21.25269
2025-10-29 15:00:00,9.70568,49.06469,-1.16383,43.16382,-17.32158,-21.50510
2025-11-05 15:00:00,34.28241,-28.58243,-3.26398,68.16681,-9.70191,-35.73449
2025-11-12 15:00:00,-11.25291,23.22953,14.16482,-5.28095,-29.66839,2.61088
2025-11-19 15:00:00,-20.06739,39.39684,-25.20482,-39.79503,17.35731,15.06680
2025-11-26 15:00:00,14.09496,0.18844,-40.26029,-43.95516,12.31728,24.12220
2025-12-03 15:00:00,-40.59606,27.75993,83.79609,-4.08077,36.66954,39.39295
2025-12-10 15:00:00,35.18342,-38.70290,-64.03644,86.19538,-28.50940,-43.00907
2025-12-17 15:00:00,6.36185,21.17117,79.93281,54.35942,-4.03803,-21.01968
2025-12-24 15:00:00,13.94049,7.96218,-42.21860,28.16612,25.21632,-13.99825
2025-12-31 15:00:00,-11.08802,33.59596,-42.00953,55.58949,,-29.54200
2026-01-07 15:00:00,-22.58011,15.07798,0.92968,24.53428,,-10.26705
2026-01-14 15:00:00,1.07924,-9.29583,24.92233,19.03772,,-39.36707
2026-01-21 15:00:00,110.84593,-55.38758,12.98740,-142.85310,,72.58430
2026-01-28 15:00:00,-65.38848,54.06657,22.38458,93.58660,,-32.83659
2026-02-04 15:00:00,95.58871,-45.91480,36.90058,110.13304,,-21.96139
2026-02-11 15:00:00,3.71817,-17.55221,-19.03486,18.40532,,-10.49613
2026-02-18 15:00:00,-22.30726,45.35459,11.17917,22.69554,,-19.23879
2026-02-25 15:00:00,14.80910,9.17078,29.73637,21.34789,,11.03946
2026-03-04 15:00:00,-6.88502,62.26159,33.53081,-46.83428,,18.58330
2026-03-11 15:00:00,-26.43573,4.28883,-28.80195,38.72846,,-25.53972
2026-03-18 15:00:00,-60.72753,-36.04524,-90.57391,-112.74075,,56.16857
2026-03-25 15:00:00,-10.26175,-18.80121,16.45406,-27.72290,,32.91373
2026-04-01 15:00:00,120.16077,37.83609,-44.87085,64.16351,,-30.20434
2026-04-08 15:00:00,73.99056,23.33673,-50.73835,-105.56153,58.55472,64.79248
2026-04-15 15:00:00,17.60511,11.62494,-66.08761,-2.07582,1.85803,0.26153
2026-04-22 15:00:00,-3.29943,19.00647,-25.97088,-0.71967,-12.47011,-15.18466
2026-04-29 15:00:00,39.75787,-33.39942,-34.67354,128.39802,-80.52568,-80.83100
2026-05-06 15:00:00,83.60949,30.67974,28.56992,29.72525,6.50834,-8.88757
2026-05-13 15:00:00,-95.84401,-13.46909,-63.06368,45.52787,-9.27807,-15.49395
2026-05-20 15:00:00,-14.01539,-2.78765,-32.25079,19.54526,-0.14430,-13.08904
2026-05-27 15:00:00,29.39745,22.10208,6.46684,-9.31350,-7.11125,-4.60407
2026-06-03 15:00:00,-120.31157,-13.14097,69.15259,38.52098,-24.42813,-9.73010
2026-06-10 15:00:00,64.47943,-5.42240,-61.03282,61.03282,22.21124,-30.23153
2026-06-17 15:00:00,-84.37434,6.05994,15.50130,26.78798,33.44581,-23.61590
2026-06-24 15:00:00,-43.10248,10.85476,-33.94640,61.31324,,-27.26626
2026-07-01 15:00:00,-10.15657,24.01819,9.93783,-40.47161,3.76391,17.27738
2026-07-08 15:00:00,-38.65961,19.63204,-106.29219,-13.25710,95.49793,72.53775
2026-07-15 15:00:00,23.81134,18.91273,-10.22190,-10.24589,23.95060,6.33380
2026-07-22 15:00:00,-29.60293,-10.40264,-53.29156,-21.55232,24.73556,20.20743
2026-07-29 15:00:00,139.65273,-48.44147,-48.82766,129.17767,-25.66194,-56.98736
2026-08-05 15:00:00,-38.91490,39.10409,-60.81018,107.28173,-24.40401,-43.56842
2026-08-12 15:00:00,14.95034,-24.10906,-45.73400,4.62655,-26.81647,-15.29695
2026-08-19 15:00:00,-7.22055,48.04713,-15.58867,9.17588,-8.09272,-13.88170
2026-08-26 15:00:00,-27.71122,2.00962,-49.49241,9.13239,-24.58347,-22.13533
2026-09-02 15:00:00,85.80584,-52.00204,-50.18451,-116.51122,68.04946,88.90113
2026-09-09 15:00:00,-30.89703,8.55338,-11.70025,12.22654,-35.16581,-22.50473
```

</details>

### Earlier Tiingo check

<details>
<summary>35 rows · Tiingo2020.csv</summary>

```csv
signal_date,gross_bp
2020-04-29 15:00:00,139.15291
2020-05-06 15:00:00,-19.80842
2020-05-13 15:00:00,-122.22898
2020-05-20 15:00:00,-10.89181
2020-05-27 15:00:00,-124.66932
2020-06-03 15:00:00,12.06467
2020-06-10 15:00:00,109.06427
2020-06-17 15:00:00,72.73055
2020-06-24 15:00:00,-79.89548
2020-07-01 15:00:00,-7.57049
2020-07-08 15:00:00,33.74471
2020-07-15 15:00:00,-134.12064
2020-07-22 15:00:00,60.46052
2020-07-29 15:00:00,-97.49557
2020-08-05 15:00:00,24.40730
2020-08-12 15:00:00,-2.97251
2020-08-19 15:00:00,5.52359
2020-08-26 15:00:00,-10.36527
2020-09-02 15:00:00,90.97506
2020-09-09 15:00:00,-84.78615
2020-09-16 15:00:00,123.61945
2020-09-23 15:00:00,97.00951
2020-09-30 15:00:00,5.85107
2020-10-07 15:00:00,20.47966
2020-10-14 15:00:00,-121.81350
2020-10-21 15:00:00,77.24013
2020-10-28 15:00:00,128.84014
2020-11-04 15:00:00,-16.89869
2020-11-11 15:00:00,-6.55490
2020-11-18 15:00:00,-75.97954
2020-11-25 15:00:00,-1.03410
2020-12-02 15:00:00,19.99370
2020-12-09 15:00:00,-52.53602
2020-12-16 15:00:00,17.12187
2020-12-23 15:00:00,-74.07649
```

</details>

### Earlier ECB comparison

<details>
<summary>1,050 rows · ECB.csv</summary>

```csv
signal_date,gross_bp
1999-02-03,-29.11914
1999-02-10,10.27626
1999-02-17,4.86182
1999-02-24,-75.14750
1999-03-03,166.03685
1999-03-10,106.83448
1999-03-17,-38.75944
1999-03-24,78.02785
1999-03-31,116.05003
1999-04-07,41.42581
1999-04-14,-266.22523
1999-04-21,-154.85165
1999-04-28,-84.93605
1999-05-05,-35.16277
1999-05-12,85.27937
1999-05-19,267.55903
1999-05-26,-28.94592
1999-06-02,111.47146
1999-06-09,29.65350
1999-06-16,131.61723
1999-06-23,-157.68582
1999-06-30,0.82506
1999-07-07,95.84110
1999-07-14,285.20780
1999-07-21,-211.46635
1999-07-28,12.04805
1999-08-04,123.46448
1999-08-11,-175.44209
1999-08-18,-89.00857
1999-08-25,-87.97254
1999-09-01,31.72329
1999-09-08,-523.42040
1999-09-15,8.71598
1999-09-22,236.83270
1999-09-29,32.19832
1999-10-06,-228.87211
1999-10-13,44.60748
1999-10-20,294.09174
1999-10-27,31.70735
1999-11-03,-5.00614
1999-11-10,22.28964
1999-11-17,-185.74950
1999-11-24,-125.74543
1999-12-01,138.15361
1999-12-08,4.32787
1999-12-15,15.58487
1999-12-22,0.17073
1999-12-29,192.38333
2000-01-05,-185.75272
2000-01-12,132.69411
2000-01-19,50.49040
2000-01-26,-136.94023
2000-02-02,117.84971
2000-02-09,7.56743
2000-02-16,-116.14088
2000-02-23,209.96346
2000-03-01,71.90422
2000-03-08,-16.66350
2000-03-15,200.19834
2000-03-22,-232.08360
2000-03-29,40.17698
2000-04-05,38.12360
2000-04-12,-56.74542
2000-04-19,64.88393
2000-04-26,-26.49433
2000-05-03,285.79903
2000-05-10,-163.89824
2000-05-17,68.28714
2000-05-24,28.57861
2000-05-31,-33.55197
2000-06-07,70.43611
2000-06-14,44.60910
2000-06-21,-10.41456
2000-06-28,120.44857
2000-07-05,118.62214
2000-07-12,-101.89091
2000-07-19,82.58232
2000-07-26,160.80795
2000-08-02,-13.98566
2000-08-09,61.54613
2000-08-16,39.55180
2000-08-23,-169.38919
2000-08-30,-358.84314
2000-09-06,119.72273
2000-09-13,-229.94777
2000-09-20,381.14027
2000-09-27,-196.44622
2000-10-04,-101.69122
2000-10-11,17.23107
2000-10-18,250.99217
2000-10-25,327.70663
2000-11-01,-97.02142
2000-11-08,81.26584
2000-11-15,69.28904
2000-11-22,-189.81536
2000-11-29,-268.28387
2000-12-06,51.95550
2000-12-13,-170.18643
2000-12-20,-236.73744
2000-12-27,-130.56273
2001-01-03,-203.63783
2001-01-10,46.15810
2001-01-17,275.13341
2001-01-24,-62.50369
2001-01-31,-155.86805
2001-02-07,-190.99090
2001-02-14,5.60052
2001-02-21,181.64726
2001-02-28,-327.17173
2001-03-07,-135.61086
2001-03-14,87.73203
2001-03-21,44.28172
2001-03-28,-28.36467
2001-04-04,131.58057
2001-04-11,17.33816
2001-04-18,154.99050
2001-04-25,-24.72877
2001-05-02,-74.16860
2001-05-09,-57.18218
2001-05-16,227.09392
2001-05-23,5.62502
2001-05-30,7.42756
2001-06-06,98.49470
2001-06-13,229.27633
2001-06-20,-3.60984
2001-06-27,-31.11646
2001-07-04,193.51744
2001-07-11,33.96153
2001-07-18,-79.36671
2001-07-25,89.18955
2001-08-01,-73.61533
2001-08-08,-191.28174
2001-08-15,-61.38123
2001-08-22,27.37327
2001-08-29,119.76523
2001-09-05,-81.34598
2001-09-12,-301.89950
2001-09-19,-98.35980
2001-09-26,297.64265
2001-10-03,135.43103
2001-10-10,121.31720
2001-10-17,-112.27063
2001-10-24,146.95227
2001-10-31,-93.14294
2001-11-07,-154.61051
2001-11-14,49.12519
2001-11-21,31.02940
2001-11-28,-12.05363
2001-12-05,-1.77210
2001-12-12,-92.73964
2001-12-19,-161.71573
2002-01-02,-50.95452
2002-01-09,115.76863
2002-01-16,-195.04733
2002-01-30,97.07563
2002-02-06,44.56107
2002-02-13,27.44076
2002-02-20,66.30020
2002-02-27,139.82628
2002-03-06,61.49136
2002-03-13,13.51288
2002-03-20,-53.35647
2002-03-27,28.30224
2002-04-03,32.03571
2002-04-10,12.09258
2002-04-17,-36.20097
2002-04-24,2.17113
2002-05-08,-69.05486
2002-05-15,-145.87567
2002-05-22,-119.63582
2002-06-05,50.28644
2002-06-12,45.23758
2002-06-19,33.15647
2002-06-26,-75.47960
2002-07-03,-100.92634
2002-07-10,-145.23922
2002-07-17,-261.70935
2002-07-24,133.88348
2002-07-31,49.18976
2002-08-07,110.28868
2002-08-14,35.71031
2002-08-21,-42.40333
2002-08-28,217.78783
2002-09-04,73.06015
2002-09-11,-25.91928
2002-09-18,-86.41918
2002-09-25,-97.69308
2002-10-02,-80.51721
2002-10-09,-3.41371
2002-10-16,-22.46917
2002-10-23,158.75937
2002-10-30,-142.99812
2002-11-06,98.89509
2002-11-13,63.54059
2002-11-20,142.89780
2002-11-27,63.55982
2002-12-04,124.88710
2002-12-11,113.56579
2003-01-08,-31.09335
2003-01-15,-70.03460
2003-02-05,14.92644
2003-02-12,138.30112
2003-02-19,-125.53497
2003-02-26,104.55848
2003-03-05,204.51411
2003-03-12,82.35402
2003-03-19,-33.64497
2003-03-26,11.02641
2003-04-02,33.08926
2003-04-09,6.10257
2003-04-16,-48.19239
2003-05-07,-42.81677
2003-05-14,-136.36663
2003-05-21,97.22169
2003-05-28,-97.84932
2003-06-04,42.35048
2003-06-11,-73.94663
2003-06-18,-20.24805
2003-06-25,-125.49622
2003-07-02,176.12864
2003-07-09,-60.34580
2003-07-16,152.80031
2003-07-23,53.92721
2003-07-30,-36.57937
2003-08-06,226.28184
2003-08-13,267.92340
2003-08-20,-38.59048
2003-08-27,-64.41638
2003-09-03,266.69890
2003-09-10,-26.91080
2003-09-17,-9.26319
2003-09-24,-72.16552
2003-10-01,-57.61714
2003-10-08,59.37370
2003-10-15,-34.44807
2003-10-22,-21.06858
2003-10-29,-225.26864
2003-11-05,58.43223
2003-11-12,-13.17583
2003-11-19,59.94461
2003-11-26,-64.45480
2003-12-03,-69.42466
2003-12-10,-166.31724
2004-01-07,-37.05895
2004-01-14,-64.37679
2004-01-21,99.40418
2004-01-28,-43.44387
2004-02-04,-53.76963
2004-02-11,-17.52902
2004-02-18,99.12337
2004-02-25,177.09109
2004-03-03,76.89072
2004-03-10,205.39992
2004-03-17,-76.78827
2004-03-24,106.83640
2004-03-31,107.80101
2004-04-07,36.75371
2004-04-14,38.08108
2004-04-21,-78.18522
2004-04-28,109.36053
2004-05-05,-252.70943
2004-05-12,64.63416
2004-05-19,61.32204
2004-05-26,-196.64481
2004-06-02,123.13824
2004-06-09,-42.33291
2004-06-16,90.06212
2004-06-23,78.08611
2004-06-30,167.96017
2004-07-07,13.65814
2004-07-14,45.47259
2004-07-21,105.65229
2004-07-28,-23.57309
2004-08-04,159.44599
2004-08-11,26.97937
2004-08-18,33.96543
2004-08-25,45.91657
2004-09-01,-51.00083
2004-09-08,39.61879
2004-09-15,150.24082
2004-09-22,-61.33902
2004-09-29,-130.62558
2004-10-06,66.46057
2004-10-13,68.63577
2004-10-20,-32.02819
2004-10-27,-119.34670
2004-11-03,-36.08618
2004-11-10,-79.46581
2004-11-17,-112.58969
2004-11-24,103.13497
2004-12-01,-12.77172
2004-12-08,-123.02164
2004-12-15,11.68065
2004-12-22,137.92745
2004-12-29,152.17095
2005-01-05,-34.40991
2005-01-12,-0.21853
2005-01-19,129.92138
2005-01-26,-37.93198
2005-02-02,-61.13973
2005-02-09,88.53039
2005-02-16,16.24995
2005-02-23,56.97652
2005-03-02,58.46316
2005-03-09,-8.21275
2005-03-16,258.53505
2005-03-23,-6.10095
2005-03-30,8.32870
2005-04-06,44.82126
2005-04-13,133.85781
2005-04-20,31.28951
2005-04-27,2.65802
2005-05-04,129.63835
2005-05-11,5.28672
2005-05-18,-46.45321
2005-05-25,-82.29059
2005-06-01,49.96312
2005-06-08,-139.85518
2005-06-15,-38.74076
2005-06-22,84.00278
2005-06-29,54.99007
2005-07-06,-139.69781
2005-07-13,129.47111
2005-07-20,57.75023
2005-07-27,6.76399
2005-08-03,-14.45338
2005-08-10,41.11592
2005-08-17,57.39650
2005-08-24,-57.65383
2005-08-31,102.41291
2005-09-07,93.78728
2005-09-14,-168.91744
2005-09-21,-23.67081
2005-09-28,61.88094
2005-10-05,-134.80702
2005-10-12,21.39803
2005-10-19,7.98463
2005-10-26,-13.74790
2005-11-02,81.68711
2005-11-09,9.74872
2005-11-16,27.76294
2005-11-23,-29.41707
2005-11-30,64.93523
2005-12-07,274.82741
2005-12-14,161.51275
2005-12-21,111.67731
2005-12-28,-102.82842
2006-01-04,52.56831
2006-01-11,36.07303
2006-01-18,-46.85702
2006-01-25,105.25064
2006-02-01,106.02522
2006-02-08,48.27801
2006-02-15,-10.34511
2006-02-22,-67.88706
2006-03-01,-27.23122
2006-03-08,-211.44667
2006-03-15,-116.11623
2006-03-22,-246.55506
2006-03-29,28.33104
2006-04-05,82.07437
2006-04-12,101.23556
2006-04-19,94.08045
2006-04-26,-152.42704
2006-05-03,-54.95991
2006-05-10,-62.98709
2006-05-17,216.14688
2006-05-24,6.14518
2006-05-31,8.87315
2006-06-07,-45.45080
2006-06-14,-2.90937
2006-06-21,-41.07110
2006-06-28,83.41874
2006-07-05,178.82675
2006-07-12,56.56881
2006-07-19,-28.86447
2006-07-26,45.97674
2006-08-02,-75.78496
2006-08-09,12.46452
2006-08-16,28.52960
2006-08-23,-123.50773
2006-08-30,90.36774
2006-09-06,-310.29862
2006-09-13,40.65901
2006-09-20,55.54094
2006-09-27,-128.43648
2006-10-04,-10.46670
2006-10-11,-27.73016
2006-10-18,135.06144
2006-10-25,-87.40518
2006-11-01,80.86806
2006-11-08,1.32621
2006-11-15,-79.22971
2006-11-22,-154.05721
2006-11-29,-82.96358
2006-12-06,62.05909
2006-12-13,8.91750
2006-12-20,-92.77389
2006-12-27,1.35232
2007-01-03,-27.49403
2007-01-10,-68.24147
2007-01-17,71.30859
2007-01-24,70.25019
2007-01-31,9.25869
2007-02-07,108.05931
2007-02-14,12.05304
2007-02-21,-3.76841
2007-02-28,-25.93470
2007-03-07,42.08115
2007-03-14,190.64412
2007-03-21,-15.59016
2007-03-28,-107.56366
2007-04-04,-90.75218
2007-04-11,-29.31494
2007-04-18,-37.15056
2007-04-25,-65.46648
2007-05-02,1.60704
2007-05-09,-119.22930
2007-05-16,-171.10561
2007-05-23,-103.24751
2007-05-30,-15.32878
2007-06-06,-32.39993
2007-06-13,-22.00719
2007-06-20,6.82033
2007-06-27,-166.87815
2007-07-04,112.56336
2007-07-11,-58.24298
2007-07-18,58.19597
2007-07-25,361.57397
2007-08-01,-92.00365
2007-08-08,-902.75471
2007-08-15,508.58682
2007-08-22,-218.08372
2007-08-29,-171.54869
2007-09-05,242.92430
2007-09-12,165.19747
2007-09-19,-117.39742
2007-09-26,-67.29177
2007-10-03,-233.29090
2007-10-10,291.07083
2007-10-17,-100.30640
2007-10-24,-141.95732
2007-10-31,-17.40307
2007-11-07,153.13551
2007-11-14,-232.71622
2007-11-21,148.53993
2007-11-28,-90.68502
2007-12-05,35.92385
2007-12-12,318.42679
2007-12-19,-75.61775
2008-01-02,27.75932
2008-01-09,-33.29924
2008-01-16,-41.60183
2008-01-30,-83.22914
2008-02-06,148.36548
2008-02-13,34.67150
2008-02-20,-16.69174
2008-02-27,176.54688
2008-03-05,-114.71351
2008-03-12,-141.60997
2008-03-19,-76.50473
2008-03-26,170.83282
2008-04-02,-149.50995
2008-04-09,188.63022
2008-04-16,46.56966
2008-05-07,-20.88604
2008-05-14,92.64865
2008-05-21,-114.97678
2008-05-28,98.23196
2008-06-04,-32.44093
2008-06-11,-17.21840
2008-06-18,-46.35397
2008-06-25,4.90381
2008-07-02,76.52657
2008-07-09,-0.01643
2008-07-16,167.79402
2008-07-23,-6.77739
2008-07-30,-26.42619
2008-08-06,-148.72853
2008-08-13,-25.78120
2008-08-20,-56.20841
2008-08-27,-302.28713
2008-09-03,-362.09576
2008-09-10,183.08081
2008-09-17,296.34553
2008-09-24,-348.71873
2008-10-01,-692.69619
2008-10-08,-252.36009
2008-10-15,-237.74687
2008-10-22,411.44069
2008-10-29,-47.42823
2008-11-05,-306.32673
2008-11-12,-6.32680
2008-11-19,162.71897
2008-11-26,-370.06865
2008-12-03,75.27456
2008-12-10,-1.65936
2009-01-07,640.37554
2009-01-14,-131.62829
2009-01-21,191.54798
2009-01-28,-115.98149
2009-02-04,139.24217
2009-02-11,-17.72052
2009-02-18,-78.09467
2009-02-25,42.20142
2009-03-04,204.80880
2009-03-11,-296.81369
2009-03-18,-367.50767
2009-03-25,-79.01632
2009-04-01,-67.07074
2009-04-08,162.70018
2009-04-15,143.05459
2009-04-22,82.24934
2009-04-29,-179.79249
2009-05-06,154.08577
2009-05-13,-150.38117
2009-05-20,-290.55200
2009-05-27,-119.57822
2009-06-03,-235.81343
2009-06-10,295.80619
2009-06-17,-108.36634
2009-06-24,59.96662
2009-07-01,-36.68777
2009-07-08,257.54650
2009-07-15,-50.26739
2009-07-22,-99.15567
2009-07-29,22.69247
2009-08-05,-47.37252
2009-08-12,244.62410
2009-08-19,-101.29955
2009-08-26,58.06782
2009-09-02,70.04312
2009-09-09,-167.36529
2009-09-16,-122.40639
2009-09-23,4.01557
2009-09-30,-177.02653
2009-10-07,50.53139
2009-10-14,107.63276
2009-10-21,112.35554
2009-10-28,82.47407
2009-11-04,48.50881
2009-11-11,-46.41952
2009-11-18,-148.87787
2009-11-25,73.14710
2009-12-02,86.99251
2009-12-09,-56.83892
2009-12-16,1.40163
2009-12-23,64.78973
2009-12-30,-194.66311
2010-01-06,85.66499
2010-01-13,201.29061
2010-01-20,78.57490
2010-01-27,26.62637
2010-02-03,-41.52867
2010-02-10,68.05904
2010-02-17,-97.52377
2010-02-24,-180.17784
2010-03-03,58.88139
2010-03-10,-18.66478
2010-03-17,-72.08987
2010-03-24,32.65502
2010-03-31,115.87344
2010-04-07,-63.24432
2010-04-14,36.61390
2010-04-21,-69.02894
2010-04-28,-173.96494
2010-05-05,66.67103
2010-05-12,-59.29066
2010-05-19,34.14105
2010-05-26,324.60241
2010-06-02,-184.31642
2010-06-09,267.97565
2010-06-16,-31.24640
2010-06-23,306.37490
2010-06-30,68.33162
2010-07-07,37.30813
2010-07-14,-102.05977
2010-07-21,27.94188
2010-07-28,-12.60798
2010-08-04,191.66273
2010-08-11,72.23456
2010-08-18,-29.61942
2010-08-25,52.91115
2010-09-01,58.75465
2010-09-08,158.81653
2010-09-15,-158.49412
2010-09-22,-141.39255
2010-09-29,-157.11702
2010-10-06,-27.95636
2010-10-13,-4.20781
2010-10-20,105.93605
2010-10-27,36.08765
2010-11-03,165.35054
2010-11-10,-38.85999
2010-11-17,25.41638
2010-11-24,-43.29651
2010-12-01,16.59513
2010-12-08,-87.81205
2010-12-15,-61.08586
2010-12-22,-77.93670
2010-12-29,216.97479
2011-01-05,121.23680
2011-01-12,252.88687
2011-01-19,-21.84789
2011-01-26,45.64264
2011-02-02,26.18804
2011-02-09,40.17958
2011-02-16,-144.58337
2011-02-23,-67.52060
2011-03-02,-72.05827
2011-03-09,-154.22253
2011-03-16,278.16605
2011-03-23,175.12244
2011-03-30,-200.32394
2011-04-06,68.20876
2011-04-13,-32.92550
2011-04-20,5.37576
2011-04-27,94.07390
2011-05-04,237.47580
2011-05-11,85.54835
2011-05-18,-59.52522
2011-05-25,-63.40440
2011-06-01,-86.74520
2011-06-08,124.85292
2011-06-15,-83.91544
2011-06-22,-44.53454
2011-06-29,47.66750
2011-07-06,-12.64582
2011-07-13,-20.05582
2011-07-20,-65.98703
2011-07-27,186.54904
2011-08-03,-527.64385
2011-08-10,803.34734
2011-08-17,45.79379
2011-08-24,208.47665
2011-08-31,-575.83267
2011-09-07,-8.93860
2011-09-14,-163.09892
2011-09-21,152.50296
2011-09-28,-206.78728
2011-10-05,358.88355
2011-10-12,36.96500
2011-10-19,13.71501
2011-10-26,71.24536
2011-11-02,209.33752
2011-11-09,21.41498
2011-11-16,-109.74278
2011-11-23,372.51268
2011-11-30,-111.95897
2011-12-07,27.86497
2011-12-14,-60.95780
2011-12-21,-5.76869
2011-12-28,-161.51394
2012-01-04,-85.57660
2012-01-11,27.22473
2012-01-18,-90.09645
2012-01-25,-91.99870
2012-02-01,-45.57489
2012-02-08,73.16117
2012-02-15,-269.66893
2012-02-22,-146.90785
2012-02-29,5.95229
2012-03-07,-122.43465
2012-03-14,7.19875
2012-03-21,62.48161
2012-03-28,2.83979
2012-04-04,81.41521
2012-04-11,45.86257
2012-04-18,-32.20597
2012-04-25,-121.56642
2012-05-02,-180.10329
2012-05-09,-173.34322
2012-05-16,-134.33882
2012-05-23,-111.74381
2012-05-30,262.49030
2012-06-06,-48.26624
2012-06-13,-60.61970
2012-06-20,48.53735
2012-06-27,-182.63572
2012-07-04,145.72313
2012-07-11,-159.30567
2012-07-18,-17.73568
2012-07-25,16.41708
2012-08-01,-49.89884
2012-08-08,40.11847
2012-08-15,121.83816
2012-08-22,78.78627
2012-08-29,-109.38302
2012-09-05,96.73516
2012-09-12,-71.17718
2012-09-19,78.11162
2012-09-26,-84.35109
2012-10-03,69.95429
2012-10-10,64.99600
2012-10-17,69.48141
2012-10-24,22.73897
2012-10-31,136.61507
2012-11-07,-16.01562
2012-11-14,22.07914
2012-11-21,-10.02940
2012-11-28,-52.22184
2012-12-05,-124.39442
2012-12-12,-63.94359
2012-12-19,-122.15553
2013-01-02,-168.69432
2013-01-09,-109.73448
2013-01-16,3.67852
2013-01-30,-186.19692
2013-02-06,86.70217
2013-02-13,74.55098
2013-02-20,59.35141
2013-02-27,-4.48031
2013-03-06,2.87236
2013-03-13,43.04664
2013-03-20,-26.40183
2013-03-27,-59.84305
2013-04-03,-38.03912
2013-04-10,238.75968
2013-04-17,-118.31358
2013-04-24,87.05152
2013-05-08,-201.37842
2013-05-15,49.61010
2013-05-22,-106.07565
2013-06-05,-119.35133
2013-06-12,-43.94771
2013-06-19,114.41668
2013-06-26,-18.47283
2013-07-03,61.30744
2013-07-10,9.27048
2013-07-17,-33.54423
2013-07-24,41.51649
2013-07-31,62.75451
2013-08-07,147.53161
2013-08-14,53.38908
2013-08-21,-36.21539
2013-08-28,134.00972
2013-09-04,-23.25950
2013-09-11,-134.75393
2013-09-18,113.92139
2013-09-25,69.41712
2013-10-02,70.46130
2013-10-09,-71.91446
2013-10-16,-16.26466
2013-10-23,95.80483
2013-10-30,114.87103
2013-11-06,-6.00796
2013-11-13,-44.71212
2013-11-20,-153.39406
2013-11-27,-70.31930
2013-12-04,-114.30638
2013-12-11,-103.68223
2014-01-08,-18.18945
2014-01-15,-133.31053
2014-02-05,103.86520
2014-02-12,-33.70489
2014-02-19,33.37830
2014-02-26,-94.47553
2014-03-05,-89.19052
2014-03-12,88.77739
2014-03-19,-24.19445
2014-03-26,97.95408
2014-04-02,-76.82806
2014-04-09,71.74419
2014-04-16,35.07080
2014-05-07,146.44089
2014-05-14,67.01150
2014-05-21,-15.47881
2014-05-28,29.23234
2014-06-04,146.22051
2014-06-11,14.44073
2014-06-18,-35.51801
2014-06-25,20.81777
2014-07-02,-20.86691
2014-07-09,99.62731
2014-07-16,8.37627
2014-07-23,51.25582
2014-07-30,-16.35211
2014-08-06,44.27698
2014-08-13,-48.04150
2014-08-20,21.94052
2014-08-27,-105.63167
2014-09-03,-16.51907
2014-09-10,-61.23045
2014-09-17,-93.99632
2014-09-24,17.25704
2014-10-01,82.95259
2014-10-08,-30.30376
2014-10-15,142.03760
2014-10-22,78.85794
2014-10-29,137.77752
2014-11-05,-119.29227
2014-11-12,-219.40627
2014-11-19,58.07073
2014-11-26,-114.36263
2014-12-03,70.89154
2014-12-10,5.56808
2015-01-07,518.82844
2015-01-14,228.23120
2015-01-21,501.01500
2015-01-28,150.14965
2015-02-04,-17.01745
2015-02-11,246.76970
2015-02-18,-18.21257
2015-02-25,-75.98630
2015-03-04,-227.30928
2015-03-11,125.75159
2015-03-18,140.73829
2015-03-25,112.10618
2015-04-01,79.35430
2015-04-08,-11.85426
2015-04-15,27.36832
2015-04-22,182.15510
2015-04-29,52.34442
2015-05-06,-80.41580
2015-05-13,70.54092
2015-05-20,-9.02343
2015-05-27,-139.35866
2015-06-03,-57.59749
2015-06-10,-88.83118
2015-06-17,66.64303
2015-06-24,-257.37350
2015-07-01,135.75595
2015-07-08,-171.58367
2015-07-15,51.94752
2015-07-22,-65.11295
2015-07-29,68.16428
2015-08-05,47.57521
2015-08-12,21.57320
2015-08-19,-39.70312
2015-08-26,-92.13459
2015-09-02,85.79361
2015-09-09,79.78877
2015-09-16,-210.56465
2015-09-23,26.69235
2015-09-30,-26.70200
2015-10-07,-218.66945
2015-10-14,23.98735
2015-10-21,-26.09248
2015-10-28,96.69752
2015-11-04,-67.59657
2015-11-11,-96.79845
2015-11-18,-31.60666
2015-11-25,-27.27166
2015-12-02,183.59547
2015-12-09,-90.58213
2015-12-16,-137.69638
2015-12-23,3.07557
2015-12-30,-88.90684
2016-01-06,-54.54503
2016-01-13,-128.74643
2016-01-20,232.18121
2016-01-27,155.11435
2016-02-03,51.28078
2016-02-10,165.29068
2016-02-17,-80.99394
2016-02-24,48.76346
2016-03-02,-16.34713
2016-03-09,82.50962
2016-03-16,34.69906
2016-03-23,-121.92598
2016-03-30,158.47231
2016-04-06,162.26238
2016-04-13,-68.06413
2016-04-20,37.10552
2016-04-27,160.93541
2016-05-04,-7.36012
2016-05-11,-115.33113
2016-05-18,-7.22596
2016-05-25,-54.15303
2016-06-01,241.28283
2016-06-08,-30.71109
2016-06-15,197.53938
2016-06-22,-436.13605
2016-06-29,-362.00568
2016-07-06,312.92786
2016-07-13,74.23537
2016-07-20,-62.29053
2016-07-27,91.62725
2016-08-03,80.20084
2016-08-10,28.36344
2016-08-17,10.87387
2016-08-24,203.70250
2016-08-31,-8.48077
2016-09-07,66.44457
2016-09-14,185.12800
2016-09-21,9.89042
2016-09-28,27.34611
2016-10-05,-240.87070
2016-10-12,-12.71036
2016-10-19,52.32425
2016-10-26,84.96947
2016-11-02,73.81904
2016-11-09,113.95539
2016-11-16,-199.88129
2016-11-23,-154.23958
2016-11-30,-22.05206
2016-12-07,-203.54037
2016-12-14,118.62878
2016-12-21,85.90882
2016-12-28,8.58850
2017-01-04,148.35693
2017-01-11,55.48711
2017-01-18,91.35279
2017-01-25,-114.46633
2017-02-01,59.17194
2017-02-08,41.30308
2017-02-15,-27.50839
2017-02-22,27.89995
2017-03-01,6.96430
2017-03-08,-1.40981
2017-03-15,-23.69823
2017-03-22,34.54029
2017-03-29,-55.15481
2017-04-05,-65.18065
2017-04-12,-51.82472
2017-04-19,-69.55217
2017-04-26,-77.58749
2017-05-03,33.41809
2017-05-10,-10.94784
2017-05-17,-51.02262
2017-05-24,-28.20764
2017-05-31,29.37440
2017-06-07,-61.01305
2017-06-14,-47.91007
2017-06-21,44.59604
2017-06-28,-37.61681
2017-07-05,-95.96388
2017-07-12,11.51484
2017-07-19,-61.26014
2017-07-26,86.95838
2017-08-02,87.01135
2017-08-09,-8.95926
2017-08-16,-108.44627
2017-08-23,-3.14433
2017-08-30,9.89292
2017-09-06,49.86451
2017-09-13,58.04666
2017-09-20,57.81171
2017-09-27,157.61636
2017-10-04,46.79089
2017-10-11,-27.95539
2017-10-18,-148.86084
2017-10-25,90.76236
2017-11-01,79.56009
2017-11-08,-34.41020
2017-11-15,-29.99344
2017-11-22,54.17374
2017-11-29,-15.09008
2017-12-06,138.83441
2017-12-13,32.73607
2017-12-20,-16.83442
2017-12-27,-32.19959
2018-01-03,-23.71407
2018-01-10,-36.89853
2018-01-17,-161.53763
2018-01-24,10.29760
2018-01-31,115.73038
2018-02-07,-111.55478
2018-02-14,-3.00860
2018-02-21,-87.44453
2018-02-28,23.74602
2018-03-07,-0.53575
2018-03-14,57.62827
2018-03-21,39.03263
2018-03-28,45.06254
2018-04-04,-89.32960
2018-04-11,20.89211
2018-04-18,89.23846
2018-04-25,-32.13993
2018-05-02,-109.17576
2018-05-09,-28.57903
2018-05-16,15.89845
2018-05-23,-69.95437
2018-05-30,89.47850
2018-06-06,67.28826
2018-06-13,42.22239
2018-06-20,42.15901
2018-06-27,32.20150
2018-07-04,46.69523
2018-07-11,-3.19976
2018-07-18,67.66460
2018-07-25,-38.06949
2018-08-01,18.03907
2018-08-08,-63.61028
2018-08-15,96.56682
2018-08-22,15.43316
2018-08-29,-50.60508
2018-09-05,-6.25920
2018-09-12,-6.39881
2018-09-19,28.65938
2018-09-26,64.77808
2018-10-03,113.54868
2018-10-10,27.81695
2018-10-17,-18.39422
2018-10-24,45.11355
2018-10-31,89.34095
2018-11-07,-100.65376
2018-11-14,54.59331
2018-11-21,-119.37830
2018-11-28,-9.10178
2018-12-05,-47.54919
2018-12-12,-3.01432
2018-12-19,-70.34361
2019-01-02,226.13541
2019-01-09,15.82979
2019-01-16,55.04776
2019-01-30,80.15187
2019-02-06,-58.56039
2019-02-13,-23.73883
2019-02-20,20.11776
2019-02-27,36.92230
2019-03-06,-56.57896
2019-03-13,159.87275
2019-03-20,-30.14495
2019-03-27,47.32113
2019-04-03,-11.68304
2019-04-10,-40.84028
2019-04-17,66.29165
2019-04-24,23.01446
2019-05-08,-12.18534
2019-05-15,-43.77539
2019-05-22,12.25827
2019-06-05,-21.25644
2019-06-12,-64.97278
2019-06-19,61.72074
2019-06-26,-21.02665
2019-07-03,-20.27094
2019-07-10,-42.44092
2019-07-17,50.52924
2019-07-24,-15.42343
2019-07-31,-41.15538
2019-08-07,-14.55148
2019-08-14,15.23770
2019-08-21,-32.04210
2019-08-28,80.16671
2019-09-04,-76.17962
2019-09-11,42.65224
2019-09-18,69.82950
2019-09-25,50.21802
2019-10-02,77.02341
2019-10-09,93.71360
2019-10-16,-53.41535
2019-10-23,-18.01087
2019-10-30,37.43703
2019-11-06,7.15650
2019-11-13,-45.04928
2019-11-20,62.38483
2019-11-27,-52.79025
2019-12-04,-41.62069
2019-12-11,34.45509
```

</details>

### Recent ECB comparison

<details>
<summary>272 rows · crossECB.csv</summary>

```csv
signal_date,gross_bp
2021-04-07,87.61118
2021-04-14,-41.31868
2021-04-21,-2.36838
2021-04-28,26.55797
2021-05-05,-20.12665
2021-05-12,10.54331
2021-05-19,-19.58382
2021-05-26,-27.96801
2021-06-02,45.12071
2021-06-09,54.08461
2021-06-16,44.66281
2021-06-23,-48.63503
2021-06-30,-119.36548
2021-07-07,29.93662
2021-07-14,-29.20511
2021-07-21,4.06044
2021-07-28,-14.69079
2021-08-04,87.11981
2021-08-11,-187.38805
2021-08-18,93.03851
2021-08-25,61.59972
2021-09-01,-3.88934
2021-09-08,63.58845
2021-09-15,45.81201
2021-09-22,100.72759
2021-09-29,65.71815
2021-10-06,59.57066
2021-10-13,-15.69966
2021-10-20,23.70809
2021-10-27,88.85022
2021-11-03,106.08291
2021-11-10,-24.19773
2021-11-17,-105.74702
2021-11-24,-137.79330
2021-12-01,60.65761
2021-12-08,107.95128
2021-12-15,-12.61074
2021-12-22,31.70071
2021-12-29,-18.43741
2022-01-05,5.08221
2022-01-12,14.74994
2022-01-19,20.53236
2022-01-26,35.90292
2022-02-02,94.63116
2022-02-09,-6.04566
2022-02-16,69.73599
2022-02-23,-80.71817
2022-03-02,-101.43349
2022-03-09,15.55785
2022-03-16,-149.26114
2022-03-23,19.44068
2022-03-30,-111.92624
2022-04-06,-75.62985
2022-04-13,-200.44407
2022-04-20,142.74613
2022-04-27,36.92060
2022-05-04,-225.80873
2022-05-11,147.51935
2022-05-18,128.00103
2022-05-25,176.52036
2022-06-01,-31.33861
2022-06-08,318.80121
2022-06-15,-166.23903
2022-06-22,-28.29571
2022-06-29,47.91477
2022-07-06,-93.41250
2022-07-13,48.64414
2022-07-20,-100.31104
2022-07-27,23.31157
2022-08-03,-98.68032
2022-08-10,142.35738
2022-08-17,66.04225
2022-08-24,20.45145
2022-08-31,-47.59091
2022-09-07,-5.77309
2022-09-14,140.33358
2022-09-21,-244.93364
2022-09-28,165.04478
2022-10-05,-84.78861
2022-10-12,109.34682
2022-10-19,94.28566
2022-10-26,213.48961
2022-11-02,-26.25401
2022-11-09,-183.88534
2022-11-16,-196.03380
2022-11-23,-95.46278
2022-11-30,-28.69842
2022-12-07,-57.47214
2022-12-14,56.39752
2022-12-21,104.46227
2022-12-28,34.01633
2023-01-04,-103.27028
2023-01-11,71.19001
2023-01-18,-304.17975
2023-01-25,-26.98932
2023-02-01,127.55861
2023-02-08,80.85507
2023-02-15,1.20473
2023-02-22,-34.62032
2023-03-01,-78.30643
2023-03-08,44.69406
2023-03-15,-42.47512
2023-03-22,50.04932
2023-03-29,-70.38436
2023-04-05,-4.42410
2023-04-12,-20.36786
2023-04-19,13.51521
2023-04-26,-1.38628
2023-05-03,100.34763
2023-05-10,-90.59081
2023-05-17,54.70083
2023-05-24,-3.41922
2023-05-31,-0.52892
2023-06-07,17.35246
2023-06-14,-31.45015
2023-06-21,-14.47532
2023-06-28,-1.58584
2023-07-05,160.28216
2023-07-12,-61.64067
2023-07-19,-30.05787
2023-07-26,92.79122
2023-08-02,10.86596
2023-08-09,-142.12306
2023-08-16,18.56762
2023-08-23,29.53457
2023-08-30,-23.33431
2023-09-06,46.11562
2023-09-13,-106.80831
2023-09-20,-103.58065
2023-09-27,90.84805
2023-10-04,57.23340
2023-10-11,225.35991
2023-10-18,-29.82928
2023-10-25,132.12181
2023-11-01,-2.57325
2023-11-08,-89.15010
2023-11-15,-11.06268
2023-11-22,-76.90734
2023-11-29,81.25443
2023-12-06,-100.60601
2023-12-13,88.59804
2023-12-20,-72.77362
2023-12-27,152.10455
2024-01-03,61.15318
2024-01-10,122.19962
2024-01-17,2.09142
2024-01-24,-27.24384
2024-01-31,-60.63055
2024-02-07,-9.52897
2024-02-14,-19.97702
2024-02-21,116.30548
2024-02-28,7.91366
2024-03-06,-29.42499
2024-03-13,44.39047
2024-03-20,-59.02781
2024-03-27,-71.42845
2024-04-03,27.74862
2024-04-10,58.59114
2024-04-17,25.64128
2024-04-24,43.76397
2024-05-08,46.22127
2024-05-15,-37.24858
2024-05-22,33.83750
2024-06-05,-27.76912
2024-06-12,-0.26902
2024-06-19,47.38124
2024-06-26,11.69816
2024-07-03,-71.91846
2024-07-10,241.54704
2024-07-17,-6.80945
2024-07-24,-0.37339
2024-07-31,-258.12775
2024-08-07,149.46086
2024-08-14,37.08662
2024-08-21,-79.60390
2024-08-28,33.18103
2024-09-04,69.28924
2024-09-11,23.85000
2024-09-18,120.63201
2024-09-25,66.98827
2024-10-02,110.23856
2024-10-09,-10.17490
2024-10-16,-120.35858
2024-10-23,-46.02572
2024-10-30,33.40221
2024-11-06,-150.80389
2024-11-13,43.38612
2024-11-20,34.88295
2024-11-27,-64.69519
2024-12-04,33.95166
2024-12-11,-8.58401
2025-01-08,6.88798
2025-01-15,65.27473
2025-02-05,100.75761
2025-02-12,-158.60972
2025-02-19,-23.59131
2025-02-26,-33.50322
2025-03-05,-69.37903
2025-03-12,-2.71140
2025-03-19,62.98271
2025-03-26,-88.62802
2025-04-02,112.84065
2025-04-09,86.97342
2025-04-16,93.37780
2025-05-07,-34.87061
2025-05-14,99.18883
2025-05-21,-48.97448
2025-05-28,16.69913
2025-06-04,11.04790
2025-06-11,45.07996
2025-06-18,-55.62570
2025-06-25,-33.68250
2025-07-02,-37.87511
2025-07-09,-9.64483
2025-07-16,46.05349
2025-07-23,29.94125
2025-07-30,106.49198
2025-08-06,92.91835
2025-08-13,57.67030
2025-08-20,82.71048
2025-08-27,9.93548
2025-09-03,8.51982
2025-09-10,-58.93991
2025-09-17,46.49402
2025-09-24,10.84987
2025-10-01,105.39074
2025-10-08,90.14435
2025-10-15,7.01746
2025-10-22,-1.96784
2025-10-29,88.28279
2025-11-05,19.40297
2025-11-12,-61.27441
2025-11-19,72.73620
2025-11-26,47.36431
2025-12-03,-107.45488
2025-12-10,41.88275
2026-01-07,-18.15954
2026-01-14,-66.98188
2026-01-21,-81.58106
2026-01-28,93.36013
2026-02-04,-77.45974
2026-02-11,60.51392
2026-02-18,-46.24350
2026-02-25,-3.71803
2026-03-04,-40.19778
2026-03-11,71.05580
2026-03-18,48.03322
2026-03-25,-54.75246
2026-04-01,136.19594
2026-04-08,41.95189
2026-04-15,64.89607
2026-04-22,69.59243
2026-04-29,-102.18119
2026-05-06,11.11049
2026-05-13,50.78510
2026-05-20,28.90798
2026-05-27,-0.16583
2026-06-03,-59.28155
2026-06-10,34.77702
2026-06-17,-7.66028
2026-06-24,26.00495
2026-07-01,67.04003
2026-07-08,67.29726
2026-07-15,-20.38577
2026-07-22,-36.01785
2026-07-29,6.63307
2026-08-05,84.43518
2026-08-12,22.99997
2026-08-19,20.92913
2026-08-26,-1.61949
2026-09-02,27.98906
2026-09-09,-15.06530
```

</details>

### Regime observations

<details>
<summary>1,862 rows · regimes.csv</summary>

```csv
date,pair,weight,vol,trend,policy,cpi,week,month,hour,protect,period
2021-04-07 15:00:00,NZDCAD,0.19950,,extended,flat,,96.93601,-19.37607,-20.26028,-20.26028,early
2021-04-07 15:00:00,NZDCHF,0.19950,,new,flat,,125.62663,106.12731,-0.69081,-0.69081,early
2021-04-07 15:00:00,NZDUSD,0.00000,,extended,flat,accelerating,176.21011,264.03107,-22.78212,-22.78212,early
2021-04-07 15:00:00,EURNZD,0.00000,,new,flat,,104.44967,169.30524,-9.27416,-9.27416,early
2021-04-07 15:00:00,AUDCAD,0.19950,,extended,flat,,57.00974,-123.15652,-18.97089,-18.97089,early
2021-04-07 15:00:00,AUDCHF,0.00000,,new,flat,,86.22715,2.47398,1.06041,1.06041,early
2021-04-07 15:00:00,CADJPY,0.00000,,extended,flat,,-11.49558,-246.53336,-7.47642,-7.47642,early
2021-04-14 15:00:00,GBPCHF,0.19950,rising,new,flat,,37.64710,,-6.28634,-6.28634,early
2021-04-14 15:00:00,EURGBP,0.19950,falling,new,flat,,56.06428,,-7.36988,-7.36988,early
2021-04-14 15:00:00,CADCHF,0.19950,rising,new,flat,,-42.12821,,-4.06835,-4.06835,early
2021-04-14 15:00:00,NZDCHF,0.00000,falling,new,flat,,23.24324,,-7.35250,-7.35250,early
2021-04-14 15:00:00,GBPJPY,0.00000,rising,new,flat,,27.75457,,-7.45588,-7.45588,early
2021-04-14 15:00:00,EURCAD,0.00000,falling,new,flat,,-24.12546,,-5.27131,-5.27131,early
2021-04-14 15:00:00,EURNZD,0.00000,rising,new,flat,,41.36198,,-8.53586,-8.53586,early
2021-04-21 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,-40.12652,37.01740,4.99123,4.99123,early
2021-04-21 15:00:00,NZDCAD,0.19950,rising,new,flat,,64.00548,358.16018,-1.94346,-1.94346,early
2021-04-21 15:00:00,NZDJPY,0.00000,falling,extended,flat,,-105.38635,-24.21200,8.78588,8.78588,early
2021-04-21 15:00:00,USDCHF,0.19950,falling,new,flat,accelerating,-45.75741,-179.13391,1.90902,1.90902,early
2021-04-21 15:00:00,GBPNZD,0.00000,falling,new,flat,,-54.05257,202.79100,0.28467,0.28467,early
2021-04-21 15:00:00,EURUSD,0.00000,falling,new,flat,accelerating,-53.70653,-150.68886,-1.08034,-1.08034,early
2021-04-21 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,-16.81468,1.80555,-0.06448,-0.06448,early
2021-04-28 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,42.48377,-67.57340,-33.62493,-33.62493,early
2021-04-28 15:00:00,USDCHF,0.19950,falling,new,flat,accelerating,5.31357,-167.25117,-39.28703,-27.56119,early
2021-04-28 15:00:00,EURUSD,0.00000,falling,new,flat,accelerating,79.50183,-86.99035,-26.20268,-26.20268,early
2021-04-28 15:00:00,GBPNZD,0.19950,falling,new,flat,,40.27526,84.51791,-11.65680,-11.65680,early
2021-04-28 15:00:00,GBPCHF,0.00000,falling,new,flat,,3.14936,-15.76169,-17.71793,-17.71793,early
2021-04-28 15:00:00,EURGBP,0.00000,rising,new,flat,,77.36446,65.14268,-4.48593,-4.48593,early
2021-04-28 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,24.16791,31.52655,-32.69993,-33.66548,early
2021-05-19 15:00:00,CADJPY,0.19950,falling,extended,flat,,-13.60752,-39.66003,-13.61678,-13.61678,early
2021-05-19 15:00:00,NZDCAD,0.19950,falling,extended,flat,,162.97651,3.16488,1.66902,1.66902,early
2021-05-19 15:00:00,AUDCAD,0.00000,falling,extended,flat,,5.33262,7.46488,-8.53447,-8.53447,early
2021-05-19 15:00:00,USDCAD,0.00000,falling,extended,flat,accelerating,18.09768,61.92506,27.83280,27.83280,early
2021-05-19 15:00:00,CHFJPY,0.19950,falling,new,flat,,-65.60241,-120.96673,-3.51858,-3.51858,early
2021-05-19 15:00:00,NZDCHF,0.00000,falling,new,flat,,110.89067,-78.04236,11.28215,11.28215,early
2021-05-19 15:00:00,EURJPY,0.00000,falling,extended,flat,,-21.46533,-21.16490,-6.24706,-6.24706,early
2021-05-26 15:00:00,AUDCAD,0.19950,falling,extended,flat,,-41.93774,-59.62027,5.59776,5.59776,early
2021-05-26 15:00:00,AUDCHF,0.19950,falling,extended,flat,,18.69227,14.38177,1.43921,1.43921,early
2021-05-26 15:00:00,CADJPY,0.19950,falling,extended,flat,,-97.76113,-16.08297,1.11006,1.11006,early
2021-05-26 15:00:00,USDCAD,0.00000,falling,extended,flat,accelerating,-52.56548,142.92252,4.16944,4.16944,early
2021-05-26 15:00:00,CHFJPY,0.00000,falling,extended,flat,,-37.55815,56.49966,-3.49557,-3.49557,early
2021-05-26 15:00:00,GBPAUD,0.00000,falling,extended,flat,,-22.96344,-93.22233,5.42549,5.42549,early
2021-05-26 15:00:00,USDCHF,0.00000,falling,new,flat,accelerating,7.63042,215.95350,-0.22287,-0.22287,early
2021-06-02 15:00:00,GBPJPY,0.19950,rising,extended,flat,,35.94511,134.47895,8.10933,8.10933,early
2021-06-02 15:00:00,EURJPY,0.19950,falling,extended,flat,,22.17549,172.25761,6.49959,6.49959,early
2021-06-02 15:00:00,CHFJPY,0.00000,rising,extended,flat,,-26.18659,168.36284,3.27761,3.27761,early
2021-06-02 15:00:00,CADJPY,0.00000,falling,extended,flat,,42.96344,160.67718,-8.24448,-8.24448,early
2021-06-02 15:00:00,GBPAUD,0.19950,falling,extended,flat,,10.12041,-70.17745,6.58861,6.58861,early
2021-06-02 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,37.45587,264.96870,3.45642,3.45642,early
2021-06-02 15:00:00,EURAUD,0.00000,falling,new,flat,,-3.42669,-32.31645,5.14092,5.14092,early
2021-06-16 15:00:00,CHFJPY,0.19950,falling,extended,flat,,111.86397,169.93253,30.46848,30.46848,early
2021-06-16 15:00:00,USDJPY,0.19950,falling,new,flat,accelerating,-88.97565,-14.64202,-56.60875,-43.77622,early
2021-06-16 15:00:00,EURCHF,0.19950,falling,extended,flat,,61.28713,-59.26318,0.04591,0.04591,early
2021-06-16 15:00:00,GBPJPY,0.00000,falling,extended,flat,,5.48463,168.28876,18.86841,18.86841,early
2021-06-16 15:00:00,EURUSD,0.00000,falling,new,flat,accelerating,-139.52304,-244.25277,-86.31787,-64.44958,early
2021-06-16 15:00:00,NZDCHF,0.00000,falling,extended,flat,,81.05563,17.04128,-44.62547,-34.11162,early
2021-06-16 15:00:00,AUDJPY,0.00000,falling,new,flat,,72.25379,304.96927,71.99339,57.53570,early
2021-06-23 15:00:00,NZDUSD,0.19950,rising,new,flat,accelerating,-114.41805,-127.82619,-23.87243,-23.87243,early
2021-06-23 15:00:00,USDCHF,0.19950,rising,new,flat,accelerating,-90.91885,-10.30037,-20.39325,-20.39325,early
2021-06-23 15:00:00,EURUSD,0.00000,rising,new,flat,accelerating,-85.38369,-128.01145,-21.67346,-21.67346,early
2021-06-23 15:00:00,GBPNZD,0.19950,falling,new,flat,,8.36164,76.27094,-11.31253,-11.31253,early
2021-06-23 15:00:00,AUDUSD,0.00000,rising,new,flat,accelerating,-122.44875,-311.18886,-21.34894,-21.34894,early
2021-06-23 15:00:00,NZDCAD,0.00000,falling,new,flat,,-18.23607,77.19163,-4.49721,-4.49721,early
2021-06-23 15:00:00,NZDJPY,0.00000,rising,new,flat,,-97.60372,-185.22750,-14.37764,-14.37764,early
2021-06-30 15:00:00,NZDUSD,0.19950,rising,new,flat,accelerating,49.10502,-65.56222,15.83537,15.83537,early
2021-06-30 15:00:00,AUDUSD,0.19950,rising,new,flat,accelerating,-15.21999,-199.28171,3.53529,3.53529,early
2021-06-30 15:00:00,EURUSD,0.00000,rising,new,flat,accelerating,-38.47541,-33.13921,8.69308,8.69308,early
2021-06-30 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,0.86458,129.98214,0.75647,0.75647,early
2021-06-30 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,-82.52932,-127.20199,6.00572,6.00572,early
2021-06-30 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,-10.00080,56.19494,19.99160,19.99160,early
2021-06-30 15:00:00,NZDJPY,0.19950,rising,new,flat,,10.89918,-153.98024,18.97105,18.97105,early
2021-07-07 15:00:00,USDCAD,0.19950,rising,new,flat,accelerating,-12.38474,-34.91756,17.82909,17.82909,early
2021-07-07 15:00:00,AUDUSD,0.19950,rising,new,flat,accelerating,-21.19970,-141.21649,-1.53652,-1.53652,early
2021-07-07 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,106.15280,211.40220,-2.37770,-2.37770,early
2021-07-07 15:00:00,EURUSD,0.00000,rising,new,flat,accelerating,19.12937,33.15687,-6.52377,-6.52377,early
2021-07-07 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,44.05883,86.63063,5.36543,5.36543,early
2021-07-07 15:00:00,CADJPY,0.19950,rising,new,flat,,-65.22440,-143.48592,16.95969,16.95969,early
2021-07-07 15:00:00,NZDUSD,0.00000,rising,new,flat,accelerating,17.59617,52.90867,-0.14260,-0.14260,early
2021-07-14 15:00:00,AUDUSD,0.19950,rising,extended,flat,accelerating,-152.32042,-128.48979,14.66138,14.66138,early
2021-07-14 15:00:00,AUDJPY,0.19950,rising,new,flat,,-135.36482,-89.83469,8.51737,8.51737,early
2021-07-14 15:00:00,USDCAD,0.19950,rising,new,flat,accelerating,-13.88462,6.78973,13.57486,13.57486,early
2021-07-14 15:00:00,EURUSD,0.00000,rising,new,flat,accelerating,-23.28171,-75.28948,7.94886,7.94886,early
2021-07-14 15:00:00,CADJPY,0.00000,rising,new,flat,,2.84471,45.41850,7.96631,7.96631,early
2021-07-14 15:00:00,EURJPY,0.00000,rising,new,flat,,-5.99590,-36.64643,2.03646,2.03646,early
2021-07-14 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,-26.39891,-66.02984,11.03228,11.03228,early
2021-07-21 15:00:00,AUDJPY,0.19950,rising,new,flat,,-24.69747,-193.33448,9.86680,9.86680,early
2021-07-21 15:00:00,AUDUSD,0.19950,falling,extended,flat,accelerating,-10.54160,-165.93540,6.18568,6.18568,early
2021-07-21 15:00:00,AUDCHF,0.00000,rising,extended,flat,,-60.16061,-165.37941,-1.11074,-1.11074,early
2021-07-21 15:00:00,CADJPY,0.19950,rising,new,flat,,-32.47774,-105.22199,-15.35924,-15.35924,early
2021-07-21 15:00:00,GBPJPY,0.00000,rising,new,flat,,123.52502,11.55451,22.06233,22.06233,early
2021-07-21 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,-18.40330,-78.08010,-19.13792,-19.13792,early
2021-07-21 15:00:00,CADCHF,0.00000,rising,new,flat,,-67.51109,-77.83208,-25.61563,-25.61563,early
2021-07-28 15:00:00,AUDCHF,0.19950,rising,extended,flat,,-39.93511,-110.11347,-1.48992,-1.48992,early
2021-07-28 15:00:00,AUDJPY,0.19950,rising,extended,flat,,-15.46695,-115.96405,15.45500,15.45500,early
2021-07-28 15:00:00,GBPAUD,0.00000,falling,extended,flat,,22.59780,3.89071,16.48597,16.48597,early
2021-07-28 15:00:00,CADCHF,0.19950,rising,new,flat,,-73.16432,-45.14680,-9.28409,-9.28409,early
2021-07-28 15:00:00,CADJPY,0.00000,rising,new,flat,,-48.62849,-50.92272,7.98996,7.98996,early
2021-07-28 15:00:00,AUDUSD,0.00000,falling,extended,flat,accelerating,42.84523,-113.32419,34.09114,34.09114,early
2021-07-28 15:00:00,NZDCHF,0.00000,rising,extended,flat,,85.38929,48.36674,-1.73721,-1.73721,early
2021-08-04 15:00:00,AUDCHF,0.19950,rising,extended,flat,,163.94418,79.71138,4.11369,4.11369,early
2021-08-04 15:00:00,CADCHF,0.19950,rising,extended,flat,,201.28579,43.89383,6.58123,6.58123,early
2021-08-04 15:00:00,AUDJPY,0.19950,rising,extended,flat,,85.69455,38.93099,3.71494,3.71494,early
2021-08-04 15:00:00,GBPAUD,0.00000,falling,extended,flat,,25.12144,72.77560,17.31893,17.31893,early
2021-08-04 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,171.27923,95.03112,3.80833,3.80833,early
2021-08-04 15:00:00,AUDNZD,0.00000,rising,extended,flat,,-3.53516,-41.68916,8.11987,8.11987,early
2021-08-04 15:00:00,EURCHF,0.00000,rising,extended,flat,,81.64561,101.31893,0.18642,0.18642,early
2021-08-11 15:00:00,AUDNZD,0.19950,rising,,flat,,35.43828,-75.97268,5.59036,5.59036,early
2021-08-11 15:00:00,AUDUSD,0.19950,falling,,flat,accelerating,-189.76603,-6.17286,5.08595,5.08595,early
2021-08-11 15:00:00,GBPAUD,0.00000,falling,,flat,,-104.29394,67.79144,1.01037,1.01037,early
2021-08-11 15:00:00,AUDCAD,0.00000,rising,,flat,,-90.90229,125.46270,-4.60580,-4.60580,early
2021-08-11 15:00:00,AUDJPY,0.00000,rising,,flat,,-238.86461,-19.04821,0.61387,0.61387,early
2021-08-11 15:00:00,EURNZD,0.19950,falling,,flat,,195.13960,-0.69040,5.10275,5.10275,early
2021-08-11 15:00:00,NZDCHF,0.00000,falling,,flat,,264.11256,-73.95678,-1.07804,-1.07804,early
2021-08-18 15:00:00,GBPAUD,0.19950,falling,extended,flat,,60.46540,58.26843,-2.05241,-2.05241,early
2021-08-18 15:00:00,AUDJPY,0.19950,falling,extended,flat,,52.67295,74.53840,-7.85892,-7.85892,early
2021-08-18 15:00:00,GBPNZD,0.19950,falling,new,flat,,125.86870,242.55417,-13.68061,-13.68061,early
2021-08-18 15:00:00,AUDCHF,0.00000,rising,extended,flat,,-4.89467,139.79968,-12.79831,-12.79831,early
2021-08-18 15:00:00,AUDUSD,0.00000,rising,extended,flat,accelerating,42.06961,122.40509,5.39072,5.39072,early
2021-08-18 15:00:00,NZDJPY,0.00000,falling,extended,flat,,118.08667,259.40270,-19.67672,-19.67672,early
2021-08-18 15:00:00,EURGBP,0.00000,falling,extended,flat,,65.33981,29.56118,1.99716,1.99716,early
2021-08-25 15:00:00,AUDNZD,0.19950,falling,extended,flat,,-8.29424,-98.48738,-7.71572,-7.71572,early
2021-08-25 15:00:00,GBPNZD,0.19950,falling,new,flat,,-99.83368,-134.10574,4.03438,4.03438,early
2021-08-25 15:00:00,AUDJPY,0.19950,rising,extended,flat,,139.42810,-43.56076,11.25739,11.25739,early
2021-08-25 15:00:00,GBPJPY,0.00000,falling,extended,flat,,48.39505,-78.95718,23.51110,23.51110,early
2021-08-25 15:00:00,AUDUSD,0.00000,rising,extended,flat,accelerating,140.50569,-3.85476,16.10428,16.10428,early
2021-08-25 15:00:00,GBPUSD,0.00000,rising,extended,flat,accelerating,49.28912,-39.35820,28.05775,28.05775,early
2021-08-25 15:00:00,AUDCHF,0.00000,rising,extended,flat,,149.88974,90.72567,15.06421,15.06421,early
2021-09-01 15:00:00,GBPNZD,0.19950,falling,new,flat,,-57.82993,25.54411,-10.58437,-10.58437,early
2021-09-01 15:00:00,NZDCHF,0.19950,falling,new,flat,,-119.10532,78.35381,-6.88428,-6.88428,early
2021-09-01 15:00:00,NZDCAD,0.00000,rising,extended,flat,,-90.15382,177.98715,-2.01871,-2.01871,early
2021-09-01 15:00:00,EURGBP,0.19950,falling,new,flat,,7.79950,-55.41048,-4.48005,-4.48005,early
2021-09-01 15:00:00,EURCHF,0.00000,rising,new,flat,,-53.32929,-2.44491,-1.84544,-1.84544,early
2021-09-01 15:00:00,GBPUSD,0.00000,falling,extended,flat,accelerating,-19.16335,-258.50685,-14.43127,-14.43127,early
2021-09-01 15:00:00,USDCHF,0.00000,falling,extended,flat,accelerating,-80.31647,-205.83583,-11.91830,-11.91830,early
2021-09-08 15:00:00,EURCAD,0.19950,rising,new,flat,,26.09114,286.69552,-5.17139,-5.17139,early
2021-09-08 15:00:00,NZDCAD,0.19950,rising,extended,flat,,8.83984,316.03326,-11.39224,-11.39224,early
2021-09-08 15:00:00,CADJPY,0.00000,rising,extended,flat,,-63.41541,143.78065,-11.49359,-11.49359,early
2021-09-08 15:00:00,USDCAD,0.00000,rising,extended,flat,accelerating,20.32718,52.06482,-5.71737,-5.71737,early
2021-09-08 15:00:00,CADCHF,0.00000,rising,extended,flat,,-4.12740,119.97888,-3.43879,-3.43879,early
2021-09-08 15:00:00,EURGBP,0.19950,falling,new,flat,,57.98810,90.48671,8.50127,8.50127,early
2021-09-08 15:00:00,AUDCAD,0.00000,rising,new,flat,,81.66820,205.16174,-4.81592,-4.81592,early
2021-09-15 15:00:00,NZDCAD,0.19950,falling,new,flat,,42.64090,374.35314,12.23663,12.23663,early
2021-09-15 15:00:00,NZDCHF,0.19950,falling,new,flat,,74.44518,141.75997,-7.50107,-7.50107,early
2021-09-15 15:00:00,NZDUSD,0.00000,falling,new,flat,accelerating,104.43590,211.12417,-7.74266,-7.74266,early
2021-09-15 15:00:00,GBPNZD,0.00000,falling,new,flat,,-17.42026,72.15760,0.05134,0.05134,early
2021-09-15 15:00:00,NZDJPY,0.00000,falling,new,flat,,86.06817,-155.25962,-3.60295,-3.60295,early
2021-09-15 15:00:00,EURNZD,0.00000,falling,new,flat,,42.21929,2.73600,-2.40560,-2.40560,early
2021-09-15 15:00:00,AUDNZD,0.00000,falling,extended,flat,,20.44485,274.85217,6.15913,6.15913,early
2021-09-22 15:00:00,NZDCAD,0.19950,falling,extended,flat,,216.66023,84.64810,10.61316,10.61316,early
2021-09-22 15:00:00,NZDCHF,0.19950,falling,new,flat,,109.16953,-211.35500,-4.24124,-4.24124,early
2021-09-22 15:00:00,GBPNZD,0.00000,falling,extended,flat,,59.81617,-128.05923,-2.36587,-2.36587,early
2021-09-22 15:00:00,CADJPY,0.19950,falling,extended,flat,,187.87865,738.50696,-7.26090,-7.26090,early
2021-09-22 15:00:00,CHFJPY,0.00000,falling,extended,flat,,80.04401,441.98360,-22.51068,-22.51068,early
2021-09-22 15:00:00,EURNZD,0.00000,falling,extended,flat,,121.39904,-320.59771,-2.51524,-2.51524,early
2021-09-22 15:00:00,GBPJPY,0.00000,falling,extended,flat,,31.09210,525.67306,-20.19292,-20.19292,early
2021-09-29 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,58.85080,435.28934,,,early
2021-09-29 15:00:00,GBPUSD,0.19950,rising,extended,flat,accelerating,95.39400,221.52642,,,early
2021-09-29 15:00:00,AUDUSD,0.00000,falling,extended,flat,accelerating,93.45474,443.35335,,,early
2021-09-29 15:00:00,USDCHF,0.00000,falling,new,flat,accelerating,58.92560,165.51528,,,early
2021-09-29 15:00:00,EURUSD,0.00000,falling,extended,flat,accelerating,-58.04178,-9.82268,,,early
2021-09-29 15:00:00,NZDCAD,0.19950,falling,new,flat,,-47.89229,106.96868,,,early
2021-09-29 15:00:00,USDJPY,0.00000,falling,new,flat,accelerating,43.77747,-170.40552,,,early
2021-10-06 15:00:00,NZDCAD,0.19950,falling,new,flat,,-67.15973,165.58544,-11.47124,-11.47124,early
2021-10-06 15:00:00,EURCAD,0.19950,falling,new,flat,,-110.92869,-121.27976,-7.79386,-7.79386,early
2021-10-06 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,64.18739,322.08032,8.68231,8.68231,early
2021-10-06 15:00:00,EURUSD,0.00000,falling,new,flat,accelerating,20.24923,35.02085,12.56031,12.56031,early
2021-10-06 15:00:00,AUDCAD,0.00000,falling,new,flat,,24.00372,79.96996,4.64265,4.64265,early
2021-10-06 15:00:00,GBPCAD,0.00000,falling,new,flat,,-73.89630,-88.47603,-3.94414,-3.94414,early
2021-10-06 15:00:00,NZDCHF,0.00000,falling,new,flat,,41.85474,148.11302,-1.09144,-1.09144,early
2021-10-13 15:00:00,CADJPY,0.19950,rising,new,flat,,-165.37395,-43.78530,11.51884,11.51884,early
2021-10-13 15:00:00,AUDJPY,0.19950,rising,new,flat,,-256.10652,-19.70562,7.17274,7.17274,early
2021-10-13 15:00:00,EURCAD,0.19950,falling,new,flat,,-34.01115,-49.97853,14.33819,14.33819,early
2021-10-13 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,-66.21814,-35.97379,19.78157,19.78157,early
2021-10-13 15:00:00,NZDCAD,0.00000,falling,new,against,,247.06414,180.08504,8.60367,8.60367,early
2021-10-13 15:00:00,GBPCAD,0.00000,falling,new,flat,,29.24258,-132.58570,4.41488,4.41488,early
2021-10-13 15:00:00,CHFJPY,0.00000,rising,new,flat,,-133.94188,-141.58776,-5.71195,-5.71195,early
2021-10-20 15:00:00,CADJPY,0.19950,falling,new,flat,,51.38618,188.98801,-5.93472,-5.93472,early
2021-10-20 15:00:00,AUDJPY,0.19950,falling,new,flat,,39.11158,294.13450,-13.98275,-13.98275,early
2021-10-20 15:00:00,NZDJPY,0.00000,rising,extended,supports,,76.82606,254.75713,-12.09675,-12.09675,early
2021-10-20 15:00:00,GBPJPY,0.00000,rising,new,flat,,102.52485,236.05899,-6.08016,-6.08016,early
2021-10-20 15:00:00,CHFJPY,0.00000,rising,new,flat,,25.99943,81.04247,-11.47320,-11.47320,early
2021-10-20 15:00:00,EURCAD,0.19950,falling,new,flat,,-28.46619,-77.98633,4.52861,4.52861,early
2021-10-20 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,42.98309,-24.65370,-2.36337,-2.36337,early
2021-10-27 15:00:00,AUDJPY,0.19950,falling,new,flat,,85.76180,292.29267,-13.16020,-13.16020,early
2021-10-27 15:00:00,NZDJPY,0.19950,falling,extended,supports,,27.17351,290.86994,-2.26649,-2.26649,early
2021-10-27 15:00:00,CADJPY,0.00000,falling,extended,flat,,38.03319,124.96411,14.64208,14.64208,early
2021-10-27 15:00:00,EURAUD,0.19950,falling,new,flat,,100.23256,85.85571,-6.08954,-6.08954,early
2021-10-27 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,113.68511,440.01549,-6.05460,-6.05460,early
2021-10-27 15:00:00,EURNZD,0.00000,falling,extended,supports,,41.11244,84.01961,4.70117,4.70117,early
2021-10-27 15:00:00,NZDUSD,0.00000,falling,new,supports,accelerating,54.35821,438.34655,4.52917,4.52917,early
2021-11-03 15:00:00,NZDJPY,0.19950,rising,new,supports,,84.75359,506.84097,-39.61795,-39.61795,early
2021-11-03 15:00:00,AUDJPY,0.19950,rising,new,flat,,111.52752,484.68701,-24.77730,-24.77730,early
2021-11-03 15:00:00,CHFJPY,0.00000,rising,new,flat,,61.15736,177.48126,-0.19990,-0.19990,early
2021-11-03 15:00:00,CADJPY,0.00000,falling,extended,flat,,32.16927,355.73589,-18.23625,-18.23625,early
2021-11-03 15:00:00,GBPJPY,0.00000,rising,new,flat,,150.28979,352.28296,-11.29657,-11.29657,early
2021-11-03 15:00:00,NZDUSD,0.19950,falling,new,supports,accelerating,70.37653,411.83742,-45.39850,-45.39850,early
2021-11-03 15:00:00,EURNZD,0.00000,rising,extended,supports,,12.98993,192.79705,-25.34991,-25.34991,early
2021-11-10 15:00:00,GBPNZD,0.19950,rising,extended,supports,,113.50284,209.52221,-12.35896,-12.35896,early
2021-11-10 15:00:00,NZDJPY,0.19950,rising,extended,supports,,66.00397,405.23666,40.51266,40.51266,early
2021-11-10 15:00:00,EURNZD,0.00000,rising,extended,supports,,-63.66392,240.68327,2.95314,2.95314,early
2021-11-10 15:00:00,GBPCHF,0.19950,rising,extended,flat,,135.93614,-127.55119,-28.74960,-28.74960,early
2021-11-10 15:00:00,NZDUSD,0.00000,rising,new,supports,accelerating,120.95290,403.70843,33.08992,33.08992,early
2021-11-10 15:00:00,AUDNZD,0.00000,rising,new,supports,,7.89384,130.83651,-4.09293,-4.09293,early
2021-11-10 15:00:00,NZDCAD,0.00000,rising,new,supports,,-1.75792,228.82298,-13.78106,-27.50540,early
2021-11-17 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,-116.88440,-212.45256,-21.64651,-21.64651,early
2021-11-17 15:00:00,AUDJPY,0.19950,falling,new,flat,,-37.26974,-273.71474,-55.80056,-48.00048,early
2021-11-17 15:00:00,EURUSD,0.19950,rising,extended,flat,accelerating,-99.00455,-49.29088,6.19042,6.19042,early
2021-11-17 15:00:00,NZDUSD,0.00000,falling,new,against,accelerating,-192.65890,-393.55835,-12.78288,-12.78288,early
2021-11-17 15:00:00,EURJPY,0.00000,falling,new,flat,,-19.40037,-109.47357,-28.30017,-29.45844,early
2021-11-17 15:00:00,NZDJPY,0.00000,falling,new,against,,-112.93887,-454.19886,-47.01657,-41.77865,early
2021-11-17 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,-100.24230,-187.64161,15.29915,15.29915,early
2021-11-24 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,-63.82043,15.63135,0.83432,0.83432,early
2021-11-24 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,-27.84908,-85.39624,-1.67444,-1.67444,early
2021-11-24 15:00:00,EURUSD,0.00000,rising,extended,flat,accelerating,122.76519,111.02442,2.05423,2.05423,early
2021-11-24 15:00:00,AUDJPY,0.19950,falling,new,flat,,-278.15615,-82.54639,3.31236,3.31236,early
2021-11-24 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,-55.88375,-138.79756,5.32402,5.32402,early
2021-11-24 15:00:00,GBPUSD,0.00000,rising,extended,flat,accelerating,-13.36176,10.34685,-7.05150,-7.05150,early
2021-11-24 15:00:00,NZDJPY,0.00000,falling,new,against,,-243.14455,-183.87328,0.56758,0.56758,early
2021-12-01 15:00:00,NZDJPY,0.19950,falling,new,against,,16.85073,151.66234,-67.33049,-27.26820,early
2021-12-01 15:00:00,AUDJPY,0.19950,rising,new,flat,,99.20288,328.91692,-67.49644,-34.05784,early
2021-12-01 15:00:00,NZDUSD,0.19950,falling,new,against,slowing,-62.24755,-19.43820,-50.22741,-28.83696,early
2021-12-01 15:00:00,AUDUSD,0.00000,falling,new,flat,slowing,20.62051,158.13954,-49.82017,-31.41750,early
2021-12-01 15:00:00,CADJPY,0.00000,rising,new,flat,,148.93058,128.34700,-69.38177,-37.79332,early
2021-12-01 15:00:00,NZDCHF,0.00000,rising,new,against,,-32.51880,-87.62020,-44.13469,-33.73605,early
2021-12-01 15:00:00,GBPJPY,0.00000,rising,new,flat,,6.38067,301.60905,-42.35189,-27.06000,early
2021-12-08 15:00:00,NZDUSD,0.19950,falling,new,against,slowing,-110.80282,37.17545,14.47178,14.47178,early
2021-12-08 15:00:00,NZDJPY,0.19950,falling,new,against,,-114.96617,203.05914,-4.38653,-4.38653,early
2021-12-08 15:00:00,NZDCHF,0.00000,falling,extended,against,,-69.12479,-44.13679,-13.77729,-13.77729,early
2021-12-08 15:00:00,AUDUSD,0.19950,rising,new,flat,slowing,-52.36824,152.17851,25.13808,25.13808,early
2021-12-08 15:00:00,AUDJPY,0.00000,rising,new,flat,,-57.49174,317.70732,5.21153,5.21153,early
2021-12-08 15:00:00,NZDCAD,0.00000,rising,extended,against,,87.52349,69.27326,13.22966,13.22966,early
2021-12-08 15:00:00,GBPUSD,0.00000,falling,extended,flat,slowing,-0.98372,260.72491,14.07406,14.07406,early
2021-12-15 15:00:00,NZDJPY,0.19950,falling,new,against,,157.38671,249.77778,51.61568,51.61568,early
2021-12-15 15:00:00,NZDCHF,0.19950,rising,extended,against,,57.88960,41.45233,29.10893,29.10893,early
2021-12-15 15:00:00,NZDUSD,0.00000,falling,extended,against,slowing,115.50321,160.85110,35.28267,35.28267,early
2021-12-15 15:00:00,EURNZD,0.00000,rising,new,against,,52.93930,11.10451,15.28640,15.28640,early
2021-12-15 15:00:00,CADJPY,0.19950,rising,new,flat,,86.39972,406.22338,49.90926,49.90926,early
2021-12-15 15:00:00,CADCHF,0.00000,rising,new,flat,,-12.90345,198.41578,28.22988,28.22988,early
2021-12-15 15:00:00,AUDJPY,0.00000,rising,new,flat,,153.89861,291.39927,45.32421,45.32421,early
2021-12-22 15:00:00,CADCHF,0.19950,rising,new,flat,,-40.21195,216.78446,-3.83864,-3.83864,early
2021-12-22 15:00:00,NZDCHF,0.19950,rising,extended,against,,-43.86620,-76.91268,1.67427,1.67427,early
2021-12-22 15:00:00,CADJPY,0.19950,rising,new,flat,,96.24606,269.87063,-2.81136,-2.81136,early
2021-12-22 15:00:00,EURCAD,0.00000,rising,new,flat,,16.74463,246.23648,-0.41225,-0.41225,early
2021-12-22 15:00:00,NZDJPY,0.00000,rising,new,against,,92.39108,-23.66637,3.91832,3.91832,early
2021-12-22 15:00:00,EURNZD,0.00000,rising,new,against,,13.69280,-47.31376,5.65381,5.65381,early
2021-12-22 15:00:00,AUDCHF,0.00000,rising,new,flat,,-3.39232,-24.52600,3.01489,3.01489,early
2021-12-29 15:00:00,AUDJPY,0.19950,falling,extended,flat,,-87.99329,191.77261,8.38876,8.38876,early
2021-12-29 15:00:00,GBPJPY,0.19950,falling,extended,supports,,-131.15814,36.51538,-4.64480,-4.64480,early
2021-12-29 15:00:00,CHFJPY,0.00000,falling,extended,flat,,-55.86496,138.82722,9.73420,9.73420,early
2021-12-29 15:00:00,USDJPY,0.00000,falling,extended,flat,slowing,-73.29088,53.95598,-1.34853,-1.34853,early
2021-12-29 15:00:00,AUDCAD,0.19950,rising,new,flat,,65.30680,275.70840,16.94596,16.94596,early
2021-12-29 15:00:00,EURJPY,0.00000,falling,new,flat,,-59.78948,117.48245,4.40664,4.40664,early
2021-12-29 15:00:00,AUDNZD,0.00000,falling,new,against,,-20.03622,-84.99478,-7.20332,-7.20332,early
2022-01-05 15:00:00,GBPJPY,0.19950,falling,new,supports,,-8.90991,121.58282,-27.15549,-34.00007,early
2022-01-05 15:00:00,AUDJPY,0.19950,falling,extended,flat,,83.79979,325.37427,34.15199,34.15199,early
2022-01-05 15:00:00,GBPCAD,0.19950,falling,new,supports,,62.29915,11.32470,-39.61402,-39.61402,early
2022-01-05 15:00:00,GBPUSD,0.00000,falling,new,supports,accelerating,-89.82821,-0.51602,3.46482,3.46482,early
2022-01-05 15:00:00,CHFJPY,0.00000,rising,extended,flat,,85.11027,169.34362,-3.75346,-3.75346,early
2022-01-05 15:00:00,EURGBP,0.00000,falling,new,supports,,-16.10639,-34.69989,-18.42667,-18.42667,early
2022-01-05 15:00:00,NZDJPY,0.00000,falling,extended,supports,,68.24753,414.74072,21.11252,21.11252,early
2022-01-12 15:00:00,GBPJPY,0.19950,falling,new,supports,,87.01957,51.40465,22.23304,22.23304,early
2022-01-12 15:00:00,CADJPY,0.19950,falling,new,flat,,49.95302,85.04173,34.03583,34.03583,early
2022-01-12 15:00:00,GBPUSD,0.19950,falling,new,supports,accelerating,43.08876,103.77095,-18.48429,-18.48429,early
2022-01-12 15:00:00,AUDJPY,0.00000,rising,new,flat,,109.30387,67.00646,7.78630,7.78630,early
2022-01-12 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,6.31336,137.42947,-6.39529,-6.39529,early
2022-01-12 15:00:00,GBPCHF,0.00000,falling,new,supports,,31.37837,10.38194,3.19278,3.19278,early
2022-01-12 15:00:00,NZDJPY,0.00000,falling,new,supports,,116.05744,173.33237,22.78455,22.78455,early
2022-01-19 15:00:00,CADJPY,0.19950,falling,new,flat,,90.16252,47.72886,-12.04061,-12.04061,early
2022-01-19 15:00:00,USDCAD,0.19950,falling,new,flat,accelerating,87.57508,142.85787,-21.41071,-21.41071,early
2022-01-19 15:00:00,NZDCAD,0.00000,falling,extended,against,,-70.23993,-58.28203,-11.17548,-11.17548,early
2022-01-19 15:00:00,EURCAD,0.00000,falling,new,flat,,30.86748,161.08819,-15.84490,-15.84490,early
2022-01-19 15:00:00,AUDCAD,0.00000,rising,new,flat,,2.76541,72.20248,-16.59476,-16.59476,early
2022-01-19 15:00:00,GBPJPY,0.19950,falling,new,supports,,89.56385,-59.05403,11.22972,11.22972,early
2022-01-19 15:00:00,CADCHF,0.00000,falling,new,flat,,35.92019,74.03379,-8.87857,-8.87857,early
2022-01-26 15:00:00,NZDCAD,0.19950,falling,extended,against,,-28.70991,210.64886,-11.96505,-11.96505,early
2022-01-26 15:00:00,AUDCAD,0.19950,rising,new,flat,,-4.70165,191.16014,-29.30930,-29.30930,early
2022-01-26 15:00:00,CADCHF,0.00000,falling,new,flat,,66.01819,118.24666,-5.14068,-25.70342,early
2022-01-26 15:00:00,EURCAD,0.00000,falling,new,flat,,61.31103,113.99217,-3.22942,-27.23944,early
2022-01-26 15:00:00,NZDJPY,0.19950,rising,extended,against,,-70.38352,197.71197,-12.82345,-12.82345,early
2022-01-26 15:00:00,GBPNZD,0.00000,falling,extended,against,,-116.04813,98.77894,1.78129,1.78129,early
2022-01-26 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,46.69454,75.03142,20.43208,-34.05347,early
2022-02-02 15:00:00,NZDJPY,0.19950,rising,extended,against,,173.16082,271.23810,4.08505,4.08505,early
2022-02-02 15:00:00,AUDJPY,0.19950,rising,extended,flat,,174.56802,281.32527,29.75917,29.75917,early
2022-02-02 15:00:00,GBPNZD,0.19950,rising,extended,against,,94.02891,355.27932,-9.73298,-9.73298,early
2022-02-02 15:00:00,NZDCAD,0.00000,falling,extended,against,,76.57386,174.71422,-11.76184,-11.76184,early
2022-02-02 15:00:00,NZDUSD,0.00000,rising,extended,against,accelerating,79.56387,167.91544,3.91870,3.91870,early
2022-02-02 15:00:00,EURNZD,0.00000,rising,extended,against,,-36.37556,372.32106,-8.22216,-8.22216,early
2022-02-02 15:00:00,NZDCHF,0.00000,rising,extended,against,,129.01093,208.48453,-4.26264,-4.26264,early
2022-02-09 15:00:00,EURNZD,0.19950,rising,extended,against,,7.96141,569.07513,-1.98956,-1.98956,early
2022-02-09 15:00:00,NZDUSD,0.19950,rising,extended,against,accelerating,-47.28673,227.43791,1.64477,1.64477,early
2022-02-09 15:00:00,NZDJPY,0.00000,rising,extended,against,,-48.75098,258.63235,3.56162,3.56162,early
2022-02-09 15:00:00,NZDCHF,0.00000,rising,extended,against,,-59.49331,258.02420,-0.56646,-0.56646,early
2022-02-09 15:00:00,EURCAD,0.19950,falling,new,flat,,43.97572,237.36921,6.34730,6.34730,early
2022-02-09 15:00:00,USDCAD,0.00000,rising,extended,flat,accelerating,-11.74176,-104.79267,9.38316,9.38316,early
2022-02-09 15:00:00,EURAUD,0.00000,rising,extended,flat,,38.97573,529.59527,1.38255,1.38255,early
2022-02-16 15:00:00,EURNZD,0.19950,rising,extended,against,,214.72659,,25.29926,25.29926,early
2022-02-16 15:00:00,NZDUSD,0.19950,rising,extended,against,accelerating,178.52698,,47.62406,47.62406,early
2022-02-16 15:00:00,EURCAD,0.19950,falling,new,flat,,16.22853,,-5.68231,-5.68231,early
2022-02-16 15:00:00,GBPNZD,0.00000,rising,extended,supports,,193.33275,,33.01139,33.01139,early
2022-02-16 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,-19.74862,,16.38156,16.38156,early
2022-02-16 15:00:00,NZDCHF,0.00000,rising,extended,against,,118.23252,,27.27103,27.27103,early
2022-02-16 15:00:00,AUDNZD,0.00000,rising,extended,against,,76.92364,,2.59915,2.59915,early
2022-02-23 15:00:00,NZDCAD,0.19950,falling,new,supports,,64.64455,-150.92671,-0.81198,-0.81198,early
2022-02-23 15:00:00,AUDCAD,0.19950,falling,new,flat,,10.04193,-211.77167,0.54253,0.54253,early
2022-02-23 15:00:00,NZDJPY,0.19950,falling,new,supports,,-3.14261,-791.45757,16.42110,16.42110,early
2022-02-23 15:00:00,AUDJPY,0.00000,falling,new,flat,,-58.03534,-853.02298,17.70124,17.70124,early
2022-02-23 15:00:00,GBPCAD,0.00000,falling,extended,supports,,204.81330,392.63608,5.36170,5.36170,early
2022-02-23 15:00:00,EURCAD,0.00000,falling,new,flat,,250.12900,421.24696,3.53986,3.53986,early
2022-02-23 15:00:00,NZDUSD,0.00000,rising,new,supports,accelerating,42.88869,-283.13523,10.18270,10.18270,early
2022-03-02 15:00:00,EURNZD,0.19950,rising,new,supports,,-160.37851,-249.50801,-3.62698,-3.62698,early
2022-03-02 15:00:00,EURAUD,0.19950,falling,new,flat,,-112.34148,-260.63426,-10.81092,-10.81092,early
2022-03-02 15:00:00,GBPNZD,0.19950,rising,new,against,,-256.89128,-458.31510,-8.36192,-8.36192,early
2022-03-02 15:00:00,GBPAUD,0.00000,falling,new,against,,-209.61043,-469.44727,-14.84358,-14.84358,early
2022-03-02 15:00:00,NZDJPY,0.00000,rising,new,supports,,-160.55507,-872.76391,-55.66029,-49.11957,early
2022-03-02 15:00:00,AUDJPY,0.00000,falling,extended,flat,,-111.53083,-883.85029,-61.74497,-44.74273,early
2022-03-02 15:00:00,NZDCHF,0.00000,rising,new,supports,,-178.55060,-337.52750,-28.17919,-32.11304,early
2022-03-23 15:00:00,AUDJPY,0.19950,rising,extended,flat,,-88.86266,-479.51537,-9.36665,-9.36665,early
2022-03-23 15:00:00,NZDJPY,0.19950,rising,extended,supports,,-84.44895,-307.08262,-17.18651,-29.51338,early
2022-03-23 15:00:00,CADJPY,0.00000,rising,extended,supports,,-123.19743,-589.62007,1.03732,1.03732,early
2022-03-23 15:00:00,EURAUD,0.19950,rising,extended,flat,,132.65402,-72.70595,1.02223,1.02223,early
2022-03-23 15:00:00,GBPAUD,0.00000,rising,new,against,,-59.93580,-58.70844,-3.54680,-3.54680,early
2022-03-23 15:00:00,EURNZD,0.00000,rising,new,supports,,137.08650,99.98791,-6.65283,-6.65283,early
2022-03-23 15:00:00,GBPNZD,0.00000,rising,new,against,,-55.50044,114.20692,-12.00322,-27.17212,early
2022-03-30 15:00:00,AUDJPY,0.19950,falling,extended,flat,,-189.60093,4.91615,7.91852,7.91852,early
2022-03-30 15:00:00,NZDJPY,0.19950,falling,new,supports,,-80.36121,132.62778,16.68939,16.68939,early
2022-03-30 15:00:00,CADJPY,0.00000,,extended,supports,,-138.89112,-255.92496,-5.12308,-5.12308,early
2022-03-30 15:00:00,EURJPY,0.00000,rising,new,flat,,84.94210,49.33573,20.56714,20.56714,early
2022-03-30 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,-144.17554,-519.19569,10.57785,10.57785,early
2022-03-30 15:00:00,CHFJPY,0.00000,rising,new,flat,,-43.25209,-32.69243,10.59984,10.59984,early
2022-03-30 15:00:00,GBPAUD,0.19950,,extended,against,,-98.99722,52.83968,-15.32867,-15.32867,early
2022-04-06 15:00:00,AUDJPY,0.19950,rising,extended,flat,,6.16415,46.62013,37.50938,37.50938,early
2022-04-06 15:00:00,CADJPY,0.19950,,new,supports,,-68.97968,-243.56755,18.69395,18.69395,early
2022-04-06 15:00:00,NZDJPY,0.00000,falling,extended,supports,,70.66961,232.77917,18.59614,18.59614,early
2022-04-06 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,-145.55223,-493.04233,-5.21322,-5.21322,early
2022-04-06 15:00:00,CHFJPY,0.00000,rising,new,flat,,-134.22518,30.01106,-3.95778,-3.95778,early
2022-04-06 15:00:00,GBPJPY,0.00000,falling,new,supports,,-137.70552,-29.43075,-0.21627,-0.21627,early
2022-04-06 15:00:00,EURJPY,0.00000,falling,new,flat,,-109.55562,-149.22769,3.88923,3.88923,early
2022-04-20 15:00:00,CADJPY,0.19950,rising,extended,supports,,210.49768,237.49972,4.88962,4.88962,early
2022-04-20 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,-53.35261,-34.92409,3.83506,3.83506,early
2022-04-20 15:00:00,AUDJPY,0.00000,rising,extended,flat,,395.56886,594.78084,5.77701,5.77701,early
2022-04-20 15:00:00,EURJPY,0.00000,rising,extended,flat,,235.09124,305.76213,5.08321,5.08321,early
2022-04-20 15:00:00,GBPJPY,0.00000,rising,extended,supports,,346.30188,484.42476,-3.50747,-3.50747,early
2022-04-20 15:00:00,CHFJPY,0.00000,rising,extended,flat,,179.31244,411.59474,16.49278,16.49278,early
2022-04-20 15:00:00,NZDJPY,0.00000,rising,extended,supports,,355.26146,690.73335,9.19546,9.19546,early
2022-04-27 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,-137.78768,-120.50842,9.48491,9.48491,early
2022-04-27 15:00:00,EURUSD,0.19950,falling,extended,supports,accelerating,-5.12186,104.89326,12.04277,12.04277,early
2022-04-27 15:00:00,AUDUSD,0.00000,rising,new,supports,accelerating,29.92451,-82.73946,-2.94780,-2.94780,early
2022-04-27 15:00:00,GBPUSD,0.00000,rising,extended,against,accelerating,-44.98160,-3.98664,1.19575,1.19575,early
2022-04-27 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,-118.02218,88.71327,10.86009,10.86009,early
2022-04-27 15:00:00,USDCHF,0.00000,falling,extended,supports,accelerating,-138.34228,59.53953,8.20040,8.20040,early
2022-04-27 15:00:00,NZDCAD,0.19950,rising,new,flat,,-145.94854,-113.33095,2.32537,2.32537,early
2022-05-04 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,-170.03648,33.67854,154.79468,89.26286,early
2022-05-04 15:00:00,AUDUSD,0.19950,rising,new,supports,accelerating,-214.66502,23.69380,156.81637,120.42881,early
2022-05-04 15:00:00,USDCHF,0.00000,falling,extended,supports,accelerating,-78.98771,189.53217,101.37644,85.96397,early
2022-05-04 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,-17.37259,-9.76619,64.74222,91.97781,early
2022-05-04 15:00:00,NZDCAD,0.19950,rising,new,flat,,-72.50105,-81.34151,88.99779,51.97084,early
2022-05-04 15:00:00,GBPUSD,0.00000,rising,extended,against,accelerating,-139.54099,-14.18355,103.21826,69.18586,early
2022-05-04 15:00:00,EURNZD,0.00000,rising,new,against,,-167.26424,-65.23658,87.65384,87.65384,early
2022-05-11 15:00:00,NZDUSD,0.19950,rising,new,flat,accelerating,-9.94412,205.80167,-78.40910,-46.38285,early
2022-05-11 15:00:00,USDCHF,0.19950,rising,extended,supports,accelerating,4.29053,160.55286,-34.56925,-34.56925,early
2022-05-11 15:00:00,AUDUSD,0.00000,rising,new,supports,accelerating,4.36021,317.97403,-86.65127,-53.76383,early
2022-05-11 15:00:00,GBPUSD,0.00000,rising,extended,supports,accelerating,63.82324,198.22450,-58.42445,-38.40829,early
2022-05-11 15:00:00,NZDCAD,0.19950,falling,new,flat,,-89.98812,-125.22393,-37.35732,-27.42381,early
2022-05-11 15:00:00,EURNZD,0.00000,falling,new,against,,33.71262,13.72440,-58.86015,-40.54343,early
2022-05-11 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,153.82329,-291.36743,19.77681,19.77681,early
2022-05-18 15:00:00,NZDUSD,0.19950,rising,new,flat,accelerating,197.25986,-146.35378,-49.42951,-30.32098,early
2022-05-18 15:00:00,NZDJPY,0.19950,rising,new,against,,126.12113,331.89825,-48.09528,-42.24502,early
2022-05-18 15:00:00,AUDUSD,0.19950,rising,new,supports,accelerating,97.64084,-72.72759,-50.16722,-32.22994,early
2022-05-18 15:00:00,AUDJPY,0.00000,rising,new,against,,27.21817,406.04598,-47.32046,-43.41889,early
2022-05-18 15:00:00,GBPUSD,0.00000,rising,extended,supports,accelerating,116.71271,-275.13396,-42.19818,-27.87662,early
2022-05-18 15:00:00,NZDCAD,0.00000,falling,new,flat,,195.10675,-41.77919,-16.41854,-25.94991,early
2022-05-18 15:00:00,USDCHF,0.00000,rising,extended,supports,accelerating,272.57899,-120.09308,20.69996,20.69996,early
2022-05-25 15:00:00,EURNZD,0.19950,falling,new,against,,27.91535,-191.32347,14.39272,14.39272,early
2022-05-25 15:00:00,EURAUD,0.19950,falling,new,against,,147.76793,-117.90701,15.11565,15.11565,early
2022-05-25 15:00:00,NZDCHF,0.19950,rising,new,against,,25.19439,-283.97226,16.95133,16.95133,early
2022-05-25 15:00:00,NZDJPY,0.00000,rising,new,against,,233.14245,400.86411,32.04680,32.04680,early
2022-05-25 15:00:00,EURUSD,0.00000,rising,new,against,accelerating,11.36054,72.42109,-19.04860,-29.41742,early
2022-05-25 15:00:00,EURCAD,0.00000,rising,new,against,,141.99514,-2.70399,-0.91363,-0.91363,early
2022-05-25 15:00:00,GBPNZD,0.00000,rising,new,against,,71.71750,-51.88359,4.12027,4.12027,early
2022-06-01 15:00:00,GBPCHF,0.19950,rising,extended,against,,182.51614,-363.04509,-0.62367,-0.62367,early
2022-06-01 15:00:00,USDCHF,0.19950,rising,new,against,accelerating,107.96702,,-11.30102,-11.30102,early
2022-06-01 15:00:00,CHFJPY,0.00000,rising,extended,flat,,-191.46455,-587.88074,-16.86591,-16.86591,early
2022-06-01 15:00:00,GBPCAD,0.19950,rising,extended,supports,,-46.14332,-108.64053,-1.58203,-1.58203,early
2022-06-01 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,-118.68091,,-11.60065,-33.38147,early
2022-06-01 15:00:00,CADJPY,0.00000,rising,extended,supports,,-417.75057,,-17.04449,-37.98485,early
2022-06-01 15:00:00,AUDCHF,0.00000,falling,new,against,,187.85954,-500.52179,7.96178,7.96178,early
2022-06-08 15:00:00,CADJPY,0.19950,rising,extended,supports,,322.03056,295.29611,7.23944,7.23944,early
2022-06-08 15:00:00,AUDJPY,0.19950,rising,extended,supports,,352.45221,516.86845,20.09785,20.09785,early
2022-06-08 15:00:00,NZDJPY,0.00000,rising,extended,supports,,328.50161,404.32478,17.12092,17.12092,early
2022-06-08 15:00:00,EURJPY,0.00000,rising,extended,flat,,303.31633,426.59261,10.41710,10.41710,early
2022-06-08 15:00:00,GBPJPY,0.00000,rising,extended,supports,,375.67321,416.57597,2.58333,2.58333,early
2022-06-08 15:00:00,CHFJPY,0.00000,rising,extended,flat,,242.74957,-153.72705,22.36445,22.36445,early
2022-06-08 15:00:00,USDCAD,0.19950,falling,new,supports,accelerating,355.75308,415.45567,22.67972,22.67972,early
2022-06-15 15:00:00,USDJPY,0.19950,falling,,supports,accelerating,-115.64497,-209.53035,57.58193,57.58193,early
2022-06-15 15:00:00,EURJPY,0.19950,falling,,flat,,-301.09377,89.95757,-8.59033,-8.59033,early
2022-06-15 15:00:00,CADJPY,0.00000,rising,,supports,,-147.23223,-223.93534,-9.16458,-9.16458,early
2022-06-15 15:00:00,AUDJPY,0.00000,falling,,supports,,-95.50184,24.59538,-29.75649,-29.75649,early
2022-06-15 15:00:00,CHFJPY,0.00000,falling,,flat,,-528.45769,-449.15766,-21.23736,-21.23736,early
2022-06-15 15:00:00,NZDJPY,0.00000,falling,,supports,,-195.08699,-68.62842,-31.75152,-31.75152,early
2022-06-15 15:00:00,GBPUSD,0.19950,rising,,supports,accelerating,181.13951,-118.13181,108.60415,55.02776,early
2022-07-06 15:00:00,AUDCHF,0.19950,rising,extended,against,,86.98009,140.30554,7.59648,7.59648,early
2022-07-06 15:00:00,AUDUSD,0.19950,rising,extended,supports,accelerating,13.57223,226.88856,18.52686,18.52686,early
2022-07-06 15:00:00,GBPCHF,0.19950,rising,new,flat,,79.85320,101.26832,5.61858,5.61858,early
2022-07-06 15:00:00,NZDCHF,0.00000,rising,extended,against,,92.67861,90.85170,4.52557,4.52557,early
2022-07-06 15:00:00,EURCHF,0.00000,,new,supports,,-19.34619,-111.98542,5.11015,5.11015,early
2022-07-06 15:00:00,GBPUSD,0.00000,rising,extended,supports,accelerating,8.77361,188.09019,16.84096,16.84096,early
2022-07-06 15:00:00,NZDUSD,0.00000,rising,extended,supports,accelerating,21.31295,177.80865,16.53108,16.53108,early
2022-07-13 15:00:00,EURCHF,0.19950,,new,supports,,66.59180,-140.07948,-15.71498,-15.71498,early
2022-07-13 15:00:00,AUDCHF,0.19950,rising,new,against,,95.93119,61.18753,-30.87582,-30.87582,early
2022-07-13 15:00:00,CHFJPY,0.00000,rising,new,supports,,-126.36889,-37.33338,7.12441,7.12441,early
2022-07-13 15:00:00,NZDCHF,0.00000,rising,extended,against,,68.59912,41.67898,-29.72607,-29.72607,early
2022-07-13 15:00:00,GBPCHF,0.00000,rising,extended,flat,,-7.29160,-118.61000,-15.22103,-15.22103,early
2022-07-13 15:00:00,EURUSD,0.19950,rising,extended,supports,accelerating,134.72830,250.31008,-18.65422,-18.65422,early
2022-07-13 15:00:00,EURCAD,0.00000,,extended,supports,,70.50047,108.21660,-8.80541,-8.80541,early
2022-07-20 15:00:00,EURCAD,0.19950,,new,supports,,-102.09668,-7.45380,-35.27833,-33.75771,early
2022-07-20 15:00:00,EURUSD,0.19950,rising,extended,supports,accelerating,-107.82505,-52.46316,-36.46652,-55.99691,early
2022-07-20 15:00:00,EURAUD,0.00000,falling,new,supports,,-140.59986,-76.64976,-21.36774,-21.36774,early
2022-07-20 15:00:00,GBPCAD,0.19950,falling,extended,supports,,36.85925,78.72659,-8.58397,-8.58397,early
2022-07-20 15:00:00,EURNZD,0.00000,falling,new,supports,,-43.17308,-89.12064,-21.18890,-27.41734,early
2022-07-20 15:00:00,GBPUSD,0.00000,rising,extended,supports,accelerating,31.27469,33.97696,-9.71825,-9.71825,early
2022-07-20 15:00:00,EURCHF,0.00000,,extended,supports,,-177.41123,-240.19440,-34.84707,-50.75989,early
2022-08-03 15:00:00,EURAUD,0.19950,falling,new,supports,,-55.24091,15.28880,-5.05463,-5.05463,early
2022-08-03 15:00:00,EURGBP,0.19950,falling,new,flat,,93.08372,331.09960,11.71968,11.71968,early
2022-08-03 15:00:00,EURNZD,0.00000,falling,new,supports,,-90.82293,106.17258,-15.40234,-15.40234,early
2022-08-03 15:00:00,EURCAD,0.00000,falling,extended,supports,,111.35642,90.04948,2.45097,2.45097,early
2022-08-03 15:00:00,AUDUSD,0.19950,rising,new,against,accelerating,-240.18692,95.62999,-28.57390,-28.57390,early
2022-08-03 15:00:00,GBPUSD,0.00000,rising,new,against,accelerating,-92.14273,411.38712,-12.19960,-12.19960,early
2022-08-03 15:00:00,EURJPY,0.00000,falling,new,against,,64.46522,249.81806,4.00307,4.00307,early
2022-08-10 15:00:00,AUDUSD,0.19950,rising,new,supports,accelerating,263.37596,534.09961,23.88047,23.88047,early
2022-08-10 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,258.73910,629.80130,30.58509,30.58509,early
2022-08-10 15:00:00,USDCHF,0.00000,falling,extended,against,accelerating,134.66369,413.00428,17.31869,17.31869,early
2022-08-10 15:00:00,USDJPY,0.00000,rising,new,against,accelerating,212.76446,853.40203,25.49452,25.49452,early
2022-08-10 15:00:00,AUDCAD,0.19950,falling,new,supports,,140.48372,230.63894,23.15836,23.15836,early
2022-08-10 15:00:00,NZDCAD,0.00000,rising,new,against,,135.66016,326.85460,29.72655,29.72655,early
2022-08-10 15:00:00,GBPUSD,0.00000,falling,new,against,accelerating,177.40779,653.32432,20.50009,20.50009,early
2022-08-17 15:00:00,EURJPY,0.19950,falling,new,against,,-83.03980,372.97360,-10.97284,-10.97284,early
2022-08-17 15:00:00,CADJPY,0.19950,rising,new,against,,82.74532,369.83968,-8.59537,-8.59537,early
2022-08-17 15:00:00,EURCHF,0.19950,falling,extended,flat,,-63.17984,-89.89628,-6.75714,-6.75714,early
2022-08-17 15:00:00,CADCHF,0.00000,falling,extended,against,,102.52004,-92.62794,-4.06766,-4.06766,early
2022-08-17 15:00:00,USDJPY,0.00000,rising,new,against,accelerating,110.15066,539.28665,-29.72048,-28.72364,early
2022-08-17 15:00:00,USDCHF,0.00000,falling,extended,against,accelerating,130.13267,76.59752,-25.15882,-25.47330,early
2022-08-17 15:00:00,AUDJPY,0.00000,falling,new,against,,108.57028,301.68637,3.52479,3.52479,early
2022-08-24 15:00:00,GBPJPY,0.19950,falling,new,against,,-5.60234,106.80146,11.66569,11.66569,early
2022-08-24 15:00:00,GBPUSD,0.19950,falling,extended,supports,accelerating,-135.13489,-407.65504,-1.27108,-1.27108,early
2022-08-24 15:00:00,GBPNZD,0.00000,falling,extended,supports,,-46.62687,98.68415,-0.97022,-0.97022,early
2022-08-24 15:00:00,GBPCHF,0.00000,falling,extended,against,,-46.35995,-419.01257,-0.87683,-0.87683,early
2022-08-24 15:00:00,EURJPY,0.19950,falling,new,against,,225.68189,426.88293,17.62234,17.62234,early
2022-08-24 15:00:00,GBPAUD,0.00000,falling,extended,supports,,-64.19648,-35.91100,0.49787,0.49787,early
2022-08-24 15:00:00,EURUSD,0.00000,falling,extended,supports,accelerating,96.05522,-88.78422,4.71554,4.71554,early
2022-08-31 15:00:00,GBPUSD,0.19950,falling,extended,supports,accelerating,-149.79447,-723.59958,-23.62015,-23.62015,early
2022-08-31 15:00:00,EURGBP,0.19950,falling,new,against,,-26.34347,-334.76286,-9.77613,-9.77613,early
2022-08-31 15:00:00,GBPAUD,0.00000,rising,new,supports,,48.28129,-196.33219,7.19191,7.19191,early
2022-08-31 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,-401.07742,-385.30889,-15.06719,-15.06719,early
2022-08-31 15:00:00,GBPCHF,0.00000,falling,extended,against,,-90.03589,-715.87029,4.62474,4.62474,early
2022-08-31 15:00:00,EURJPY,0.00000,falling,new,supports,,-277.26619,3.69007,-0.75221,-0.75221,early
2022-08-31 15:00:00,GBPCAD,0.00000,falling,extended,supports,,-91.28120,-306.10217,9.18500,9.18500,early
2022-09-07 15:00:00,USDJPY,0.19950,falling,new,supports,accelerating,101.35093,-24.34901,46.22944,46.22944,early
2022-09-07 15:00:00,GBPUSD,0.19950,falling,extended,supports,accelerating,81.31979,-172.09889,53.79485,53.79485,early
2022-09-07 15:00:00,NZDUSD,0.00000,falling,extended,supports,accelerating,-32.95908,-561.33619,71.69439,54.53747,early
2022-09-07 15:00:00,CADJPY,0.19950,falling,new,supports,,91.15959,343.74181,3.64805,3.64805,early
2022-09-07 15:00:00,AUDUSD,0.00000,falling,extended,against,accelerating,33.01276,-399.63480,58.10929,58.10929,early
2022-09-07 15:00:00,EURJPY,0.00000,falling,new,supports,,46.93467,50.29559,-23.23815,-28.18540,early
2022-09-07 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-100.37259,7.13533,-0.33966,-0.33966,early
2022-09-14 15:00:00,USDJPY,0.19950,falling,extended,supports,accelerating,-84.33372,-272.43436,-18.33033,-18.33033,early
2022-09-14 15:00:00,CHFJPY,0.19950,falling,extended,supports,,-44.79084,103.42997,-2.18572,-2.18572,early
2022-09-14 15:00:00,NZDUSD,0.19950,rising,new,supports,accelerating,-217.64569,-702.32684,-15.21779,-15.21779,early
2022-09-14 15:00:00,GBPUSD,0.00000,falling,extended,supports,accelerating,-204.04548,-414.45938,-19.58809,-19.58809,early
2022-09-14 15:00:00,EURJPY,0.00000,falling,new,supports,,29.13047,35.41639,-4.06043,-4.06043,early
2022-09-14 15:00:00,CADJPY,0.00000,falling,extended,supports,,98.27009,204.55840,-8.74347,-8.74347,early
2022-09-14 15:00:00,NZDCHF,0.00000,falling,extended,against,,-175.59162,-326.03843,-0.60557,-0.60557,early
2022-09-21 15:00:00,NZDCHF,0.19950,falling,extended,against,,-204.30746,19.79006,-36.36172,-36.36172,early
2022-09-21 15:00:00,NZDUSD,0.19950,falling,extended,against,accelerating,-312.13423,-372.73008,-44.78817,-44.78817,early
2022-09-21 15:00:00,CHFJPY,0.19950,falling,extended,flat,,109.22449,12.22627,28.95688,28.95688,early
2022-09-21 15:00:00,USDJPY,0.00000,falling,extended,supports,accelerating,-1.24868,-383.44997,17.30920,17.30920,early
2022-09-21 15:00:00,GBPCHF,0.00000,falling,extended,against,,-343.21767,305.70066,-31.77361,-31.77361,early
2022-09-21 15:00:00,GBPUSD,0.00000,falling,extended,supports,accelerating,-451.07943,-87.49862,-43.47020,-43.47020,early
2022-09-21 15:00:00,EURNZD,0.00000,falling,new,supports,,-108.51130,-270.92790,-12.80402,-12.80402,early
2022-09-28 15:00:00,GBPUSD,0.19950,rising,,supports,accelerating,401.70622,699.00440,49.58495,66.48261,early
2022-09-28 15:00:00,NZDUSD,0.19950,falling,,supports,accelerating,1.40281,226.09825,35.33569,35.33569,early
2022-09-28 15:00:00,GBPCHF,0.19950,rising,,against,,485.29905,807.72165,53.22798,56.77651,early
2022-09-28 15:00:00,NZDCHF,0.00000,falling,,against,,84.73755,334.89907,37.56155,37.56155,early
2022-09-28 15:00:00,AUDUSD,0.00000,falling,,against,accelerating,-70.66895,-19.06300,9.82959,9.82959,early
2022-09-28 15:00:00,AUDCHF,0.00000,falling,,against,,12.97757,90.49126,13.37951,13.37951,early
2022-09-28 15:00:00,USDCAD,0.00000,falling,,against,accelerating,-9.22671,72.79337,16.85019,16.85019,early
2022-10-05 15:00:00,NZDUSD,0.19950,falling,extended,supports,accelerating,-173.94973,274.88772,64.08627,69.34643,early
2022-10-05 15:00:00,NZDJPY,0.19950,falling,new,against,,-26.93033,438.53762,48.39726,48.39726,early
2022-10-05 15:00:00,NZDCHF,0.00000,rising,extended,against,,-30.87689,424.86103,54.08488,50.87721,early
2022-10-05 15:00:00,EURNZD,0.00000,falling,new,supports,,5.37756,265.86304,40.95672,40.95672,early
2022-10-05 15:00:00,AUDUSD,0.19950,falling,extended,against,accelerating,-302.83338,-84.03215,53.90481,60.32389,early
2022-10-05 15:00:00,AUDJPY,0.00000,falling,new,against,,-156.11728,79.83140,41.73190,41.73190,early
2022-10-05 15:00:00,GBPNZD,0.00000,rising,new,flat,,-12.28517,105.77912,16.89616,16.89616,early
2022-10-12 15:00:00,AUDUSD,0.19950,falling,extended,supports,accelerating,-2.79046,261.75983,4.06553,4.06553,early
2022-10-12 15:00:00,NZDUSD,0.19950,falling,extended,flat,accelerating,111.95107,493.68572,2.76544,2.76544,early
2022-10-12 15:00:00,USDCAD,0.00000,falling,extended,against,accelerating,11.09456,232.27191,-17.75594,-17.75594,early
2022-10-12 15:00:00,AUDJPY,0.19950,falling,new,against,,193.07860,222.74070,1.79106,1.79106,early
2022-10-12 15:00:00,GBPUSD,0.00000,rising,extended,supports,accelerating,122.91528,251.28493,0.36057,-27.85365,early
2022-10-12 15:00:00,EURAUD,0.00000,rising,new,flat,,-93.02602,-80.25725,-6.66647,-6.66647,early
2022-10-12 15:00:00,NZDJPY,0.00000,rising,new,against,,307.17179,454.09870,-2.00428,103.31131,early
2022-10-19 15:00:00,AUDUSD,0.19950,falling,extended,supports,accelerating,357.22979,741.30754,-0.31895,-0.31895,early
2022-10-19 15:00:00,GBPAUD,0.19950,rising,new,against,,21.63075,169.45717,3.34998,3.34998,early
2022-10-19 15:00:00,EURAUD,0.00000,rising,extended,flat,,65.62104,121.86933,5.29021,5.29021,early
2022-10-19 15:00:00,USDCHF,0.19950,rising,new,supports,accelerating,176.34306,629.18353,-5.37838,-5.37838,early
2022-10-19 15:00:00,USDJPY,0.00000,falling,extended,supports,accelerating,220.81063,721.36989,-5.94215,-5.94215,early
2022-10-19 15:00:00,GBPCHF,0.00000,rising,new,supports,,-158.80332,57.36408,-1.33023,-1.33023,early
2022-10-19 15:00:00,NZDUSD,0.00000,falling,extended,supports,accelerating,286.69410,831.02459,2.64644,2.64644,early
2022-10-26 15:00:00,GBPJPY,0.19950,rising,new,supports,,85.73104,90.80050,0.20570,0.20570,early
2022-10-26 15:00:00,GBPCHF,0.19950,rising,new,supports,,3.49200,73.58933,-11.12881,-11.12881,early
2022-10-26 15:00:00,GBPUSD,0.00000,rising,new,against,accelerating,127.98968,-382.63187,-11.45170,-11.45170,early
2022-10-26 15:00:00,GBPAUD,0.00000,rising,new,against,,-7.60684,-43.15911,-23.97625,-23.97625,early
2022-10-26 15:00:00,GBPCAD,0.00000,rising,new,supports,,71.41749,-255.15949,-18.90269,-18.90269,early
2022-10-26 15:00:00,EURJPY,0.19950,,extended,supports,,150.30995,171.52997,-2.10169,-2.10169,early
2022-10-26 15:00:00,EURCHF,0.00000,,new,supports,,69.16073,154.58956,-12.88828,-12.88828,early
2022-11-02 15:00:00,NZDJPY,0.19950,rising,new,supports,,11.36924,-45.63669,15.47889,15.47889,early
2022-11-02 15:00:00,NZDCHF,0.19950,falling,new,supports,,104.72918,-107.10824,24.59394,24.59394,early
2022-11-02 15:00:00,AUDNZD,0.00000,,new,against,,-1.37172,-140.29066,-20.71151,-20.71151,early
2022-11-02 15:00:00,GBPJPY,0.19950,falling,extended,supports,,135.17147,151.19656,19.08714,19.08714,early
2022-11-02 15:00:00,GBPCHF,0.00000,falling,new,supports,,228.29622,89.90106,25.53972,25.53972,early
2022-11-02 15:00:00,NZDUSD,0.00000,falling,new,supports,slowing,-44.84828,-578.13054,57.82812,57.82812,early
2022-11-02 15:00:00,EURNZD,0.00000,,new,supports,,108.25789,-157.96510,13.47589,13.47589,early
2022-11-09 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,-449.28994,-793.42931,20.54835,20.54835,early
2022-11-09 15:00:00,NZDJPY,0.19950,rising,new,supports,,36.92305,-114.20518,-4.17883,-4.17883,early
2022-11-09 15:00:00,NZDCHF,0.00000,falling,new,supports,,-21.89486,-324.83012,2.32996,2.32996,early
2022-11-09 15:00:00,EURUSD,0.19950,falling,new,flat,slowing,-367.85498,-464.08729,25.03017,25.03017,early
2022-11-09 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,-476.75725,-437.43824,23.60762,23.60762,early
2022-11-09 15:00:00,EURJPY,0.00000,,extended,supports,,119.03352,215.30506,1.12466,1.12466,early
2022-11-09 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,-443.60032,-695.85757,28.92053,28.92053,early
2022-11-16 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,-122.71875,-464.82377,10.63458,10.63458,early
2022-11-16 15:00:00,USDJPY,0.19950,rising,new,against,slowing,27.41058,-327.98912,-2.65512,-2.65512,early
2022-11-16 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,44.67242,-164.92888,19.17666,19.17666,early
2022-11-16 15:00:00,USDCHF,0.00000,rising,new,against,slowing,-3.44779,-204.56111,14.58429,14.58429,early
2022-11-16 15:00:00,EURUSD,0.00000,rising,new,flat,slowing,26.22709,-231.21456,10.81351,10.81351,early
2022-11-16 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,-146.08549,-421.12786,-16.14531,-16.14531,early
2022-11-16 15:00:00,NZDCAD,0.19950,rising,new,against,,-174.23392,-651.47049,-3.65914,-3.65914,early
2022-11-23 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,38.72642,-101.16731,-15.63703,-15.63703,early
2022-11-23 15:00:00,NZDCAD,0.19950,rising,new,against,,-92.52559,-273.12312,0.05993,0.05993,early
2022-11-23 15:00:00,USDJPY,0.19950,rising,new,against,slowing,-16.97495,-571.23475,-23.83065,-23.83065,early
2022-11-23 15:00:00,USDCHF,0.00000,rising,new,against,slowing,109.84889,-172.73546,-5.88878,-5.88878,early
2022-11-23 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,129.61739,-34.74524,1.16019,1.16019,early
2022-11-23 15:00:00,AUDNZD,0.00000,rising,extended,against,,1.48384,-113.74968,0.60286,0.60286,early
2022-11-23 15:00:00,EURNZD,0.00000,rising,new,against,,-36.45141,126.85513,9.19391,9.19391,early
2022-11-30 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,-260.14704,-184.32856,-144.17736,-35.01795,early
2022-11-30 15:00:00,USDJPY,0.19950,rising,new,against,slowing,-203.01608,-384.91511,-110.07247,-84.26584,early
2022-11-30 15:00:00,EURUSD,0.00000,rising,new,flat,slowing,-197.76829,-306.55866,-111.66621,-71.17507,early
2022-11-30 15:00:00,NZDCAD,0.19950,rising,new,flat,,-296.67295,-209.65572,-54.33298,-57.18324,early
2022-11-30 15:00:00,USDCHF,0.00000,rising,new,against,slowing,-147.37398,-260.53232,-82.80161,-43.18487,early
2022-11-30 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,-42.45975,-84.96203,-136.16005,-26.35115,early
2022-11-30 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,-235.78915,-103.47901,-123.15726,-40.80056,early
2022-12-07 15:00:00,NZDCAD,0.19950,rising,new,flat,,-88.03803,167.17529,-4.78450,-4.78450,early
2022-12-07 15:00:00,GBPCAD,0.19950,falling,extended,flat,,-136.01377,183.97125,-46.09961,-43.08656,early
2022-12-07 15:00:00,CADJPY,0.00000,rising,extended,against,,-102.55217,-288.30189,-60.22148,-33.34578,early
2022-12-07 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,-120.68440,107.40158,27.05967,27.05967,early
2022-12-07 15:00:00,GBPUSD,0.00000,falling,new,against,slowing,-168.87061,124.33692,-14.75918,-14.75918,early
2022-12-07 15:00:00,USDJPY,0.00000,rising,new,against,slowing,-135.40867,-348.40272,-28.96950,-25.53120,early
2022-12-07 15:00:00,EURCAD,0.00000,falling,extended,supports,,-102.46255,-34.08503,-41.27967,-32.81384,early
2022-12-14 15:00:00,GBPCAD,0.19950,falling,extended,supports,,203.43145,323.20798,2.37787,2.37787,early
2022-12-14 15:00:00,NZDCAD,0.19950,rising,extended,supports,,204.11346,257.44099,37.42622,37.42622,early
2022-12-14 15:00:00,CADJPY,0.00000,rising,extended,against,,-252.56568,-71.15133,45.25456,45.25456,early
2022-12-14 15:00:00,GBPUSD,0.19950,falling,extended,against,slowing,240.29713,225.77304,-0.40311,-27.57286,early
2022-12-14 15:00:00,EURCAD,0.00000,falling,extended,supports,,-6.85363,-3.04664,-12.63855,-12.63855,early
2022-12-14 15:00:00,NZDUSD,0.00000,rising,extended,against,slowing,240.93771,159.66345,33.94191,33.94191,early
2022-12-14 15:00:00,CADCHF,0.00000,falling,extended,against,,-8.81316,176.81546,13.21392,13.21392,early
2022-12-21 15:00:00,CADJPY,0.19950,rising,extended,against,,184.95865,-122.44945,16.50208,16.50208,early
2022-12-21 15:00:00,USDJPY,0.19950,rising,extended,against,slowing,169.34468,-276.17364,14.35851,14.35851,early
2022-12-21 15:00:00,AUDJPY,0.00000,rising,extended,against,,230.08626,154.69984,-2.14415,-2.14415,early
2022-12-21 15:00:00,GBPJPY,0.00000,falling,new,against,,108.28948,-43.36348,-8.07198,-8.07198,early
2022-12-21 15:00:00,NZDJPY,0.00000,rising,new,against,,213.93068,-4.75289,5.77430,5.77430,early
2022-12-21 15:00:00,EURCAD,0.19950,falling,extended,against,,12.49929,-48.80854,2.42217,2.42217,early
2022-12-21 15:00:00,CHFJPY,0.00000,rising,extended,against,,147.35605,-131.94225,16.84506,16.84506,early
2022-12-28 15:00:00,CADJPY,0.19950,rising,extended,against,,-118.14269,-218.79351,8.09983,8.09983,early
2022-12-28 15:00:00,USDJPY,0.19950,rising,extended,against,slowing,-166.50369,-351.82584,10.76498,10.76498,early
2022-12-28 15:00:00,GBPJPY,0.00000,rising,new,against,,-158.47401,-87.19318,4.11632,4.11632,early
2022-12-28 15:00:00,CADCHF,0.19950,falling,extended,against,,57.65808,44.55001,-1.46391,-1.46391,early
2022-12-28 15:00:00,EURCAD,0.00000,falling,extended,supports,,62.73187,-130.35005,-1.55906,-1.55906,early
2022-12-28 15:00:00,AUDJPY,0.00000,rising,extended,against,,-21.69420,110.06146,-5.34874,-5.34874,early
2022-12-28 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,9.68966,-88.01240,1.72344,1.72344,early
2023-01-04 15:00:00,GBPJPY,0.19950,rising,new,against,,111.31933,18.72319,57.19694,57.98305,early
2023-01-04 15:00:00,NZDJPY,0.19950,rising,new,against,,112.56975,0.66060,29.36743,29.36743,early
2023-01-04 15:00:00,USDJPY,0.00000,rising,extended,against,slowing,44.10213,-211.24487,45.44938,45.44938,early
2023-01-04 15:00:00,GBPAUD,0.19950,falling,new,against,,-0.62591,-88.75764,32.51806,32.51806,early
2023-01-04 15:00:00,CADJPY,0.00000,rising,extended,against,,114.59838,-60.62960,76.83836,69.15452,early
2023-01-04 15:00:00,EURJPY,0.00000,rising,new,against,,186.39146,82.95496,47.47242,47.47242,early
2023-01-04 15:00:00,CHFJPY,0.00000,rising,extended,against,,26.01193,-46.92194,43.82028,43.82028,early
2023-01-11 15:00:00,GBPJPY,0.19950,rising,new,against,,-104.49827,-125.82561,9.79526,9.79526,early
2023-01-11 15:00:00,NZDJPY,0.19950,rising,new,against,,-132.76899,-154.27547,16.03364,16.03364,early
2023-01-11 15:00:00,EURGBP,0.19950,falling,new,flat,,145.71441,-11.26862,16.12321,16.12321,early
2023-01-11 15:00:00,GBPCAD,0.00000,falling,new,against,,198.18579,-41.37672,15.65690,15.65690,early
2023-01-11 15:00:00,EURNZD,0.00000,falling,new,supports,,118.87385,-39.39107,24.88568,24.88568,early
2023-01-11 15:00:00,NZDCAD,0.00000,rising,new,supports,,171.36268,-69.65922,27.49717,27.49717,early
2023-01-11 15:00:00,GBPAUD,0.00000,falling,new,against,,57.64702,-96.14318,6.91372,6.91372,early
2023-01-18 15:00:00,AUDUSD,0.19950,rising,extended,against,slowing,-92.19533,193.01213,97.32759,74.29696,early
2023-01-18 15:00:00,NZDUSD,0.19950,rising,extended,against,slowing,16.85467,323.68385,59.71418,56.93318,early
2023-01-18 15:00:00,AUDCHF,0.19950,falling,new,flat,,-168.44215,56.78385,64.04249,51.54639,early
2023-01-18 15:00:00,AUDCAD,0.00000,rising,extended,against,,-97.93361,181.44252,33.78019,33.78019,early
2023-01-18 15:00:00,USDJPY,0.00000,rising,extended,against,slowing,93.69248,448.87018,23.71819,23.71819,early
2023-01-18 15:00:00,EURAUD,0.00000,falling,new,against,,-26.67131,46.62510,62.65717,54.63084,early
2023-01-18 15:00:00,GBPUSD,0.00000,falling,extended,flat,slowing,29.49175,321.37601,42.92192,42.92192,early
2023-01-25 15:00:00,AUDUSD,0.19950,rising,extended,against,slowing,2.47298,373.70038,-36.31303,-29.53083,early
2023-01-25 15:00:00,AUDCHF,0.19950,rising,new,flat,,66.65022,268.12510,-9.59951,-9.59951,early
2023-01-25 15:00:00,USDJPY,0.19950,rising,extended,against,slowing,-25.92271,379.42654,-4.08979,-4.08979,early
2023-01-25 15:00:00,AUDCAD,0.00000,rising,extended,against,,68.18749,275.04337,-15.54022,-15.54022,early
2023-01-25 15:00:00,CHFJPY,0.00000,rising,extended,against,,40.74985,280.09603,23.61212,23.61212,early
2023-01-25 15:00:00,EURUSD,0.00000,rising,extended,flat,slowing,-15.99307,255.80668,-11.51139,-11.51139,early
2023-01-25 15:00:00,AUDNZD,0.00000,rising,new,against,,-28.76454,14.71052,-8.49113,-8.49113,early
2023-02-01 15:00:00,AUDUSD,0.19950,rising,extended,against,slowing,193.57676,450.82168,-67.62677,-67.62677,early
2023-02-01 15:00:00,EURUSD,0.19950,falling,extended,flat,slowing,179.58399,229.16898,-53.38975,-53.38975,early
2023-02-01 15:00:00,GBPUSD,0.00000,falling,extended,flat,slowing,201.36146,261.64462,-35.86149,-35.86149,early
2023-02-01 15:00:00,NZDUSD,0.00000,rising,extended,against,slowing,210.61171,291.87771,-70.16836,-70.16836,early
2023-02-01 15:00:00,USDCAD,0.00000,falling,extended,against,slowing,77.60555,206.43335,-16.21196,-16.21196,early
2023-02-01 15:00:00,AUDCHF,0.19950,rising,new,flat,,121.33617,180.59270,-15.07538,-15.07538,early
2023-02-01 15:00:00,AUDJPY,0.00000,rising,new,supports,,25.18079,-66.20682,-29.24952,-29.24952,early
2023-02-08 15:00:00,NZDCHF,0.19950,rising,new,against,,-13.95782,-96.55140,-4.21886,-4.21886,early
2023-02-08 15:00:00,GBPCHF,0.19950,falling,new,against,,-11.92096,8.76296,-11.91386,-11.91386,early
2023-02-08 15:00:00,NZDJPY,0.19950,rising,extended,against,,147.26572,97.10387,-6.09102,-6.09102,early
2023-02-08 15:00:00,GBPJPY,0.00000,rising,extended,against,,148.84129,201.96913,-13.19423,-13.19423,early
2023-02-08 15:00:00,AUDNZD,0.00000,falling,new,against,,23.74920,182.65578,24.53899,24.53899,early
2023-02-08 15:00:00,GBPAUD,0.00000,falling,extended,against,,25.33328,287.20756,15.08135,15.08135,early
2023-02-08 15:00:00,EURCHF,0.00000,rising,new,flat,,5.16325,49.24588,-7.29118,-7.29118,early
2023-02-15 15:00:00,USDJPY,0.19950,falling,new,supports,slowing,-24.24884,108.83692,7.67074,7.67074,early
2023-02-15 15:00:00,CADJPY,0.19950,falling,new,supports,,68.18265,388.68031,-5.99565,-5.99565,early
2023-02-15 15:00:00,NZDUSD,0.19950,falling,new,flat,slowing,-51.51805,-135.68380,23.29905,23.29905,early
2023-02-15 15:00:00,NZDCAD,0.00000,falling,new,flat,,41.00665,144.22972,9.75238,9.75238,early
2023-02-15 15:00:00,GBPUSD,0.00000,falling,new,against,slowing,53.76022,23.63359,15.66327,15.66327,early
2023-02-15 15:00:00,CHFJPY,0.00000,falling,new,supports,,18.97141,96.43677,-5.16912,-5.16912,early
2023-02-15 15:00:00,GBPCAD,0.00000,falling,new,against,,146.54140,303.77400,2.32840,2.32840,early
2023-02-22 15:00:00,USDJPY,0.19950,falling,new,supports,slowing,-111.63106,144.87530,-24.99954,-24.99954,early
2023-02-22 15:00:00,AUDUSD,0.19950,falling,new,supports,slowing,-79.59428,-196.40857,-33.14877,-33.14877,early
2023-02-22 15:00:00,NZDUSD,0.00000,falling,new,flat,slowing,35.54705,-22.80375,-34.88848,-34.88848,early
2023-02-22 15:00:00,CHFJPY,0.19950,falling,new,supports,,-8.28286,82.85999,-5.17893,-5.17893,early
2023-02-22 15:00:00,AUDCHF,0.00000,falling,new,flat,,20.88218,-260.92780,-12.62128,-12.62128,early
2023-02-22 15:00:00,NZDCHF,0.00000,falling,new,against,,135.37920,-87.77116,-18.02952,-18.02952,early
2023-02-22 15:00:00,CADJPY,0.00000,falling,new,supports,,-68.68228,276.44244,-6.53973,-6.53973,early
2023-03-01 15:00:00,USDJPY,0.19950,falling,new,supports,slowing,-56.70324,253.86852,-4.95910,-4.95910,early
2023-03-01 15:00:00,AUDUSD,0.19950,falling,new,supports,slowing,-233.26875,-126.01802,-17.88962,-17.88962,early
2023-03-01 15:00:00,NZDUSD,0.00000,falling,new,supports,slowing,-226.88660,-55.85913,-10.54928,-10.54928,early
2023-03-01 15:00:00,EURJPY,0.19950,falling,new,supports,,55.88294,111.41858,9.19032,9.19032,early
2023-03-01 15:00:00,CADJPY,0.00000,falling,new,supports,,81.77030,235.06112,1.99845,1.99845,early
2023-03-01 15:00:00,GBPUSD,0.00000,falling,new,against,slowing,-143.01955,250.03564,7.57898,7.57898,early
2023-03-01 15:00:00,CHFJPY,0.00000,falling,new,supports,,-42.68583,43.56176,8.10694,8.10694,early
2023-03-08 15:00:00,AUDUSD,0.19950,falling,new,supports,slowing,3.70708,179.75265,-28.82978,-25.19768,early
2023-03-08 15:00:00,USDJPY,0.19950,falling,new,supports,slowing,301.42006,430.80806,-24.58223,-26.04328,early
2023-03-08 15:00:00,EURAUD,0.19950,falling,new,supports,,21.40634,-160.19722,-22.57315,-25.35957,early
2023-03-08 15:00:00,GBPAUD,0.00000,rising,new,supports,,-159.44558,-340.32083,-34.41683,-35.05883,early
2023-03-08 15:00:00,NZDUSD,0.00000,falling,extended,supports,slowing,107.17380,341.47052,-16.26880,-25.50687,early
2023-03-08 15:00:00,AUDCHF,0.00000,falling,new,flat,,-169.99415,-204.42465,-21.32110,-21.32110,early
2023-03-08 15:00:00,EURJPY,0.00000,falling,new,supports,,319.12177,96.48200,-18.17213,-18.17213,early
2023-03-15 15:00:00,AUDJPY,0.19950,falling,extended,against,,101.14174,147.99341,42.65522,-31.15141,early
2023-03-15 15:00:00,GBPAUD,0.19950,rising,new,supports,,-51.95087,-242.36012,-10.05459,-26.61993,early
2023-03-15 15:00:00,AUDCHF,0.00000,falling,extended,flat,,106.63512,-185.84825,94.52105,63.83240,early
2023-03-15 15:00:00,AUDUSD,0.00000,falling,extended,supports,slowing,112.74738,115.58910,14.22045,14.22045,early
2023-03-15 15:00:00,CADJPY,0.19950,falling,new,against,,44.05522,288.25013,56.61896,86.74649,early
2023-03-15 15:00:00,GBPCAD,0.00000,rising,new,supports,,-108.72928,-102.32222,3.91513,3.91513,early
2023-03-15 15:00:00,CADCHF,0.00000,rising,new,supports,,49.89027,-44.89009,108.61451,91.07196,early
2023-03-22 15:00:00,AUDJPY,0.19950,falling,new,against,,-6.71105,206.00533,-107.05890,-31.23256,early
2023-03-22 15:00:00,EURAUD,0.19950,falling,new,supports,,-40.58732,-101.91230,-65.07787,-65.07787,early
2023-03-22 15:00:00,GBPAUD,0.00000,rising,new,flat,,-74.65728,-122.28531,-30.88200,-30.88200,early
2023-03-22 15:00:00,CADJPY,0.19950,falling,new,against,,110.06360,356.60922,-112.74015,-71.36762,early
2023-03-22 15:00:00,AUDCHF,0.00000,rising,new,against,,-54.39650,-230.14939,-58.70208,-58.70208,early
2023-03-22 15:00:00,EURCAD,0.00000,rising,new,supports,,75.92253,48.67326,-70.84033,-59.56260,early
2023-03-22 15:00:00,GBPCAD,0.00000,rising,new,supports,,41.79422,28.64006,-36.04677,-33.06770,early
2023-03-29 15:00:00,AUDJPY,0.19950,falling,new,against,,-53.51085,-18.97319,11.05720,11.05720,early
2023-03-29 15:00:00,GBPAUD,0.19950,falling,new,supports,,-54.26710,-235.45322,-0.05425,-0.05425,early
2023-03-29 15:00:00,NZDJPY,0.19950,falling,new,against,,44.53516,-66.04895,3.57318,3.57318,early
2023-03-29 15:00:00,AUDCHF,0.00000,rising,new,flat,,-86.66912,-421.50878,-6.10575,-6.10575,early
2023-03-29 15:00:00,GBPNZD,0.00000,falling,extended,supports,,44.01188,-282.50677,-3.03212,-3.03212,early
2023-03-29 15:00:00,USDJPY,0.00000,falling,new,against,slowing,-120.23631,76.83207,9.49499,9.49499,early
2023-03-29 15:00:00,EURAUD,0.00000,falling,extended,supports,,-12.54777,-302.27349,-11.53762,-11.53762,early
2023-04-05 15:00:00,GBPUSD,0.19950,falling,new,supports,slowing,-0.96241,-61.32855,6.97781,6.97781,early
2023-04-05 15:00:00,USDJPY,0.19950,falling,new,against,slowing,161.48449,315.30475,14.83425,14.83425,early
2023-04-05 15:00:00,USDCHF,0.00000,rising,new,flat,slowing,-90.90064,-200.03513,14.63951,14.63951,early
2023-04-05 15:00:00,GBPAUD,0.19950,falling,extended,supports,,-61.48486,-141.17869,-3.99291,-3.99291,early
2023-04-05 15:00:00,EURUSD,0.00000,rising,new,supports,slowing,-63.32155,-118.96095,12.31978,12.31978,early
2023-04-05 15:00:00,AUDJPY,0.00000,falling,new,against,,107.07356,242.83890,3.97019,3.97019,early
2023-04-05 15:00:00,NZDUSD,0.00000,falling,new,flat,slowing,186.04631,147.08371,21.80629,21.80629,early
2023-04-12 15:00:00,EURJPY,0.19950,falling,new,supports,,-84.85305,-76.14587,2.59570,2.59570,early
2023-04-12 15:00:00,EURUSD,0.19950,rising,new,supports,slowing,30.62915,19.45140,-1.86588,-1.86588,early
2023-04-12 15:00:00,EURNZD,0.00000,rising,extended,flat,,18.73190,244.90436,-5.79523,-5.79523,early
2023-04-12 15:00:00,GBPJPY,0.19950,falling,new,supports,,-91.54451,-209.46635,-7.76405,-7.76405,early
2023-04-12 15:00:00,GBPUSD,0.00000,falling,new,supports,slowing,23.92730,-113.94976,-12.02954,-12.02954,early
2023-04-12 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-96.95564,-160.08087,-0.67307,-0.67307,early
2023-04-12 15:00:00,GBPNZD,0.00000,falling,extended,against,,12.26223,111.66080,-14.89496,-14.89496,early
2023-04-19 15:00:00,CHFJPY,0.19950,falling,extended,supports,,-13.98835,-187.04786,-7.66564,-7.66564,early
2023-04-19 15:00:00,CADJPY,0.19950,falling,extended,supports,,189.42155,-177.32408,0.99808,0.99808,early
2023-04-19 15:00:00,GBPJPY,0.00000,falling,extended,supports,,43.75054,-228.40887,-0.11928,-0.11928,early
2023-04-19 15:00:00,EURJPY,0.00000,falling,extended,supports,,-9.30864,-86.28810,-1.59167,-1.59167,early
2023-04-19 15:00:00,NZDCHF,0.19950,falling,extended,against,,-209.17549,77.81584,-11.65961,-11.65961,early
2023-04-19 15:00:00,USDCHF,0.00000,falling,new,flat,slowing,-93.59082,8.56607,-7.62373,-7.62373,early
2023-04-19 15:00:00,AUDJPY,0.00000,falling,new,supports,,231.68958,-101.21410,2.26431,2.26431,early
2023-04-26 15:00:00,NZDCHF,0.19950,falling,extended,against,,133.09937,130.93015,-19.04971,-25.00275,early
2023-04-26 15:00:00,AUDCHF,0.19950,falling,extended,flat,,55.46514,61.79652,-16.13383,-25.04989,early
2023-04-26 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-156.19900,-222.16919,18.63809,18.63809,early
2023-04-26 15:00:00,CADCHF,0.00000,falling,extended,supports,,-40.96091,183.96370,-17.95538,-17.95538,early
2023-04-26 15:00:00,EURNZD,0.19950,falling,extended,flat,,169.22497,223.56063,-14.76273,-14.76273,early
2023-04-26 15:00:00,USDCHF,0.00000,falling,extended,flat,slowing,-33.53404,175.28093,12.13292,12.13292,early
2023-04-26 15:00:00,EURAUD,0.00000,rising,extended,supports,,91.28502,153.42854,-14.72591,-14.72591,early
2023-05-03 15:00:00,CHFJPY,0.19950,falling,extended,supports,,107.06211,-33.03950,3.27665,-27.03234,early
2023-05-03 15:00:00,EURJPY,0.19950,falling,extended,supports,,136.03957,42.58883,16.81875,16.81875,early
2023-05-03 15:00:00,GBPJPY,0.00000,falling,extended,supports,,6.09831,-202.10129,16.46335,-25.97617,early
2023-05-03 15:00:00,NZDCHF,0.19950,falling,extended,against,,230.22381,-108.58462,-35.69782,-35.69782,early
2023-05-03 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,58.33016,-324.46361,22.24431,22.24431,early
2023-05-03 15:00:00,CADCHF,0.00000,falling,extended,supports,,220.42282,303.37983,-28.38621,-28.38621,early
2023-05-03 15:00:00,AUDJPY,0.00000,falling,new,supports,,-70.71611,-15.87464,29.56025,-28.34241,early
2023-05-10 15:00:00,NZDJPY,0.19950,rising,new,supports,,-51.69749,95.16352,-0.05850,-0.05850,early
2023-05-10 15:00:00,EURNZD,0.19950,falling,new,flat,,43.30363,248.77652,-0.28970,-0.28970,early
2023-05-10 15:00:00,NZDUSD,0.00000,falling,new,supports,slowing,167.92846,492.29793,-17.31370,-17.31370,early
2023-05-10 15:00:00,GBPJPY,0.19950,rising,extended,supports,,-110.48703,-266.56149,2.18074,2.18074,early
2023-05-10 15:00:00,AUDJPY,0.00000,rising,new,supports,,-53.88632,-245.30382,-8.24493,-8.24493,early
2023-05-10 15:00:00,CHFJPY,0.00000,rising,extended,supports,,-123.92263,-198.71461,-6.95502,-6.95502,early
2023-05-10 15:00:00,NZDCAD,0.00000,falling,new,supports,,86.16260,499.36191,-18.35888,-18.35888,early
2023-05-17 15:00:00,NZDJPY,0.19950,rising,new,supports,,111.07584,-109.22238,-15.65546,-27.12062,early
2023-05-17 15:00:00,GBPJPY,0.19950,rising,extended,supports,,-29.51005,-305.90675,-21.27629,-21.27629,early
2023-05-17 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,-117.68924,-131.54995,-7.23542,-7.23542,early
2023-05-17 15:00:00,CHFJPY,0.00000,rising,extended,supports,,-49.10968,-157.72635,-17.82764,-17.82764,early
2023-05-17 15:00:00,CADJPY,0.00000,rising,extended,flat,,-39.14474,-280.62604,-36.77011,-34.56391,early
2023-05-17 15:00:00,EURNZD,0.19950,rising,new,supports,,163.67614,48.80206,-1.44226,-1.44226,early
2023-05-17 15:00:00,AUDNZD,0.00000,rising,extended,supports,,61.24876,290.20281,6.62277,6.62277,early
2023-05-24 15:00:00,CADJPY,0.19950,rising,new,flat,,-46.04318,-515.60632,-8.05782,-8.05782,early
2023-05-24 15:00:00,USDJPY,0.19950,falling,new,supports,slowing,-45.31708,-209.36918,-13.11572,-13.11572,early
2023-05-24 15:00:00,NZDJPY,0.00000,rising,new,supports,,139.25986,-341.31624,-3.00129,-3.00129,early
2023-05-24 15:00:00,GBPJPY,0.00000,rising,extended,supports,,-68.20252,-504.10797,-9.12475,-9.12475,early
2023-05-24 15:00:00,AUDJPY,0.00000,rising,new,supports,,59.01803,-570.17078,-11.42819,-11.42819,early
2023-05-24 15:00:00,EURCAD,0.19950,rising,new,against,,-99.52417,-129.40932,-3.35117,-3.35117,early
2023-05-24 15:00:00,EURUSD,0.00000,falling,new,against,slowing,-98.64122,177.21184,-7.99379,-7.99379,early
2023-05-31 15:00:00,NZDCAD,0.19950,rising,extended,against,,-77.45170,-99.86852,34.74012,34.74012,early
2023-05-31 15:00:00,NZDUSD,0.19950,rising,extended,against,slowing,89.01717,152.96412,45.62478,45.62478,early
2023-05-31 15:00:00,EURCAD,0.19950,falling,new,against,,-121.33870,-20.46723,20.79167,20.79167,early
2023-05-31 15:00:00,EURUSD,0.00000,falling,new,against,slowing,45.42482,232.65764,31.54115,31.54115,early
2023-05-31 15:00:00,CADJPY,0.00000,falling,new,flat,,-180.88815,-566.49220,19.93049,19.93049,early
2023-05-31 15:00:00,USDJPY,0.00000,falling,new,supports,slowing,-14.69109,-313.53798,30.51267,30.51267,early
2023-05-31 15:00:00,AUDCAD,0.00000,falling,extended,against,,118.94980,-27.60821,37.51812,37.51812,early
2023-06-07 15:00:00,NZDCAD,0.19950,rising,new,against,,241.75457,150.83576,-13.48451,-13.48451,early
2023-06-07 15:00:00,NZDUSD,0.19950,rising,new,against,slowing,301.69490,220.26890,-19.75811,-19.75811,early
2023-06-07 15:00:00,CADJPY,0.19950,falling,extended,flat,,-14.54997,-392.03270,-12.65098,-12.65098,early
2023-06-07 15:00:00,USDJPY,0.00000,falling,new,supports,slowing,46.14746,-321.80464,-18.46646,-18.46646,early
2023-06-07 15:00:00,GBPNZD,0.00000,rising,extended,against,,106.03947,14.19705,-5.90314,-5.90314,early
2023-06-07 15:00:00,AUDNZD,0.00000,falling,new,against,,48.06586,216.14400,-7.62849,-7.62849,early
2023-06-07 15:00:00,NZDCHF,0.00000,rising,extended,against,,172.85105,99.99948,-3.45615,-3.45615,early
2023-06-14 15:00:00,AUDJPY,0.19950,falling,extended,supports,,-121.18702,152.65856,15.44410,15.44410,early
2023-06-14 15:00:00,GBPJPY,0.19950,falling,extended,supports,,-227.71128,-149.54210,-15.20792,-15.20792,early
2023-06-14 15:00:00,CADJPY,0.00000,falling,extended,supports,,-274.12502,1.43021,-5.72041,-5.72041,early
2023-06-14 15:00:00,AUDNZD,0.19950,falling,new,against,,-0.09125,163.71751,21.07943,21.07943,early
2023-06-14 15:00:00,AUDUSD,0.00000,falling,extended,against,slowing,74.35033,71.84340,58.41062,58.41062,early
2023-06-14 15:00:00,AUDCHF,0.00000,falling,new,against,,98.37354,407.08134,11.82853,11.82853,early
2023-06-14 15:00:00,EURAUD,0.00000,falling,new,against,,159.33882,312.39864,29.75750,29.75750,early
2023-06-21 15:00:00,AUDJPY,0.19950,falling,extended,supports,,90.50355,190.71649,-4.25565,-4.25565,early
2023-06-21 15:00:00,CADJPY,0.19950,falling,extended,supports,,-96.92906,149.06122,9.04432,9.04432,early
2023-06-21 15:00:00,GBPJPY,0.00000,falling,extended,supports,,-70.92560,39.42430,-10.61034,-10.61034,early
2023-06-21 15:00:00,EURJPY,0.00000,falling,extended,supports,,-106.24830,-55.11898,-12.91803,-12.91803,early
2023-06-21 15:00:00,AUDUSD,0.19950,falling,new,against,slowing,239.71118,25.69538,-25.80988,-31.41431,early
2023-06-21 15:00:00,NZDJPY,0.00000,falling,extended,supports,,14.00082,77.36287,-8.98611,-8.98611,early
2023-06-21 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-122.24957,-237.48762,-3.14980,-3.14980,early
2023-06-28 15:00:00,CADJPY,0.19950,falling,extended,supports,,-6.42865,245.04876,-12.40210,-12.40210,early
2023-06-28 15:00:00,EURJPY,0.19950,falling,extended,supports,,10.27499,109.91230,-26.13531,-26.13531,early
2023-06-28 15:00:00,AUDJPY,0.00000,falling,extended,supports,,-87.54491,65.73043,14.08753,14.08753,early
2023-06-28 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-17.09880,-129.53068,-22.86977,-22.86977,early
2023-06-28 15:00:00,GBPJPY,0.00000,falling,extended,supports,,-79.79340,38.12607,-18.62892,-18.62892,early
2023-06-28 15:00:00,NZDJPY,0.00000,falling,extended,supports,,-179.32461,70.24231,5.86624,5.86624,early
2023-06-28 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,-22.95775,267.92681,-14.59474,-14.59474,early
2023-07-05 15:00:00,NZDJPY,0.19950,falling,extended,supports,,280.41421,258.34612,-5.20256,-5.20256,early
2023-07-05 15:00:00,GBPJPY,0.19950,falling,extended,supports,,228.88818,90.82869,-1.85081,-1.85081,early
2023-07-05 15:00:00,EURJPY,0.00000,falling,extended,supports,,216.98157,28.62199,3.85112,3.85112,early
2023-07-05 15:00:00,CHFJPY,0.00000,falling,extended,supports,,105.23126,-131.76356,0.77655,0.77655,early
2023-07-05 15:00:00,CADJPY,0.00000,falling,extended,supports,,378.91294,141.46273,-0.00000,-0.00000,early
2023-07-05 15:00:00,AUDJPY,0.00000,falling,extended,supports,,270.88695,277.50317,2.95907,2.95907,early
2023-07-05 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,448.76491,93.99921,-7.15958,-7.15958,early
2023-07-12 15:00:00,AUDCHF,0.19950,falling,new,against,,-119.66466,-280.89556,8.49654,8.49654,early
2023-07-12 15:00:00,USDCHF,0.19950,falling,new,flat,slowing,-91.40096,106.89098,-3.80303,-3.80303,early
2023-07-12 15:00:00,EURAUD,0.19950,falling,new,supports,,-92.65128,-253.92045,-2.01225,-2.01225,early
2023-07-12 15:00:00,GBPAUD,0.00000,falling,new,supports,,44.65899,-172.79444,9.37131,9.37131,early
2023-07-12 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-203.37051,-277.68384,-21.18877,-21.18877,early
2023-07-12 15:00:00,CADCHF,0.00000,falling,new,flat,,-76.61996,-91.17155,-6.83527,-6.83527,early
2023-07-12 15:00:00,NZDCHF,0.00000,falling,new,flat,,-168.23578,-285.85057,-2.19873,-2.19873,early
2023-07-19 15:00:00,AUDCHF,0.19950,falling,new,against,,20.18684,-272.83136,4.29941,4.29941,early
2023-07-19 15:00:00,USDCHF,0.19950,rising,extended,flat,slowing,31.52608,216.97342,-12.90945,-12.90945,early
2023-07-19 15:00:00,CADCHF,0.00000,falling,new,against,,-13.40200,-50.25425,-17.60227,-17.60227,early
2023-07-19 15:00:00,NZDCHF,0.00000,rising,extended,flat,,-21.63837,-264.52473,15.83856,15.83856,early
2023-07-19 15:00:00,GBPCHF,0.00000,rising,new,against,,58.00115,101.39390,18.93897,18.93897,early
2023-07-19 15:00:00,EURAUD,0.19950,rising,new,supports,,93.10862,-227.27640,7.88415,7.88415,early
2023-07-19 15:00:00,CHFJPY,0.00000,falling,extended,supports,,-14.29263,-206.55067,-8.15109,-8.15109,early
2023-07-26 15:00:00,USDCHF,0.19950,rising,new,flat,slowing,177.59170,183.91085,-29.38960,-31.18660,early
2023-07-26 15:00:00,CADCHF,0.19950,falling,new,against,,91.54080,-56.10005,-14.94367,-14.94367,early
2023-07-26 15:00:00,USDJPY,0.19950,rising,new,against,slowing,196.88535,295.48362,-14.99106,-30.37382,early
2023-07-26 15:00:00,CADJPY,0.00000,falling,new,against,,110.01469,54.92456,-0.94146,-0.94146,early
2023-07-26 15:00:00,GBPUSD,0.00000,rising,extended,supports,slowing,170.35762,168.70567,-14.23091,-14.23091,early
2023-07-26 15:00:00,EURCHF,0.00000,falling,extended,against,,51.67458,-12.93428,-11.61762,-11.61762,early
2023-07-26 15:00:00,AUDUSD,0.00000,rising,new,supports,slowing,321.10280,433.25236,-16.35898,-34.42048,early
2023-08-02 15:00:00,AUDCHF,0.19950,rising,new,against,,-37.50550,-81.29415,0.87059,0.87059,early
2023-08-02 15:00:00,NZDCHF,0.19950,rising,new,flat,,-67.83254,-176.35875,-6.08614,-6.08614,early
2023-08-02 15:00:00,CADCHF,0.00000,falling,new,against,,-92.69038,-144.94393,-9.49199,-9.49199,early
2023-08-02 15:00:00,AUDJPY,0.19950,rising,new,against,,0.85395,116.95047,14.35769,14.35769,early
2023-08-02 15:00:00,NZDJPY,0.00000,rising,new,against,,-30.64410,22.30589,6.71646,6.71646,early
2023-08-02 15:00:00,GBPCHF,0.00000,rising,new,against,,-8.96379,0.67196,0.00000,0.00000,early
2023-08-02 15:00:00,EURAUD,0.00000,rising,new,supports,,-59.20723,-61.04996,1.04653,1.04653,early
2023-08-09 15:00:00,AUDUSD,0.19950,rising,new,supports,slowing,-131.52857,-221.07326,11.34239,11.34239,early
2023-08-09 15:00:00,NZDUSD,0.19950,falling,extended,flat,slowing,-165.64855,-292.11526,9.92154,9.92154,early
2023-08-09 15:00:00,USDJPY,0.00000,rising,extended,supports,slowing,-154.21415,-279.16743,-8.46168,-8.46168,early
2023-08-09 15:00:00,AUDCHF,0.19950,rising,extended,supports,,-111.60046,-46.42209,15.29252,15.29252,early
2023-08-09 15:00:00,NZDCHF,0.00000,falling,extended,flat,,-146.90994,-117.77448,10.84108,10.84108,early
2023-08-09 15:00:00,EURAUD,0.00000,rising,extended,supports,,-66.00723,20.14357,12.12748,12.12748,early
2023-08-09 15:00:00,EURNZD,0.00000,falling,extended,supports,,-100.55488,-50.78762,10.11172,10.11172,early
2023-08-16 15:00:00,NZDUSD,0.19950,falling,new,flat,slowing,43.11400,-54.70459,-21.51948,-21.51948,early
2023-08-16 15:00:00,AUDUSD,0.19950,rising,new,supports,slowing,45.47839,-22.93374,-27.33365,-27.33365,early
2023-08-16 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,82.08056,-111.97531,-38.09491,-28.32259,early
2023-08-16 15:00:00,GBPNZD,0.19950,falling,extended,supports,,69.88656,151.24948,0.32663,0.32663,early
2023-08-16 15:00:00,GBPAUD,0.00000,rising,extended,supports,,71.80991,182.57142,-5.85959,-5.85959,early
2023-08-16 15:00:00,GBPJPY,0.00000,falling,extended,supports,,108.53518,93.78016,-16.24739,-16.24739,early
2023-08-16 15:00:00,EURUSD,0.00000,rising,new,against,slowing,-38.27347,-154.49301,-26.32291,-26.32291,early
2023-08-23 15:00:00,AUDUSD,0.19950,falling,new,supports,slowing,39.80750,46.19587,6.49321,6.49321,early
2023-08-23 15:00:00,NZDUSD,0.19950,falling,new,flat,slowing,12.46335,1.67384,-0.50219,-0.50219,early
2023-08-23 15:00:00,USDJPY,0.00000,rising,extended,supports,slowing,-90.78614,-212.78890,-16.83630,-16.83630,early
2023-08-23 15:00:00,USDCAD,0.00000,falling,new,against,slowing,18.55185,85.87818,4.94750,4.94750,early
2023-08-23 15:00:00,AUDCHF,0.19950,falling,extended,supports,,25.04560,236.08252,-1.75979,-1.75979,early
2023-08-23 15:00:00,GBPAUD,0.00000,rising,extended,supports,,31.54303,306.08784,2.54389,2.54389,early
2023-08-23 15:00:00,EURAUD,0.00000,rising,new,supports,,-19.21676,182.78727,4.13885,4.13885,early
2023-08-30 15:00:00,GBPJPY,0.19950,falling,extended,supports,,62.79807,237.58876,-17.36681,-17.36681,early
2023-08-30 15:00:00,GBPNZD,0.19950,falling,extended,supports,,-2.93758,383.34344,-20.04898,-20.04898,early
2023-08-30 15:00:00,CHFJPY,0.19950,falling,extended,supports,,56.50626,236.42482,-5.55956,-5.55956,early
2023-08-30 15:00:00,NZDCHF,0.00000,falling,extended,supports,,-9.24827,382.27645,-12.00766,-12.00766,early
2023-08-30 15:00:00,EURJPY,0.00000,rising,extended,supports,,80.46914,149.39348,-18.46876,-18.46876,early
2023-08-30 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,-116.24771,-239.65890,-22.30262,-22.30262,early
2023-08-30 15:00:00,GBPCAD,0.00000,falling,extended,supports,,75.72975,479.68471,-7.41354,-7.41354,early
2023-09-06 15:00:00,NZDUSD,0.19950,falling,extended,supports,slowing,71.76212,81.47738,-6.55503,-6.55503,early
2023-09-06 15:00:00,USDJPY,0.19950,falling,extended,supports,slowing,12.97797,-79.63278,-2.30269,-2.30269,early
2023-09-06 15:00:00,EURUSD,0.00000,rising,new,against,slowing,21.49310,-183.65388,12.50834,12.50834,early
2023-09-06 15:00:00,AUDUSD,0.00000,falling,extended,supports,slowing,66.61095,-71.08122,-2.89898,-2.89898,early
2023-09-06 15:00:00,GBPUSD,0.00000,falling,new,against,slowing,-8.48496,-278.36251,5.36086,5.36086,early
2023-09-06 15:00:00,USDCHF,0.00000,falling,new,flat,slowing,-1.00838,-261.81460,11.37280,11.37280,early
2023-09-06 15:00:00,USDCAD,0.00000,falling,extended,against,slowing,89.88064,-61.75518,12.81394,12.81394,early
2023-09-13 15:00:00,GBPUSD,0.19950,falling,new,against,slowing,-80.56455,-149.66414,0.40040,0.40040,early
2023-09-13 15:00:00,GBPCAD,0.19950,falling,new,against,,-160.73585,-88.09975,14.64345,14.64345,early
2023-09-13 15:00:00,EURUSD,0.19950,falling,new,against,slowing,-20.09301,-115.37157,-3.53953,-3.53953,early
2023-09-13 15:00:00,USDCHF,0.00000,falling,new,flat,slowing,-30.98592,-112.07782,-8.23465,-8.23465,early
2023-09-13 15:00:00,GBPAUD,0.00000,falling,new,against,,-195.32632,-122.30811,7.35655,7.35655,early
2023-09-13 15:00:00,EURCAD,0.00000,falling,new,against,,-100.43071,-53.40983,11.42428,11.42428,early
2023-09-13 15:00:00,CADCHF,0.00000,falling,new,flat,,-111.96468,-51.04849,6.06566,6.06566,early
2023-09-20 15:00:00,GBPCAD,0.19950,falling,new,against,,-145.04418,5.25948,-5.11055,-5.11055,early
2023-09-20 15:00:00,CADJPY,0.19950,falling,new,supports,,-53.02287,56.96074,3.63512,3.63512,early
2023-09-20 15:00:00,CADCHF,0.00000,falling,new,flat,,-205.92509,164.41833,-8.24742,-8.24742,early
2023-09-20 15:00:00,GBPAUD,0.19950,falling,new,against,,-4.72244,60.14678,42.12470,42.12470,early
2023-09-20 15:00:00,AUDJPY,0.00000,falling,new,flat,,86.77718,111.76226,50.36196,50.36196,early
2023-09-20 15:00:00,GBPNZD,0.00000,falling,new,against,,-126.34250,4.02656,43.36051,43.36051,early
2023-09-20 15:00:00,EURCAD,0.00000,falling,new,against,,-128.87471,27.90632,-18.21310,-18.21310,early
2023-09-27 15:00:00,GBPCAD,0.19950,falling,new,flat,,187.04277,197.21586,2.59261,2.59261,early
2023-09-27 15:00:00,CADCHF,0.19950,falling,new,supports,,208.17465,463.38160,-15.42416,-15.42416,early
2023-09-27 15:00:00,GBPUSD,0.19950,falling,new,flat,slowing,19.84708,5.68638,6.75965,6.75965,early
2023-09-27 15:00:00,USDCHF,0.00000,falling,new,supports,slowing,41.50062,273.21981,-10.27213,-10.27213,early
2023-09-27 15:00:00,GBPNZD,0.00000,falling,new,against,,26.68268,180.00101,13.65223,13.65223,early
2023-09-27 15:00:00,NZDCHF,0.00000,falling,new,flat,,48.54825,447.48244,-0.09172,-0.09172,early
2023-09-27 15:00:00,EURCAD,0.00000,falling,new,against,,175.89559,261.18748,-7.18257,-7.18257,early
2023-10-04 15:00:00,GBPNZD,0.19950,falling,new,against,,-47.39004,132.98075,4.65228,4.65228,early
2023-10-04 15:00:00,NZDCHF,0.19950,falling,new,flat,,-18.96922,220.77227,14.19433,14.19433,early
2023-10-04 15:00:00,GBPUSD,0.19950,falling,extended,flat,slowing,120.21341,-23.63980,-3.45540,-3.45540,early
2023-10-04 15:00:00,USDCHF,0.00000,falling,new,supports,slowing,148.72840,64.05856,2.18304,2.18304,early
2023-10-04 15:00:00,EURNZD,0.00000,falling,new,against,,-77.88034,175.11901,6.98088,6.98088,early
2023-10-04 15:00:00,GBPCAD,0.00000,falling,new,flat,,30.63751,78.42359,-2.39489,-2.39489,early
2023-10-04 15:00:00,GBPJPY,0.00000,falling,new,against,,131.90492,118.88531,11.35971,11.35971,early
2023-10-11 15:00:00,GBPNZD,0.19950,falling,new,against,,151.07642,158.08888,7.88037,7.88037,early
2023-10-11 15:00:00,NZDJPY,0.19950,rising,extended,flat,,218.65721,47.09019,-6.68747,-6.68747,early
2023-10-11 15:00:00,NZDCHF,0.00000,falling,new,flat,,321.20314,215.08405,8.18767,8.18767,early
2023-10-11 15:00:00,EURNZD,0.00000,falling,new,against,,199.66708,257.23045,3.17730,3.17730,early
2023-10-11 15:00:00,NZDCAD,0.00000,falling,new,against,,218.58187,38.73180,18.53579,18.53579,early
2023-10-11 15:00:00,AUDNZD,0.00000,falling,new,flat,,163.69205,184.05870,8.97565,8.97565,early
2023-10-11 15:00:00,NZDUSD,0.00000,falling,new,against,slowing,276.48117,170.25572,1.90985,1.90985,early
2023-10-18 15:00:00,AUDUSD,0.19950,rising,extended,supports,slowing,-3.15759,297.81230,2.44674,2.44674,early
2023-10-18 15:00:00,USDCAD,0.19950,rising,extended,supports,slowing,-55.62041,27.41420,-9.85560,-9.85560,early
2023-10-18 15:00:00,GBPUSD,0.00000,falling,extended,flat,slowing,-8.89394,238.96252,-6.83212,-6.83212,early
2023-10-18 15:00:00,AUDCHF,0.19950,falling,new,flat,,-40.92685,157.73060,8.78349,8.78349,early
2023-10-18 15:00:00,NZDUSD,0.00000,rising,extended,supports,slowing,-58.56081,292.99193,-1.62194,-1.62194,early
2023-10-18 15:00:00,EURUSD,0.00000,rising,extended,against,slowing,48.97142,312.31507,3.79818,3.79818,early
2023-10-18 15:00:00,CADCHF,0.00000,rising,new,flat,,-93.03817,-112.28968,-3.42988,-3.42988,early
2023-10-25 15:00:00,CADCHF,0.19950,falling,new,flat,,88.46396,-85.37320,1.15398,1.15398,early
2023-10-25 15:00:00,NZDCHF,0.19950,rising,new,flat,,178.16192,208.92726,-18.89670,-18.89670,early
2023-10-25 15:00:00,AUDCHF,0.00000,falling,new,flat,,213.34492,205.57189,-20.28487,-20.28487,early
2023-10-25 15:00:00,CHFJPY,0.00000,falling,new,flat,,95.83516,-92.26378,7.31376,7.31376,early
2023-10-25 15:00:00,USDCHF,0.00000,falling,new,against,slowing,167.66064,-105.95836,15.47192,15.47192,early
2023-10-25 15:00:00,EURCAD,0.19950,falling,new,supports,,-34.99428,-242.56058,-0.13720,-0.13720,early
2023-10-25 15:00:00,EURNZD,0.00000,falling,new,supports,,54.09482,50.72086,-18.40476,-18.40476,early
2023-11-01 15:00:00,CHFJPY,0.19950,falling,new,flat,,-118.79489,-153.43275,-20.79629,-20.79629,early
2023-11-01 15:00:00,AUDJPY,0.19950,falling,extended,flat,,-74.00085,-157.91541,-39.61004,-25.60859,early
2023-11-01 15:00:00,EURJPY,0.00000,rising,new,supports,,-148.91709,-165.80820,-22.15588,-22.15588,early
2023-11-01 15:00:00,NZDCHF,0.19950,rising,new,flat,,24.65744,149.54756,6.12485,6.12485,early
2023-11-01 15:00:00,AUDNZD,0.00000,rising,new,flat,,70.75225,146.60983,-10.85712,-10.85712,early
2023-11-01 15:00:00,CADCHF,0.00000,falling,new,flat,,-69.24944,-181.98759,-12.58197,-12.58197,early
2023-11-01 15:00:00,AUDCAD,0.00000,falling,new,flat,,-22.61805,-185.36446,-31.98415,-31.98415,early
2023-11-08 15:00:00,EURNZD,0.19950,falling,new,supports,,38.50527,315.38504,-15.89781,-15.89781,early
2023-11-08 15:00:00,EURCAD,0.19950,falling,new,supports,,-47.20653,93.03690,0.33847,0.33847,early
2023-11-08 15:00:00,NZDCHF,0.19950,rising,new,flat,,47.07524,112.07139,-7.04973,-7.04973,early
2023-11-08 15:00:00,AUDNZD,0.00000,rising,new,flat,,15.79094,141.33953,5.95153,5.95153,early
2023-11-08 15:00:00,CADCHF,0.00000,falling,new,flat,,-38.46602,-110.40878,11.13372,11.13372,early
2023-11-08 15:00:00,EURJPY,0.00000,falling,extended,supports,,-152.25297,164.48545,-9.62926,-9.62926,early
2023-11-08 15:00:00,NZDUSD,0.00000,rising,extended,flat,slowing,186.76648,394.49712,-17.48385,-17.48385,early
2023-11-15 15:00:00,EURJPY,0.19950,falling,new,supports,,79.90882,453.64655,-13.96644,-13.96644,early
2023-11-15 15:00:00,NZDJPY,0.19950,falling,extended,flat,,118.48126,235.17679,-13.67899,-13.67899,early
2023-11-15 15:00:00,AUDJPY,0.00000,falling,extended,supports,,69.84788,301.29001,-6.59999,-6.59999,early
2023-11-15 15:00:00,GBPJPY,0.00000,falling,new,flat,,67.84198,321.74604,-12.22295,-12.22295,early
2023-11-15 15:00:00,EURUSD,0.19950,rising,new,supports,slowing,-0.41415,65.32757,17.57866,17.57866,early
2023-11-15 15:00:00,EURCAD,0.00000,falling,new,supports,,-62.12869,128.83936,1.21275,1.21275,early
2023-11-15 15:00:00,NZDUSD,0.00000,rising,new,flat,slowing,37.04200,-153.42582,13.01533,13.01533,early
2023-11-22 15:00:00,NZDUSD,0.19950,rising,new,flat,slowing,-241.36183,-457.34149,-22.46611,-22.46611,early
2023-11-22 15:00:00,AUDUSD,0.19950,rising,new,supports,slowing,-133.49242,-358.17567,-11.17344,-11.17344,early
2023-11-22 15:00:00,NZDCAD,0.19950,rising,new,flat,,-127.76037,-143.22837,8.83836,8.83836,early
2023-11-22 15:00:00,AUDCAD,0.00000,rising,new,supports,,-19.18986,-43.88774,20.04343,20.04343,early
2023-11-22 15:00:00,NZDJPY,0.00000,rising,extended,flat,,-87.55964,-48.30244,-15.67651,-15.67651,early
2023-11-22 15:00:00,AUDJPY,0.00000,falling,extended,supports,,21.39312,51.66725,-4.24338,-4.24338,early
2023-11-22 15:00:00,GBPUSD,0.00000,rising,new,flat,slowing,-189.06890,-166.51796,-25.28313,-25.28313,early
2023-11-29 15:00:00,NZDUSD,0.19950,rising,new,flat,slowing,-3.41081,-294.99578,-1.54325,-1.54325,early
2023-11-29 15:00:00,GBPUSD,0.19950,rising,new,flat,slowing,82.16895,-72.19851,-8.58491,-8.58491,early
2023-11-29 15:00:00,EURUSD,0.00000,rising,new,supports,slowing,169.77322,-120.09817,-7.65390,-7.65390,early
2023-11-29 15:00:00,USDCHF,0.00000,rising,new,flat,slowing,-15.72755,-335.05548,-23.25847,-23.25847,early
2023-11-29 15:00:00,AUDUSD,0.00000,rising,new,supports,slowing,62.49523,-340.01479,-2.26547,-2.26547,early
2023-11-29 15:00:00,NZDCAD,0.19950,rising,extended,flat,,15.79127,-7.28907,2.86887,2.86887,early
2023-11-29 15:00:00,NZDJPY,0.00000,rising,extended,flat,,8.71051,63.35153,13.44582,13.44582,early
2023-12-06 15:00:00,NZDUSD,0.19950,rising,extended,flat,accelerating,54.30482,-111.90893,21.76049,21.76049,early
2023-12-06 15:00:00,EURNZD,0.19950,rising,extended,against,,58.60848,-6.30806,2.56808,2.56808,early
2023-12-06 15:00:00,USDCHF,0.19950,falling,new,flat,accelerating,29.31908,-244.03183,14.65243,14.65243,early
2023-12-06 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,53.58656,-27.99268,24.85547,24.85547,early
2023-12-06 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,-141.08562,-248.85708,8.49061,8.49061,early
2023-12-06 15:00:00,AUDUSD,0.00000,rising,extended,supports,accelerating,-5.08997,-198.99769,39.28631,39.28631,early
2023-12-06 15:00:00,NZDCAD,0.00000,rising,extended,flat,,47.16311,46.68195,4.90874,4.90874,early
2023-12-13 15:00:00,EURJPY,0.19950,rising,new,against,,62.50666,190.27423,-53.57627,-53.57627,early
2023-12-13 15:00:00,USDJPY,0.19950,rising,new,flat,accelerating,-101.99330,31.39893,-138.91664,-138.91664,early
2023-12-13 15:00:00,GBPJPY,0.00000,rising,new,flat,,11.10394,198.49377,-58.85054,-58.85054,early
2023-12-13 15:00:00,CADJPY,0.00000,rising,new,flat,,86.58667,175.18696,-86.96262,-86.96262,early
2023-12-13 15:00:00,AUDJPY,0.00000,rising,new,against,,179.77488,201.64302,-16.01055,-16.01055,early
2023-12-13 15:00:00,CHFJPY,0.00000,rising,new,flat,,71.71723,318.38757,-65.03403,-65.03403,early
2023-12-13 15:00:00,NZDJPY,0.00000,rising,new,flat,,164.99797,200.17651,-14.34196,-14.34196,early
2023-12-20 15:00:00,NZDUSD,0.19950,falling,extended,flat,accelerating,-79.01612,316.05886,35.45169,35.45169,early
2023-12-20 15:00:00,USDJPY,0.19950,rising,new,flat,accelerating,-103.32557,326.21206,8.21235,8.21235,early
2023-12-20 15:00:00,EURNZD,0.19950,falling,new,against,,41.98442,202.00415,12.49570,12.49570,early
2023-12-20 15:00:00,AUDUSD,0.00000,falling,extended,supports,accelerating,-115.33154,363.53424,36.99273,36.99273,early
2023-12-20 15:00:00,EURJPY,0.00000,rising,new,against,,17.93222,212.00655,-16.42619,-16.42619,early
2023-12-20 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,-86.93576,147.77217,16.06558,16.06558,early
2023-12-20 15:00:00,GBPNZD,0.00000,falling,extended,flat,,15.92622,307.61728,15.04514,15.04514,early
2023-12-27 15:00:00,USDJPY,0.19950,rising,extended,flat,accelerating,97.54741,327.57158,-22.46693,-22.46693,early
2023-12-27 15:00:00,AUDUSD,0.19950,rising,extended,supports,accelerating,203.51233,366.40452,11.82456,11.82456,early
2023-12-27 15:00:00,USDCAD,0.00000,rising,new,flat,accelerating,109.80680,210.93481,6.05827,6.05827,early
2023-12-27 15:00:00,USDCHF,0.00000,rising,extended,flat,accelerating,75.29611,199.79428,-33.44679,-51.70661,early
2023-12-27 15:00:00,NZDUSD,0.00000,falling,extended,flat,accelerating,179.67605,339.27930,8.59601,8.59601,early
2023-12-27 15:00:00,GBPJPY,0.19950,rising,new,flat,,-28.66172,299.91957,-17.95322,-17.95322,early
2023-12-27 15:00:00,GBPAUD,0.00000,rising,new,supports,,77.31461,338.54057,16.39059,16.39059,early
2024-01-03 15:00:00,USDJPY,0.19950,rising,extended,flat,accelerating,139.17038,178.03293,-25.24321,-25.24321,early
2024-01-03 15:00:00,GBPJPY,0.19950,rising,new,flat,,224.68077,260.71490,3.55683,3.55683,early
2024-01-03 15:00:00,USDCHF,0.19950,rising,extended,flat,accelerating,-13.85099,64.36605,-21.99375,-21.99375,early
2024-01-03 15:00:00,GBPCHF,0.00000,rising,extended,flat,,72.65691,148.22258,7.66373,7.66373,early
2024-01-03 15:00:00,AUDUSD,0.00000,rising,extended,supports,accelerating,23.41782,151.16323,-26.22111,-26.22111,early
2024-01-03 15:00:00,GBPAUD,0.00000,rising,extended,supports,,108.84440,233.35487,2.25894,2.25894,early
2024-01-03 15:00:00,EURJPY,0.00000,rising,new,flat,,196.56241,138.50532,-13.05925,-13.05925,early
2024-01-10 15:00:00,CHFJPY,0.19950,rising,extended,flat,,3.06988,78.50428,-3.21558,-3.21558,early
2024-01-10 15:00:00,USDCHF,0.19950,rising,extended,flat,accelerating,195.53046,237.54334,1.82067,1.82067,early
2024-01-10 15:00:00,AUDJPY,0.19950,rising,new,supports,,59.14377,94.38455,-11.64001,-11.64001,early
2024-01-10 15:00:00,NZDJPY,0.00000,rising,new,flat,,24.89383,31.47261,2.81154,2.81154,early
2024-01-10 15:00:00,AUDUSD,0.00000,rising,extended,supports,accelerating,251.93563,253.46718,-6.27198,-6.27198,early
2024-01-10 15:00:00,NZDUSD,0.00000,falling,extended,flat,accelerating,217.80741,190.27973,2.00682,2.00682,early
2024-01-10 15:00:00,GBPJPY,0.00000,rising,new,flat,,-130.54610,-75.95306,-9.81336,-9.81336,early
2024-01-17 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,112.46126,-67.14838,19.21943,19.21943,early
2024-01-17 15:00:00,USDJPY,0.19950,rising,new,flat,accelerating,101.96605,-145.05220,11.99053,11.99053,early
2024-01-17 15:00:00,GBPAUD,0.19950,falling,new,against,,37.29038,18.69241,3.22427,3.22427,early
2024-01-17 15:00:00,NZDUSD,0.00000,falling,new,flat,accelerating,55.79568,-19.05154,14.11097,14.11097,early
2024-01-17 15:00:00,GBPJPY,0.00000,rising,new,flat,,26.64558,-59.42970,-4.41728,-4.41728,early
2024-01-17 15:00:00,AUDCHF,0.00000,falling,new,against,,52.77986,140.56676,-10.14288,-10.14288,early
2024-01-17 15:00:00,GBPNZD,0.00000,falling,new,flat,,-19.00108,66.61989,-2.33526,-2.33526,early
2024-01-24 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,11.72896,-91.88473,-34.90467,-34.90467,early
2024-01-24 15:00:00,GBPAUD,0.19950,rising,new,against,,27.87110,19.09953,-13.41128,-13.41128,early
2024-01-24 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,44.12107,66.67613,-26.02531,-26.02531,early
2024-01-24 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,51.99123,-222.52264,-42.22683,-25.17957,early
2024-01-24 15:00:00,GBPNZD,0.00000,rising,new,flat,,59.21462,177.23864,-5.31044,-5.31044,early
2024-01-24 15:00:00,GBPJPY,0.00000,rising,extended,flat,,67.86639,-111.75405,-20.54445,-20.54445,early
2024-01-24 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,94.31432,-19.48185,-21.05794,-21.05794,early
2024-01-31 15:00:00,GBPJPY,0.19950,falling,new,flat,,-39.91893,-248.92950,3.19667,3.19667,early
2024-01-31 15:00:00,GBPAUD,0.19950,falling,new,against,,-45.79714,-116.92508,-6.67243,-6.67243,early
2024-01-31 15:00:00,USDJPY,0.19950,falling,new,flat,accelerating,-119.94881,-311.91448,-14.05777,-14.05777,early
2024-01-31 15:00:00,CADJPY,0.00000,falling,new,flat,,-39.22021,-159.56459,17.82083,17.82083,early
2024-01-31 15:00:00,CHFJPY,0.00000,falling,extended,flat,,38.96233,-58.08738,10.27191,10.27191,early
2024-01-31 15:00:00,EURJPY,0.00000,falling,new,flat,,-23.21303,-286.60522,6.17214,6.17214,early
2024-01-31 15:00:00,GBPNZD,0.00000,rising,new,flat,,7.95571,-46.39887,3.96419,3.96419,early
2024-02-07 15:00:00,AUDUSD,0.19950,falling,new,against,slowing,-65.61683,56.51156,-16.00588,-16.00588,early
2024-02-07 15:00:00,USDCHF,0.19950,rising,new,flat,slowing,-166.02635,-114.56264,-31.08511,-33.72333,early
2024-02-07 15:00:00,AUDCAD,0.19950,falling,new,against,,-2.55904,89.71970,-17.62666,-17.62666,early
2024-02-07 15:00:00,GBPAUD,0.00000,falling,new,against,,-0.67192,-31.48024,-14.00752,-14.00752,early
2024-02-07 15:00:00,NZDUSD,0.00000,rising,new,flat,slowing,-46.57922,25.82017,-4.66345,-4.66345,early
2024-02-07 15:00:00,USDJPY,0.00000,falling,new,flat,slowing,-179.06067,-95.58990,-12.77489,-12.77489,early
2024-02-07 15:00:00,EURUSD,0.00000,falling,new,flat,slowing,-32.91720,137.10860,14.27011,14.27011,early
2024-02-14 15:00:00,USDCHF,0.19950,falling,new,flat,slowing,62.46944,95.04692,7.55871,7.55871,early
2024-02-14 15:00:00,CADCHF,0.19950,falling,new,flat,,32.16299,34.08072,1.52911,1.52911,early
2024-02-14 15:00:00,NZDCHF,0.00000,falling,new,flat,,-79.34387,-25.28470,9.55172,9.55172,early
2024-02-14 15:00:00,GBPCHF,0.00000,falling,new,flat,,12.36886,-100.85171,-2.02274,-2.02274,early
2024-02-14 15:00:00,USDJPY,0.19950,falling,new,flat,slowing,24.49560,192.99433,3.85076,3.85076,early
2024-02-14 15:00:00,AUDCHF,0.00000,falling,new,flat,,-25.18893,-112.85386,1.30452,1.30452,early
2024-02-14 15:00:00,CADJPY,0.00000,falling,new,flat,,-6.74673,131.56744,-2.69960,-2.69960,early
2024-02-21 15:00:00,NZDJPY,0.19950,falling,extended,flat,,94.73247,129.04175,-6.85024,-6.85024,early
2024-02-21 15:00:00,NZDCHF,0.19950,falling,new,flat,,141.01705,106.36627,3.12808,3.12808,early
2024-02-21 15:00:00,USDJPY,0.19950,falling,new,flat,slowing,-37.40060,-93.50428,3.32776,3.32776,early
2024-02-21 15:00:00,USDCHF,0.00000,rising,new,flat,slowing,9.02919,-116.13864,12.94168,12.94168,early
2024-02-21 15:00:00,CADJPY,0.00000,falling,extended,flat,,1.79868,-55.37572,-4.27149,-4.27149,early
2024-02-21 15:00:00,GBPNZD,0.00000,rising,new,flat,,164.42289,300.20564,4.03571,4.03571,early
2024-02-21 15:00:00,EURNZD,0.00000,falling,extended,flat,,159.05809,268.23976,-0.22839,-0.22839,early
2024-02-28 15:00:00,USDCHF,0.19950,falling,new,flat,slowing,-20.03491,-285.90416,10.11272,10.11272,early
2024-02-28 15:00:00,USDJPY,0.19950,falling,new,flat,slowing,96.37577,-35.34532,7.75790,7.75790,early
2024-02-28 15:00:00,EURCHF,0.19950,falling,new,flat,,-85.00469,-272.79638,10.90684,10.90684,early
2024-02-28 15:00:00,EURJPY,0.00000,falling,new,flat,,30.92396,-15.86921,8.10921,8.10921,early
2024-02-28 15:00:00,GBPCHF,0.00000,falling,new,flat,,-90.28600,-266.70019,9.87765,9.87765,early
2024-02-28 15:00:00,GBPJPY,0.00000,falling,new,flat,,25.71134,-9.89959,7.36286,7.36286,early
2024-02-28 15:00:00,AUDUSD,0.00000,falling,extended,flat,slowing,110.11000,46.70357,-1.07793,-1.07793,early
2024-03-06 15:00:00,EURCHF,0.19950,falling,new,flat,,8.53047,-174.56732,2.80762,2.80762,early
2024-03-06 15:00:00,EURJPY,0.19950,falling,extended,flat,,74.62238,-81.19687,9.20867,9.20867,early
2024-03-06 15:00:00,GBPCHF,0.19950,falling,new,flat,,0.88994,-160.66375,-3.55959,-3.55959,early
2024-03-06 15:00:00,GBPJPY,0.00000,falling,extended,flat,,67.05473,-67.26045,2.57444,2.57444,early
2024-03-06 15:00:00,AUDCHF,0.00000,falling,new,flat,,-42.65685,-233.86889,-6.47696,-6.47696,early
2024-03-06 15:00:00,EURCAD,0.00000,falling,new,flat,,-3.59576,65.35548,5.63210,5.63210,early
2024-03-06 15:00:00,NZDCHF,0.00000,rising,new,flat,,-4.53357,-34.64351,-5.73766,-5.73766,early
2024-03-13 15:00:00,AUDUSD,0.19950,falling,new,flat,slowing,142.12573,174.42081,1.43461,1.43461,early
2024-03-13 15:00:00,EURUSD,0.19950,falling,new,flat,slowing,81.29119,190.59354,-3.60947,-3.60947,early
2024-03-13 15:00:00,GBPUSD,0.00000,falling,extended,flat,slowing,67.66663,201.03996,0.46886,0.46886,early
2024-03-13 15:00:00,USDJPY,0.00000,falling,new,flat,slowing,262.00301,343.56187,7.14090,7.14090,early
2024-03-13 15:00:00,AUDCAD,0.19950,falling,new,flat,,73.97753,12.05782,1.40123,1.40123,early
2024-03-13 15:00:00,EURCAD,0.00000,falling,new,flat,,13.03228,28.87034,-3.39161,-3.39161,early
2024-03-13 15:00:00,NZDUSD,0.00000,falling,new,flat,slowing,201.07075,294.23098,2.51773,2.51773,early
2024-03-20 15:00:00,GBPNZD,0.19950,falling,extended,flat,,7.47948,-8.58856,25.06468,25.06468,early
2024-03-20 15:00:00,EURNZD,0.19950,falling,extended,flat,,-24.98259,-25.42617,19.87210,19.87210,early
2024-03-20 15:00:00,NZDUSD,0.00000,falling,extended,flat,slowing,-56.59193,-222.21275,82.28645,72.17674,early
2024-03-20 15:00:00,AUDNZD,0.00000,falling,new,flat,,-50.38258,-50.88835,-5.68408,-5.68408,early
2024-03-20 15:00:00,NZDCAD,0.00000,falling,extended,flat,,-39.54534,-45.49679,23.94917,23.94917,early
2024-03-20 15:00:00,GBPCHF,0.19950,falling,extended,flat,,-96.64245,-18.74249,-6.40049,-6.40049,early
2024-03-20 15:00:00,GBPJPY,0.00000,falling,extended,flat,,91.61539,20.82371,-27.26054,-27.26054,early
2024-03-27 15:00:00,AUDCHF,0.19950,rising,new,supports,,-31.26323,-30.41956,-4.23137,-4.23137,early
2024-03-27 15:00:00,USDCHF,0.19950,falling,extended,supports,slowing,19.01089,-93.91443,9.71726,9.71726,early
2024-03-27 15:00:00,EURCHF,0.00000,falling,extended,supports,,13.22437,30.76469,3.52077,3.52077,early
2024-03-27 15:00:00,CADCHF,0.00000,rising,extended,supports,,-28.46444,5.62757,-2.25039,-2.25039,early
2024-03-27 15:00:00,GBPCHF,0.00000,falling,extended,supports,,15.75045,63.59113,3.06018,3.06018,early
2024-03-27 15:00:00,CHFJPY,0.00000,falling,new,supports,,47.48900,158.75353,8.23304,8.23304,early
2024-03-27 15:00:00,AUDNZD,0.19950,falling,new,flat,,-52.78315,-70.14840,-11.17308,-11.17308,early
2024-04-03 15:00:00,CADCHF,0.19950,falling,extended,supports,,26.21430,2.61834,14.21198,14.21198,early
2024-04-03 15:00:00,USDCHF,0.19950,falling,extended,supports,slowing,-97.92748,-171.49655,6.63801,6.63801,early
2024-04-03 15:00:00,AUDCHF,0.00000,rising,extended,supports,,-22.75218,-74.80284,-0.84363,-0.84363,early
2024-04-03 15:00:00,NZDCAD,0.19950,falling,extended,flat,,89.35041,10.78154,21.14321,21.14321,early
2024-04-03 15:00:00,NZDUSD,0.00000,falling,extended,flat,slowing,-34.06788,-163.03567,14.08744,14.08744,early
2024-04-03 15:00:00,AUDNZD,0.00000,falling,new,flat,,41.57038,-65.78266,5.80869,5.80869,early
2024-04-03 15:00:00,EURCHF,0.00000,rising,extended,supports,,-14.49993,-34.68312,0.35765,0.35765,early
2024-04-10 15:00:00,USDCHF,0.19950,falling,extended,supports,slowing,7.01401,56.41555,-5.31344,-5.31344,early
2024-04-10 15:00:00,USDJPY,0.19950,falling,extended,against,slowing,-111.31080,-163.65841,-3.82592,-3.82592,early
2024-04-10 15:00:00,NZDUSD,0.00000,falling,extended,flat,slowing,-129.05251,41.23407,-2.00741,-2.00741,early
2024-04-10 15:00:00,AUDCHF,0.19950,rising,extended,supports,,146.68739,-59.16556,-13.46745,-13.46745,early
2024-04-10 15:00:00,CADCHF,0.00000,rising,extended,supports,,90.40291,75.65671,-15.37423,-15.37423,early
2024-04-10 15:00:00,EURCHF,0.00000,rising,extended,supports,,94.47307,38.13287,-12.09153,-12.09153,early
2024-04-10 15:00:00,GBPCHF,0.00000,rising,extended,supports,,87.94977,87.94977,-4.58565,-4.58565,early
2024-04-17 15:00:00,USDCHF,0.19950,falling,extended,supports,slowing,-22.01185,87.92681,20.66569,20.66569,early
2024-04-17 15:00:00,NZDUSD,0.19950,falling,extended,flat,slowing,35.18510,334.36284,25.33383,25.33383,early
2024-04-17 15:00:00,GBPUSD,0.00000,rising,new,flat,slowing,-8.20160,170.69776,9.08236,9.08236,early
2024-04-17 15:00:00,EURUSD,0.00000,rising,new,flat,slowing,40.50733,201.60614,26.58987,26.58987,early
2024-04-17 15:00:00,USDJPY,0.00000,falling,extended,against,slowing,-32.47941,-26.57897,18.10938,18.10938,early
2024-04-17 15:00:00,AUDUSD,0.00000,rising,extended,flat,slowing,104.63103,390.10630,28.28182,28.28182,early
2024-04-17 15:00:00,USDCAD,0.00000,rising,extended,flat,slowing,60.66459,140.11951,24.33724,24.33724,early
2024-04-24 15:00:00,USDJPY,0.19950,falling,extended,against,slowing,-161.72135,-88.73030,-11.63623,-11.63623,early
2024-04-24 15:00:00,AUDJPY,0.19950,rising,extended,against,,-181.99568,-322.28812,-35.90682,-32.82341,early
2024-04-24 15:00:00,CHFJPY,0.00000,falling,new,against,,-107.85410,-90.49437,-5.15669,-5.15669,early
2024-04-24 15:00:00,CADJPY,0.00000,falling,extended,against,,-134.43366,-127.44904,-27.42210,-26.53752,early
2024-04-24 15:00:00,GBPUSD,0.19950,rising,extended,flat,slowing,44.86562,241.12682,25.74106,25.74106,early
2024-04-24 15:00:00,EURJPY,0.00000,falling,extended,against,,-156.84965,-228.06876,-25.24674,-25.24674,early
2024-04-24 15:00:00,NZDUSD,0.00000,falling,extended,flat,slowing,-35.10037,303.84737,26.84904,26.84904,early
2024-05-01 15:00:00,USDJPY,0.19950,falling,extended,against,accelerating,141.85315,1.04669,10.59322,10.59322,early
2024-05-01 15:00:00,AUDJPY,0.19950,rising,extended,against,,6.35063,-187.18178,-0.92787,-28.27576,early
2024-05-01 15:00:00,GBPJPY,0.00000,rising,extended,against,,130.04310,-176.87502,5.68922,5.68922,early
2024-05-01 15:00:00,EURJPY,0.00000,rising,extended,against,,72.95626,-119.71914,1.33623,1.33623,early
2024-05-01 15:00:00,NZDJPY,0.00000,rising,extended,against,,-28.65977,-356.88474,-0.00000,-0.00000,early
2024-05-01 15:00:00,CHFJPY,0.00000,falling,new,against,,21.01056,-59.43619,6.26740,6.26740,early
2024-05-01 15:00:00,CADJPY,0.00000,rising,extended,against,,112.34347,-39.19780,9.60049,9.60049,early
2024-05-08 15:00:00,AUDJPY,0.19950,rising,extended,against,,-109.59134,-139.51356,-5.86398,-5.86398,early
2024-05-08 15:00:00,CHFJPY,0.19950,rising,new,against,,-17.22025,-205.99912,-9.05572,-9.05572,early
2024-05-08 15:00:00,NZDJPY,0.00000,rising,extended,against,,-137.90459,-347.49929,-4.87698,-4.87698,early
2024-05-08 15:00:00,USDJPY,0.00000,rising,extended,against,accelerating,25.76864,-50.37875,-13.35028,-13.35028,early
2024-05-08 15:00:00,EURJPY,0.00000,rising,extended,against,,-71.53085,-152.16214,-4.51662,-4.51662,early
2024-05-08 15:00:00,CADJPY,0.00000,rising,extended,against,,-51.06207,-60.71691,-3.53053,-3.53053,early
2024-05-08 15:00:00,GBPAUD,0.19950,rising,extended,flat,,-13.40951,122.48421,3.08028,3.08028,early
2024-05-15 15:00:00,AUDJPY,0.19950,rising,extended,against,,-37.05173,-95.05464,-25.81032,-25.81032,early
2024-05-15 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,57.41139,-40.08231,-29.52262,-32.44491,early
2024-05-15 15:00:00,NZDJPY,0.19950,rising,new,against,,-99.77440,-242.41016,-26.16528,-26.16528,early
2024-05-15 15:00:00,NZDUSD,0.00000,falling,new,flat,accelerating,-4.66962,-187.19599,-34.08802,-36.46435,early
2024-05-15 15:00:00,AUDCHF,0.00000,falling,extended,supports,,-50.42375,97.85018,-13.67366,-13.67366,early
2024-05-15 15:00:00,EURJPY,0.00000,rising,extended,against,,-72.64452,-38.94746,-16.45279,-16.45279,early
2024-05-15 15:00:00,AUDCAD,0.00000,falling,extended,flat,,17.35227,-96.94722,-23.66669,-23.66669,early
2024-05-22 15:00:00,NZDJPY,0.19950,rising,new,against,,-90.54597,-138.92036,14.07795,14.07795,early
2024-05-22 15:00:00,GBPJPY,0.19950,rising,extended,against,,-53.64291,-82.29779,1.30454,1.30454,early
2024-05-22 15:00:00,AUDJPY,0.00000,rising,extended,against,,-46.88935,-150.26521,13.19452,13.19452,early
2024-05-22 15:00:00,NZDCHF,0.19950,falling,new,supports,,-13.88025,287.26114,10.03656,10.03656,early
2024-05-22 15:00:00,NZDUSD,0.00000,falling,new,flat,accelerating,-18.65672,-48.04402,21.29507,21.29507,early
2024-05-22 15:00:00,NZDCAD,0.00000,rising,new,flat,,-44.36188,-76.22621,6.65109,6.65109,early
2024-05-22 15:00:00,GBPCHF,0.00000,falling,extended,supports,,22.79277,343.91225,-1.71825,-1.71825,early
2024-05-29 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,-109.67902,63.39438,-2.69780,-2.69780,early
2024-05-29 15:00:00,NZDJPY,0.19950,rising,extended,against,,-19.27432,-123.39472,-0.05186,-0.05186,early
2024-05-29 15:00:00,NZDCAD,0.00000,rising,new,flat,,-110.16927,68.95919,-9.18679,-9.18679,early
2024-05-29 15:00:00,NZDCHF,0.00000,falling,extended,supports,,106.15715,245.22600,2.41617,2.41617,early
2024-05-29 15:00:00,EURNZD,0.00000,falling,new,flat,,-59.94846,-55.16892,-9.13650,-9.13650,early
2024-05-29 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,-36.12358,-44.92729,4.68416,4.68416,early
2024-05-29 15:00:00,GBPNZD,0.00000,falling,new,flat,,-64.53488,-6.16036,-10.00751,-10.00751,early
2024-06-05 15:00:00,NZDJPY,0.19950,falling,extended,against,,-32.81546,-215.22615,-4.96923,-4.96923,early
2024-06-05 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,-54.19062,116.63031,-17.46570,-17.46570,early
2024-06-05 15:00:00,NZDCAD,0.00000,falling,new,flat,,-44.62296,174.62443,-5.42808,-5.42808,early
2024-06-05 15:00:00,GBPJPY,0.19950,falling,extended,against,,-34.03177,-327.52870,-9.77573,-9.77573,early
2024-06-05 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,-55.44853,4.15147,-17.62052,-17.62052,early
2024-06-05 15:00:00,AUDNZD,0.00000,rising,new,flat,,32.53169,230.76266,-1.58268,-1.58268,early
2024-06-05 15:00:00,GBPCAD,0.00000,falling,new,flat,,-46.03607,61.90462,-6.28562,-6.28562,early
2024-06-12 15:00:00,NZDCAD,0.19950,rising,extended,supports,,122.92790,280.91835,34.77301,34.77301,early
2024-06-12 15:00:00,NZDJPY,0.19950,falling,extended,against,,3.71540,-148.25784,2.06373,2.06373,early
2024-06-12 15:00:00,EURNZD,0.00000,falling,new,flat,,47.87777,201.93017,27.06391,27.06391,early
2024-06-12 15:00:00,NZDUSD,0.00000,falling,new,flat,accelerating,134.48234,220.52005,58.86942,58.86942,early
2024-06-12 15:00:00,CADCHF,0.19950,rising,new,flat,,-101.06941,143.66256,4.60582,4.60582,early
2024-06-12 15:00:00,GBPCAD,0.00000,falling,extended,supports,,79.66350,59.47347,8.81634,8.81634,early
2024-06-12 15:00:00,CHFJPY,0.00000,falling,extended,against,,-220.24611,-285.51012,-32.32358,-32.32358,early
2024-06-19 15:00:00,CHFJPY,0.19950,falling,extended,against,,-20.40589,96.01738,0.69955,0.69955,early
2024-06-19 15:00:00,EURCHF,0.19950,rising,new,flat,,89.69610,178.12952,1.31571,1.31571,early
2024-06-19 15:00:00,CADCHF,0.00000,rising,new,flat,,158.47705,25.55665,3.87717,3.87717,early
2024-06-19 15:00:00,USDCHF,0.00000,rising,new,against,accelerating,152.31043,8.99070,5.20450,5.20450,early
2024-06-19 15:00:00,GBPCHF,0.00000,rising,new,against,,72.86935,227.68713,0.66689,0.66689,early
2024-06-19 15:00:00,NZDCHF,0.00000,rising,new,against,,55.91539,-94.69961,-4.05784,-4.05784,early
2024-06-19 15:00:00,AUDCHF,0.00000,falling,new,against,,112.52410,88.60817,1.69527,1.69527,early
2024-06-26 15:00:00,CHFJPY,0.19950,falling,extended,against,,-12.41881,312.56533,-8.23781,-8.23781,early
2024-06-26 15:00:00,EURCHF,0.19950,rising,new,flat,,145.80960,6.30916,-2.24281,-2.24281,early
2024-06-26 15:00:00,GBPCHF,0.00000,rising,new,against,,147.86202,82.19646,0.22068,0.22068,early
2024-06-26 15:00:00,AUDJPY,0.19950,falling,extended,flat,,-154.80710,538.74026,-12.68501,-12.68501,early
2024-06-26 15:00:00,NZDCHF,0.00000,rising,new,against,,97.19669,-368.21539,8.07043,8.07043,early
2024-06-26 15:00:00,CADJPY,0.00000,falling,extended,against,,-102.83248,528.17700,-5.32799,-5.32799,early
2024-06-26 15:00:00,USDJPY,0.00000,rising,extended,flat,accelerating,-49.66379,464.95270,-7.15693,-7.15693,early
2024-07-03 15:00:00,AUDJPY,0.19950,falling,extended,flat,,-57.21694,990.86006,6.82119,6.82119,early
2024-07-03 15:00:00,CADJPY,0.19950,falling,extended,against,,-27.80530,843.55155,-6.53912,-6.53912,early
2024-07-03 15:00:00,GBPJPY,0.00000,falling,extended,flat,,-76.19540,653.11528,4.94869,4.94869,early
2024-07-03 15:00:00,USDJPY,0.00000,falling,extended,flat,accelerating,-15.87137,712.10947,-13.65465,-13.65465,early
2024-07-03 15:00:00,EURJPY,0.00000,falling,extended,against,,-37.89065,689.95944,-0.83151,-0.83151,early
2024-07-03 15:00:00,CHFJPY,0.00000,falling,extended,against,,-32.43931,481.05696,-6.13582,-6.13582,early
2024-07-03 15:00:00,AUDNZD,0.19950,falling,new,flat,,-91.19499,5.05040,3.27511,3.27511,early
2024-07-10 15:00:00,AUDJPY,0.19950,falling,extended,flat,,352.68421,1219.35475,-1.92470,-1.92470,early
2024-07-10 15:00:00,CADJPY,0.19950,falling,extended,against,,380.30820,1014.43932,7.78308,7.78308,early
2024-07-10 15:00:00,USDJPY,0.00000,falling,extended,flat,accelerating,324.96494,927.07844,0.27822,0.27822,early
2024-07-10 15:00:00,GBPJPY,0.00000,falling,extended,flat,,197.88472,1024.98985,-3.80372,-3.80372,early
2024-07-10 15:00:00,EURJPY,0.00000,falling,extended,against,,224.03460,833.09829,-5.42719,-5.42719,early
2024-07-10 15:00:00,AUDNZD,0.19950,rising,new,flat,,10.23719,177.44653,-1.62269,-1.62269,early
2024-07-10 15:00:00,CHFJPY,0.00000,falling,extended,against,,161.28139,541.18961,4.44797,4.44797,early
2024-07-17 15:00:00,GBPNZD,0.19950,falling,new,flat,,-145.18596,37.53016,9.38246,9.38246,early
2024-07-17 15:00:00,EURNZD,0.19950,falling,new,against,,-135.70720,-166.96607,6.80246,6.80246,early
2024-07-17 15:00:00,GBPCHF,0.19950,falling,new,supports,,72.62133,359.48439,10.64731,10.64731,early
2024-07-17 15:00:00,GBPUSD,0.00000,falling,extended,flat,accelerating,63.55937,121.60838,-2.15294,-2.15294,early
2024-07-17 15:00:00,GBPCAD,0.00000,rising,extended,supports,,-9.54734,113.15358,-4.07361,-4.07361,early
2024-07-17 15:00:00,EURCHF,0.00000,falling,new,flat,,82.12426,154.78984,9.51263,9.51263,early
2024-07-17 15:00:00,NZDJPY,0.00000,falling,new,flat,,-413.82401,-723.24212,-16.93899,-16.93899,early
2024-07-24 15:00:00,NZDJPY,0.19950,rising,new,flat,,-195.44091,-192.81347,4.16694,4.16694,early
2024-07-24 15:00:00,CADJPY,0.19950,rising,new,supports,,-212.54206,-400.42476,22.24319,22.24319,early
2024-07-24 15:00:00,AUDJPY,0.00000,rising,new,flat,,-297.31269,-322.33086,11.50998,11.50998,early
2024-07-24 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,-197.49298,-553.97562,41.59509,41.59509,early
2024-07-24 15:00:00,GBPNZD,0.19950,falling,new,flat,,67.21023,237.75729,-16.97625,-16.97625,early
2024-07-24 15:00:00,EURNZD,0.00000,falling,new,against,,29.92819,92.43184,-20.98142,-20.98142,early
2024-07-24 15:00:00,NZDCHF,0.00000,falling,new,against,,-44.15145,-16.76031,-16.27053,-16.27053,early
2024-07-31 15:00:00,NZDJPY,0.19950,rising,new,flat,,-90.02821,82.40673,-34.88801,-34.88801,early
2024-07-31 15:00:00,AUDJPY,0.19950,rising,new,flat,,-171.27776,-29.30454,-30.63566,-30.63566,early
2024-07-31 15:00:00,CADJPY,0.00000,rising,new,supports,,-143.08248,-148.67154,-40.16341,-40.16341,early
2024-07-31 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,-199.09759,-400.95923,-39.03341,-39.03341,early
2024-07-31 15:00:00,EURJPY,0.00000,rising,new,supports,,-105.24820,-124.54624,-39.35327,-39.35327,early
2024-07-31 15:00:00,GBPJPY,0.00000,rising,new,flat,,-295.67918,-123.87141,-27.88949,-27.88949,early
2024-07-31 15:00:00,NZDCHF,0.19950,rising,new,against,,-57.31499,44.62718,-14.52669,-14.52669,early
2024-08-07 15:00:00,AUDJPY,0.19950,rising,new,supports,,58.84313,43.54627,-86.97183,-27.17870,early
2024-08-07 15:00:00,NZDJPY,0.19950,rising,new,supports,,-23.94900,91.81718,-71.25328,-46.20462,early
2024-08-07 15:00:00,GBPJPY,0.00000,rising,new,supports,,65.98333,115.96447,-59.26661,-42.11610,early
2024-08-07 15:00:00,CADJPY,0.00000,rising,new,supports,,-13.51226,-59.30994,-52.15002,-33.52502,early
2024-08-07 15:00:00,USDJPY,0.00000,rising,new,supports,accelerating,-37.44635,-213.18501,-38.59734,-26.04811,early
2024-08-07 15:00:00,EURJPY,0.00000,rising,new,supports,,52.29932,-71.44256,-39.76964,-28.15852,early
2024-08-07 15:00:00,AUDCHF,0.19950,rising,new,against,,79.50320,57.16563,-90.84495,-37.48457,early
2024-08-14 15:00:00,AUDJPY,0.19950,rising,new,supports,,87.41646,-303.68060,6.27876,6.27876,early
2024-08-14 15:00:00,GBPJPY,0.19950,rising,new,supports,,61.70674,-220.56635,16.11031,16.11031,early
2024-08-14 15:00:00,NZDJPY,0.00000,rising,new,supports,,116.60464,-189.93820,-8.82198,-8.82198,early
2024-08-14 15:00:00,CADJPY,0.00000,rising,new,supports,,-31.28797,-282.30160,17.71768,17.71768,early
2024-08-14 15:00:00,USDJPY,0.00000,rising,new,supports,accelerating,-119.93870,-356.27901,32.30781,32.30781,early
2024-08-14 15:00:00,EURJPY,0.00000,rising,new,supports,,-6.61133,-366.46095,23.00846,23.00846,early
2024-08-14 15:00:00,AUDCHF,0.19950,rising,extended,against,,58.01923,-103.34532,-9.18756,-9.18756,early
2024-08-21 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,-44.47659,-221.67507,-7.20106,-25.77222,early
2024-08-21 15:00:00,GBPJPY,0.19950,rising,extended,supports,,44.11770,-134.62736,-2.34375,-2.34375,early
2024-08-21 15:00:00,CADJPY,0.00000,rising,extended,supports,,39.21116,-245.26003,-22.91808,-29.46610,early
2024-08-21 15:00:00,USDCHF,0.19950,rising,extended,against,accelerating,-113.25377,-66.21409,-1.11558,-1.11558,early
2024-08-21 15:00:00,NZDUSD,0.00000,rising,new,against,accelerating,-130.30341,-67.21831,1.86670,1.86670,early
2024-08-21 15:00:00,AUDJPY,0.00000,rising,extended,supports,,-4.28637,-214.82915,-23.77405,-27.95747,early
2024-08-21 15:00:00,EURJPY,0.00000,rising,extended,supports,,-64.98603,-251.41907,-4.82106,-4.82106,early
2024-08-28 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,69.53656,-58.94727,-0.00000,-0.00000,early
2024-08-28 15:00:00,USDCHF,0.19950,rising,extended,against,accelerating,74.01415,88.85742,4.33499,4.33499,early
2024-08-28 15:00:00,USDJPY,0.00000,rising,extended,supports,accelerating,-11.32336,-4.63860,15.95448,15.95448,early
2024-08-28 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,87.31610,-82.02696,1.32727,1.32727,early
2024-08-28 15:00:00,GBPUSD,0.00000,falling,extended,against,accelerating,44.79648,-103.77626,11.96952,11.96952,early
2024-08-28 15:00:00,EURUSD,0.00000,rising,extended,against,accelerating,40.70739,-15.17778,11.68408,11.68408,early
2024-08-28 15:00:00,USDCAD,0.00000,rising,new,against,accelerating,42.54758,3.19364,13.44515,13.44515,early
2024-09-04 15:00:00,GBPUSD,0.19950,falling,new,against,slowing,89.89237,-97.91194,-2.13070,-2.13070,early
2024-09-04 15:00:00,NZDUSD,0.19950,falling,new,against,slowing,125.25379,-123.06688,-0.48402,-0.48402,early
2024-09-04 15:00:00,AUDUSD,0.00000,falling,new,flat,slowing,107.84074,-254.03903,1.26452,1.26452,early
2024-09-04 15:00:00,USDJPY,0.00000,falling,extended,supports,slowing,-180.54036,119.88689,-33.57356,-29.24260,early
2024-09-04 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,27.25463,15.84380,-16.74055,-16.74055,early
2024-09-04 15:00:00,EURGBP,0.19950,falling,new,flat,,28.06812,-125.54913,-4.03231,-4.03231,early
2024-09-04 15:00:00,GBPCAD,0.00000,falling,new,supports,,34.67625,-72.20754,1.97003,1.97003,early
2024-09-11 15:00:00,EURJPY,0.19950,falling,extended,supports,,108.43056,456.57422,50.90616,50.90616,early
2024-09-11 15:00:00,USDJPY,0.19950,falling,extended,supports,slowing,14.66524,516.52721,45.75666,45.75666,early
2024-09-11 15:00:00,AUDJPY,0.00000,falling,extended,supports,,176.26791,622.66639,81.38190,56.02300,early
2024-09-11 15:00:00,CADJPY,0.00000,falling,extended,supports,,5.75360,446.92579,65.22625,65.22625,early
2024-09-11 15:00:00,GBPJPY,0.00000,falling,extended,supports,,147.64573,557.02721,61.05671,50.27562,early
2024-09-11 15:00:00,NZDJPY,0.00000,falling,extended,supports,,146.58271,418.04544,62.24640,51.41092,early
2024-09-11 15:00:00,CHFJPY,0.00000,falling,extended,supports,,68.77812,406.75552,25.05551,25.05551,early
2024-09-18 15:00:00,EURJPY,0.19950,falling,extended,supports,,197.28306,312.33090,26.74729,-26.96913,early
2024-09-18 15:00:00,USDJPY,0.19950,falling,extended,supports,slowing,172.55988,533.73933,35.82601,-56.82138,early
2024-09-18 15:00:00,CADJPY,0.00000,falling,extended,supports,,276.78112,412.92585,27.32175,-32.11504,early
2024-09-18 15:00:00,AUDJPY,0.00000,falling,extended,supports,,287.87356,390.26027,21.47556,21.47556,early
2024-09-18 15:00:00,CHFJPY,0.00000,falling,extended,supports,,131.00721,320.67611,25.62880,25.62880,early
2024-09-18 15:00:00,NZDJPY,0.00000,falling,extended,supports,,294.15531,295.31341,11.81375,11.81375,early
2024-09-18 15:00:00,GBPJPY,0.00000,falling,extended,supports,,277.90752,382.26384,28.13247,28.13247,early
2024-09-25 15:00:00,GBPCHF,0.19950,falling,new,against,,49.76730,101.12072,7.06043,7.06043,early
2024-09-25 15:00:00,AUDCHF,0.19950,falling,new,flat,,-85.29659,106.02259,16.35745,16.35745,early
2024-09-25 15:00:00,NZDCHF,0.00000,falling,new,against,,4.40712,246.18789,19.03083,19.03083,early
2024-09-25 15:00:00,GBPCAD,0.19950,falling,extended,supports,,36.67477,26.48159,2.50546,2.50546,early
2024-09-25 15:00:00,GBPUSD,0.00000,falling,extended,supports,slowing,50.66080,299.92698,16.49435,16.49435,early
2024-09-25 15:00:00,EURCHF,0.00000,falling,new,against,,83.32652,133.51859,5.70457,5.70457,early
2024-09-25 15:00:00,GBPJPY,0.00000,falling,new,against,,-62.67731,-266.47548,-7.99556,-7.99556,early
2024-10-02 15:00:00,AUDJPY,0.19950,falling,new,against,,39.45269,-10.96733,-16.08763,-16.08763,early
2024-10-02 15:00:00,EURAUD,0.19950,falling,new,supports,,161.39341,294.65837,10.35807,10.35807,early
2024-10-02 15:00:00,AUDCHF,0.00000,falling,new,supports,,133.62462,267.74377,14.93811,14.93811,early
2024-10-02 15:00:00,NZDJPY,0.19950,falling,new,against,,130.69856,-2.78207,-7.96548,-7.96548,early
2024-10-02 15:00:00,AUDUSD,0.00000,falling,extended,supports,slowing,255.45243,464.28509,10.87768,10.87768,early
2024-10-02 15:00:00,GBPJPY,0.00000,falling,new,against,,-68.79664,-278.08860,-27.52582,-27.52582,early
2024-10-02 15:00:00,AUDCAD,0.00000,rising,new,supports,,104.05921,153.35729,1.61329,1.61329,early
2024-10-16 15:00:00,USDJPY,0.19950,falling,new,against,slowing,-205.30204,-346.10414,-0.16698,-0.16698,early
2024-10-16 15:00:00,CADJPY,0.19950,falling,new,against,,-157.65964,-204.18396,-16.09788,-16.09788,early
2024-10-16 15:00:00,AUDJPY,0.00000,falling,new,against,,-158.94585,-99.26457,-5.51431,-5.51431,early
2024-10-16 15:00:00,GBPJPY,0.00000,falling,new,against,,-162.11916,-131.79140,12.92212,12.92212,early
2024-10-16 15:00:00,CHFJPY,0.00000,falling,new,against,,-178.20328,-126.04396,14.86313,14.86313,early
2024-10-16 15:00:00,EURJPY,0.00000,falling,new,against,,-119.02213,-81.73974,13.26957,13.26957,early
2024-10-16 15:00:00,NZDJPY,0.00000,falling,new,against,,-120.80500,-86.85967,-0.11029,-0.11029,early
2024-10-23 15:00:00,USDJPY,0.19950,falling,new,against,slowing,-21.83150,-175.77539,15.34455,15.34455,early
2024-10-23 15:00:00,NZDUSD,0.19950,falling,new,supports,slowing,-33.02562,-225.23949,1.49869,1.49869,early
2024-10-23 15:00:00,CHFJPY,0.19950,falling,new,against,,-22.93774,41.47792,11.48203,11.48203,early
2024-10-23 15:00:00,EURUSD,0.00000,falling,new,supports,slowing,78.45642,-241.50728,6.44778,6.44778,early
2024-10-23 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,-74.16916,-214.00483,4.22256,4.22256,early
2024-10-23 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,52.16673,-226.75149,-8.42102,-8.42102,early
2024-10-23 15:00:00,CADJPY,0.00000,falling,new,against,,30.83413,-56.20846,13.58234,13.58234,early
2024-10-30 15:00:00,USDJPY,0.19950,falling,new,against,slowing,-77.85127,134.98507,-9.40212,-9.40212,early
2024-10-30 15:00:00,NZDUSD,0.19950,falling,new,supports,slowing,-59.06692,-136.67562,-11.86210,-11.86210,early
2024-10-30 15:00:00,AUDUSD,0.00000,falling,new,against,slowing,-11.70533,-136.44676,-9.34359,-9.34359,early
2024-10-30 15:00:00,USDCAD,0.00000,falling,new,supports,slowing,-7.47309,-83.18170,7.69153,7.69153,early
2024-10-30 15:00:00,EURJPY,0.19950,falling,new,against,,38.56853,408.43656,-6.43073,-6.43073,early
2024-10-30 15:00:00,EURNZD,0.00000,falling,new,against,,56.99406,136.57580,-11.04683,-11.04683,early
2024-10-30 15:00:00,CHFJPY,0.00000,falling,extended,against,,23.36301,302.81198,-11.88001,-11.88001,early
2024-11-13 15:00:00,USDJPY,0.19950,falling,extended,against,slowing,-34.97329,164.61612,-35.90554,-27.29208,early
2024-11-13 15:00:00,EURUSD,0.19950,rising,extended,supports,slowing,-63.61769,-93.12410,-21.90984,-28.42613,early
2024-11-13 15:00:00,NZDUSD,0.00000,rising,new,flat,slowing,-50.87946,-195.75421,-30.41625,-26.09528,early
2024-11-13 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,-13.62571,-208.71742,-23.15563,-23.15563,early
2024-11-13 15:00:00,GBPUSD,0.00000,rising,new,against,slowing,-55.63932,15.39187,-15.08936,-15.08936,early
2024-11-13 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,-23.57338,-8.54258,-27.44983,-29.88352,early
2024-11-13 15:00:00,CADJPY,0.19950,falling,extended,against,,-9.68414,286.15825,-14.64591,-28.84117,early
2024-11-20 15:00:00,NZDUSD,0.19950,rising,extended,against,slowing,55.53824,-260.27703,-2.72503,-2.72503,early
2024-11-20 15:00:00,GBPUSD,0.19950,rising,extended,against,slowing,18.55457,30.69508,-5.69008,-5.69008,early
2024-11-20 15:00:00,EURUSD,0.00000,rising,extended,supports,slowing,46.60422,-45.53343,16.82238,16.82238,early
2024-11-20 15:00:00,AUDUSD,0.00000,rising,extended,against,slowing,3.38892,-288.61119,6.39381,6.39381,early
2024-11-20 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,50.20969,-83.21995,11.40579,11.40579,early
2024-11-20 15:00:00,USDJPY,0.00000,falling,extended,against,slowing,288.92895,97.49493,10.44794,10.44794,early
2024-11-20 15:00:00,NZDCAD,0.19950,falling,extended,against,,72.10055,-34.65955,-17.33018,-17.33018,early
2024-11-27 15:00:00,EURJPY,0.19950,falling,new,supports,,-86.01365,,-12.77159,-12.77159,early
2024-11-27 15:00:00,GBPJPY,0.19950,falling,new,supports,,-22.55128,,-8.63970,-27.25030,early
2024-11-27 15:00:00,CHFJPY,0.00000,falling,new,supports,,-76.53341,,-14.43191,-14.43191,early
2024-11-27 15:00:00,EURUSD,0.19950,rising,extended,supports,slowing,-39.14623,,-7.47338,-7.47338,early
2024-11-27 15:00:00,GBPUSD,0.00000,rising,extended,against,slowing,24.42369,,-3.23418,-3.23418,early
2024-11-27 15:00:00,AUDJPY,0.00000,falling,new,flat,,-138.60282,,-0.35673,-29.55760,early
2024-11-27 15:00:00,NZDJPY,0.00000,falling,new,supports,,-120.83359,,-20.17654,-31.32969,early
2024-12-04 15:00:00,AUDJPY,0.19950,falling,new,flat,,28.84337,,5.78734,5.78734,early
2024-12-04 15:00:00,EURJPY,0.19950,falling,new,supports,,99.30855,,-11.77685,-11.77685,early
2024-12-04 15:00:00,NZDJPY,0.00000,falling,new,supports,,9.86568,,-1.30473,-1.30473,early
2024-12-04 15:00:00,GBPJPY,0.00000,falling,new,supports,,164.62740,,-3.11313,-3.11313,early
2024-12-04 15:00:00,CHFJPY,0.00000,rising,new,supports,,130.90587,,-1.46897,-1.46897,early
2024-12-04 15:00:00,CADJPY,0.00000,falling,new,supports,,81.48297,,2.57136,2.57136,early
2024-12-04 15:00:00,AUDUSD,0.19950,rising,extended,against,slowing,-107.27378,,2.87539,2.87539,early
2024-12-11 15:00:00,AUDJPY,0.19950,falling,new,flat,,8.65226,131.80142,20.81562,20.81562,early
2024-12-11 15:00:00,NZDJPY,0.19950,falling,new,supports,,-13.32664,63.15870,6.91390,6.91390,early
2024-12-11 15:00:00,CADJPY,0.00000,rising,new,supports,,-26.69981,208.11857,-2.78235,-2.78235,early
2024-12-11 15:00:00,EURJPY,0.00000,rising,new,supports,,85.88019,198.80226,12.62958,12.62958,early
2024-12-11 15:00:00,GBPAUD,0.19950,rising,new,against,,-53.07748,70.52360,7.26730,7.26730,early
2024-12-11 15:00:00,GBPNZD,0.00000,rising,extended,supports,,-75.25695,1.86202,-2.95170,-2.95170,early
2024-12-11 15:00:00,AUDCHF,0.00000,falling,new,against,,4.44089,51.83540,14.65820,14.65820,early
2025-01-08 15:00:00,USDJPY,0.19950,falling,,against,slowing,132.33188,401.61203,-5.58800,-5.58800,later
2025-01-08 15:00:00,GBPUSD,0.19950,rising,,against,slowing,-69.26519,140.46327,11.50431,11.50431,later
2025-01-08 15:00:00,NZDUSD,0.00000,falling,,supports,slowing,30.18796,159.78399,-4.10249,-4.10249,later
2025-01-08 15:00:00,USDCHF,0.00000,falling,,flat,slowing,-5.59533,118.11987,-5.59689,-5.59689,later
2025-01-08 15:00:00,AUDUSD,0.00000,falling,,against,slowing,28.06653,136.53318,2.65758,2.65758,later
2025-01-08 15:00:00,CADJPY,0.19950,falling,,against,,100.42078,331.76702,-4.54174,-4.54174,later
2025-01-08 15:00:00,EURUSD,0.00000,falling,,flat,slowing,4.17314,116.19453,7.23171,7.23171,later
2025-01-15 15:00:00,GBPUSD,0.19950,rising,extended,against,slowing,49.07177,142.71956,-22.27117,-37.52651,later
2025-01-15 15:00:00,GBPCAD,0.19950,rising,new,against,,78.23502,115.57715,-25.89605,-32.86806,later
2025-01-15 15:00:00,GBPAUD,0.00000,falling,new,supports,,-24.76608,65.00449,-25.90364,-26.30998,later
2025-01-15 15:00:00,USDCHF,0.19950,falling,extended,flat,slowing,54.27489,-18.19059,-11.13268,-11.13268,later
2025-01-15 15:00:00,GBPJPY,0.00000,rising,new,supports,,55.90285,23.64329,-11.30061,-11.30061,later
2025-01-15 15:00:00,EURGBP,0.00000,falling,new,against,,-61.06726,76.29296,-9.99096,-9.99096,later
2025-01-15 15:00:00,CADCHF,0.00000,falling,new,against,,82.88649,-46.27459,-15.32959,-15.32959,later
2025-02-05 15:00:00,USDJPY,0.19950,falling,new,supports,accelerating,150.04473,-214.92559,25.40415,25.40415,later
2025-02-05 15:00:00,CADJPY,0.19950,rising,extended,supports,,144.49435,-291.29776,5.63394,5.63394,later
2025-02-05 15:00:00,CHFJPY,0.00000,rising,extended,supports,,7.98722,-80.97090,19.38415,19.38415,later
2025-02-05 15:00:00,EURJPY,0.00000,rising,extended,supports,,104.23803,108.91779,10.53193,10.53193,later
2025-02-05 15:00:00,AUDJPY,0.00000,rising,extended,supports,,119.22421,-197.10942,11.80058,11.80058,later
2025-02-05 15:00:00,GBPJPY,0.00000,falling,extended,supports,,83.11539,59.57649,15.54242,15.54242,later
2025-02-05 15:00:00,NZDJPY,0.00000,rising,extended,supports,,38.53436,-203.99769,7.50244,7.50244,later
2025-02-12 15:00:00,CHFJPY,0.19950,rising,extended,supports,,-91.04677,-63.48192,0.00000,0.00000,later
2025-02-12 15:00:00,GBPCHF,0.19950,falling,new,supports,,-18.47332,-79.58736,-9.24520,-9.24520,later
2025-02-12 15:00:00,NZDJPY,0.19950,rising,extended,supports,,-58.98498,-245.00617,20.52361,20.52361,later
2025-02-12 15:00:00,GBPNZD,0.00000,rising,extended,supports,,13.98217,-261.13035,15.78405,15.78405,later
2025-02-12 15:00:00,USDJPY,0.00000,falling,new,supports,accelerating,-197.34966,-404.40178,-0.67987,-0.67987,later
2025-02-12 15:00:00,CADJPY,0.00000,rising,extended,supports,,-145.43338,-476.23534,6.94139,6.94139,later
2025-02-12 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,-124.28279,-420.26332,-9.89207,-34.90373,later
2025-02-19 15:00:00,USDJPY,0.19950,rising,new,supports,accelerating,-128.41097,-92.22006,6.90122,6.90122,later
2025-02-19 15:00:00,EURJPY,0.19950,rising,extended,supports,,-50.65167,334.66648,8.33085,8.33085,later
2025-02-19 15:00:00,CHFJPY,0.00000,rising,extended,supports,,-16.87436,177.16853,5.52058,5.52058,later
2025-02-19 15:00:00,NZDJPY,0.00000,rising,extended,supports,,-138.70672,34.00353,-8.44306,-8.44306,later
2025-02-19 15:00:00,GBPUSD,0.19950,rising,new,flat,accelerating,-83.21319,-295.13225,4.44808,4.44808,later
2025-02-19 15:00:00,AUDJPY,0.00000,rising,extended,supports,,-180.57180,-122.80815,5.14855,5.14855,later
2025-02-19 15:00:00,EURGBP,0.00000,falling,new,supports,,-4.95298,130.42750,6.03872,6.03872,later
2025-02-26 15:00:00,USDJPY,0.19950,falling,new,supports,accelerating,-39.20969,79.62038,-43.54792,-37.66126,later
2025-02-26 15:00:00,CADJPY,0.19950,rising,extended,supports,,-72.48415,143.88395,-33.35173,-28.79286,later
2025-02-26 15:00:00,EURJPY,0.00000,rising,new,supports,,204.98494,338.27687,-57.21126,-35.56204,later
2025-02-26 15:00:00,NZDJPY,0.00000,rising,extended,supports,,-44.84036,144.89253,-54.82553,-48.90320,later
2025-02-26 15:00:00,AUDJPY,0.00000,rising,extended,supports,,-56.71454,61.86936,-55.97153,-52.31776,later
2025-02-26 15:00:00,CHFJPY,0.00000,rising,extended,supports,,18.96301,189.79104,-44.98647,-28.24732,later
2025-02-26 15:00:00,GBPUSD,0.19950,rising,new,flat,accelerating,-134.03380,-149.56633,8.34981,8.34981,later
2025-03-05 15:00:00,EURCAD,0.19950,rising,extended,supports,,-147.70532,-35.49187,18.51953,18.51953,later
2025-03-05 15:00:00,CADJPY,0.19950,falling,extended,supports,,-40.44323,132.05157,33.83604,33.83604,later
2025-03-05 15:00:00,GBPCAD,0.00000,falling,extended,supports,,-80.12842,-24.40226,17.54789,17.54789,later
2025-03-05 15:00:00,EURUSD,0.19950,rising,new,against,accelerating,-146.70889,-94.67132,-23.26932,-23.26932,later
2025-03-05 15:00:00,USDJPY,0.00000,falling,new,supports,accelerating,-39.43146,72.80083,-7.79018,-7.79018,later
2025-03-05 15:00:00,EURNZD,0.00000,rising,extended,flat,,-109.97311,-28.50466,22.66679,22.66679,later
2025-03-05 15:00:00,EURAUD,0.00000,rising,extended,against,,-146.48837,-103.33773,30.33915,30.33915,later
2025-03-12 15:00:00,EURCAD,0.19950,rising,new,supports,,90.76049,42.30774,45.84254,59.76697,later
2025-03-12 15:00:00,EURUSD,0.19950,rising,new,against,accelerating,43.43775,-103.90390,31.12313,31.12313,later
2025-03-12 15:00:00,GBPCAD,0.19950,falling,new,supports,,47.91923,300.26245,14.86362,14.86362,later
2025-03-12 15:00:00,EURAUD,0.00000,rising,extended,against,,82.38465,-596.27300,49.43552,51.74424,later
2025-03-12 15:00:00,CADJPY,0.00000,falling,new,supports,,163.18837,-72.57704,16.50125,16.50125,later
2025-03-12 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,0.84828,153.86234,0.30845,0.30845,later
2025-03-12 15:00:00,CADCHF,0.00000,rising,new,supports,,15.48114,-334.55977,6.11571,6.11571,later
2025-03-19 15:00:00,EURCAD,0.19950,rising,new,against,,140.27406,-135.48555,-16.55369,-16.55369,later
2025-03-19 15:00:00,EURAUD,0.19950,rising,new,against,,49.47198,-363.66293,11.61001,11.61001,later
2025-03-19 15:00:00,EURUSD,0.00000,rising,new,against,accelerating,88.69780,-453.51941,-20.08826,-28.08679,later
2025-03-19 15:00:00,GBPCAD,0.19950,falling,new,supports,,114.07354,106.18324,-20.18245,-20.18245,later
2025-03-19 15:00:00,CADCHF,0.00000,rising,new,supports,,95.61309,-458.12716,-15.46916,-15.46916,later
2025-03-19 15:00:00,EURJPY,0.00000,rising,new,against,,47.04128,62.31890,59.12302,52.35297,later
2025-03-19 15:00:00,GBPAUD,0.00000,rising,new,flat,,22.92127,-122.26752,7.95712,7.95712,later
2025-03-26 15:00:00,EURJPY,0.19950,rising,,against,,-33.73742,34.90168,34.59462,34.59462,later
2025-03-26 15:00:00,EURUSD,0.19950,rising,,against,accelerating,-80.09799,-513.53352,27.36308,27.36308,later
2025-03-26 15:00:00,EURAUD,0.00000,rising,,against,,-88.70600,-405.27542,3.80147,3.80147,later
2025-03-26 15:00:00,GBPJPY,0.19950,falling,,against,,-21.24672,265.99978,5.87095,5.87095,later
2025-03-26 15:00:00,EURCAD,0.00000,rising,,flat,,-118.82109,-256.62527,8.78417,8.78417,later
2025-03-26 15:00:00,EURNZD,0.00000,rising,,flat,,-84.21437,-136.51674,-2.02371,-2.02371,later
2025-03-26 15:00:00,CHFJPY,0.00000,falling,,against,,23.49108,-115.47506,14.37140,14.37140,later
2025-04-02 15:00:00,EURJPY,0.19950,falling,,against,,175.20476,74.57092,13.28205,13.28205,later
2025-04-02 15:00:00,GBPJPY,0.19950,falling,,against,,489.91634,223.11457,-8.73634,-8.73634,later
2025-04-02 15:00:00,CHFJPY,0.00000,falling,,against,,-138.67621,-187.69981,6.90862,6.90862,later
2025-04-02 15:00:00,NZDJPY,0.00000,rising,,against,,651.12160,173.42119,2.09099,2.09099,later
2025-04-02 15:00:00,CADJPY,0.00000,falling,,against,,245.07184,145.35314,3.10070,3.10070,later
2025-04-02 15:00:00,EURAUD,0.19950,rising,,against,,-639.42364,-278.30662,11.88337,11.88337,later
2025-04-02 15:00:00,GBPAUD,0.00000,rising,,flat,,-325.34380,-126.18510,-10.97458,-10.97458,later
2025-04-09 15:00:00,AUDCHF,0.19950,rising,extended,flat,,292.67527,495.86562,427.18543,388.57539,later
2025-04-09 15:00:00,NZDCHF,0.19950,rising,extended,supports,,314.21266,483.08492,329.99808,307.12163,later
2025-04-09 15:00:00,AUDJPY,0.19950,rising,extended,supports,,441.57433,622.83732,438.37944,367.01935,later
2025-04-09 15:00:00,GBPCHF,0.00000,rising,new,flat,,36.92569,199.25796,213.58772,175.89577,later
2025-04-09 15:00:00,AUDCAD,0.00000,rising,new,against,,401.61881,439.33453,181.11900,147.06746,later
2025-04-09 15:00:00,EURAUD,0.00000,rising,extended,against,,314.99472,459.55430,323.43489,53.69737,later
2025-04-09 15:00:00,NZDJPY,0.00000,rising,extended,supports,,462.85550,610.20556,340.70198,286.14999,later
2025-04-16 15:00:00,USDCHF,0.19950,rising,extended,against,accelerating,157.12377,308.72135,-7.36865,-7.36865,later
2025-04-16 15:00:00,AUDCHF,0.19950,rising,extended,flat,,135.12751,400.48693,-35.09278,-25.95904,later
2025-04-16 15:00:00,GBPCHF,0.00000,rising,new,flat,,165.29682,350.98514,-12.05406,-12.05406,later
2025-04-16 15:00:00,NZDCHF,0.00000,rising,extended,supports,,213.18398,288.75059,-3.62574,-3.62574,later
2025-04-16 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,4.69809,275.04838,-32.75412,-33.21001,later
2025-04-16 15:00:00,CADCHF,0.00000,rising,extended,supports,,148.47674,247.91354,7.67100,7.67100,later
2025-04-16 15:00:00,EURUSD,0.00000,rising,extended,against,accelerating,28.68369,156.11067,-4.65662,-4.65662,later
2025-04-23 15:00:00,USDCHF,0.19950,rising,extended,against,accelerating,-53.33637,-25.05691,34.57635,34.57635,later
2025-04-23 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,-1.05162,75.21878,52.68342,55.73296,later
2025-04-23 15:00:00,EURUSD,0.00000,rising,extended,against,accelerating,0.79305,5.59675,18.90026,18.90026,later
2025-04-23 15:00:00,AUDCHF,0.19950,rising,extended,flat,,-13.76332,120.21359,8.53687,8.53687,later
2025-04-23 15:00:00,NZDUSD,0.00000,rising,extended,against,accelerating,52.71157,-1.76066,20.20744,20.20744,later
2025-04-23 15:00:00,AUDJPY,0.00000,rising,extended,supports,,37.88008,218.27159,27.11637,27.11637,later
2025-04-23 15:00:00,GBPCHF,0.00000,rising,new,flat,,10.71066,117.19105,42.63760,42.63760,later
2025-04-30 15:00:00,USDCHF,0.19950,rising,extended,against,accelerating,-15.69133,59.86264,30.50726,30.50726,later
2025-04-30 15:00:00,AUDCHF,0.19950,rising,extended,flat,,81.82616,88.88947,41.79331,41.79331,later
2025-04-30 15:00:00,USDJPY,0.19950,rising,extended,flat,accelerating,59.13930,168.21257,19.94679,19.94679,later
2025-04-30 15:00:00,EURUSD,0.00000,rising,extended,against,accelerating,0.74905,55.98048,15.99380,15.99380,later
2025-04-30 15:00:00,GBPCHF,0.00000,rising,new,flat,,-13.67522,148.53269,20.72657,20.72657,later
2025-04-30 15:00:00,NZDCHF,0.00000,rising,extended,supports,,56.99884,90.55557,42.41021,42.41021,later
2025-04-30 15:00:00,CADCHF,0.00000,rising,extended,supports,,5.87076,51.04400,46.97987,46.97987,later
2025-05-07 15:00:00,AUDUSD,0.19950,rising,new,against,accelerating,22.46948,-57.41598,45.89464,45.89464,later
2025-05-07 15:00:00,NZDUSD,0.19950,rising,new,against,accelerating,100.24135,-91.53858,51.04175,51.04175,later
2025-05-07 15:00:00,AUDJPY,0.19950,rising,new,against,,-189.79288,-18.59303,22.17056,22.17056,later
2025-05-07 15:00:00,NZDJPY,0.00000,falling,new,against,,-112.04664,-52.81600,31.26021,31.26021,later
2025-05-07 15:00:00,AUDCHF,0.00000,rising,new,flat,,-197.29657,-19.29458,23.08163,23.08163,later
2025-05-07 15:00:00,NZDCHF,0.00000,rising,new,against,,-119.87832,-53.33292,32.18709,32.18709,later
2025-05-07 15:00:00,GBPUSD,0.00000,falling,extended,against,accelerating,31.75261,-167.44411,34.47526,34.47526,later
2025-05-14 15:00:00,AUDCHF,0.19950,falling,new,flat,,145.14583,129.22599,-12.00813,-12.00813,later
2025-05-14 15:00:00,AUDJPY,0.19950,falling,new,against,,166.08610,27.45478,10.63869,10.63869,later
2025-05-14 15:00:00,GBPCHF,0.19950,falling,new,flat,,68.49726,54.98527,-9.62399,-9.62399,later
2025-05-14 15:00:00,NZDCHF,0.00000,falling,new,against,,95.15743,27.51366,-5.23349,-5.23349,later
2025-05-14 15:00:00,GBPJPY,0.00000,falling,new,against,,89.33128,-47.90453,12.00486,12.00486,later
2025-05-14 15:00:00,USDCHF,0.00000,rising,new,supports,accelerating,176.65449,244.14754,-40.06954,-33.34167,later
2025-05-14 15:00:00,NZDJPY,0.00000,falling,new,against,,116.30500,-74.75049,16.32102,16.32102,later
2025-05-21 15:00:00,GBPJPY,0.19950,falling,new,against,,-105.29936,-79.98981,21.40408,21.40408,later
2025-05-21 15:00:00,GBPNZD,0.19950,falling,extended,supports,,-33.89958,116.11682,-23.86534,-23.86534,later
2025-05-21 15:00:00,AUDJPY,0.19950,falling,new,against,,-16.72255,-142.34583,52.68511,52.68511,later
2025-05-21 15:00:00,EURGBP,0.00000,falling,new,supports,,-61.47280,137.73674,0.82977,0.82977,later
2025-05-21 15:00:00,GBPUSD,0.00000,falling,extended,against,accelerating,-10.77871,-17.90857,21.27153,21.27153,later
2025-05-21 15:00:00,GBPCAD,0.00000,falling,extended,flat,,-10.48867,80.50942,-8.87968,-8.87968,later
2025-05-21 15:00:00,AUDNZD,0.00000,falling,new,supports,,54.75234,53.73225,7.24039,7.24039,later
2025-05-28 15:00:00,GBPJPY,0.19950,falling,extended,against,,67.58345,-159.32735,6.45384,6.45384,later
2025-05-28 15:00:00,AUDJPY,0.19950,falling,new,against,,21.83630,-153.59696,-3.70705,-3.70705,later
2025-05-28 15:00:00,NZDJPY,0.00000,falling,new,against,,14.49301,-151.94881,0.40551,0.40551,later
2025-05-28 15:00:00,CADJPY,0.00000,falling,new,against,,38.42166,-88.21494,22.38948,22.38948,later
2025-05-28 15:00:00,USDJPY,0.00000,rising,new,flat,accelerating,147.83085,-30.11682,9.96215,9.96215,later
2025-05-28 15:00:00,EURGBP,0.19950,falling,new,supports,,41.77608,170.40660,0.35781,0.35781,later
2025-05-28 15:00:00,GBPCHF,0.00000,falling,new,flat,,33.26743,146.71074,2.91728,2.91728,later
2025-06-04 15:00:00,GBPUSD,0.19950,falling,extended,against,slowing,9.65959,-38.83900,16.14068,16.14068,later
2025-06-04 15:00:00,GBPJPY,0.19950,falling,extended,against,,-99.51990,-97.55399,18.79665,18.79665,later
2025-06-04 15:00:00,GBPCHF,0.00000,falling,new,flat,,-4.72712,285.94257,10.13194,10.13194,later
2025-06-04 15:00:00,GBPAUD,0.00000,falling,extended,against,,44.39418,73.24790,8.09296,8.09296,later
2025-06-04 15:00:00,EURGBP,0.00000,falling,new,supports,,66.99994,276.32960,6.17614,6.17614,later
2025-06-04 15:00:00,USDCAD,0.19950,falling,extended,against,slowing,-4.68271,-35.61435,8.19282,8.19282,later
2025-06-04 15:00:00,NZDUSD,0.00000,falling,extended,against,slowing,-24.76017,-75.24950,3.81398,3.81398,later
2025-06-11 15:00:00,EURUSD,0.19950,falling,extended,against,slowing,-26.94494,-186.93664,5.57033,5.57033,later
2025-06-11 15:00:00,USDCHF,0.19950,falling,extended,against,slowing,-25.47367,-295.21160,11.83598,11.83598,later
2025-06-11 15:00:00,USDCAD,0.00000,falling,extended,against,slowing,15.43001,22.80753,2.04917,2.04917,later
2025-06-11 15:00:00,NZDUSD,0.00000,falling,extended,against,slowing,1.07526,90.39309,28.61680,28.61680,later
2025-06-11 15:00:00,GBPUSD,0.00000,falling,extended,against,slowing,63.49839,-20.78237,12.46763,12.46763,later
2025-06-11 15:00:00,EURAUD,0.19950,falling,extended,against,,-29.69186,-171.15449,-25.59337,-25.59337,later
2025-06-11 15:00:00,AUDCHF,0.00000,falling,extended,against,,-28.11096,-279.91770,-18.71433,-18.71433,later
2025-06-18 15:00:00,EURJPY,0.19950,falling,new,against,,-155.98440,-334.57078,2.67165,2.67165,later
2025-06-18 15:00:00,NZDJPY,0.19950,falling,new,against,,-30.51466,-68.10119,-4.40677,-4.40677,later
2025-06-18 15:00:00,CADJPY,0.00000,falling,new,flat,,-22.45413,-225.31222,-26.50198,-26.50198,later
2025-06-18 15:00:00,AUDJPY,0.00000,falling,new,against,,-27.97368,-245.88439,-15.81028,-15.81028,later
2025-06-18 15:00:00,CHFJPY,0.00000,falling,extended,against,,-214.37333,-437.65064,-15.12432,-15.12432,later
2025-06-18 15:00:00,EURUSD,0.19950,falling,extended,against,slowing,-85.95429,-93.99759,39.75539,39.75539,later
2025-06-18 15:00:00,NZDUSD,0.00000,falling,extended,against,slowing,42.85608,176.74615,32.42483,32.42483,later
2025-06-25 15:00:00,EURJPY,0.19950,falling,extended,against,,-18.04119,,-8.60021,-8.60021,later
2025-06-25 15:00:00,CHFJPY,0.19950,falling,extended,against,,-42.93481,,11.48312,11.48312,later
2025-06-25 15:00:00,EURUSD,0.19950,falling,extended,against,slowing,-144.90159,,-33.26190,-35.49944,later
2025-06-25 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,-169.53430,,-12.78320,-12.78320,later
2025-06-25 15:00:00,EURCAD,0.00000,falling,extended,against,,-48.76109,,-10.57714,-10.57714,later
2025-06-25 15:00:00,CADCHF,0.00000,falling,extended,against,,-74.50897,,8.53242,8.53242,later
2025-06-25 15:00:00,EURNZD,0.00000,falling,extended,flat,,-50.50522,,-3.08201,-3.08201,later
2025-07-02 15:00:00,CHFJPY,0.19950,falling,extended,against,,-146.32540,-122.53965,-0.96431,-0.96431,later
2025-07-02 15:00:00,EURJPY,0.19950,falling,extended,against,,-119.99405,-87.38169,-1.12103,-1.12103,later
2025-07-02 15:00:00,USDCHF,0.19950,falling,extended,against,slowing,44.02061,237.00748,-11.17142,-11.17142,later
2025-07-02 15:00:00,GBPCHF,0.00000,falling,extended,flat,,17.13003,-21.56998,-0.23169,-0.23169,later
2025-07-02 15:00:00,EURUSD,0.00000,falling,extended,against,slowing,70.86418,275.61561,-11.02676,-11.02676,later
2025-07-02 15:00:00,CADCHF,0.00000,falling,extended,against,,-10.32081,95.39159,14.18379,14.18379,later
2025-07-02 15:00:00,EURGBP,0.00000,falling,extended,against,,43.18761,16.88232,-0.57767,-0.57767,later
2025-07-09 15:00:00,CHFJPY,0.19950,falling,extended,against,,-34.01710,69.75030,0.54303,0.54303,later
2025-07-09 15:00:00,NZDCHF,0.19950,falling,new,supports,,-14.06514,29.22157,5.55917,5.55917,later
2025-07-09 15:00:00,CADCHF,0.00000,falling,new,against,,64.33097,86.10956,-8.17486,-8.17486,later
2025-07-09 15:00:00,EURJPY,0.19950,falling,extended,against,,-40.55113,1.80739,3.76020,3.76020,later
2025-07-09 15:00:00,USDCHF,0.00000,falling,extended,against,slowing,73.87546,119.18214,-14.13858,-14.13858,later
2025-07-09 15:00:00,AUDCHF,0.00000,falling,new,against,,59.00571,77.64237,1.92456,1.92456,later
2025-07-09 15:00:00,EURNZD,0.00000,falling,new,flat,,-20.70542,-38.79394,10.33785,10.33785,later
2025-07-30 15:00:00,USDJPY,0.19950,falling,extended,flat,slowing,122.66697,89.41355,-22.70654,-22.70654,later
2025-07-30 15:00:00,NZDUSD,0.19950,falling,new,supports,slowing,44.64839,-109.03694,-30.62165,-30.45247,later
2025-07-30 15:00:00,EURUSD,0.00000,falling,new,supports,slowing,153.57962,122.96569,-39.23620,-38.75665,later
2025-07-30 15:00:00,GBPUSD,0.00000,falling,new,supports,slowing,64.05922,144.58155,-20.94446,-25.84155,later
2025-07-30 15:00:00,USDCHF,0.00000,falling,new,supports,slowing,73.80473,91.51710,-31.31164,-26.50394,later
2025-07-30 15:00:00,CADJPY,0.19950,falling,extended,flat,,68.80868,97.30738,-6.25492,-6.25492,later
2025-07-30 15:00:00,AUDJPY,0.00000,falling,extended,against,,42.25582,21.18375,7.27908,7.27908,later
2025-08-06 15:00:00,GBPUSD,0.19950,falling,new,supports,slowing,157.89645,66.62638,-1.04802,-1.04802,later
2025-08-06 15:00:00,USDCHF,0.19950,falling,new,supports,slowing,10.31287,24.93061,-18.06926,-18.06926,later
2025-08-06 15:00:00,GBPCAD,0.19950,falling,new,supports,,176.72574,101.09857,0.54483,0.54483,later
2025-08-06 15:00:00,GBPAUD,0.00000,falling,new,supports,,94.67171,-3.79778,-2.11759,-2.11759,later
2025-08-06 15:00:00,GBPJPY,0.00000,falling,new,supports,,157.46252,114.98737,-5.87151,-5.87151,later
2025-08-06 15:00:00,EURGBP,0.00000,rising,extended,flat,,100.51958,42.06758,-9.51988,-9.51988,later
2025-08-06 15:00:00,CADCHF,0.00000,falling,new,supports,,29.04868,59.89835,-15.78296,-15.78296,later
2025-08-13 15:00:00,GBPCAD,0.19950,falling,new,against,,11.11342,-38.60003,0.40147,0.40147,later
2025-08-13 15:00:00,GBPUSD,0.19950,rising,extended,against,slowing,90.15472,18.14320,-1.91584,-1.91584,later
2025-08-13 15:00:00,GBPCHF,0.00000,falling,new,flat,,89.48245,98.72930,-16.71743,-16.71743,later
2025-08-13 15:00:00,EURCAD,0.19950,rising,extended,against,,-22.92037,-58.00434,14.38818,14.38818,later
2025-08-13 15:00:00,NZDCAD,0.00000,falling,new,against,,183.40697,-20.34095,7.84075,7.84075,later
2025-08-13 15:00:00,EURUSD,0.00000,rising,extended,against,slowing,56.20241,-0.76829,12.25046,12.25046,later
2025-08-13 15:00:00,CADJPY,0.00000,falling,new,flat,,-82.60243,-48.72802,15.89156,15.89156,later
2025-08-20 15:00:00,NZDUSD,0.19950,falling,new,supports,slowing,44.05293,253.08145,9.44847,9.44847,later
2025-08-20 15:00:00,NZDJPY,0.19950,rising,new,supports,,81.01493,195.99973,15.52188,15.52188,later
2025-08-20 15:00:00,EURNZD,0.00000,rising,extended,flat,,75.54683,85.47146,2.82358,2.82358,later
2025-08-20 15:00:00,GBPNZD,0.00000,falling,new,flat,,30.75622,97.88489,5.38868,5.38868,later
2025-08-20 15:00:00,AUDUSD,0.19950,falling,new,supports,slowing,104.93584,365.70721,9.49084,9.49084,later
2025-08-20 15:00:00,NZDCHF,0.00000,rising,extended,flat,,36.13287,36.34565,1.17457,1.17457,later
2025-08-20 15:00:00,AUDJPY,0.00000,falling,new,supports,,142.52447,309.21394,19.71365,19.71365,later
2025-08-27 15:00:00,GBPNZD,0.19950,falling,new,supports,,70.31989,-42.93284,1.45443,1.45443,later
2025-08-27 15:00:00,EURNZD,0.19950,rising,extended,supports,,1.33447,-169.25904,2.51769,2.51769,later
2025-08-27 15:00:00,NZDCHF,0.00000,rising,extended,supports,,49.24550,-166.06973,2.55346,2.55346,later
2025-08-27 15:00:00,NZDJPY,0.00000,rising,new,supports,,71.34504,7.63752,2.14164,2.14164,later
2025-08-27 15:00:00,AUDNZD,0.00000,rising,extended,supports,,-26.52045,-196.50377,2.52054,2.52054,later
2025-08-27 15:00:00,GBPCAD,0.19950,falling,new,against,,41.44414,-35.92256,4.02841,4.02841,later
2025-08-27 15:00:00,NZDUSD,0.00000,falling,extended,supports,slowing,56.28293,-57.28955,25.05666,25.05666,later
2025-09-03 15:00:00,AUDNZD,0.19950,rising,extended,flat,,9.56622,-201.53327,3.63612,3.63612,later
2025-09-03 15:00:00,GBPNZD,0.19950,falling,new,flat,,52.38506,-137.06563,-1.98936,-1.98936,later
2025-09-03 15:00:00,NZDCHF,0.00000,rising,extended,flat,,59.53404,-180.11191,1.48220,1.48220,later
2025-09-03 15:00:00,AUDJPY,0.19950,falling,extended,against,,-75.61327,-26.74329,1.75431,1.75431,later
2025-09-03 15:00:00,GBPJPY,0.00000,falling,extended,against,,-32.56204,37.71157,-4.17112,-4.17112,later
2025-09-03 15:00:00,EURNZD,0.00000,falling,extended,flat,,91.97723,-160.14170,4.02885,4.02885,later
2025-09-03 15:00:00,AUDCAD,0.00000,falling,extended,against,,-157.40570,-202.81891,4.70692,4.70692,later
2025-09-10 15:00:00,AUDCAD,0.19950,rising,extended,against,,-2.99764,-11.71295,-1.63532,-1.63532,later
2025-09-10 15:00:00,AUDNZD,0.19950,rising,extended,flat,,-34.71805,-234.43344,-4.71800,-4.71800,later
2025-09-10 15:00:00,CADCHF,0.19950,falling,extended,against,,-77.06580,-29.53699,0.43373,0.43373,later
2025-09-10 15:00:00,AUDJPY,0.00000,rising,extended,against,,6.55687,-289.45252,9.37121,9.37121,later
2025-09-10 15:00:00,GBPAUD,0.00000,falling,extended,flat,,20.42268,-50.01101,0.48908,0.48908,later
2025-09-10 15:00:00,NZDCHF,0.00000,rising,extended,flat,,-108.56675,-251.07883,-5.36740,-5.36740,later
2025-09-10 15:00:00,AUDUSD,0.00000,rising,extended,against,accelerating,-61.99191,67.08792,12.37652,12.37652,later
2025-09-17 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,121.78893,233.78723,11.17503,11.17503,later
2025-09-17 15:00:00,AUDJPY,0.19950,falling,extended,against,,-37.49029,-92.47353,-17.11495,-17.11495,later
2025-09-17 15:00:00,AUDCAD,0.00000,falling,new,against,,26.19160,39.03962,4.90450,4.90450,later
2025-09-17 15:00:00,NZDUSD,0.19950,falling,new,against,accelerating,266.31806,423.48081,1.67497,1.67497,later
2025-09-17 15:00:00,GBPAUD,0.00000,falling,new,flat,,-34.17528,38.19262,-4.49036,-4.49036,later
2025-09-17 15:00:00,USDCHF,0.00000,rising,extended,against,accelerating,100.29756,126.04665,16.19695,16.19695,later
2025-09-17 15:00:00,EURAUD,0.00000,falling,new,against,,34.66705,57.32942,-5.40326,-5.40326,later
2025-09-24 15:00:00,AUDJPY,0.19950,falling,extended,against,,79.80340,-75.52426,-5.25821,-5.25821,later
2025-09-24 15:00:00,AUDCAD,0.19950,falling,extended,flat,,-68.60717,69.63129,-0.27319,-0.27319,later
2025-09-24 15:00:00,AUDNZD,0.00000,rising,extended,flat,,-31.54994,21.60472,4.76644,4.76644,later
2025-09-24 15:00:00,EURJPY,0.19950,falling,extended,flat,,121.48633,-93.31239,-6.75772,-6.75772,later
2025-09-24 15:00:00,CHFJPY,0.00000,falling,extended,flat,,145.95654,-196.55319,-6.41608,-6.41608,later
2025-09-24 15:00:00,EURCAD,0.00000,falling,extended,supports,,-26.50557,51.43595,-2.32921,-2.32921,later
2025-09-24 15:00:00,GBPAUD,0.00000,falling,extended,flat,,-7.74110,71.97892,4.01598,4.01598,later
2025-10-01 15:00:00,AUDCAD,0.19950,rising,extended,flat,,33.70026,29.88970,-6.24033,-6.24033,later
2025-10-01 15:00:00,CADJPY,0.19950,falling,new,supports,,371.36090,361.30559,5.45230,5.45230,later
2025-10-01 15:00:00,AUDNZD,0.19950,rising,extended,flat,,-23.33395,-34.73941,-4.53146,-4.53146,later
2025-10-01 15:00:00,CADCHF,0.00000,rising,new,supports,,42.28520,8.73324,-10.48447,-10.48447,later
2025-10-01 15:00:00,NZDJPY,0.00000,falling,extended,supports,,311.91646,293.76517,1.75401,1.75401,later
2025-10-01 15:00:00,EURCAD,0.00000,falling,extended,supports,,99.96090,93.41787,2.38418,2.38418,later
2025-10-01 15:00:00,NZDCHF,0.00000,falling,extended,supports,,-11.43289,-53.71853,-9.37823,-9.37823,later
2025-10-08 15:00:00,USDJPY,0.19950,rising,extended,against,accelerating,98.76900,-103.24816,0.81848,0.81848,later
2025-10-08 15:00:00,NZDUSD,0.19950,falling,extended,flat,accelerating,-94.69760,-214.49951,13.50147,13.50147,later
2025-10-08 15:00:00,CHFJPY,0.19950,rising,extended,flat,,38.40897,10.50834,-2.49442,-2.49442,later
2025-10-08 15:00:00,AUDJPY,0.00000,rising,extended,against,,203.53586,21.01563,-7.46217,-7.46217,later
2025-10-08 15:00:00,CADJPY,0.00000,rising,new,against,,156.30893,17.37461,2.05573,2.05573,later
2025-10-08 15:00:00,NZDCHF,0.00000,falling,extended,supports,,-154.54107,-100.54478,6.25931,6.25931,later
2025-10-08 15:00:00,EURJPY,0.00000,rising,extended,flat,,71.93532,6.99810,-17.94046,-17.94046,later
2025-10-15 15:00:00,NZDUSD,0.19950,falling,new,supports,accelerating,49.24337,-108.57832,-2.18428,-2.18428,later
2025-10-15 15:00:00,USDJPY,0.19950,rising,new,against,accelerating,-37.75395,-230.13565,-2.31449,-2.31449,later
2025-10-15 15:00:00,NZDCHF,0.19950,falling,extended,supports,,31.73355,-109.20760,-10.08319,-10.08319,later
2025-10-15 15:00:00,EURNZD,0.00000,falling,extended,supports,,71.41231,-71.88248,-10.20406,-10.20406,later
2025-10-15 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,-17.36605,41.37239,-3.76194,-3.76194,later
2025-10-15 15:00:00,NZDCAD,0.00000,rising,new,supports,,9.33405,-135.82711,4.85597,4.85597,later
2025-10-15 15:00:00,GBPUSD,0.00000,rising,new,flat,accelerating,-17.56045,-198.61312,-0.52262,-0.52262,later
2025-10-22 15:00:00,USDJPY,0.19950,rising,extended,against,accelerating,-7.83653,-305.82888,-12.51701,-12.51701,later
2025-10-22 15:00:00,CHFJPY,0.19950,rising,extended,flat,,-7.59898,-196.74893,-7.20867,-7.20867,later
2025-10-22 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,168.53775,-55.60476,-17.15042,-29.53256,later
2025-10-22 15:00:00,GBPJPY,0.00000,rising,extended,against,,89.03641,-85.95493,-2.24190,-2.24190,later
2025-10-22 15:00:00,CADJPY,0.00000,rising,new,against,,-68.59949,-264.44668,-8.51808,-8.51808,later
2025-10-22 15:00:00,AUDCHF,0.00000,rising,new,supports,,167.70073,51.56762,-11.59644,-34.78933,later
2025-10-22 15:00:00,NZDUSD,0.00000,falling,extended,supports,accelerating,80.35858,-254.29501,-18.25785,-18.25785,later
2025-10-29 15:00:00,CADJPY,0.19950,rising,new,against,,7.31930,-175.42321,-20.80666,-32.46753,later
2025-10-29 15:00:00,CHFJPY,0.19950,rising,extended,flat,,34.76667,-169.98312,0.26193,0.26193,later
2025-10-29 15:00:00,USDJPY,0.00000,rising,new,against,accelerating,-156.42668,-292.36803,-59.70542,-60.16621,later
2025-10-29 15:00:00,AUDJPY,0.00000,rising,extended,against,,14.44677,-136.06594,-1.19473,-1.19473,later
2025-10-29 15:00:00,NZDJPY,0.00000,rising,new,against,,93.08760,-104.20379,2.72517,2.72517,later
2025-10-29 15:00:00,EURJPY,0.00000,rising,extended,flat,,3.27391,-228.53674,-4.06350,-4.06350,later
2025-10-29 15:00:00,GBPCAD,0.19950,rising,new,flat,,11.67923,105.02864,2.03827,-33.01989,later
2025-11-05 15:00:00,GBPUSD,0.19950,falling,new,against,accelerating,68.24087,219.78240,2.91380,2.91380,later
2025-11-05 15:00:00,NZDUSD,0.19950,falling,extended,supports,accelerating,11.22359,189.36908,10.87620,10.87620,later
2025-11-05 15:00:00,GBPJPY,0.19950,rising,new,supports,,96.28726,278.82961,-9.34229,-9.34229,later
2025-11-05 15:00:00,EURGBP,0.00000,falling,new,supports,,-31.19313,63.82297,-2.38574,-2.38574,later
2025-11-05 15:00:00,GBPCAD,0.00000,rising,new,against,,-22.69192,95.50061,-5.56475,-5.56475,later
2025-11-05 15:00:00,GBPCHF,0.00000,rising,extended,supports,,-106.19317,88.69499,-6.85304,-6.85304,later
2025-11-05 15:00:00,GBPAUD,0.00000,rising,extended,flat,,7.17437,70.89455,-5.98079,-5.98079,later
2025-11-12 15:00:00,AUDJPY,0.19950,rising,extended,against,,1.13651,-259.08337,-5.43516,-5.43516,later
2025-11-12 15:00:00,CADJPY,0.19950,falling,extended,against,,-84.20818,-215.84618,3.16549,3.16549,later
2025-11-12 15:00:00,CHFJPY,0.00000,falling,extended,flat,,-21.35598,-43.30763,9.78789,9.78789,later
2025-11-12 15:00:00,USDJPY,0.00000,falling,extended,against,accelerating,-113.44718,-111.97750,1.55097,1.55097,later
2025-11-12 15:00:00,GBPAUD,0.19950,rising,extended,against,,75.91148,-3.53672,-7.54533,-7.54533,later
2025-11-12 15:00:00,GBPCAD,0.00000,rising,new,against,,-10.07159,39.64326,0.27207,0.27207,later
2025-11-12 15:00:00,GBPCHF,0.00000,rising,extended,flat,,52.88119,211.97197,7.40387,7.40387,later
2025-11-19 15:00:00,USDJPY,0.19950,falling,extended,against,accelerating,5.62432,70.69320,-33.48082,-33.48082,later
2025-11-19 15:00:00,AUDJPY,0.19950,rising,extended,flat,,-62.61150,-152.90458,-32.16991,-32.16991,later
2025-11-19 15:00:00,CADJPY,0.00000,falling,extended,against,,20.42397,-113.92006,-19.05787,-19.05787,later
2025-11-19 15:00:00,EURJPY,0.00000,rising,extended,flat,,-31.21541,-106.33948,-10.95630,-10.95630,later
2025-11-19 15:00:00,NZDUSD,0.19950,falling,extended,supports,accelerating,146.42872,310.99414,-23.00880,-23.00880,later
2025-11-19 15:00:00,CHFJPY,0.00000,rising,extended,flat,,19.16683,-54.85294,-10.02403,-10.02403,later
2025-11-19 15:00:00,AUDNZD,0.00000,rising,extended,supports,,78.61683,87.49237,-22.15709,-22.15709,later
2025-11-26 15:00:00,USDJPY,0.19950,rising,extended,against,accelerating,76.94814,38.59259,-2.55723,-2.55723,later
2025-11-26 15:00:00,GBPJPY,0.19950,rising,extended,flat,,-2.24744,-168.00351,-8.86992,-8.86992,later
2025-11-26 15:00:00,EURJPY,0.00000,rising,extended,flat,,16.61767,-119.04609,-6.09544,-6.09544,later
2025-11-26 15:00:00,NZDUSD,0.19950,rising,extended,flat,accelerating,128.19009,255.52873,10.10678,10.10678,later
2025-11-26 15:00:00,GBPNZD,0.00000,rising,new,supports,,48.94287,44.62109,3.44129,3.44129,later
2025-11-26 15:00:00,CHFJPY,0.00000,rising,extended,flat,,14.04467,-167.39517,-19.31397,-19.31397,later
2025-11-26 15:00:00,CADJPY,0.00000,rising,extended,against,,-0.67398,-239.30641,-14.82813,-14.82813,later
2025-12-03 15:00:00,GBPJPY,0.19950,falling,extended,flat,,-73.13994,-187.05154,-10.39021,-10.39021,later
2025-12-03 15:00:00,NZDJPY,0.19950,rising,new,against,,-109.24270,-75.62420,-16.88151,-16.88151,later
2025-12-03 15:00:00,EURJPY,0.00000,falling,extended,flat,,-65.59206,-170.13609,-6.68575,-6.68575,later
2025-12-03 15:00:00,AUDJPY,0.00000,rising,extended,flat,,-139.92616,-204.61838,-0.87885,-0.87885,later
2025-12-03 15:00:00,CHFJPY,0.00000,falling,extended,flat,,-55.16315,-201.55256,-10.05738,-10.05738,later
2025-12-03 15:00:00,GBPUSD,0.19950,falling,new,supports,accelerating,7.87936,-89.23997,-14.70235,-14.70235,later
2025-12-03 15:00:00,CADJPY,0.00000,rising,extended,against,,-151.38799,-273.66794,3.59446,3.59446,later
2025-12-10 15:00:00,NZDJPY,0.19950,rising,new,against,,60.89531,-15.85614,-28.36464,-28.36464,later
2025-12-10 15:00:00,GBPJPY,0.19950,falling,extended,flat,,10.36784,-131.96651,-19.04584,-19.04584,later
2025-12-10 15:00:00,NZDCHF,0.19950,rising,new,against,,94.44148,73.89609,-22.42128,-22.42128,later
2025-12-10 15:00:00,AUDJPY,0.00000,rising,extended,flat,,107.31529,-149.05357,-32.21023,-32.21023,later
2025-12-10 15:00:00,GBPCHF,0.00000,falling,new,flat,,43.11665,-42.93154,-14.26333,-14.26333,later
2025-12-10 15:00:00,AUDCHF,0.00000,rising,new,flat,,139.90208,-59.43067,-27.69173,-27.69173,later
2025-12-10 15:00:00,NZDUSD,0.00000,falling,new,against,accelerating,-7.78358,-2.68170,-44.47021,-44.47021,later
2025-12-17 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,-90.96331,51.83155,12.96759,12.96759,later
2025-12-17 15:00:00,NZDJPY,0.19950,rising,extended,against,,-113.39495,-121.53196,0.27815,0.27815,later
2025-12-17 15:00:00,AUDUSD,0.19950,falling,new,supports,accelerating,-151.61699,-108.46779,9.68062,9.68062,later
2025-12-17 15:00:00,GBPUSD,0.00000,falling,new,supports,accelerating,-79.98199,-42.30068,16.64266,16.64266,later
2025-12-17 15:00:00,NZDCHF,0.00000,rising,new,against,,-20.11100,-1.52333,6.09378,6.09378,later
2025-12-17 15:00:00,USDCAD,0.00000,rising,new,supports,accelerating,-82.04292,71.86993,6.16796,6.16796,later
2025-12-17 15:00:00,EURUSD,0.00000,falling,new,supports,accelerating,-21.41847,79.44380,6.72172,6.72172,later
2025-12-24 15:00:00,AUDUSD,0.19950,falling,new,supports,accelerating,65.39366,-86.92547,9.53495,9.53495,later
2025-12-24 15:00:00,USDCAD,0.19950,rising,new,supports,accelerating,28.71140,94.37124,5.77980,5.77980,later
2025-12-24 15:00:00,NZDUSD,0.00000,falling,new,against,accelerating,149.40143,-22.24885,0.77101,0.77101,later
2025-12-24 15:00:00,AUDJPY,0.19950,falling,extended,against,,2.10458,-243.50771,5.59568,5.59568,later
2025-12-24 15:00:00,CADJPY,0.00000,falling,extended,against,,-35.03551,-61.66785,2.19356,2.19356,later
2025-12-24 15:00:00,USDCHF,0.00000,falling,new,supports,accelerating,43.25945,66.01560,-10.07771,-10.07771,later
2025-12-24 15:00:00,GBPUSD,0.00000,rising,new,supports,accelerating,41.69517,59.25613,4.07199,4.07199,later
2025-12-31 15:00:00,CADJPY,0.19950,rising,extended,against,,81.86782,104.59335,8.74355,8.74355,later
2025-12-31 15:00:00,AUDJPY,0.19950,falling,extended,against,,-84.36135,-271.80972,-6.98411,-6.98411,later
2025-12-31 15:00:00,USDCAD,0.19950,rising,new,supports,accelerating,76.30796,-108.18766,9.62969,9.62969,later
2025-12-31 15:00:00,CHFJPY,0.00000,falling,extended,against,,57.40915,-82.80631,6.82387,6.82387,later
2025-12-31 15:00:00,GBPJPY,0.00000,falling,extended,against,,-18.05491,-37.28234,-7.25695,-7.25695,later
2025-12-31 15:00:00,NZDCAD,0.00000,rising,extended,supports,,130.60546,375.38687,13.38731,13.38731,later
2025-12-31 15:00:00,EURJPY,0.00000,rising,extended,against,,50.29262,43.25223,2.20004,2.20004,later
2026-01-07 15:00:00,AUDUSD,0.19950,falling,extended,supports,,65.91775,-394.63946,-0.81755,-0.81755,later
2026-01-07 15:00:00,AUDJPY,0.19950,falling,extended,against,,-25.29800,-393.04267,-4.31654,-4.31654,later
2026-01-07 15:00:00,AUDNZD,0.00000,falling,extended,supports,,19.30889,-15.45463,-5.11256,-5.11256,later
2026-01-07 15:00:00,GBPUSD,0.19950,falling,new,supports,,18.33916,-135.05505,11.94291,11.94291,later
2026-01-07 15:00:00,GBPJPY,0.00000,falling,extended,against,,-73.61099,-133.79872,7.95404,7.95404,later
2026-01-07 15:00:00,GBPNZD,0.00000,falling,new,supports,,-28.66758,243.96350,7.18254,7.18254,later
2026-01-07 15:00:00,AUDCAD,0.00000,falling,extended,supports,,17.50300,-292.43478,-24.48277,-25.28989,later
2026-01-14 15:00:00,AUDJPY,0.19950,falling,extended,against,,-135.95294,-327.34723,-19.06781,-19.06781,later
2026-01-14 15:00:00,GBPJPY,0.19950,falling,extended,against,,15.56852,157.86105,-5.33430,-5.33430,later
2026-01-14 15:00:00,USDJPY,0.00000,falling,extended,against,,-5.94288,289.10256,-23.90506,-23.90506,later
2026-01-14 15:00:00,AUDCAD,0.19950,falling,new,supports,,-70.36420,-417.01297,9.70246,9.70246,later
2026-01-14 15:00:00,EURAUD,0.00000,falling,extended,flat,,-93.86631,-446.40276,-14.98846,-14.98846,later
2026-01-14 15:00:00,AUDNZD,0.00000,falling,extended,supports,,35.05757,-132.30444,-11.19189,-11.19189,later
2026-01-14 15:00:00,GBPCAD,0.00000,falling,new,flat,,81.04393,67.82783,23.15744,23.15744,later
2026-01-21 15:00:00,AUDJPY,0.19950,falling,extended,against,,-26.19743,-184.06506,-0.00000,-0.00000,later
2026-01-21 15:00:00,AUDCAD,0.19950,rising,extended,supports,,-157.71774,-339.66671,-12.57828,-12.57828,later
2026-01-21 15:00:00,NZDJPY,0.19950,falling,extended,against,,-5.94119,7.94511,-5.67282,-5.67282,later
2026-01-21 15:00:00,USDJPY,0.00000,falling,extended,against,,305.07523,251.72046,-10.42855,-10.42855,later
2026-01-21 15:00:00,EURAUD,0.00000,falling,extended,flat,,-127.04942,-333.13670,1.56216,1.56216,later
2026-01-21 15:00:00,AUDCHF,0.00000,falling,extended,flat,,-14.40487,-145.41514,-8.37015,-8.37015,later
2026-01-21 15:00:00,GBPAUD,0.00000,falling,extended,supports,,-64.67636,-347.75407,9.32852,9.32852,later
2026-01-28 15:00:00,AUDUSD,0.19950,rising,extended,supports,,0.42867,-156.44535,-16.00331,-16.00331,later
2026-01-28 15:00:00,NZDUSD,0.19950,rising,new,supports,,49.84227,74.52293,-18.14717,-18.14717,later
2026-01-28 15:00:00,AUDCAD,0.19950,rising,new,supports,,-81.85585,-245.12689,-21.86512,-21.86512,later
2026-01-28 15:00:00,NZDCAD,0.00000,falling,new,flat,,-30.75180,-13.98427,-23.58822,-23.58822,later
2026-01-28 15:00:00,USDCHF,0.00000,rising,extended,supports,,101.19875,52.11755,9.09889,9.09889,later
2026-01-28 15:00:00,EURAUD,0.00000,falling,extended,flat,,-123.40304,-276.19960,-18.10665,-18.10665,later
2026-01-28 15:00:00,EURNZD,0.00000,falling,new,against,,-72.15104,-45.19195,-16.62141,-16.62141,later
2026-02-04 15:00:00,AUDJPY,0.19950,rising,extended,against,,40.39745,-133.10154,-10.67187,-10.67187,later
2026-02-04 15:00:00,AUDUSD,0.19950,rising,extended,supports,slowing,-155.46724,-103.70079,-0.35723,-0.35723,later
2026-02-04 15:00:00,NZDJPY,0.19950,rising,extended,against,,135.06593,91.23605,-14.14427,-14.14427,later
2026-02-04 15:00:00,NZDUSD,0.00000,rising,extended,flat,slowing,-57.87683,123.00525,-4.33045,-4.33045,later
2026-02-04 15:00:00,AUDCAD,0.00000,rising,extended,flat,,-107.07520,-94.14159,3.39674,3.39674,later
2026-02-04 15:00:00,EURAUD,0.00000,rising,extended,flat,,-102.08399,-236.94149,10.70819,10.70819,later
2026-02-04 15:00:00,NZDCAD,0.00000,falling,extended,against,,-11.26418,131.35330,-0.73106,-0.73106,later
2026-02-11 15:00:00,AUDUSD,0.19950,rising,extended,supports,slowing,50.42306,-58.35583,-30.81079,-28.34874,later
2026-02-11 15:00:00,NZDUSD,0.19950,rising,extended,flat,slowing,75.13021,219.31621,-28.97903,-28.73064,later
2026-02-11 15:00:00,GBPAUD,0.19950,falling,new,supports,,-14.13859,-232.75999,-31.35924,-26.58888,later
2026-02-11 15:00:00,EURAUD,0.00000,rising,extended,supports,,19.39975,-308.76268,-13.69489,-13.69489,later
2026-02-11 15:00:00,AUDCAD,0.00000,rising,extended,supports,,6.98207,-55.68173,-0.77551,-0.77551,later
2026-02-11 15:00:00,GBPNZD,0.00000,falling,new,flat,,10.66924,44.85799,-29.27856,-30.03156,later
2026-02-11 15:00:00,USDCHF,0.00000,rising,new,supports,slowing,-15.22174,103.92279,-25.30712,-31.58535,later
2026-02-18 15:00:00,AUDUSD,0.19950,rising,extended,supports,slowing,-51.82985,-6.57293,48.28800,48.28800,later
2026-02-18 15:00:00,GBPAUD,0.19950,rising,extended,supports,,-60.85142,-172.70158,14.67068,14.67068,later
2026-02-18 15:00:00,EURAUD,0.00000,rising,extended,supports,,-70.11233,-272.03921,18.42386,18.42386,later
2026-02-18 15:00:00,AUDCAD,0.00000,rising,extended,supports,,-63.17792,-29.96257,25.09248,25.09248,later
2026-02-18 15:00:00,USDCHF,0.19950,rising,extended,supports,slowing,26.02482,229.03330,17.63177,17.63177,later
2026-02-18 15:00:00,USDJPY,0.00000,rising,new,supports,slowing,134.26520,331.26070,28.42115,28.42115,later
2026-02-18 15:00:00,NZDUSD,0.00000,rising,extended,flat,slowing,7.42728,261.66716,48.71823,48.71823,later
2026-02-25 15:00:00,AUDJPY,0.19950,rising,extended,flat,,5.39894,30.27166,-23.34410,-23.34410,later
2026-02-25 15:00:00,GBPAUD,0.19950,rising,extended,supports,,-72.46093,89.49910,-6.09319,-6.09319,later
2026-02-25 15:00:00,EURAUD,0.00000,rising,extended,supports,,-84.14493,12.16080,-14.99941,-14.99941,later
2026-02-25 15:00:00,USDJPY,0.19950,falling,new,against,slowing,-47.91154,-179.61177,-4.66835,-4.66835,later
2026-02-25 15:00:00,AUDCAD,0.00000,rising,extended,supports,,69.12945,124.41478,-16.45160,-16.45160,later
2026-02-25 15:00:00,AUDNZD,0.00000,rising,extended,supports,,-45.47545,-86.90382,-5.18135,-5.18135,later
2026-02-25 15:00:00,AUDCHF,0.00000,rising,extended,supports,,-32.69015,-26.79567,-14.09796,-14.09796,later
2026-03-04 15:00:00,GBPAUD,0.19950,rising,extended,supports,,-85.30904,155.39839,-8.73007,-8.73007,later
2026-03-04 15:00:00,GBPUSD,0.19950,rising,new,flat,slowing,24.58675,-26.56024,7.40755,7.40755,later
2026-03-04 15:00:00,GBPCAD,0.00000,rising,new,supports,,-16.72241,130.07871,-10.27158,-10.27158,later
2026-03-04 15:00:00,AUDNZD,0.19950,rising,extended,supports,,-148.42836,-93.40986,0.92254,0.92254,later
2026-03-04 15:00:00,EURAUD,0.00000,rising,extended,supports,,-173.90517,158.98174,-16.58410,-16.58410,later
2026-03-04 15:00:00,GBPJPY,0.00000,rising,new,supports,,132.97672,65.73959,-0.07143,-0.07143,later
2026-03-04 15:00:00,GBPCHF,0.00000,rising,extended,supports,,32.08585,143.34603,-7.19493,-7.19493,later
2026-03-11 15:00:00,AUDJPY,0.19950,rising,extended,flat,,62.09856,153.15839,-16.46721,-16.46721,later
2026-03-11 15:00:00,CADJPY,0.19950,falling,extended,against,,27.22724,210.73452,-20.55322,-20.55322,later
2026-03-11 15:00:00,USDJPY,0.00000,falling,new,against,slowing,-40.83998,27.92990,-7.27179,-7.27179,later
2026-03-11 15:00:00,EURAUD,0.19950,rising,extended,supports,,56.12322,228.12703,-3.43064,-3.43064,later
2026-03-11 15:00:00,AUDNZD,0.00000,rising,extended,supports,,-14.86265,2.39661,9.83317,9.83317,later
2026-03-11 15:00:00,GBPAUD,0.00000,rising,extended,supports,,45.91981,155.48477,6.00331,6.00331,later
2026-03-11 15:00:00,CHFJPY,0.00000,falling,extended,against,,65.94744,146.16145,-17.93766,-17.93766,later
2026-03-18 15:00:00,AUDJPY,0.19950,rising,extended,flat,,181.42243,-88.56954,36.24087,36.24087,later
2026-03-18 15:00:00,USDJPY,0.19950,falling,new,against,slowing,17.38372,28.50758,-21.38159,-21.38159,later
2026-03-18 15:00:00,CADJPY,0.00000,falling,extended,against,,92.52436,61.80370,-0.85872,-0.85872,later
2026-03-18 15:00:00,EURAUD,0.19950,rising,extended,supports,,214.08768,127.73960,20.06909,20.06909,later
2026-03-18 15:00:00,AUDNZD,0.00000,rising,extended,supports,,121.86263,-0.61880,-1.65018,-1.65018,later
2026-03-18 15:00:00,EURUSD,0.00000,rising,new,flat,slowing,49.30109,244.87307,-37.87056,-30.83498,later
2026-03-18 15:00:00,NZDUSD,0.00000,rising,new,flat,slowing,-42.56458,116.38086,-56.34671,-41.53215,later
2026-03-25 15:00:00,NZDUSD,0.19950,rising,new,flat,slowing,-77.17980,162.75362,-9.97583,-9.97583,later
2026-03-25 15:00:00,USDCHF,0.19950,rising,new,flat,slowing,-18.54773,105.37572,2.02067,2.02067,later
2026-03-25 15:00:00,NZDCAD,0.19950,rising,new,flat,,-22.33759,61.63692,1.37117,1.37117,later
2026-03-25 15:00:00,AUDUSD,0.00000,rising,new,against,slowing,-25.60268,283.25290,-17.66911,-17.66911,later
2026-03-25 15:00:00,EURUSD,0.00000,rising,new,flat,slowing,37.87181,123.43768,-5.35878,-5.35878,later
2026-03-25 15:00:00,GBPNZD,0.00000,rising,new,flat,,-45.31240,63.42110,-6.17421,-6.17421,later
2026-03-25 15:00:00,USDJPY,0.00000,falling,extended,flat,slowing,35.92995,-18.19882,-16.01698,-16.01698,later
2026-04-01 15:00:00,NZDUSD,0.19950,rising,new,flat,,114.69073,114.09098,-32.58599,-41.68581,later
2026-04-01 15:00:00,EURNZD,0.19950,rising,new,flat,,52.07314,45.55851,-7.45162,-7.45162,later
2026-04-01 15:00:00,GBPNZD,0.00000,falling,new,flat,,32.64591,-5.43064,-10.88587,-10.88587,later
2026-04-01 15:00:00,NZDJPY,0.00000,rising,new,flat,,102.49027,217.96046,-16.55928,-28.58251,later
2026-04-01 15:00:00,USDCAD,0.19950,rising,new,flat,,16.15498,147.87875,-5.98116,-5.98116,later
2026-04-01 15:00:00,USDCHF,0.00000,falling,new,flat,,43.90142,38.14220,-18.21540,-18.21540,later
2026-04-01 15:00:00,EURCAD,0.00000,rising,new,flat,,-47.86046,77.81946,19.92242,19.92242,later
2026-04-08 15:00:00,EURCAD,0.19950,rising,new,flat,,-13.33284,111.86626,26.43640,26.43640,later
2026-04-08 15:00:00,EURAUD,0.19950,rising,new,against,,44.26420,185.56655,4.13871,4.13871,later
2026-04-08 15:00:00,EURNZD,0.00000,rising,new,flat,,26.37643,145.52095,-1.49810,-1.49810,later
2026-04-08 15:00:00,EURCHF,0.00000,rising,new,flat,,10.08065,76.50872,-0.75838,-0.75838,later
2026-04-08 15:00:00,CADJPY,0.19950,falling,new,flat,,121.70359,44.72426,20.11632,20.11632,later
2026-04-08 15:00:00,GBPCAD,0.00000,rising,new,flat,,-13.55296,52.91124,34.37534,34.37534,later
2026-04-08 15:00:00,AUDJPY,0.00000,falling,new,against,,179.62936,118.84426,-1.52012,-1.52012,later
2026-04-15 15:00:00,EURCAD,0.19950,falling,new,flat,,130.63478,102.17709,6.04513,6.04513,later
2026-04-15 15:00:00,EURUSD,0.19950,rising,new,flat,,72.13431,74.26882,-1.35613,-1.35613,later
2026-04-15 15:00:00,GBPCAD,0.19950,rising,new,flat,,105.82395,63.89970,5.09568,5.09568,later
2026-04-15 15:00:00,EURJPY,0.00000,falling,new,flat,,42.24926,149.01165,1.43909,1.43909,later
2026-04-15 15:00:00,GBPUSD,0.00000,rising,new,flat,,46.98729,35.51562,-2.28489,-2.28489,later
2026-04-15 15:00:00,GBPJPY,0.00000,falling,new,flat,,17.44238,110.64204,0.55619,0.55619,later
2026-04-15 15:00:00,EURCHF,0.00000,rising,new,flat,,47.34129,60.80732,-3.25346,-3.25346,later
2026-04-22 15:00:00,AUDJPY,0.19950,falling,extended,supports,,-1.40077,55.04770,-0.35022,-0.35022,later
2026-04-22 15:00:00,AUDUSD,0.19950,rising,extended,supports,,45.06529,14.67290,3.07207,3.07207,later
2026-04-22 15:00:00,GBPAUD,0.00000,falling,extended,supports,,34.03966,-32.34693,2.70448,2.70448,later
2026-04-22 15:00:00,AUDCAD,0.00000,falling,extended,supports,,36.09789,-48.43736,-5.36659,-5.36659,later
2026-04-22 15:00:00,AUDCHF,0.00000,falling,extended,supports,,-40.02140,-38.24607,-13.36720,-13.36720,later
2026-04-22 15:00:00,NZDJPY,0.19950,falling,new,flat,,78.77516,108.97939,7.37440,7.37440,later
2026-04-22 15:00:00,EURAUD,0.00000,falling,extended,supports,,29.24032,-66.64350,-3.85143,-3.85143,later
2026-04-29 15:00:00,AUDJPY,0.19950,falling,extended,supports,,93.31601,38.37312,7.44106,7.44106,later
2026-04-29 15:00:00,AUDUSD,0.19950,falling,new,supports,,-145.93311,-9.11341,16.55188,16.55188,later
2026-04-29 15:00:00,CADJPY,0.19950,falling,extended,flat,,202.12721,161.89392,-2.77322,-2.77322,later
2026-04-29 15:00:00,AUDCHF,0.00000,falling,extended,supports,,-7.98509,30.13456,5.32552,5.32552,later
2026-04-29 15:00:00,NZDJPY,0.00000,falling,new,flat,,37.07180,-50.29813,1.28335,1.28335,later
2026-04-29 15:00:00,GBPJPY,0.00000,falling,extended,flat,,161.32504,92.16698,0.23133,0.23133,later
2026-04-29 15:00:00,EURAUD,0.00000,falling,extended,supports,,-97.20708,-65.15976,0.97529,0.97529,later
2026-05-06 15:00:00,AUDUSD,0.19950,falling,extended,supports,slowing,-39.18273,133.03657,-5.39128,-5.39128,later
2026-05-06 15:00:00,NZDUSD,0.19950,falling,new,flat,slowing,32.29363,144.27556,-1.34340,-1.34340,later
2026-05-06 15:00:00,EURAUD,0.19950,falling,extended,supports,,-74.50711,6.52225,-9.66347,-9.66347,later
2026-05-06 15:00:00,USDCAD,0.00000,falling,new,flat,slowing,58.69841,195.31999,9.54269,9.54269,later
2026-05-06 15:00:00,EURNZD,0.00000,falling,new,flat,,-3.06593,17.61722,-4.33218,-4.33218,later
2026-05-06 15:00:00,GBPAUD,0.00000,falling,extended,supports,,-95.16346,14.43583,-6.59792,-6.59792,later
2026-05-06 15:00:00,AUDCHF,0.00000,falling,extended,supports,,-79.06227,-12.58575,2.66064,2.66064,later
2026-05-13 15:00:00,EURAUD,0.19950,falling,extended,supports,,75.83036,198.95457,11.16199,11.16199,later
2026-05-13 15:00:00,GBPAUD,0.19950,falling,extended,supports,,96.70640,241.97500,14.93355,14.93355,later
2026-05-13 15:00:00,AUDCHF,0.00000,falling,extended,supports,,88.82270,135.89501,21.55741,21.55741,later
2026-05-13 15:00:00,EURJPY,0.19950,rising,new,flat,,-14.99693,26.71671,1.13610,1.13610,later
2026-05-13 15:00:00,AUDUSD,0.00000,falling,extended,supports,slowing,154.72345,338.05168,12.25507,12.25507,later
2026-05-13 15:00:00,EURNZD,0.00000,falling,new,flat,,34.45662,55.11912,2.12874,2.12874,later
2026-05-13 15:00:00,GBPJPY,0.00000,falling,new,flat,,5.90319,69.70183,4.87391,4.87391,later
2026-05-20 15:00:00,EURJPY,0.19950,rising,new,flat,,48.91413,63.38031,8.28972,8.28972,later
2026-05-20 15:00:00,NZDJPY,0.19950,rising,new,flat,,80.50236,-3.96974,5.95343,5.95343,later
2026-05-20 15:00:00,CHFJPY,0.00000,falling,new,flat,,46.52661,18.40401,9.54518,9.54518,later
2026-05-20 15:00:00,CADJPY,0.00000,rising,new,flat,,-21.18117,-116.50837,3.46156,3.46156,later
2026-05-20 15:00:00,EURUSD,0.19950,falling,extended,flat,slowing,9.59167,-22.83332,7.65980,7.65980,later
2026-05-20 15:00:00,GBPJPY,0.00000,rising,new,flat,,30.67788,52.76281,-1.82664,-1.82664,later
2026-05-20 15:00:00,EURAUD,0.00000,falling,extended,supports,,30.72407,89.35947,-4.03104,-4.03104,later
2026-05-27 15:00:00,NZDCAD,0.19950,rising,new,flat,,-4.60023,140.24436,-11.84064,-11.84064,later
2026-05-27 15:00:00,CADCHF,0.19950,falling,new,flat,,2.89879,29.21298,-2.45994,-2.45994,later
2026-05-27 15:00:00,CADJPY,0.00000,rising,new,flat,,-13.06024,-148.26153,3.16537,3.16537,later
2026-05-27 15:00:00,EURNZD,0.19950,rising,new,flat,,17.81990,185.24533,-11.65407,-11.65407,later
2026-05-27 15:00:00,GBPNZD,0.00000,rising,new,flat,,43.78550,227.12079,-11.62860,-11.62860,later
2026-05-27 15:00:00,USDCAD,0.00000,falling,new,flat,slowing,-44.29702,-290.66656,-1.19303,-1.19303,later
2026-05-27 15:00:00,AUDCAD,0.00000,falling,extended,supports,,-47.81457,53.84961,-9.42369,-9.42369,later
2026-06-03 15:00:00,USDJPY,0.19950,falling,new,flat,accelerating,-31.51879,-151.77773,-6.59501,-6.59501,later
2026-06-03 15:00:00,USDCAD,0.19950,falling,new,flat,accelerating,-27.06585,-223.83430,-3.70725,-3.70725,later
2026-06-03 15:00:00,USDCHF,0.00000,falling,new,flat,accelerating,-95.95825,-221.97151,-16.62852,-16.62852,later
2026-06-03 15:00:00,NZDUSD,0.00000,rising,new,flat,accelerating,-82.36905,-334.06734,-8.09234,-8.09234,later
2026-06-03 15:00:00,AUDUSD,0.00000,falling,new,against,accelerating,-165.83238,-335.98232,-11.69746,-11.69746,later
2026-06-03 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,-33.51411,-117.69995,-11.09064,-11.09064,later
2026-06-03 15:00:00,EURUSD,0.00000,falling,new,flat,accelerating,-47.80968,-192.27430,-5.77345,-5.77345,later
2026-06-10 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,70.89284,-159.07305,-30.40921,-30.40921,later
2026-06-10 15:00:00,GBPAUD,0.19950,rising,new,against,,66.23272,-137.21672,-16.93604,-16.93604,later
2026-06-10 15:00:00,EURAUD,0.00000,falling,new,against,,33.76474,-24.61982,-23.28239,-23.28239,later
2026-06-10 15:00:00,USDCHF,0.19950,falling,extended,flat,accelerating,68.17730,-150.53299,-19.03724,-19.03724,later
2026-06-10 15:00:00,NZDUSD,0.00000,rising,extended,flat,accelerating,-9.62398,-241.22271,-33.49595,-33.49595,later
2026-06-10 15:00:00,AUDCAD,0.00000,falling,new,against,,142.24457,25.83743,-19.01967,-19.01967,later
2026-06-10 15:00:00,AUDJPY,0.00000,falling,new,against,,55.54156,-22.74808,-26.13944,-26.13944,later
2026-06-17 15:00:00,USDCAD,0.19950,falling,extended,flat,accelerating,-146.87835,-12.71411,-62.04296,-28.68730,later
2026-06-17 15:00:00,EURCAD,0.19950,falling,extended,flat,,65.05437,122.59464,23.18245,23.18245,later
2026-06-17 15:00:00,GBPCAD,0.00000,falling,extended,flat,,30.93796,-88.05122,21.25859,21.25859,later
2026-06-17 15:00:00,CADCHF,0.00000,falling,extended,flat,,96.82578,157.17399,33.16911,33.16911,later
2026-06-17 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,-252.85716,-103.49160,-89.52248,-41.43773,later
2026-06-17 15:00:00,CADJPY,0.00000,falling,extended,flat,,-52.93433,104.21229,-30.20579,-30.20579,later
2026-06-17 15:00:00,NZDCAD,0.00000,rising,extended,flat,,151.34263,-51.34517,31.25402,31.25402,later
2026-06-24 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,56.97115,308.06821,-1.94875,-1.94875,later
2026-06-24 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,11.81438,152.43737,-2.46581,-2.46581,later
2026-06-24 15:00:00,USDCHF,0.00000,falling,new,flat,accelerating,50.64083,-9.22464,-1.53815,-1.53815,later
2026-06-24 15:00:00,NZDJPY,0.19950,rising,new,supports,,97.38152,389.49401,0.00000,0.00000,later
2026-06-24 15:00:00,USDCAD,0.00000,rising,extended,flat,accelerating,22.53524,107.96793,3.86285,3.86285,later
2026-06-24 15:00:00,EURUSD,0.00000,falling,new,against,accelerating,31.32137,57.46461,4.45003,4.45003,later
2026-06-24 15:00:00,GBPNZD,0.00000,rising,new,flat,,-33.03969,144.28744,-3.15286,-3.15286,later
2026-07-01 15:00:00,NZDUSD,0.19950,falling,new,flat,accelerating,10.47558,159.72101,-9.24801,-9.24801,later
2026-07-01 15:00:00,AUDUSD,0.19950,falling,new,against,accelerating,11.07688,39.04024,-12.96641,-12.96641,later
2026-07-01 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,11.65668,83.62246,-6.01852,-6.01852,later
2026-07-01 15:00:00,USDCHF,0.00000,falling,new,flat,accelerating,-24.51973,-140.06769,-9.77046,-9.77046,later
2026-07-01 15:00:00,GBPNZD,0.19950,falling,new,flat,,-51.34449,153.15950,-9.29912,-9.29912,later
2026-07-01 15:00:00,GBPAUD,0.00000,falling,new,against,,-51.22938,32.38684,-13.41204,-13.41204,later
2026-07-01 15:00:00,NZDJPY,0.00000,falling,new,supports,,24.31964,248.46032,-1.46421,-1.46421,later
2026-07-08 15:00:00,NZDUSD,0.19950,falling,extended,flat,accelerating,269.35405,337.12661,42.23233,42.23233,later
2026-07-08 15:00:00,GBPNZD,0.19950,falling,new,flat,,168.29684,261.14632,10.71898,10.71898,later
2026-07-08 15:00:00,USDCAD,0.19950,rising,extended,flat,accelerating,99.97232,120.56518,17.44235,17.44235,later
2026-07-08 15:00:00,GBPCAD,0.00000,falling,extended,flat,,-0.79123,44.64747,-13.92618,-13.92618,later
2026-07-08 15:00:00,AUDUSD,0.00000,falling,extended,against,accelerating,126.47429,200.36415,39.94153,39.94153,later
2026-07-08 15:00:00,USDCHF,0.00000,falling,extended,flat,accelerating,47.48811,34.35686,33.37261,33.37261,later
2026-07-08 15:00:00,USDJPY,0.00000,falling,extended,against,accelerating,33.25096,312.79329,11.83366,11.83366,later
2026-07-15 15:00:00,GBPCHF,0.19950,rising,extended,flat,,5.92636,-72.71328,-9.96620,-26.77554,later
2026-07-15 15:00:00,NZDCHF,0.19950,falling,new,supports,,-54.21158,-108.97104,2.01722,2.01722,later
2026-07-15 15:00:00,EURGBP,0.19950,rising,extended,against,,70.20998,80.51763,-3.83560,-3.83560,later
2026-07-15 15:00:00,USDCHF,0.00000,falling,extended,flat,accelerating,-82.83384,-62.09723,19.33792,19.33792,later
2026-07-15 15:00:00,GBPJPY,0.00000,falling,new,against,,30.43843,170.01063,-34.96240,-29.45525,later
2026-07-15 15:00:00,EURNZD,0.00000,falling,extended,flat,,9.97575,44.08845,5.76891,5.76891,later
2026-07-15 15:00:00,GBPAUD,0.00000,rising,new,against,,92.04820,91.05391,-16.33398,-29.29746,later
2026-07-22 15:00:00,NZDJPY,0.19950,falling,new,flat,,43.65217,104.99132,8.63767,8.63767,later
2026-07-22 15:00:00,NZDCHF,0.19950,falling,new,supports,,10.88226,-14.45613,0.52798,0.52798,later
2026-07-22 15:00:00,NZDUSD,0.00000,falling,new,supports,accelerating,91.37606,-182.47781,10.47885,10.47885,later
2026-07-22 15:00:00,GBPJPY,0.19950,falling,new,against,,19.68550,116.98224,-2.40669,-2.40669,later
2026-07-22 15:00:00,EURNZD,0.00000,falling,new,flat,,64.25888,34.06187,9.51176,9.51176,later
2026-07-22 15:00:00,AUDJPY,0.00000,falling,new,flat,,53.75318,115.68054,2.93448,2.93448,later
2026-07-22 15:00:00,NZDCAD,0.00000,falling,new,supports,,89.43288,6.22213,12.74530,12.74530,later
2026-07-29 15:00:00,NZDCHF,0.19950,falling,new,supports,,-37.98354,-109.86176,18.28791,-27.37901,later
2026-07-29 15:00:00,NZDJPY,0.19950,falling,new,flat,,197.61367,-10.41570,-18.14440,-56.39048,later
2026-07-29 15:00:00,CADCHF,0.19950,falling,new,flat,,101.10297,27.44100,35.13474,35.13474,later
2026-07-29 15:00:00,AUDCHF,0.00000,falling,new,supports,,-22.67814,-160.01598,29.83183,29.83183,later
2026-07-29 15:00:00,EURNZD,0.00000,falling,new,flat,,-45.45705,-56.40775,16.41861,-28.68190,later
2026-07-29 15:00:00,CADJPY,0.00000,falling,new,against,,337.07692,127.48670,-0.17194,-0.17194,later
2026-07-29 15:00:00,NZDUSD,0.00000,falling,new,supports,accelerating,-187.88119,-288.43389,-41.78007,-89.62779,later
2026-08-05 15:00:00,NZDUSD,0.19950,falling,new,supports,accelerating,21.20422,53.65099,-14.63157,-14.63157,later
2026-08-05 15:00:00,USDJPY,0.19950,rising,new,supports,accelerating,99.02477,71.63710,3.74218,3.74218,later
2026-08-05 15:00:00,NZDCHF,0.19950,falling,new,supports,,-27.65817,-11.15660,-5.16018,-5.16018,later
2026-08-05 15:00:00,CHFJPY,0.00000,rising,new,supports,,50.03230,6.29975,10.06740,10.06740,later
2026-08-05 15:00:00,GBPNZD,0.00000,falling,new,supports,,56.66404,83.00354,-13.44761,-13.44761,later
2026-08-05 15:00:00,GBPJPY,0.00000,rising,new,supports,,134.47803,100.97521,5.32405,5.32405,later
2026-08-05 15:00:00,NZDCAD,0.00000,falling,new,supports,,91.92608,174.32622,-7.94903,-7.94903,later
2026-08-12 15:00:00,CHFJPY,0.19950,rising,extended,supports,,98.61317,-347.17795,-8.46233,-8.46233,later
2026-08-12 15:00:00,USDJPY,0.19950,rising,new,supports,accelerating,-48.82181,-363.85089,16.35988,16.35988,later
2026-08-12 15:00:00,GBPJPY,0.00000,rising,new,supports,,22.58996,-336.27001,3.48646,3.48646,later
2026-08-12 15:00:00,AUDCHF,0.19950,rising,new,flat,,73.37188,-190.90116,-16.46786,-16.46786,later
2026-08-12 15:00:00,EURCHF,0.00000,falling,extended,supports,,39.84676,-58.96990,-10.08866,-10.08866,later
2026-08-12 15:00:00,CADCHF,0.00000,rising,extended,flat,,76.08658,-65.63565,-10.28930,-10.28930,later
2026-08-12 15:00:00,NZDJPY,0.00000,rising,new,flat,,58.45145,-405.73749,1.01720,1.01720,later
2026-08-19 15:00:00,USDJPY,0.19950,rising,new,supports,accelerating,57.39059,-214.93995,-19.21675,-19.21675,later
2026-08-19 15:00:00,EURUSD,0.19950,rising,new,supports,accelerating,11.58083,108.87288,-11.40266,-11.40266,later
2026-08-19 15:00:00,USDCAD,0.00000,falling,new,flat,accelerating,40.03782,81.85368,-7.59675,-7.59675,later
2026-08-19 15:00:00,NZDUSD,0.00000,falling,new,supports,accelerating,-14.58003,291.55237,-10.28937,-10.28937,later
2026-08-19 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,-64.73149,-13.82122,-3.36993,-3.36993,later
2026-08-19 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,9.77927,119.58615,-0.77167,-0.77167,later
2026-08-19 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,69.64372,237.63213,-31.81787,-31.81787,later
2026-08-26 15:00:00,AUDUSD,0.19950,falling,new,flat,accelerating,-1.04625,,-7.46368,-7.46368,later
2026-08-26 15:00:00,USDJPY,0.19950,rising,new,supports,accelerating,-35.95645,,-1.25496,-1.25496,later
2026-08-26 15:00:00,NZDUSD,0.00000,falling,new,supports,accelerating,154.20369,,-10.94811,-10.94811,later
2026-08-26 15:00:00,EURUSD,0.00000,rising,new,supports,accelerating,50.20974,,-2.53209,-2.53209,later
2026-08-26 15:00:00,GBPUSD,0.00000,falling,new,flat,accelerating,67.79812,,-0.25748,-0.25748,later
2026-08-26 15:00:00,AUDCAD,0.19950,falling,new,flat,,17.50829,,-7.54008,-7.54008,later
2026-08-26 15:00:00,USDCHF,0.00000,rising,new,flat,accelerating,93.72974,,-0.68284,-0.68284,later
2026-09-02 15:00:00,AUDJPY,0.19950,falling,new,against,,268.29591,,-0.92240,-0.92240,later
2026-09-02 15:00:00,AUDCHF,0.19950,rising,extended,flat,,-35.19578,,-0.00000,-0.00000,later
2026-09-02 15:00:00,AUDNZD,0.00000,rising,new,against,,-76.97329,,7.58431,7.58431,later
2026-09-02 15:00:00,CADJPY,0.19950,falling,new,against,,303.97477,,-7.50138,-7.50138,later
2026-09-02 15:00:00,CADCHF,0.00000,rising,extended,flat,,0.68144,,-6.47348,-6.47348,later
2026-09-02 15:00:00,NZDCAD,0.00000,falling,new,against,,-41.58010,,-1.04969,-1.04969,later
2026-09-02 15:00:00,AUDUSD,0.00000,falling,new,flat,accelerating,-67.91139,,-2.30164,-2.30164,later
2026-09-09 15:00:00,NZDJPY,0.19950,rising,extended,against,,-42.63065,,-1.28233,-1.28233,later
2026-09-09 15:00:00,USDJPY,0.19950,rising,extended,supports,accelerating,100.08913,,6.48033,6.48033,later
2026-09-09 15:00:00,GBPJPY,0.00000,rising,extended,supports,,24.56063,,5.48065,5.48065,later
2026-09-09 15:00:00,CHFJPY,0.00000,rising,extended,supports,,-7.04845,,7.12514,7.12514,later
2026-09-09 15:00:00,EURJPY,0.00000,rising,extended,flat,,22.79992,,9.83056,9.83056,later
2026-09-09 15:00:00,CADJPY,0.00000,rising,extended,supports,,7.37052,,4.49588,4.49588,later
2026-09-09 15:00:00,AUDNZD,0.19950,rising,new,against,,-23.23933,,-3.96540,-3.96540,later
```

</details>

### Matched risk tests

<details>
<summary>265 rows · matched.csv</summary>

```csv
date,week,hour,protect,target_capped
2021-04-07 15:00:00,54.57769,-9.16144,-9.16144,-9.16144
2021-04-14 15:00:00,9.09384,-4.73305,-4.73305,-4.73305
2021-04-21 15:00:00,-5.56175,-0.20812,-0.20812,-0.20812
2021-04-28 15:00:00,16.37348,-18.06847,-15.72916,-15.72916
2021-05-19 15:00:00,15.51443,-4.28254,-4.28254,-4.28254
2021-05-26 15:00:00,-25.33782,0.42833,0.42833,0.42833
2021-06-02 15:00:00,12.41708,3.03191,3.03191,3.03191
2021-06-16 15:00:00,15.59600,-6.40283,-3.84274,-3.84274
2021-06-23 15:00:00,-40.49356,-12.28485,-12.28485,-12.28485
2021-06-30 15:00:00,7.73745,6.45217,6.45217,6.45217
2021-07-07 15:00:00,-20.90936,5.43683,5.43683,5.43683
2021-07-14 15:00:00,-61.36019,6.13535,6.13535,6.13535
2021-07-21 15:00:00,-14.70650,-1.05870,-1.05870,-1.05870
2021-07-28 15:00:00,-26.84599,-0.26315,-0.26315,-0.26315
2021-08-04 15:00:00,88.76244,1.67777,1.67777,1.67777
2021-08-11 15:00:00,6.94496,1.95092,1.95092,1.95092
2021-08-18 15:00:00,46.48491,-5.90359,-5.90359,-5.90359
2021-08-25 15:00:00,5.04739,0.31442,0.31442,0.31442
2021-09-01 15:00:00,-34.93958,-5.57577,-5.57577,-5.57577
2021-09-08 15:00:00,17.34036,-2.80544,-2.80544,-2.80544
2021-09-15 15:00:00,22.56067,0.14674,0.14674,0.14674
2021-09-22 15:00:00,101.28783,-1.37435,-1.37435,-1.37435
2021-10-06 15:00:00,-23.92026,-3.30827,-3.30827,-3.30827
2021-10-13 15:00:00,-92.06758,5.39244,5.39244,5.39244
2021-10-20 15:00:00,11.17830,-4.26708,-4.26708,-4.26708
2021-10-27 15:00:00,41.32999,-5.48949,-5.48949,-5.48949
2021-11-03 15:00:00,52.00120,-23.10085,-23.10085,-23.10085
2021-11-10 15:00:00,61.73387,-1.31588,-1.31588,-1.31588
2021-11-17 15:00:00,-51.70216,-15.41270,-13.85659,-13.85659
2021-11-24 15:00:00,-74.97722,-0.70379,-0.70379,-0.70379
2021-12-01 15:00:00,9.53731,-38.11534,-19.18452,-19.18452
2021-12-08 15:00:00,-56.68538,5.83006,5.83006,5.83006
2021-12-15 15:00:00,58.98737,24.86446,24.86446,24.54213
2021-12-22 15:00:00,1.23050,-2.18966,-2.18966,-2.18966
2021-12-29 15:00:00,-31.88900,2.93064,2.93064,2.93064
2022-01-05 15:00:00,26.17221,-7.70419,-9.06969,-9.06969
2022-01-12 15:00:00,34.72524,6.34102,6.34102,6.34102
2022-01-19 15:00:00,52.12964,-5.63021,-5.63021,-5.63021
2022-01-26 15:00:00,-21.90412,-11.98951,-11.98951,-11.98951
2022-02-02 15:00:00,86.93367,3.61319,3.61319,3.61319
2022-02-09 15:00:00,-0.26924,0.00050,0.00050,0.00050
2022-02-16 15:00:00,80.49468,12.21758,12.21758,12.21758
2022-02-23 15:00:00,13.07600,2.02526,2.02526,2.02526
2022-03-02 15:00:00,-106.85445,-5.74556,-5.74556,-5.74556
2022-03-23 15:00:00,-9.30819,-6.29042,-8.74963,-8.74963
2022-03-30 15:00:00,-74.80439,0.65421,0.65421,0.65421
2022-04-06 15:00:00,-13.32970,10.41456,10.41456,10.41456
2022-04-20 15:00:00,30.55244,0.94257,0.94257,0.94257
2022-04-27 15:00:00,-58.82419,3.56168,3.56168,3.56168
2022-05-04 15:00:00,-92.40891,78.72446,51.00467,28.72800
2022-05-11 15:00:00,-20.27752,-31.18897,-22.81799,-22.81799
2022-05-18 15:00:00,82.79686,-30.66156,-22.10379,-22.10379
2022-05-25 15:00:00,38.87809,8.07171,8.07171,8.07171
2022-06-01 15:00:00,47.54880,-3.89159,-3.89159,-3.89159
2022-06-08 15:00:00,204.33505,8.78139,8.78139,8.78139
2022-06-15 15:00:00,-48.19905,30.24335,19.55486,17.03923
2022-07-06 15:00:00,34.79390,5.13551,5.13551,5.13551
2022-07-13 15:00:00,58.10463,-14.21338,-14.21338,-14.21338
2022-07-20 15:00:00,-35.72296,-17.22260,-20.81555,-20.81555
2022-08-03 15:00:00,-41.56465,-5.56781,-5.56781,-5.56781
2022-08-10 15:00:00,130.99146,14.28897,14.28897,14.28897
2022-08-17 15:00:00,-13.86013,-6.44891,-6.44891,-6.44891
2022-08-24 15:00:00,15.74946,4.39238,4.39238,4.39238
2022-08-31 15:00:00,-116.35147,-10.86546,-10.86546,-10.86546
2022-09-07 15:00:00,53.43215,19.48563,19.48563,18.72856
2022-09-14 15:00:00,-70.37766,-8.32590,-8.32590,-8.32590
2022-09-21 15:00:00,-82.43683,-11.60950,-11.60950,-11.60950
2022-09-28 15:00:00,176.04041,26.36365,30.44266,25.80247
2022-10-05 15:00:00,-101.68783,31.99747,34.32748,28.40825
2022-10-12 15:00:00,59.09972,0.52309,0.52309,0.52309
2022-10-19 15:00:00,109.56612,-1.66530,-1.66530,-1.66530
2022-10-26 15:00:00,46.58983,-3.79545,-3.79545,-3.79545
2022-11-02 15:00:00,48.93134,10.60541,10.60541,10.60541
2022-11-09 15:00:00,-156.85126,7.06224,7.06224,7.06224
2022-11-16 15:00:00,-54.97065,-0.33509,-0.33509,-0.33509
2022-11-23 15:00:00,-15.31644,-9.05885,-9.05885,-9.05885
2022-11-30 15:00:00,-152.78430,-62.75927,-36.40217,-36.40217
2022-12-07 15:00:00,-69.97187,-5.94997,-5.34887,-5.34887
2022-12-14 15:00:00,128.04749,6.66350,1.24313,1.24313
2022-12-21 15:00:00,71.98012,5.44291,5.44291,5.44291
2022-12-28 15:00:00,-46.48116,2.27448,2.27448,2.27448
2023-01-04 15:00:00,43.34400,22.55994,22.71677,21.12415
2023-01-11 15:00:00,-19.46179,7.17245,7.17245,7.17245
2023-01-18 15:00:00,-49.83167,42.90931,35.26692,28.72800
2023-01-25 15:00:00,7.42150,-11.17246,-9.81942,-9.81942
2023-02-01 15:00:00,97.45514,-28.34733,-28.34733,-28.34733
2023-02-08 15:00:00,23.01969,-5.63064,-5.63064,-5.63064
2023-02-15 15:00:00,-2.71006,3.78534,3.78534,3.78534
2023-02-22 15:00:00,-40.99889,-13.83078,-13.83078,-13.83078
2023-03-01 15:00:00,-47.89777,-3.92185,-3.92185,-3.92185
2023-03-08 15:00:00,63.94643,-16.35604,-16.47881,-16.47881
2023-03-15 15:00:00,17.40559,16.60231,4.58354,-2.74738
2023-03-22 15:00:00,11.32466,-58.02995,-34.64877,-34.64877
2023-03-29 15:00:00,-13.81394,1.71094,1.71094,1.71094
2023-04-05 15:00:00,18.56092,2.35792,2.35792,2.35792
2023-04-12 15:00:00,-30.27780,-2.60033,-2.60033,-2.60033
2023-04-19 15:00:00,-7.92859,-4.85327,-4.85327,-4.85327
2023-04-26 15:00:00,70.18200,-11.16128,-14.12766,-14.12766
2023-05-03 15:00:00,93.23144,-4.30968,-10.35633,-10.35633
2023-05-10 15:00:00,-24.91374,-0.83141,-0.83141,-0.83141
2023-05-17 15:00:00,47.72877,-8.85261,-11.13991,-11.13991
2023-05-24 15:00:00,-39.27844,-6.08968,-6.08968,-6.08968
2023-05-31 15:00:00,-23.09676,18.98374,18.98374,18.98374
2023-06-07 15:00:00,104.31845,-10.35277,-10.35277,-10.35277
2023-06-14 15:00:00,-70.82042,3.05546,3.05546,3.05546
2023-06-21 15:00:00,45.34349,-5.39073,-6.50882,-6.50882
2023-06-28 15:00:00,-0.03066,-8.48621,-8.48621,-8.48621
2023-07-05 15:00:00,100.80783,-2.20515,-2.20515,-2.20515
2023-07-12 15:00:00,-61.78852,-0.66209,-0.66209,-0.66209
2023-07-19 15:00:00,27.69490,-1.34182,-1.34182,-1.34182
2023-07-26 15:00:00,91.77356,-13.03221,-16.45957,-16.45957
2023-08-02 15:00:00,-22.04157,0.62686,0.62686,0.62686
2023-08-09 15:00:00,-82.74813,6.09601,6.09601,6.09601
2023-08-16 15:00:00,30.41955,-10.87804,-10.87804,-10.87804
2023-08-23 15:00:00,14.22763,-0.35287,-0.35287,-0.35287
2023-08-30 15:00:00,22.01817,-9.77058,-9.77058,-9.77058
2023-09-06 15:00:00,16.10765,-2.56512,-2.56512,-2.56512
2023-09-13 15:00:00,-53.34499,1.09811,1.09811,1.09811
2023-09-20 15:00:00,-41.65350,6.91253,6.91253,6.91253
2023-09-27 15:00:00,81.60837,-2.40834,-2.40834,-2.40834
2023-10-04 15:00:00,9.54690,1.87355,1.87355,1.87355
2023-10-11 15:00:00,72.96386,-0.56002,-0.56002,-0.56002
2023-10-18 15:00:00,-21.08812,-0.92276,-0.92276,-0.92276
2023-10-25 15:00:00,45.01350,-4.76405,-4.76405,-4.76405
2023-11-01 15:00:00,-34.74059,-12.02615,-9.23287,-9.23287
2023-11-08 15:00:00,6.45861,-5.70751,-5.70751,-5.70751
2023-11-15 15:00:00,38.29920,-3.20532,-3.20532,-3.20532
2023-11-22 15:00:00,-101.46862,-6.14484,-6.14484,-6.14484
2023-11-29 15:00:00,17.66561,-2.64523,-2.64523,-2.64523
2023-12-06 15:00:00,27.17836,6.57971,6.57971,6.57971
2023-12-13 15:00:00,-8.67558,-39.20034,-39.20034,-39.20034
2023-12-20 15:00:00,-29.19827,10.00687,10.00687,10.00687
2023-12-27 15:00:00,53.14641,-6.90182,-6.90182,-6.90182
2024-01-03 15:00:00,68.62803,-9.91118,-9.91118,-9.91118
2024-01-10 15:00:00,50.22295,-3.79747,-3.79747,-3.79747
2024-01-17 15:00:00,49.02068,5.67263,5.67263,5.67263
2024-01-24 15:00:00,15.50537,-16.02808,-16.02808,-16.02808
2024-01-31 15:00:00,-42.22714,-4.69494,-4.69494,-4.69494
2024-02-07 15:00:00,-47.92034,-14.10817,-14.63450,-14.63450
2024-02-14 15:00:00,22.56904,1.38425,1.38425,1.38425
2024-02-21 15:00:00,38.37361,-1.27568,-1.27568,-1.27568
2024-02-28 15:00:00,-2.92543,4.54410,4.54410,4.54410
2024-03-06 15:00:00,15.56954,0.49011,0.49011,0.49011
2024-03-13 15:00:00,58.13319,-1.35134,-1.35134,-1.35134
2024-03-20 15:00:00,-23.96904,6.49099,6.49099,6.49099
2024-03-27 15:00:00,-14.17158,-2.33159,-2.33159,-2.33159
2024-04-03 15:00:00,2.32163,7.18065,7.18065,7.18065
2024-04-10 15:00:00,7.25992,-5.70706,-5.70706,-5.70706
2024-04-17 15:00:00,1.83006,8.37890,8.37890,8.37890
2024-04-24 15:00:00,-60.81786,-5.54650,-4.93136,-4.93136
2024-05-01 15:00:00,28.76865,1.13024,-4.32567,-4.32567
2024-05-08 15:00:00,-29.17111,-3.55897,-3.55897,-3.55897
2024-05-15 15:00:00,-17.04024,-17.45589,-18.03889,-18.03889
2024-05-22 15:00:00,-32.73179,3.87410,3.87410,3.87410
2024-05-29 15:00:00,-34.12985,-0.81107,-0.81107,-0.81107
2024-06-05 15:00:00,-25.34405,-7.62303,-7.62303,-7.62303
2024-06-12 15:00:00,3.90499,7.07079,7.07079,7.07079
2024-06-19 15:00:00,13.02540,-0.39596,-0.39596,-0.39596
2024-06-26 15:00:00,-5.46955,-5.81854,-5.81854,-5.81854
2024-07-03 15:00:00,-36.35234,-0.48734,-0.48734,-0.48734
2024-07-10 15:00:00,147.07731,-0.35198,-0.35198,-0.35198
2024-07-17 15:00:00,-42.74723,4.15603,4.15603,4.15603
2024-07-24 15:00:00,-69.18116,0.68506,0.68506,0.68506
2024-07-31 15:00:00,-64.76188,-17.16705,-17.16705,-17.16705
2024-08-07 15:00:00,21.62527,-50.88648,-23.31514,-23.31514
2024-08-14 15:00:00,40.12791,1.43670,1.43670,1.43670
2024-08-21 15:00:00,-23.86273,-3.32375,-7.02869,-7.02869
2024-08-28 15:00:00,27.84037,0.06683,0.06683,0.06683
2024-09-04 15:00:00,47.32425,-2.52308,-2.52308,-2.52308
2024-09-11 15:00:00,23.75961,18.48623,18.48623,18.30545
2024-09-18 15:00:00,72.98567,11.68537,-17.51421,-17.51421
2024-09-25 15:00:00,-0.96848,3.97471,3.97471,3.97471
2024-10-02 15:00:00,64.94616,-3.92916,-3.92916,-3.92916
2024-10-16 15:00:00,-73.20885,-4.04284,-4.04284,-4.04284
2024-10-23 15:00:00,-16.71708,4.45389,4.45389,4.45389
2024-10-30 15:00:00,-20.81776,-6.72214,-6.72214,-6.72214
2024-11-13 15:00:00,-22.79789,-15.65303,-18.06660,-18.06660
2024-11-20 15:00:00,27.96857,-6.33318,-6.33318,-6.33318
2024-11-27 15:00:00,-30.66538,-6.95949,-10.67231,-10.67231
2024-12-04 15:00:00,2.96819,-1.81827,-1.81827,-1.81827
2024-12-11 15:00:00,-12.71850,5.78487,5.78487,5.78487
2025-01-08 15:00:00,31.41875,-0.92277,-0.92277,-0.92277
2025-01-15 15:00:00,35.02854,-13.02733,-17.46169,-17.46169
2025-02-05 15:00:00,57.96255,5.39410,5.39410,5.39410
2025-02-12 15:00:00,-34.81376,1.05304,1.05304,1.05304
2025-02-19 15:00:00,-53.52103,2.72919,2.72919,2.72919
2025-02-26 15:00:00,-50.21966,-14.87269,-12.78881,-12.78881
2025-03-05 15:00:00,-68.00106,4.60571,4.60571,4.60571
2025-03-12 15:00:00,35.13543,17.12294,19.90087,17.95236
2025-03-19 15:00:00,59.41501,-6.20966,-6.20966,-6.20966
2025-03-26 15:00:00,-28.14588,12.33482,12.33482,12.33482
2025-04-02 15:00:00,3.92964,2.08060,2.08060,2.08060
2025-04-09 15:00:00,207.97122,237.31781,210.81492,28.72800
2025-04-16 15:00:00,58.04440,-16.20250,-14.47127,-14.47127
2025-04-23 15:00:00,-14.79319,17.91443,18.52281,17.37909
2025-04-30 15:00:00,23.79519,17.20635,17.20635,17.20635
2025-05-07 15:00:00,-14.57987,22.56484,22.56484,22.35701
2025-05-14 15:00:00,74.55897,-3.39019,-3.39019,-3.39019
2025-05-21 15:00:00,-32.30334,8.82266,8.82266,8.28698
2025-05-28 15:00:00,24.97657,-0.57763,-0.57763,-0.57763
2025-06-04 15:00:00,-20.05833,7.40747,7.40747,7.40747
2025-06-11 15:00:00,-17.57804,-2.83032,-2.83032,-2.83032
2025-06-18 15:00:00,-55.55144,6.38804,6.38804,6.38804
2025-06-25 15:00:00,-42.26958,-7.25761,-7.70400,-7.70400
2025-07-02 15:00:00,-45.54562,-3.84172,-3.84172,-3.84172
2025-07-09 15:00:00,-18.87936,0.77055,0.77055,0.77055
2025-07-30 15:00:00,45.90975,-13.08383,-13.05008,-13.05008
2025-08-06 15:00:00,67.61754,-4.90220,-4.90220,-4.90220
2025-08-13 15:00:00,14.43338,1.37132,1.37132,1.37132
2025-08-20 15:00:00,44.68874,5.67801,5.67801,5.67801
2025-08-27 15:00:00,21.36615,0.39911,0.39911,0.39911
2025-09-03 15:00:00,-3.92257,-0.51849,-0.51849,-0.51849
2025-09-10 15:00:00,-24.09591,-2.37796,-2.37796,-2.37796
2025-09-17 15:00:00,68.75103,-2.04786,-2.04786,-2.04786
2025-09-24 15:00:00,25.27317,-3.64868,-3.64868,-3.64868
2025-10-01 15:00:00,74.95758,-2.25824,-2.25824,-2.25824
2025-10-08 15:00:00,7.27783,1.16219,1.16219,1.16219
2025-10-15 15:00:00,7.42598,-4.10610,-4.10610,-4.10610
2025-10-22 15:00:00,29.34690,-8.55378,-11.02402,-11.02402
2025-10-29 15:00:00,9.52916,-4.88904,-14.20949,-14.20949
2025-11-05 15:00:00,33.86547,-0.30968,-0.30968,-0.30968
2025-11-12 15:00:00,-2.62546,-3.15509,-3.15509,-3.15509
2025-11-19 15:00:00,16.64659,-18.88458,-18.88458,-18.88458
2025-11-26 15:00:00,39.27971,-1.46041,-1.46041,-1.46041
2025-12-03 15:00:00,-36.01040,-9.57083,-9.57083,-9.57083
2025-12-10 15:00:00,31.86107,-15.12844,-15.12844,-15.12844
2025-12-17 15:00:00,-72.21406,3.37681,3.37681,3.37681
2025-12-24 15:00:00,17.99682,2.97463,2.97463,2.97463
2025-12-31 15:00:00,13.52898,1.07513,1.07513,1.07513
2026-01-07 15:00:00,10.56530,0.16136,0.16136,0.16136
2026-01-14 15:00:00,-39.25135,-4.12958,-4.12958,-4.12958
2026-01-21 15:00:00,-39.07334,-4.83810,-4.83810,-4.83810
2026-01-28 15:00:00,-7.49819,-12.37211,-12.37211,-12.37211
2026-02-04 15:00:00,2.79223,-6.21909,-6.21909,-6.21909
2026-02-11 15:00:00,21.03023,-19.38124,-17.88882,-17.88882
2026-02-18 15:00:00,-18.48496,14.88079,14.88079,14.88079
2026-02-25 15:00:00,-24.13422,-8.00108,-8.00108,-8.00108
2026-03-04 15:00:00,-42.92255,-1.27680,-1.27680,-1.27680
2026-03-11 15:00:00,27.82008,-9.26699,-9.26699,-9.26699
2026-03-18 15:00:00,81.17532,5.77121,5.77121,5.77121
2026-03-25 15:00:00,-24.75099,-2.51051,-2.51051,-2.51051
2026-04-01 15:00:00,35.29531,-10.37775,-12.19316,-12.19316
2026-04-08 15:00:00,29.25367,8.91594,8.91594,8.91594
2026-04-15 15:00:00,60.36731,0.75504,0.75504,0.75504
2026-04-22 15:00:00,23.22972,0.81720,0.81720,0.81720
2026-04-29 15:00:00,28.63027,3.03634,3.03634,3.03634
2026-05-06 15:00:00,-17.43554,-4.46843,-4.46843,-4.46843
2026-05-13 15:00:00,30.23220,4.23571,4.23571,4.23571
2026-05-20 15:00:00,26.53513,3.17264,3.17264,3.17264
2026-05-27 15:00:00,2.01863,-6.37495,-6.37495,-6.37495
2026-06-03 15:00:00,-12.48564,-2.85330,-2.85330,-2.85330
2026-06-10 15:00:00,39.76092,-14.44031,-14.44031,-14.44031
2026-06-17 15:00:00,-67.96589,-26.80941,-10.56204,-10.56204
2026-06-24 15:00:00,31.95333,-2.07770,-2.07770,-2.07770
2026-07-01 15:00:00,-7.14051,-7.48395,-7.48395,-7.48395
2026-07-08 15:00:00,106.05883,12.84654,12.84654,12.84654
2026-07-15 15:00:00,3.17699,-3.54802,-6.90149,-6.90149
2026-07-22 15:00:00,13.60988,0.15141,0.15141,0.15141
2026-07-29 15:00:00,50.81925,5.84101,-10.89963,-10.89963
2026-08-05 15:00:00,17.27088,-4.39889,-4.39889,-4.39889
2026-08-12 15:00:00,23.37407,-2.90678,-2.90678,-2.90678
2026-08-19 15:00:00,12.96180,-6.90657,-6.90657,-6.90657
2026-08-26 15:00:00,-5.08614,-4.44061,-4.44061,-4.44061
2026-09-02 15:00:00,105.94944,-2.87755,-2.87755,-2.87755
2026-09-09 15:00:00,5.62972,-0.95109,-0.95109,-0.95109
```

</details>

### Earlier risk tests

<details>
<summary>35 rows · earlier.csv</summary>

```csv
date,week,hour,target_capped
2020-04-29 15:00:00,65.64649,-2.63692,-2.63692
2020-05-06 15:00:00,4.10572,6.45023,6.45023
2020-05-13 15:00:00,-38.93629,4.33564,4.33564
2020-05-20 15:00:00,-2.10820,-8.76196,-9.63720
2020-05-27 15:00:00,-80.61290,-4.22601,-4.22601
2020-06-03 15:00:00,0.00084,15.97571,15.97571
2020-06-10 15:00:00,74.95047,4.11084,-32.36108
2020-06-17 15:00:00,45.60690,13.16304,13.16304
2020-06-24 15:00:00,-53.65521,1.60639,1.60639
2020-07-01 15:00:00,9.50035,4.03728,4.03728
2020-07-08 15:00:00,29.15700,9.72114,9.72114
2020-07-15 15:00:00,-87.62559,7.40123,7.40123
2020-07-22 15:00:00,78.37830,-2.67996,-2.67996
2020-07-29 15:00:00,-76.62490,-1.19700,-1.19700
2020-08-05 15:00:00,24.51509,10.52502,10.52502
2020-08-12 15:00:00,22.07917,7.31549,7.31549
2020-08-19 15:00:00,9.71868,6.16683,2.86089
2020-08-26 15:00:00,-7.07487,3.48106,3.48106
2020-09-02 15:00:00,53.77419,-8.15564,-11.41356
2020-09-09 15:00:00,-55.63573,-7.52384,-7.52384
2020-09-16 15:00:00,79.28305,9.57026,9.57026
2020-09-23 15:00:00,73.27847,-10.78141,-11.34459
2020-09-30 15:00:00,4.96783,-9.34254,-10.02125
2020-10-07 15:00:00,3.76331,-7.19781,-7.19781
2020-10-14 15:00:00,-68.93418,-10.34529,-10.34529
2020-10-21 15:00:00,34.66299,-0.73314,-0.73314
2020-10-28 15:00:00,65.09090,-6.03625,-6.03625
2020-11-04 15:00:00,3.84398,-3.65737,-3.65737
2020-11-11 15:00:00,21.63598,-1.60692,-1.60692
2020-11-18 15:00:00,-40.75254,-5.98543,-5.98543
2020-11-25 15:00:00,-42.00203,-13.85532,-13.85532
2020-12-02 15:00:00,9.25200,-9.22809,-9.22809
2020-12-09 15:00:00,-28.04568,-0.93195,-0.93195
2020-12-16 15:00:00,-0.49157,3.46216,3.46216
2020-12-23 15:00:00,-68.45719,1.96441,1.96441
```

</details>

### Monthly portfolio comparisons

<details>
<summary>122 rows · monthly.csv</summary>

```csv
date,end,vix,slope,change,usd,value,value_carry,value_net,value_stress,value_ties,rates,rates_carry,rates_net,rates_stress,rates_ties,trend,trend_carry,trend_net,trend_stress,trend_ties,position,position_carry,position_net,position_stress,position_ties,blend,blend_carry,blend_net,blend_stress,blend_ties,plusCOT,plusCOT_carry,plusCOT_net,plusCOT_stress,plusCOT_ties,split_net,split_stress,rates_reverse_tie_net,blend_reverse_tie_net
2016-10-03,2016-11-01,13.29000,0.48000,0.19000,17.31474,-53.30450,4.31931,-54.93739,-61.48810,0,63.21270,7.68758,64.94808,58.39737,0,73.11795,6.18177,73.34751,66.79681,0,46.58476,0.83216,41.46471,34.91401,0,-3.64578,6.93467,-2.66331,-9.21402,0,98.36038,7.13281,99.54098,92.99028,0,27.78607,21.23536,64.94808,-2.66331
2016-11-01,2016-12-01,17.06000,0.52000,0.19000,-113.35262,215.26097,4.46825,213.61304,206.89836,0,193.37781,7.95267,195.21431,188.49963,0,-265.88682,4.34527,-267.65772,-274.37240,0,-209.29853,6.39493,-209.01978,-215.73445,0,22.00814,7.17380,23.06576,16.35109,0,22.00814,7.17380,23.06576,16.35109,0,47.05654,40.34186,195.21431,23.06576
2016-12-01,2017-01-02,13.33000,0.63000,0.31000,39.63323,-43.12456,4.76614,-44.80255,-51.84517,0,-0.49990,8.04559,1.10156,-5.94106,0,-94.62791,3.54181,-97.53023,-104.57285,0,-49.86883,6.38400,-49.92895,-56.97158,0,-31.14625,7.38970,-30.20067,-37.24330,0,-31.56731,6.77753,-31.23390,-38.27653,0,-47.07707,-54.11969,1.10156,-30.20067
2017-01-02,2017-02-01,14.04000,0.69000,0.43000,-66.49052,82.35461,4.05832,80.29676,73.58208,0,8.79579,7.74771,10.42732,3.71264,0,45.94121,4.34527,44.17030,37.45563,0,98.12099,5.98500,97.98981,91.27513,0,65.98503,7.54274,67.41160,60.69692,0,83.39241,6.96884,84.24506,77.53039,0,44.96479,38.25012,10.42732,67.41160
2017-02-01,2017-03-01,11.99000,0.67000,0.33000,-86.66524,14.39786,0.95651,9.56614,3.17941,0,72.89550,7.23119,74.33846,67.95173,0,5.45830,1.95127,1.62134,-4.76539,0,107.32676,5.58600,107.12452,100.73779,0,23.94653,5.93034,24.08864,17.70190,0,75.11976,6.50425,75.83577,69.44904,1,28.50865,22.12192,74.33846,24.08864
2017-03-01,2017-04-03,12.92000,0.69000,0.11000,72.12803,31.50151,1.12731,26.02072,18.81413,0,-132.55014,8.52248,-130.63576,-137.84236,0,-121.25766,7.66572,-120.20003,-127.40663,0,-86.36450,7.44026,-85.53234,-92.73893,0,-90.38578,6.98933,-90.00454,-97.21114,0,-121.25766,7.66572,-120.20003,-127.40663,0,-74.93836,-82.14495,-130.63576,-90.00454
2017-04-03,2017-05-02,12.37000,0.51000,0.07000,226.84961,7.05419,-1.94171,-0.83972,-7.39043,0,-93.11015,7.88572,-91.17664,-97.72734,0,-169.10546,4.79483,-170.26283,-176.81354,0,-93.11015,7.88572,-91.17664,-97.72734,0,-223.88912,6.73654,-223.10479,-229.65549,1,-141.80958,7.29132,-140.47047,-147.02117,0,-87.42640,-93.97710,-91.17664,-159.73080
2017-05-02,2017-06-01,10.82000,0.48000,0.06000,165.44830,-21.48251,-1.84469,-29.44338,-36.15806,0,-117.45051,8.15764,-115.40905,-122.12373,0,-62.04557,5.53408,-62.62768,-69.34236,0,-61.76709,6.96884,-60.91443,-67.62911,0,-117.45051,8.15764,-115.40905,-122.12373,0,-86.46302,7.58373,-84.99547,-91.71015,1,-69.16004,-75.87472,-115.40905,-115.40905
2017-06-01,2017-07-03,10.41000,0.30000,0.06000,-35.97152,43.71392,-1.96767,35.30213,28.25950,0,127.11842,8.70148,129.37578,122.33316,0,53.65905,1.53041,48.74534,41.70271,0,155.82601,7.43342,156.81531,149.77269,0,180.11194,5.64066,179.30848,172.26585,1,155.82601,7.43342,156.81531,149.77269,1,71.14108,64.09846,129.37578,233.54626
2017-07-03,2017-08-01,11.18000,0.35000,0.10000,126.74610,155.57685,0.75291,150.37756,143.82685,0,15.30755,8.28198,17.63732,11.08662,0,122.83731,3.13051,120.01561,113.46491,0,20.06146,6.93467,21.04393,14.49323,0,170.26297,5.50811,169.81888,163.26817,0,130.64789,6.10251,130.79820,124.24749,0,96.01016,89.45946,17.63732,169.81888
2017-08-01,2017-09-01,10.26000,0.27000,0.06000,154.70775,26.03665,0.63539,20.39189,13.51324,0,-131.14001,8.85315,-128.56701,-135.44566,0,47.29709,1.65202,42.66897,35.79032,0,61.16493,1.31315,56.19793,49.31927,0,-107.37442,6.31158,-107.34299,-114.22164,0,-107.37442,6.31158,-107.34299,-114.22164,0,-21.83538,-28.71403,-128.56701,-107.34299
2017-09-01,2017-10-02,10.59000,0.32000,0.05000,-88.04638,23.81996,0.63539,18.17520,11.29655,0,75.19420,8.85315,77.76720,70.88855,0,-82.57101,0.59303,-88.25813,-95.13678,0,102.97867,2.49922,99.19774,92.31909,0,-2.18664,3.34641,-5.12039,-11.99904,0,-9.05500,2.28742,-13.04773,-19.92638,1,2.56142,-4.31723,77.76720,-5.12039
2017-10-02,2017-11-01,9.51000,0.41000,0.09000,97.46678,65.43427,-1.59873,57.71936,51.00469,0,-11.12715,8.56757,-8.67576,-15.39044,0,26.70545,-2.50058,18.08869,11.37401,0,-101.20884,2.21363,-105.11139,-111.82607,0,-8.47713,4.05832,-10.53498,-17.24966,0,-8.47713,4.05832,-10.53498,-17.24966,0,22.37743,15.66275,-8.67576,-10.53498
2017-11-01,2017-12-01,10.18000,0.45000,0.26000,151.61145,28.11128,-2.82853,19.16657,12.45189,0,-149.58235,8.56757,-147.13096,-153.84564,0,23.43625,0.57390,17.89398,11.17930,0,-57.70961,2.00866,-61.81712,-68.53180,0,-58.62965,4.05832,-60.68751,-67.40219,0,-58.62965,4.05832,-60.68751,-67.40219,0,-36.69014,-43.40482,-147.13096,-60.68751
2017-12-01,2018-01-02,11.28000,0.51000,0.45000,-40.44099,-53.88404,-5.20340,-65.53156,-72.57419,0,80.82997,9.13874,83.52459,76.48196,0,12.42991,-2.23003,3.75576,-3.28686,0,177.77222,4.76614,176.09423,169.05161,0,98.77818,4.76614,97.10020,90.05757,0,98.77818,4.76614,97.10020,90.05757,1,7.24960,0.20697,83.52459,97.10020
2018-01-02,2018-02-01,11.04000,0.50000,0.42000,9.95276,99.00584,-1.18880,91.70086,84.98619,0,-83.69155,8.97750,-80.83022,-87.54490,0,94.01183,-1.68072,86.21493,79.50025,0,53.77822,0.77887,48.44091,41.72624,0,76.92572,5.28812,76.09766,69.38298,0,46.82750,4.05832,44.76965,38.05497,0,32.36186,25.64718,-80.83022,76.09766
2018-02-01,2018-03-01,13.54000,0.68000,0.54000,-27.38153,-198.89829,3.40516,-201.28135,-207.66809,0,-80.83833,8.37900,-78.24756,-84.63429,0,-200.73334,-1.56867,-208.09025,-214.47698,0,-207.95517,3.59647,-210.14693,-216.53367,0,-196.81872,4.93558,-197.67138,-204.05811,0,-245.40761,4.17037,-247.02547,-253.41220,0,-162.53972,-168.92645,-78.24756,-197.67138
2018-03-01,2018-04-03,19.85000,0.60000,0.50000,69.25703,24.51361,4.01323,21.91875,14.71215,0,-9.27790,9.87525,-6.01075,-13.21735,0,43.81113,-8.79303,28.41001,21.20341,0,37.97488,4.23869,35.60548,28.39888,0,68.36530,5.36600,67.12321,59.91661,0,48.74727,4.91508,47.05426,39.84766,0,14.77267,7.56607,-6.01075,67.12321
2018-04-03,2018-05-02,19.97000,0.54000,0.38000,14.94279,-109.02829,-5.50811,-120.48861,-127.03931,0,80.99839,9.07452,84.12070,77.56999,0,-62.14843,-7.09318,-75.19381,-81.74452,0,105.71180,3.72491,103.48450,96.93380,0,-148.00716,-3.52678,-157.48615,-164.03685,1,39.16291,1.54544,34.75614,28.20544,0,-37.18724,-43.73795,84.12070,-102.20621
2018-05-02,2018-06-01,15.93000,0.62000,0.36000,-202.68938,-15.49238,2.82853,-18.78003,-25.49471,0,27.21023,9.38743,30.48148,23.76680,0,-149.81928,-1.02483,-156.96029,-163.67497,0,-74.05722,3.85336,-76.32004,-83.03472,0,-107.20015,4.46825,-108.84808,-115.56276,0,-87.86663,4.05832,-89.92448,-96.63916,0,-48.41961,-55.13429,30.48148,-108.84808
2018-06-01,2018-07-02,15.43000,0.47000,0.15000,129.59196,-78.01803,2.92281,-81.37537,-88.25402,0,-81.82363,9.70035,-78.40344,-85.28209,0,19.99861,-1.48259,12.23587,5.35722,0,0.37919,3.98180,-1.91916,-8.79781,0,-67.35374,6.94697,-66.68691,-73.56556,0,-67.35374,6.94697,-66.68691,-73.56556,1,-49.18098,-56.05963,-78.40344,-66.68691
2018-07-02,2018-08-01,16.09000,0.59000,0.25000,4.71713,33.79697,-0.86086,26.81994,20.10526,0,46.82606,9.79736,50.50725,43.79257,0,-56.36814,-3.44342,-65.92774,-72.64242,0,13.11134,2.25462,9.24979,2.53511,0,23.26597,7.74771,24.89750,18.18282,1,3.36502,5.32911,2.57795,-4.13673,1,3.79982,-2.91486,50.50725,1.51467
2018-08-01,2018-09-03,12.83000,0.64000,0.18000,14.59713,-54.48476,-0.49602,-61.58887,-68.79547,0,-104.52951,10.77710,-100.36051,-107.56711,1,68.86491,-4.28378,57.97303,50.76643,0,-189.38776,2.02916,-193.96670,-201.17329,0,-136.77164,8.97340,-134.40634,-141.61293,0,-201.82601,5.59147,-202.84264,-210.04923,0,-34.65878,-41.86538,-150.51972,-134.40634
2018-09-03,2018-10-01,12.86000,0.51000,0.22000,4.20116,112.81502,3.40516,110.43195,104.04522,0,115.48719,9.14421,118.84316,112.45643,1,-46.07436,-4.39993,-56.26253,-62.64926,0,3.70241,3.25212,1.16630,-5.22043,0,140.32441,7.61379,142.14998,135.76324,0,44.61057,5.54774,44.37008,37.98335,0,57.67086,51.28413,82.77076,142.14998
2018-10-01,2018-11-01,12.12000,0.62000,0.29000,-100.36676,-34.76836,3.77000,-37.27851,-44.15716,0,21.56118,10.12394,25.40497,18.52632,1,25.72633,-6.31158,13.13460,6.25595,0,78.30724,0.04236,72.06945,65.19080,0,17.47800,5.04079,16.23864,9.35999,0,28.54186,5.71854,27.98026,21.10161,0,0.42035,-6.45830,56.98338,16.23864
2018-11-01,2018-12-03,21.23000,0.53000,0.20000,-108.46046,131.18615,3.45436,128.19638,121.15376,0,87.90713,11.32504,92.78805,85.74542,0,-112.42233,-4.76614,-123.63259,-130.67521,0,-123.20609,0.21863,-129.43158,-136.47421,0,20.80611,8.52658,22.88856,15.84594,0,-130.42781,6.34027,-130.53166,-137.57429,0,32.45061,25.40799,92.78805,22.88856
2018-12-03,2019-01-02,18.07000,0.43000,0.16000,153.94549,-277.21403,3.23846,-280.09175,-286.80642,0,-256.98713,10.61723,-252.48608,-259.20076,0,116.51796,2.50058,112.90237,106.18769,0,181.87037,0.04099,175.79519,169.08051,0,-256.98713,10.61723,-252.48608,-259.20076,0,-198.91841,8.97750,-196.05709,-202.77177,0,-139.89182,-146.60650,-252.48608,-252.48608
2019-01-02,2019-02-01,25.42000,0.03000,-0.33000,-137.64521,191.47805,2.82853,188.19040,181.47572,0,143.57162,11.02716,148.48260,141.76793,0,-229.63132,-5.69805,-241.44555,-248.16023,0,-98.19148,-1.68072,-105.98838,-112.70306,0,61.50082,6.35394,61.73858,55.02390,0,43.91260,5.28812,43.08454,36.36986,0,31.74248,25.02781,148.48260,61.73858
2019-02-01,2019-03-01,16.57000,0.04000,-0.42000,8.66836,54.62367,2.63996,51.47540,45.08867,0,51.29517,10.29201,55.79895,49.41222,0,-35.02739,-1.10955,-41.92517,-48.31190,0,114.49836,1.10955,109.81968,103.43295,0,39.18453,7.84336,41.23966,34.85292,0,138.31921,5.31818,137.84915,131.46242,0,21.78306,15.39633,55.79895,41.23966
2019-03-01,2019-04-01,14.78000,0.07000,-0.29000,-92.60467,-37.40057,2.92281,-40.75791,-47.63656,0,-29.53185,11.39473,-24.41727,-31.29592,0,11.43251,1.31315,6.46551,-0.41314,0,-37.64981,5.46439,-38.46558,-45.34423,0,-46.18276,9.70035,-42.76256,-49.64121,0,-46.18276,9.70035,-42.76256,-49.64121,0,-19.56989,-26.44854,-24.41727,-42.76256
2019-04-01,2019-05-02,13.71000,-0.13000,-0.21000,100.79614,-37.52317,2.92281,-40.88051,-47.75916,0,-10.71751,11.39473,-5.60293,-12.48158,0,22.13107,3.00753,18.85845,11.97980,0,-19.83509,8.00596,-18.10928,-24.98793,0,-10.71751,11.39473,-5.60293,-12.48158,0,-10.71751,11.39473,-5.60293,-12.48158,0,-9.20833,-16.08698,-5.60293,-5.60293
2019-05-02,2019-06-03,13.12000,-0.16000,-0.25000,-9.89271,-96.41132,-1.35551,-104.21095,-111.25357,0,-121.91396,11.76230,-116.59578,-123.63841,0,187.23761,-1.26805,179.52543,172.48281,0,7.84161,-1.96767,-0.57019,-7.61281,0,-120.66532,11.32504,-115.78440,-122.82703,0,-68.97151,1.26805,-74.14758,-81.19021,1,-13.76043,-20.80306,-116.59578,-115.78440
2019-06-03,2019-07-01,18.71000,-0.40000,-0.57000,18.26670,45.68656,2.63996,42.53829,36.15155,0,38.49100,9.90941,42.61218,36.22545,1,-22.66045,-3.40516,-31.85384,-38.24058,0,-96.56960,-2.63996,-104.99779,-111.38452,0,-31.93128,7.46075,-30.25876,-36.64549,0,-42.29601,5.01210,-43.07215,-49.45888,1,17.76554,11.37881,12.58341,-30.25876
2019-07-01,2019-08-01,15.08000,-0.37000,-0.52000,-70.27135,-51.90690,-0.46596,-58.65301,-65.53166,0,28.67201,10.97113,33.36299,26.48434,0,128.84096,-1.86382,120.69698,113.81833,0,5.82790,-1.48259,-1.93484,-8.81349,0,87.85032,8.42956,89.99973,83.12108,1,12.35294,2.49922,8.57201,1.69336,0,31.80232,24.92367,33.36299,43.70020
2019-08-01,2019-09-02,16.12000,-0.19000,-0.38000,3.42545,-152.43340,1.70532,-157.17221,-164.21483,0,-134.42069,11.32504,-129.53977,-136.58239,0,110.14653,-0.39353,103.30887,96.26625,0,-98.37308,5.20340,-99.61380,-106.65643,0,-82.35134,9.83836,-78.95711,-85.99973,0,-155.26934,10.01326,-151.70020,-158.74282,0,-61.13437,-68.17699,-129.53977,-78.95711
2019-09-02,2019-10-01,18.98000,-0.49000,-0.45000,-20.36708,44.15490,1.14917,39.35187,32.80116,0,48.91862,9.07452,52.04094,45.49023,1,-36.47308,3.20976,-39.21552,-45.76623,0,22.00271,4.55707,20.60758,14.05687,0,48.91862,9.07452,52.04094,45.49023,0,33.98625,7.88572,35.91976,29.36905,0,17.39243,10.84172,74.95201,52.04094
2019-10-01,2019-11-01,16.24000,-0.25000,-0.12000,-11.28556,189.77567,1.65202,185.14754,178.26889,0,10.06342,9.27675,13.06002,6.18137,1,-196.21921,3.00753,-199.49183,-206.37048,0,-194.11783,-1.22843,-201.62641,-208.50506,0,10.06342,9.27675,13.06002,6.18137,0,-152.13176,2.58393,-155.82798,-162.70663,0,-0.42809,-7.30674,5.07091,13.06002
2019-11-01,2019-12-02,13.22000,-0.02000,-0.37000,-31.94966,27.52167,1.22843,22.46994,15.59129,0,62.11764,9.27675,65.11423,58.23558,0,-8.32463,-3.13461,-17.73939,-24.61804,0,-52.57012,-1.44023,-60.29050,-67.16915,0,44.86037,8.85315,47.43337,40.55472,0,18.12661,4.44776,16.29421,9.41556,0,23.28159,16.40294,65.11423,47.43337
2019-12-02,2020-01-02,12.62000,0.02000,0.11000,-68.45594,120.69176,1.65202,116.06363,109.18498,0,12.41050,8.85315,14.98351,8.10486,0,-57.23852,1.10135,-62.41732,-69.29597,0,-16.21256,-1.01663,-23.50935,-30.38800,0,52.09422,7.37057,53.18464,46.30599,0,-59.44647,6.98933,-58.73729,-65.61594,1,22.87661,15.99796,14.98351,53.18464
2020-01-02,2020-02-03,13.78000,0.03000,-0.05000,41.61724,-157.69123,1.70532,-162.43004,-169.47267,0,-99.37791,9.13874,-96.68329,-103.72592,0,64.02404,-1.09315,56.48676,49.44414,0,130.26892,-1.70532,122.11948,115.07686,0,-120.89648,7.60833,-119.73227,-126.77489,1,42.16054,1.48668,37.20310,30.16048,1,-67.54219,-74.58482,-96.68329,-110.89503
2020-02-03,2020-03-02,18.84000,-0.22000,-0.19000,146.08006,-120.56872,-0.80347,-127.16042,-133.54715,0,-118.68588,7.99640,-116.47772,-122.86445,0,67.99827,-0.19130,62.01873,55.63200,0,108.59998,-1.30085,101.51090,95.12417,0,-102.92546,4.36167,-104.35202,-110.73876,1,-11.77244,1.30085,-16.25983,-22.64656,0,-60.53980,-66.92653,-116.47772,-31.47126
2020-03-02,2020-04-01,40.11000,-0.41000,-0.75000,201.88446,-263.79806,-0.86086,-270.77510,-277.48978,0,-208.08206,8.56757,-205.63067,-212.34535,0,298.02138,-1.59873,290.30646,283.59179,0,-133.15240,5.28812,-133.98046,-140.69514,0,-87.37319,2.21363,-91.27574,-97.99042,1,-133.15240,5.28812,-133.98046,-140.69514,1,-62.03310,-68.74778,-205.63067,-180.79506
2020-04-01,2020-05-04,53.54000,0.12000,-1.35000,-159.57935,129.70326,-0.49602,122.59914,115.39255,0,179.91723,3.78777,177.09690,169.89030,0,-181.01148,-3.56230,-191.18188,-198.38848,0,-153.21676,-1.84879,-161.67365,-168.88024,0,153.84543,2.20953,149.44687,142.24027,1,-114.75818,-1.21750,-122.58377,-129.79037,1,36.17139,28.96479,177.09690,138.22262
2020-05-04,2020-06-01,34.15000,0.11000,-1.21000,1.01334,198.85376,1.87475,194.94028,188.55354,0,188.49012,2.44866,185.15054,178.76381,0,-158.96838,-2.02779,-166.78441,-173.17114,0,79.06592,-0.61216,72.66552,66.27879,0,228.37549,2.29562,224.88287,218.49614,1,147.73197,-0.38260,141.56114,135.17440,1,71.10214,64.71540,185.15054,229.08729
2020-06-01,2020-07-01,27.51000,0.02000,-0.70000,-47.91575,92.59940,2.41860,88.90182,82.18714,0,77.58051,2.62356,74.08790,67.37322,0,-74.38712,-2.17264,-82.67593,-89.39061,0,-46.05402,-0.90185,-53.07205,-59.78673,0,77.58051,2.62356,74.08790,67.37322,1,35.79608,0.94284,30.62274,23.90806,0,26.77126,20.05658,74.08790,116.63866
2020-07-01,2020-08-03,30.43000,0.00000,-0.07000,162.49109,53.47946,2.66046,49.53182,42.32522,0,-38.08071,2.88592,-41.80288,-49.00948,0,-91.91731,-2.38990,-100.91530,-108.12190,0,54.07761,-1.66842,45.80109,38.59450,0,-38.08071,2.88592,-41.80288,-49.00948,1,39.40515,-0.72148,32.07557,24.86897,0,-31.06212,-38.26872,-41.80288,-83.12930
2020-08-03,2020-09-01,24.46000,0.02000,-0.09000,-13.72630,146.29704,2.33798,142.68281,136.13211,0,102.37885,2.53611,98.96275,92.41205,0,35.33274,-2.02096,27.35958,20.80887,0,-84.91168,-2.02096,-92.88485,-99.43555,0,149.71211,2.10022,145.86012,139.30941,0,115.05911,0.51515,109.62206,103.07135,1,89.66838,83.11768,98.96275,145.86012
2020-09-01,2020-10-01,26.41000,0.03000,-0.02000,-12.60262,-127.74116,0.94284,-132.91450,-139.62917,0,-65.84680,2.62356,-69.33941,-76.05409,0,-118.08613,-1.10682,-125.30912,-132.02380,0,150.92392,-2.17264,142.63511,135.92043,0,-127.74116,0.94284,-132.91450,-139.62917,0,-72.50859,-0.86086,-79.48562,-86.20030,1,-109.18768,-115.90235,-69.33941,-132.91450
2020-10-01,2020-11-02,26.37000,0.03000,-0.03000,-50.09271,-59.34714,2.31748,-63.47378,-70.51641,0,-45.53519,2.79847,-49.18085,-56.22347,0,-78.47066,-1.35551,-86.27029,-93.31291,0,-21.23575,-2.09885,-29.77873,-36.82135,0,-67.05134,2.31748,-71.17799,-78.22061,0,-66.91920,-0.91825,-74.28157,-81.32419,0,-66.30831,-73.35093,-49.18085,-71.17799
2020-11-02,2020-12-01,38.02000,0.05000,0.03000,-13.99127,180.72379,1.94171,176.71330,170.16259,0,162.80441,2.53611,159.38831,152.83761,0,92.86027,-1.54544,85.36263,78.81192,0,-110.51258,-1.54544,-118.01023,-124.56094,0,180.72379,1.94171,176.71330,170.16259,1,70.97724,-0.95104,64.07399,57.52329,1,140.48808,133.93737,159.38831,185.25507
2020-12-01,2021-01-04,20.57000,0.08000,0.02000,4.75159,22.18173,2.27649,17.68615,10.31558,0,-50.70572,2.74108,-54.73671,-62.10728,0,72.81781,-1.81190,64.23385,56.86328,0,120.54492,-2.36940,111.40344,104.03287,0,53.75606,1.06855,48.05255,40.68198,1,109.31275,0.78980,103.33049,95.95992,0,9.06110,1.69053,-54.73671,98.95167
2021-01-04,2021-02-01,22.75000,0.04000,0.00000,-69.90163,48.26532,1.64519,44.12228,37.73555,0,82.84858,2.25736,79.31771,72.93097,0,-86.14306,-1.72171,-93.65300,-100.03974,0,12.60631,-1.45389,5.36419,-1.02255,0,60.33856,2.21910,56.76943,50.38269,1,49.70484,0.65042,44.56703,38.18030,0,9.92900,3.54226,79.31771,19.81133
2021-02-01,2021-03-01,33.09000,0.05000,-0.03000,-40.80786,74.15533,1.49215,69.85925,63.47252,0,121.95535,2.25736,118.42447,112.03774,0,56.77415,0.11478,51.10070,44.71397,0,-83.66585,-1.91301,-91.36710,-97.75383,0,129.16707,2.02779,125.40663,119.01990,0,74.15533,1.49215,69.85925,63.47252,1,79.79481,73.40808,118.42447,125.40663
2021-03-01,2021-04-01,27.95000,0.10000,-0.02000,-33.82970,98.00098,1.05899,92.77982,85.90117,0,131.92855,2.49922,128.14761,121.26896,0,-106.65504,0.12708,-112.80811,-119.68676,0,-103.13106,-2.28742,-111.69862,-118.57728,0,56.46462,2.20270,52.38717,45.50852,0,-9.96863,1.65202,-14.59676,-21.47541,0,36.03977,29.16112,128.14761,52.38717
2021-04-01,2021-05-03,19.40000,0.13000,0.03000,43.90524,-109.57822,-0.39353,-116.41588,-123.45850,0,-36.79200,2.57984,-40.65629,-47.69891,0,53.79913,2.31748,49.67248,42.62986,0,27.41825,-2.40493,18.56920,11.52657,0,-36.79200,2.57984,-40.65629,-47.69891,0,-36.66650,2.27375,-40.83687,-47.87950,0,-35.79990,-42.84252,-40.65629,-40.65629
2021-05-03,2021-06-01,18.61000,0.15000,0.05000,24.86651,-35.28147,-1.86246,-43.09613,-49.64684,0,4.38938,2.33798,0.77515,-5.77555,0,35.91974,2.10022,32.06775,25.51705,0,-24.96816,-1.38693,-32.30730,-38.85801,0,4.38938,2.33798,0.77515,-5.77555,0,28.61502,0.75291,23.41572,16.86501,0,-3.41774,-9.96845,0.77515,0.77515
2021-06-01,2021-07-01,16.76000,0.13000,0.00000,-8.05370,79.26005,-1.92668,71.21719,64.50251,0,18.09755,2.41860,14.39997,7.68529,0,-95.72615,1.92668,-99.91565,-106.63033,0,-80.25371,-0.94284,-87.31273,-94.02741,0,12.26252,2.25462,8.40097,1.68629,0,-100.02271,0.94284,-105.19605,-111.91073,0,-4.76616,-11.48084,14.39997,8.40097
2021-07-01,2021-08-02,15.83000,0.20000,0.09000,-16.59477,118.15351,-2.05512,109.65426,102.61164,0,-100.49604,2.57984,-104.36033,-111.40295,0,-118.15351,2.05512,-122.54251,-129.58513,0,-4.38134,-1.22433,-12.04980,-19.09242,0,-100.49604,2.57984,-104.36033,-111.40295,0,-70.01683,0.74334,-75.71761,-82.76024,1,-39.08286,-46.12548,-104.36033,-104.36033
2021-08-02,2021-09-01,18.24000,0.13000,0.03000,-3.02800,2.11541,-1.92668,-5.92745,-12.64213,0,52.68663,2.41860,48.98905,42.27437,0,22.59056,2.17264,18.64702,11.93234,0,22.10469,0.69688,16.68539,9.97072,0,52.68663,2.41860,48.98905,42.27437,0,34.20558,2.37760,30.46700,23.75233,0,20.56954,13.85486,48.98905,48.98905
2021-09-01,2021-10-01,16.48000,0.16000,0.06000,-54.62480,35.88926,-2.17264,27.60045,20.88577,0,33.17643,2.41860,29.47885,22.76417,0,1.08621,2.37760,-2.65236,-9.36704,0,-37.53480,0.69688,-42.95410,-49.66878,0,33.17643,2.41860,29.47885,22.76417,0,21.57247,2.17264,17.62893,10.91425,0,18.14231,11.42763,29.47885,29.47885
2021-10-01,2021-11-01,23.14000,0.24000,0.03000,-160.38336,-88.02565,-2.28742,-96.59322,-103.47187,0,140.92525,2.49922,137.14431,130.26566,0,162.40578,2.45686,158.58248,151.70383,0,242.03384,-0.72011,235.03358,228.15493,0,211.51816,2.45686,207.69487,200.81622,0,229.04277,1.01663,223.77925,216.90060,0,66.37786,59.49921,137.14431,207.69487
2021-11-01,2021-12-01,16.26000,0.43000,0.29000,37.03976,108.49585,-2.62356,99.75611,93.04143,0,-109.81356,2.82853,-113.10121,-119.81589,0,-233.51660,1.35277,-238.28001,-244.99468,0,-192.86838,-0.28695,-199.27151,-205.98619,0,-143.10880,2.45959,-146.76538,-153.48006,1,-177.50021,1.39377,-182.22262,-188.93730,0,-83.87504,-90.58971,-113.10121,-182.22262
2021-12-01,2022-01-03,27.19000,0.47000,0.32000,-3.62437,-14.58811,-2.88592,-24.08213,-31.28872,0,6.95369,3.11138,3.45698,-3.74962,0,30.30168,0.85676,24.55034,17.34375,0,33.89240,-0.27055,27.01375,19.80716,0,39.73879,2.38990,35.52059,28.31400,1,20.44663,-0.67639,13.16214,5.95555,1,1.30840,-5.89820,3.45698,55.77806
2022-01-03,2022-02-01,17.22000,0.67000,0.45000,9.88068,34.90259,-3.32864,25.62174,19.07103,0,-34.90259,3.32864,-37.52615,-44.07686,0,48.98636,0.99067,44.02483,37.47412,0,-46.91542,0.00000,-52.86762,-59.41833,0,-11.30977,1.78320,-15.47877,-22.02948,0,-12.95874,1.78320,-17.12775,-23.67845,1,10.70681,4.15610,-37.52615,-15.47877
2022-02-01,2022-03-01,24.83000,0.96000,0.70000,-138.82632,-10.68245,-1.91301,-18.38369,-24.77043,0,50.37220,3.21386,47.79783,41.41109,0,-102.36614,-0.19130,-108.34567,-114.73241,0,-16.22211,2.86952,-19.14083,-25.52756,0,-62.67639,1.10955,-67.35507,-73.74181,0,-61.69603,2.10432,-65.37995,-71.76668,0,-26.31051,-32.69725,47.79783,-67.35507
2022-03-01,2022-04-01,30.15000,1.09000,0.94000,-61.71681,-90.20587,-2.32978,-98.81579,-105.69445,0,203.78144,3.98180,201.48309,194.60444,0,114.44868,-1.73674,106.43179,99.55314,0,84.35657,3.60057,81.67698,74.79833,0,262.14333,2.24506,258.10824,251.22959,0,243.91436,3.34641,240.98062,234.10197,0,69.69970,62.82104,201.48309,258.10824
2022-04-01,2022-05-02,20.56000,1.76000,1.55000,48.06141,-189.36394,-2.75337,-198.39747,-205.27612,0,13.71508,5.25259,12.68751,5.80886,0,137.18741,-0.88955,130.01771,123.13905,0,62.15475,2.75337,58.62798,51.74933,0,-16.23592,0.16944,-22.34663,-29.22528,1,47.17926,0.21180,41.11090,34.23225,1,-18.56408,-25.44274,12.68751,-43.13195
2022-05-02,2022-06-01,33.40000,1.85000,1.55000,50.74353,40.87993,-3.48442,31.27934,24.56466,0,1.77443,6.72288,2.38113,-4.33355,0,19.66066,-0.04099,13.50349,6.78881,0,-44.05213,5.53408,-44.63423,-51.34891,0,30.11500,4.87818,28.87701,22.16233,1,-8.68576,5.94401,-8.85793,-15.57261,1,15.72132,9.00664,2.38113,59.39631
2022-06-01,2022-07-01,26.19000,1.37000,1.09000,96.19144,59.40965,-6.92784,46.36563,39.65095,0,-107.09405,7.13281,-106.07742,-112.79210,0,183.64450,0.36894,177.89726,171.18259,0,67.56562,3.89435,65.34379,58.62912,0,70.85349,4.05832,68.79563,62.08095,1,74.06112,5.53408,73.47901,66.76433,0,39.39516,32.68048,-106.07742,-54.98816
2022-07-01,2022-08-01,28.71000,1.20000,0.61000,-344.99178,-74.63109,-6.90461,-87.81586,-94.69451,0,47.80649,9.27675,50.80309,43.92444,0,11.30801,2.92281,7.95067,1.07202,0,-151.18460,1.05899,-156.40576,-163.28441,0,-71.59205,5.29495,-72.57725,-79.45590,0,-134.07231,2.75337,-137.59909,-144.47774,1,-9.68737,-16.56602,50.80309,-72.57725
2022-08-01,2022-09-01,21.33000,0.48000,0.19000,141.77371,-90.04930,-9.86978,-106.19924,-113.07789,0,77.83538,11.81833,83.37356,76.49490,0,136.18023,4.61720,134.51727,127.63862,0,7.94567,4.99843,6.66395,-0.21470,0,125.48342,9.27675,128.48002,121.60137,0,77.83538,11.81833,83.37356,76.49490,0,37.23053,30.35188,83.37356,128.48002
2022-09-01,2022-10-03,25.87000,0.49000,0.92000,156.67207,50.92822,-11.49995,32.98415,25.94153,0,-90.66137,13.51134,-83.59415,-90.63677,0,-7.67657,8.00186,-6.11883,-13.16145,0,139.39064,3.45436,136.40087,129.35825,0,-76.93544,11.32504,-72.05452,-79.09714,0,-76.93544,11.32504,-72.05452,-79.09714,0,-18.90961,-25.95223,-83.59415,-72.05452
2022-10-03,2022-11-01,31.62000,0.89000,1.30000,63.68128,60.07984,-7.25169,46.87594,40.32524,0,112.03654,12.24465,118.32899,111.77828,0,-91.62070,2.73424,-94.83867,-101.38937,0,144.06366,4.55707,142.66853,136.11782,0,80.49568,7.72721,82.27068,75.71998,0,157.21400,7.33094,158.59274,152.04203,1,23.45542,16.90472,118.32899,82.27068
2022-11-01,2022-12-01,25.88000,0.29000,1.62000,-24.03279,241.99320,-9.14147,226.73555,220.02087,0,-188.70251,13.48675,-181.33194,-188.04662,0,-295.61124,2.00866,-299.71875,-306.43343,0,-99.35286,9.63339,-95.83565,-102.55032,0,-192.84985,11.27312,-187.69291,-194.40759,1,-99.35286,9.63339,-95.83565,-102.55032,1,-84.77171,-91.48639,-181.33194,-100.40479
2022-12-01,2023-01-02,20.58000,0.01000,0.92000,131.56892,59.31999,-4.06652,48.80935,41.76673,0,-197.78795,16.57216,-187.65991,-194.70254,0,-80.41805,5.64066,-81.22152,-88.26414,0,-76.60639,0.43726,-82.61325,-89.65587,0,-156.44332,15.08548,-147.80196,-154.84458,0,-171.49865,10.27562,-167.66715,-174.70978,0,-73.35736,-80.39998,-187.65991,-147.80196
2023-01-02,2023-02-01,21.67000,-0.01000,0.19000,2.91599,28.77602,-3.64839,19.01145,12.29677,0,5.32809,15.53640,14.74832,8.03364,0,-38.55704,0.36894,-44.30428,-51.01896,0,-28.77602,0.77887,-34.11333,-40.82801,0,-60.46669,10.45325,-56.12961,-62.84429,1,-58.45923,7.58373,-56.99167,-63.70635,0,-3.51484,-10.22952,14.74832,8.21808
2023-02-01,2023-03-01,19.40000,-0.49000,-0.30000,89.33992,-24.12791,-12.74067,-42.65681,-49.04354,0,69.85323,14.50064,78.56564,72.17891,0,41.44280,1.26259,36.91715,30.53042,0,35.32085,2.90778,32.44040,26.05366,0,119.28788,4.78253,118.28218,111.89545,1,122.48897,5.93034,122.63108,116.24435,0,24.27533,17.88860,78.56564,131.88775
2023-03-01,2023-04-03,20.70000,-0.07000,0.35000,33.69069,35.00983,-9.87525,18.52649,11.31989,0,-88.89512,17.09004,-78.41318,-85.61977,0,-19.53021,0.85676,-25.28155,-32.48815,0,39.09259,5.45619,37.94068,30.73408,0,-42.40530,7.16970,-41.84369,-49.05029,0,13.40927,8.34211,15.14328,7.93669,0,-28.38941,-35.59601,-78.41318,-41.84369
2023-04-03,2023-05-02,18.70000,-0.79000,-0.35000,126.43787,-22.90852,-8.44049,-37.30122,-43.85192,0,-32.57739,14.62226,-23.90734,-30.45804,0,166.24269,2.57574,162.86622,156.31551,0,141.66125,5.50811,141.21716,134.66646,0,109.72193,7.33094,111.10067,104.54996,1,142.69610,6.93467,143.67857,137.12786,0,33.88589,27.33518,-23.90734,129.70538
2023-05-02,2023-06-01,15.78000,-1.06000,-0.21000,-86.52574,38.28560,-9.55140,22.61802,15.90334,0,44.58525,15.94634,54.41541,47.70073,0,39.24136,-5.69805,27.42713,20.71245,0,-34.83976,5.57507,-35.38087,-42.09555,0,10.68879,2.86952,7.44214,0.72746,1,-3.77374,13.11781,3.22789,-3.48679,0,34.82019,28.10551,54.41541,4.03049
2023-06-01,2023-07-03,17.94000,-1.12000,-0.41000,81.32525,-62.47767,-12.19956,-81.12136,-88.16398,0,86.42820,17.44668,97.43076,90.38814,1,54.87982,1.96767,50.40337,43.36074,0,116.61107,13.90488,124.07182,117.02920,0,78.83035,7.21479,79.60102,72.55840,1,120.82969,14.86685,129.25241,122.20979,0,22.23759,15.19497,111.13640,96.69153
2023-07-03,2023-08-01,13.59000,-0.56000,0.77000,-4.55640,-7.36778,-10.89735,-24.21733,-30.76803,0,-70.37244,15.81106,-60.51358,-67.06429,0,68.23717,3.17014,65.45511,58.90440,0,-52.03309,10.61996,-47.36534,-53.91605,0,34.45391,4.55707,33.05878,26.50807,0,-39.81336,12.83905,-32.92651,-39.47722,1,-6.42527,-12.97597,-60.51358,33.05878
2023-08-01,2023-09-01,13.63000,-0.67000,0.84000,44.96840,-13.82915,-11.39473,-31.50403,-38.38268,0,-5.53623,16.90148,5.08510,-1.79355,1,56.41945,2.96517,53.10447,46.22582,0,-38.27694,13.47035,-31.08674,-37.96539,0,-42.06086,9.10731,-39.23370,-46.11235,0,-51.63008,13.08911,-44.82111,-51.69976,0,8.89518,2.01653,-14.40485,-39.23370
2023-09-01,2023-10-02,13.57000,-0.71000,0.45000,-67.34627,-23.55033,-9.44619,-39.27667,-46.15532,0,74.80041,17.57923,86.09949,79.22084,0,-111.21344,3.81236,-113.68122,-120.55988,0,-22.60676,1.82146,-27.06545,-33.94410,0,41.77577,3.81236,39.30798,32.42933,1,-27.66634,4.23596,-29.71054,-36.58919,1,-22.28613,-29.16479,86.09949,17.36550
2023-10-02,2023-11-01,17.52000,-0.52000,0.16000,79.96708,-2.47687,-11.02716,-19.62020,-26.33488,0,-37.56259,17.01216,-26.66661,-33.38129,0,38.56352,3.48442,35.93176,29.21708,0,-5.62178,7.50175,-4.23621,-10.95089,0,-52.65287,9.22346,-49.54558,-56.26026,0,-22.03065,9.63339,-18.51344,-25.22812,0,-3.45168,-10.16636,-26.66661,-49.54558
2023-11-01,2023-12-01,18.14000,-0.52000,0.19000,-36.93269,7.44992,-5.53408,-4.20034,-10.91502,0,5.92575,17.01216,16.82173,10.10705,0,55.53962,4.09932,53.52276,46.80808,0,99.70592,14.10164,107.69138,100.97670,0,31.02511,15.16747,40.07639,33.36171,1,68.91529,15.57740,78.37651,71.66183,1,22.04805,15.33337,16.82173,105.89484
2023-12-01,2024-01-02,12.92000,-0.72000,-0.17000,-130.09982,109.90332,-5.46575,97.99344,90.95082,0,-162.97084,17.70904,-151.70592,-158.74855,0,-90.79229,3.06082,-94.17559,-101.21821,0,-73.22965,15.26038,-64.41339,-71.45601,0,-124.88078,17.05315,-114.27175,-121.31437,1,-62.41034,10.71288,-58.14159,-65.18421,1,-49.29602,-56.33865,-151.70592,-58.14159
2024-01-02,2024-02-01,12.45000,-1.17000,-0.80000,73.21967,-142.55752,-5.12414,-153.79785,-160.51252,0,126.31308,16.60223,136.79913,130.08445,0,151.80362,2.86952,148.55696,141.84228,0,84.13774,5.32911,83.35067,76.63599,0,70.50401,10.04332,74.43115,67.71647,0,60.99014,4.71421,59.58817,52.87349,0,43.85275,37.13807,136.79913,74.43115
2024-02-01,2024-03-01,14.35000,-1.15000,-0.80000,92.81725,-9.11038,-4.71558,-19.77816,-26.32887,0,98.82820,16.04882,108.92481,102.37410,0,-21.98992,3.56640,-24.37572,-30.92643,0,13.30255,5.15147,12.50181,5.95111,0,28.13984,9.70854,31.89618,25.34547,1,46.57237,8.91601,49.53617,42.98547,0,21.59031,15.03960,108.92481,36.19261
2024-03-01,2024-04-02,13.40000,-0.81000,0.00000,29.54434,78.26534,-5.42203,66.39919,59.35657,0,9.13459,17.70904,20.39951,13.35688,0,-16.67609,3.06082,-20.05939,-27.10201,0,32.83574,8.26422,34.65584,27.61321,0,51.98475,15.52274,61.06336,54.02074,1,32.90886,9.40110,35.86583,28.82321,0,22.24644,15.20381,20.39951,47.52067
2024-04-02,2024-05-02,13.01000,-0.87000,0.36000,20.97838,-55.64618,-4.22229,-65.98465,-72.69933,0,22.15501,16.76620,32.80503,26.09035,0,26.15530,3.64839,23.68751,16.97284,0,27.66827,9.59240,31.14449,24.42981,0,9.15384,15.94634,18.98399,12.26932,0,22.15501,16.76620,32.80503,26.09035,1,-3.16404,-9.87871,32.80503,18.98399
2024-05-02,2024-06-03,15.65000,-0.42000,0.68000,0.97744,-46.51928,-4.50378,-57.46718,-64.50980,0,74.20235,17.88395,85.64218,78.59955,0,-27.98538,9.75090,-24.67859,-31.72122,0,148.31768,3.19200,145.06556,138.02294,0,11.39743,17.00942,21.96273,14.92011,1,98.24374,16.96570,108.76532,101.72269,0,1.16547,-5.87716,85.64218,33.42277
2024-06-03,2024-07-01,12.92000,-0.57000,0.25000,-14.27343,-57.93726,-12.89371,-76.61920,-83.00594,0,20.51460,15.64845,30.37482,23.98809,0,36.38010,7.15467,37.74654,31.35980,0,31.10658,2.79300,28.11134,21.72461,0,16.82265,13.50588,24.54030,18.15357,0,14.08936,7.38423,15.68536,9.29863,1,-2.83261,-9.21935,30.37482,24.54030
2024-07-01,2024-08-01,12.44000,-0.77000,0.12000,-36.37366,189.06679,-15.12237,167.66427,160.78562,0,-224.16216,17.91811,-212.52420,-219.40285,0,-107.48196,3.26169,-110.50042,-117.37907,0,-48.48548,4.82899,-49.93664,-56.81529,0,-193.29012,2.62629,-196.94398,-203.82263,0,-96.45100,4.99843,-97.73272,-104.61137,0,-51.78678,-58.66543,-212.52420,-196.94398
2024-08-01,2024-09-02,16.36000,-1.12000,-0.75000,-53.95941,34.84967,-16.04745,12.35809,5.31547,0,-17.83383,18.49611,-5.78184,-12.82447,0,-76.08218,3.19200,-79.33430,-86.37693,0,-25.93131,12.63682,-19.73861,-26.78123,0,-72.72851,11.32504,-67.84760,-74.89022,0,-25.93131,12.63682,-19.73861,-26.78123,0,-24.25268,-31.29531,-5.78184,-67.84760
2024-09-02,2024-10-01,15.00000,-1.30000,-0.98000,-86.45471,-17.90390,-13.82972,-37.68583,-44.23653,0,0.67640,15.65255,10.37674,3.82604,0,56.11031,7.09318,57.25128,50.70058,0,12.38209,13.47308,19.90297,13.35226,0,6.93749,7.72721,8.71249,2.16178,1,9.68439,12.08615,15.81834,9.26763,1,9.98073,3.43003,10.37674,18.02193
2024-10-01,2024-11-01,16.73000,-1.07000,-1.05000,180.28820,-60.95780,-14.35990,-81.59785,-88.47650,0,31.23569,17.15563,42.11117,35.23252,0,-26.04048,2.07562,-30.24501,-37.12366,0,-44.37618,14.99529,-35.66103,-42.53968,0,-34.83907,3.60057,-37.51866,-44.39731,0,-87.87532,8.85315,-85.30231,-92.18097,0,-23.24390,-30.12255,42.11117,-37.51866
2024-11-01,2024-12-02,23.16000,-0.48000,-0.13000,-195.94510,64.39354,-3.60057,54.51282,47.63417,0,12.57473,17.15563,23.45021,16.57156,0,-130.85639,2.49922,-134.63732,-141.51598,0,-40.28666,16.30844,-30.25837,-37.13702,0,-19.06020,16.26608,-9.07427,-15.95292,1,-71.92158,15.41889,-62.78284,-69.66149,0,-18.89143,-25.77008,23.45021,-62.52137
2024-12-02,2025-01-02,13.51000,-0.45000,0.22000,143.39855,-52.97902,-10.97113,-70.23031,-77.10896,0,34.09085,16.30844,44.11914,37.24049,0,98.70238,-2.32978,90.09245,83.21380,0,54.63022,7.45529,55.80536,48.92671,0,73.11090,7.66709,74.49784,67.61918,1,48.35076,8.51428,50.58489,43.70624,1,21.32709,14.44844,44.11914,85.63169
2025-01-02,2025-02-03,17.35000,-0.12000,0.59000,-2.46575,14.96863,-12.19956,-3.67506,-10.71768,0,-32.41595,17.00942,-21.85065,-28.89327,0,-22.00531,5.72811,-22.72132,-29.76394,0,17.63535,11.54367,22.73490,15.69227,0,-23.67975,12.46192,-17.66196,-24.70458,1,-6.32161,16.39726,3.63153,-3.41109,1,-16.08234,-23.12496,-21.85065,-39.35012
2025-02-03,2025-03-03,16.43000,-0.09000,0.06000,25.83808,38.61589,-10.67462,22.15304,15.76631,0,-38.20876,14.88325,-29.11374,-35.50048,0,27.89846,0.42086,22.53109,16.14436,0,-14.01008,10.10071,-9.69760,-16.08433,0,28.30560,4.62949,27.14686,20.76013,0,-17.39045,8.07292,-15.10577,-21.49250,1,5.19013,-1.19660,-29.11374,27.14686
2025-03-03,2025-04-01,19.63000,-0.33000,-0.20000,158.71875,-15.75470,-3.36827,-25.07518,-31.62589,0,-88.03247,14.62226,-79.36241,-85.91312,0,22.14536,-2.33798,13.85518,7.30447,0,-32.67195,14.22599,-24.39816,-30.94887,0,-65.84869,3.76454,-68.03636,-74.58706,0,-65.16656,10.65959,-60.45918,-67.00988,0,-30.19414,-36.74485,-79.36241,-68.03636
2025-04-01,2025-05-02,22.28000,-0.43000,-0.36000,76.77524,38.36830,-3.60057,28.48758,21.60893,0,-181.74822,16.47788,-171.55049,-178.42914,0,29.77897,-9.06495,14.43387,7.55522,0,-4.67587,3.00753,-7.94849,-14.82714,0,-2.91830,2.32978,-6.86868,-13.74733,1,-107.74407,-2.07562,-116.09984,-122.97849,1,-42.87635,-49.75500,-171.55049,-39.96807
2025-05-02,2025-06-02,24.70000,-0.71000,-0.58000,-38.05916,15.33291,-4.02416,5.02860,-1.85005,0,-1.54538,16.90148,9.07594,2.19729,0,19.59351,-8.64136,4.67201,-2.20664,0,-6.81897,1.31315,-11.78597,-18.66462,0,56.23294,-0.38124,49.57155,42.69290,0,14.39614,3.85472,11.97071,5.09206,1,6.25885,-0.61980,9.07594,49.57155
2025-06-02,2025-07-01,18.57000,-0.47000,-0.10000,165.00712,-56.69662,-6.53841,-69.18723,-75.73794,0,-73.95217,15.01852,-64.88585,-71.43656,0,25.73329,-8.08385,11.69724,5.14653,0,-14.42503,6.37990,-13.99734,-20.54804,0,-125.01664,1.82283,-129.14601,-135.69672,1,-83.24155,3.60603,-85.58772,-92.13843,0,-40.79195,-47.34266,-64.88585,-65.95085
2025-07-01,2025-08-01,16.73000,-0.69000,-0.17000,7.98803,-34.31831,-5.97270,-46.57117,-53.44982,0,103.54385,16.90148,114.16518,107.28653,0,-107.77003,-15.20709,-129.25727,-136.13592,0,-106.27977,0.25416,-112.30576,-119.18441,0,61.01333,-2.49922,52.23396,45.35531,1,-60.92592,-0.59303,-67.79911,-74.67776,0,-20.55442,-27.43307,114.16518,-49.10296
2025-08-01,2025-09-01,16.72000,-0.47000,0.34000,82.74101,8.35732,-2.58393,-0.50677,-7.38542,0,-42.30200,16.90148,-31.68067,-38.55932,0,76.65014,-6.09978,64.27020,57.39155,0,82.54250,1.27079,77.53314,70.65449,0,7.93864,3.43113,5.08961,-1.78904,1,82.54250,1.27079,77.53314,70.65449,0,10.69425,3.81560,-31.68067,16.14215
2025-09-01,2025-10-01,15.36000,-0.64000,-0.30000,35.95287,-6.58713,1.39377,-11.30955,-18.02422,0,1.11485,15.53640,10.53508,3.82040,0,38.56999,-5.49308,26.96073,20.24605,0,33.20712,-0.77887,26.31207,19.59739,0,16.97007,6.35394,17.20783,10.49316,1,45.50394,5.12414,44.51191,37.79723,0,8.72875,2.01408,10.53508,17.48500
2025-10-01,2025-11-03,16.28000,-0.42000,-0.12000,13.04642,-35.26117,0.00000,-41.86927,-49.07586,0,82.19798,16.63912,92.22901,85.02241,0,39.50032,-1.98407,30.90816,23.70156,0,-111.59697,-4.68962,-122.89468,-130.10128,0,9.27113,7.25989,9.92292,2.71633,1,-69.36457,3.65249,-72.32017,-79.52677,0,27.08930,19.88270,92.22901,89.91093
2025-11-03,2025-12-01,17.44000,-0.29000,-0.34000,54.13484,-42.82550,-0.76521,-49.37894,-55.76567,0,-6.27081,14.11804,2.05900,-4.32773,0,42.82550,0.76521,37.80247,31.41574,0,11.37093,2.33388,7.91657,1.52984,0,-34.50954,8.76160,-31.53617,-37.92290,1,25.44118,7.07815,26.73110,20.34436,0,-3.17249,-9.55922,2.05900,-7.44136
2025-12-01,2026-01-02,16.35000,-0.41000,-0.12000,-13.95152,-45.25977,-1.31178,-53.01568,-60.05830,0,61.22040,15.69764,70.47392,63.43130,0,45.25977,1.31178,40.12743,33.08481,0,13.09714,-0.61216,6.04085,-1.00177,0,61.22040,15.69764,70.47392,63.43130,1,14.98081,12.46192,20.99861,13.95598,1,19.19522,12.15260,70.47392,75.49974
2026-01-02,2026-02-02,14.95000,-0.20000,-0.13000,-104.65279,22.46266,-0.84719,15.33531,8.45666,0,22.94706,13.93630,30.60322,23.72457,0,30.08022,-1.73674,22.06333,15.18468,0,24.82817,2.37214,20.92016,14.04151,0,35.67726,11.60653,41.00364,34.12499,1,152.61908,5.04079,151.37972,144.50107,0,22.66729,15.78864,30.60322,75.94043
2026-02-02,2026-03-02,17.44000,-0.15000,-0.08000,-48.63935,14.40304,-0.76521,7.84960,1.46287,0,49.09021,12.58763,55.88960,49.50287,0,34.64873,-1.56867,27.29182,20.90509,0,-88.02648,2.14258,-91.67213,-98.05887,0,24.61412,10.48332,29.30920,22.92247,1,4.01110,10.10071,8.32358,1.93684,0,30.34367,23.95694,55.88960,-5.67122
2026-03-02,2026-04-01,19.86000,-0.29000,-0.09000,52.92623,-41.13083,-0.81986,-48.06687,-54.78155,0,20.20335,13.89668,27.98385,21.26917,0,-33.70859,-1.27079,-41.09556,-47.81024,0,1.26312,1.68072,-3.17234,-9.88702,0,-57.96732,9.18247,-54.90103,-61.61571,0,-8.99523,11.02716,-4.08425,-10.79893,1,-20.39286,-27.10754,27.98385,-54.90103
2026-04-01,2026-05-04,25.25000,0.09000,0.32000,-82.70341,-23.85474,-4.68962,-35.15245,-42.35905,0,46.67389,15.73727,55.80307,48.59647,0,46.90266,-0.94694,39.34763,32.14103,0,19.94383,8.29701,21.63275,14.42615,0,92.47872,10.55164,96.42226,89.21566,1,40.18183,12.35534,45.92907,38.72248,0,19.99942,12.79282,55.80307,109.75609
2026-05-04,2026-06-01,16.89000,0.20000,0.36000,-2.05959,-24.00824,-3.97907,-33.77554,-40.16227,0,23.67049,13.35284,31.23510,24.84836,0,-4.02506,-0.80347,-10.61676,-17.00349,0,14.19728,7.03989,15.44893,9.06220,0,-27.10953,10.67462,-22.22314,-28.60988,1,-8.30524,12.97023,-1.12324,-7.50997,1,-4.38573,-10.77247,31.23510,-34.37712
2026-06-01,2026-07-01,15.32000,0.29000,0.60000,72.93780,-10.65260,-4.67322,-21.44200,-28.15667,0,40.33341,14.71654,48.93377,42.21909,0,-120.93307,-2.91051,-129.95976,-136.67444,0,10.65260,4.67322,9.20964,2.49496,0,-91.25226,7.13281,-90.23563,-96.95031,0,-46.18980,12.05199,-40.25399,-46.96867,0,-34.15600,-40.87067,48.93377,-90.23563
2026-07-01,2026-08-03,16.45000,0.27000,0.32000,-64.20453,79.03755,-8.74794,63.68152,56.47492,0,-43.49235,15.28635,-34.81410,-42.02069,1,-131.90057,4.46415,-134.04451,-141.25111,0,-97.53181,4.68962,-99.45029,-106.65689,0,-42.25980,15.28635,-33.58155,-40.78815,1,-105.50098,11.22802,-100.88106,-108.08765,1,-35.05903,-42.26563,-77.09593,-42.95988
2026-08-03,2026-09-01,15.99000,0.45000,0.40000,24.75579,-74.64263,-7.29132,-87.88615,-94.43685,0,77.07342,13.43346,84.55467,78.00396,1,74.64263,7.29132,75.98174,69.43103,0,74.64263,7.29132,75.98174,69.43103,0,77.07342,13.43346,84.55467,78.00396,1,77.07342,13.43346,84.55467,78.00396,0,24.21675,17.66605,95.06218,95.06218
2026-09-01,2026-10-01,14.92000,0.43000,0.36000,-20.01501,30.04546,-7.54274,16.38654,9.67187,0,-14.84794,13.89668,-7.06744,-13.78212,1,-110.57406,12.05199,-104.63825,-111.35293,0,-30.04546,7.54274,-28.61890,-35.33358,0,-66.12275,11.84702,-60.39191,-67.10658,1,-14.84794,13.89668,-7.06744,-13.78212,0,-31.77305,-38.48773,-6.94349,-104.51430
2026-10-01,2026-11-02,16.34000,0.68000,0.74000,-152.43964,13.83920,-7.60833,-0.21325,-7.25588,0,-32.93971,14.82312,-24.56071,-31.60333,0,20.06580,14.38586,28.00754,20.96492,0,0.69316,10.01326,4.26229,-2.78033,0,-3.65157,12.63682,2.54113,-4.50149,1,20.06580,14.38586,28.00754,20.96492,0,1.07786,-5.96476,-24.56071,36.04435
2026-11-02,2026-12-01,19.42000,0.40000,0.28000,8.46086,84.67365,-7.29132,71.43013,64.87943,0,-39.22197,13.82972,-31.34445,-37.89516,0,-63.51877,10.85772,-58.61326,-65.16397,0,-28.94024,9.47078,-25.42166,-31.97237,0,-8.66873,11.05585,-3.56508,-10.11579,0,-23.50367,13.43346,-16.02242,-22.57312,1,-6.17586,-12.72657,-31.34445,-3.56508
```

</details>
