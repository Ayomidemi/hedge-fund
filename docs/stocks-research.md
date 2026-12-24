# Stock research

**Research extended 23 December 2026. Study only. No account, strategy, or order setting was changed.**

This note covers how stocks work, how they trade, which models have a measured record, and how a backtest has to be built. SCOPE is being rewritten, so it is not used here as a boundary on what may be studied. The live Capital and Invest books stay on the monthly ETF rule while this study continues.

FX research is in [fx-research.md](fx-research.md). ETFs, futures, and fixed income remain separate studies. They appear here only as a market or cash comparison.

French data-library returns are used below only as summary statistics. This note is the record of the stock study.

## Findings

| Question | Evidence | What follows |
| --- | --- | --- |
| What does the US stock market pay? | From July 1963 through October 2026, the French market return compounded at 10.83% a year. The one-month bill compounded at 4.44%. The market's worst peak-to-trough fall was 50.31%. From January 2000 through December 2009 the market compounded at −0.38% a year. | A stock book has to be judged against the market and against bills, over periods that include a lost decade. |
| Does a published long-short premium stay positive in every decade? | Over July 1963–October 2026, HML compounded at 3.09% a year and Mom at 6.16%. Over January 2010–October 2026, HML compounded at −0.97% and Mom at 2.02%, with t-statistics of −0.13 and 0.90. | A full-sample premium is not a current premium. Each model needs a later period read on its own. |
| Does the attractive long leg beat the market after the fact? | Over July 1963–October 2026, the value-weight high book-to-market decile compounded at 14.45% and the high prior-return decile at 16.95%, against the market's 10.83%. Over January 2010–October 2026, the high book-to-market decile compounded at 13.15%, against the market's 14.02%. | The long leg is the relevant comparison for a long-only book. Its lead over the market changes by period. |
| Do equal weights change the picture? | The equal-weight high book-to-market decile compounded at 18.76% over July 1963–October 2026, against 14.45% for the value-weight decile. | Equal weights put more of the result in smaller stocks. Both weightings have to be reported. |
| Is low risk the same thing as a higher return? | Over July 1963–October 2026, the low-beta decile compounded at 10.98%, close to the market, with volatility of 12.04% against the market's 15.39%. Over January 2010–October 2026 it compounded at 11.97%, against the market's 14.02%. | Low beta reduced the size of the fall. In the later period it also lagged the market. |
| Can a small downloaded sample choose a stock rule? | On 339 sample files, a 12-1 momentum book of 20 names beat SPY after costs only when the liquidity floor was $1 million. At a $5 million floor, the same rule compounded at 13.97% after 15 bp costs, against SPY at 15.04% over the same months. One sample file, TRAW, has a broken adjusted price. | The sample can show how a test behaves. The wider download below is the price test that replaces it. |
| Does a wider US download change the price-rule ranking? | On the cleaned Tiingo universe, from the March 2009 exit through the December 2026 exit, SPY compounded at 15.17% with a next-session open fill. After 15 bp costs on each side, equal weight compounded at 12.03%, the high-momentum decile at 8.64%, and the low-volatility decile at 9.60%, each at a $5 million dollar-volume floor. The 20-name momentum book compounded at −3.10%. | None of these price rules beat SPY after costs on this download. The 20-name books are a concentrated tail of the same ranks. |
| Can accounting rules be tested on the full market with the current data access? | Tiingo statements on this plan cover the current Dow 30, and the as-reported history starts in 2024. Over 31 months, the six highest book-to-market names compounded at 27.53% before costs, against 18.50% for an equal-weight Dow book. | That window is short, the membership is known with hindsight, and the result is a date-timing check. |
| Can the NGX history be measured with the current NGN Market plan? | The account plan is free. The company list returned 152 identifiers. The chart endpoint returned `PLAN_REQUIRED` and asked for a Hobby plan or higher. | An NGX stock test needs a plan that includes historical prices. |
| Which long-only stock rule beat the market in both the lost decade and the later years? | French value-weight portfolios through October 2026, measured on 23 December 2026. Large stocks are those above the NYSE median. From January 2010 through October 2026 the market compounded at 14.02%. Large winners compounded at 14.05%. Large profitable stocks compounded at 15.27%. Large conservative stocks compounded at 15.51%. From January 2000 through December 2009 the market compounded at −0.38%. Large winners compounded at 0.39%, large profitable stocks at 1.92%, and large conservative stocks at 3.66%. | Large-stock momentum only matched the market after 2010. The large-stock rules that led in both periods, before costs, were profitability and slow asset growth. Profitability had the larger lead after 2010. |

## What a stock is

A share of stock signifies an ownership position in a corporation and a proportional claim on that corporation's assets and profits. Most stocks also provide voting rights on certain corporate decisions. Source: [Investor.gov, Stock](https://www.investor.gov/introduction-investing/investing-basics/glossary/stock).

Companies issue stock to raise money. The SEC lists uses such as paying debt, launching products, entering markets, and enlarging facilities. Owners can gain from a price rise, from dividends, and from the vote. Source: [Investor.gov, Stocks](https://www.investor.gov/introduction-investing/investing-basics/investment-products/stocks).

**Common stock** can vote and can receive dividends. **Preferred stock** usually cannot vote. Preferred holders are paid dividends before common holders, and they stand ahead of common holders if the company is liquidated. If the company is liquidated, bondholders are paid first, then preferred holders, then common holders. Common holders may receive nothing.

The SEC also groups stocks as growth, income, value, and blue-chip, and by size as large-cap, mid-cap, small-cap, microcap, and penny stocks. Those labels describe the company or the price. They are not, by themselves, a trading rule.

Most non-US companies that trade in the US market trade as American Depositary Receipts. A US depositary bank issues the ADR. Each ADR represents one or more foreign shares, or a fraction of a share. The ADR price corresponds to the home-market price, adjusted for that ratio. ADRs trade in dollars and clear through US settlement systems. Source: [Investor.gov, ADRs](https://www.investor.gov/introduction-investing/investing-basics/glossary/american-depositary-receipts-adrs). An ADR still carries the foreign company's business risk, and it can carry a depositary fee.

A stock is a claim on one company. A product failure, a lawsuit, or a financing problem can move that share by a large amount. A basket of stocks reduces that company risk. The basket still falls when the stock market falls.

## How the owner is paid

The owner is paid in three ways that can be measured:

1. **Price change.** The share is sold above or below the purchase price.
2. **Dividends.** The company distributes cash or additional shares.
3. **Corporate actions.** A split, spin-off, merger, or tender changes the shares or the cash the owner holds.

There is no guarantee of a price gain or a dividend. Investor.gov says large-company stocks as a group have lost money on average about one year in three, and that holding stocks for a long period, such as 15 years, has generally been rewarded with positive returns.

A cash dividend has a record date and an ex-dividend date. The ex-dividend date is usually the record date, or one business day before the record date when the record date is not a business day. A buyer on or after the ex-dividend date does not receive that dividend. With a significant dividend, the share price may fall by about that amount on the ex-dividend date. If the dividend is 25% or more of the stock's value, the ex-dividend date is deferred until one business day after the dividend is paid. Source: [Investor.gov, ex-dividend dates](https://www.investor.gov/introduction-investing/investing-basics/glossary/ex-dividend-dates-when-are-you-entitled-stock-and).

A backtest counts the dividend once. Either it uses prices already adjusted for dividends, or it adds the cash dividend to an unadjusted price. The current paper books credit cash dividends after the ex-date, and they do not simulate share splits. A research test that mixes adjusted prices with a second cash credit would count the same dividend twice.

Other actions that change the claim:

- A split increases the share count and reduces the price per share.
- A reverse split does the opposite.
- A spin-off gives owners shares in a separated business. Tiingo represents spin-offs as stock dividends.
- A merger, tender, or liquidation can end the listing. The owner receives cash, shares, or both.
- A company can issue new shares, which dilutes existing owners, or repurchase shares, which reduces the share count.

Tiingo's daily file carries the raw price, the adjusted price, the cash dividend on the ex-date, and the split factor. Its adjustment follows the CRSP method and includes splits and dividends. Source: [Tiingo end-of-day documentation](https://www.tiingo.com/documentation/end-of-day).

## How US stocks trade

NYSE core trading runs from 9:30 a.m. to 4:00 p.m. Eastern Time. The core open is an auction at 9:30 a.m. The closing imbalance period runs from 3:50 p.m., and the closing auction is at 4:00 p.m. Source: [NYSE trading hours](https://www.nyse.com/trade/hours-calendars). On 24 December 2026 the NYSE closes early, at 1:00 p.m. Eastern Time. Christmas Day, 25 December 2026, is a market holiday.

The SEC describes the common order types. Source: [Investor.gov, order types](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14), updated 18 August 2026.

- A **market order** seeks the best available price and generally executes immediately. The fill price is not guaranteed, and a large order can fill at several prices.
- A **limit order** buys or sells only at the limit price or better. It may not fill.
- A **stop order** becomes a market order when the stop price is reached. The stop price is a trigger. The fill can be far from that trigger.
- A **stop-limit order** becomes a limit order when the stop is reached. The price is controlled, and the order may not fill.
- A **trailing stop** moves the stop price with a favourable move and holds it when the price turns.

The same bulletin describes day, good-til-canceled, immediate-or-cancel, fill-or-kill, all-or-none, on-open, and on-close instructions. A day order generally cancels at the end of regular hours.

US stocks also have volatility pauses. A market-wide halt can trigger after a 7%, 13%, or 20% fall in the S&P 500 from the prior close. A Level 1 or Level 2 decline before 3:25 p.m. Eastern Time halts trading for 15 minutes. A Level 3 decline halts trading for the rest of the day. Separately, the Limit Up-Limit Down rule blocks trades outside a price band around the stock's recent average price. If the price stays at the band for 15 seconds, trading in that stock pauses for five minutes. The bands are generally 5%, 10%, 20%, or a small dollar amount, depending on the stock. Source: [Investor.gov, circuit breakers](https://www.investor.gov/introduction-investing/investing-basics/glossary/stock-market-circuit-breakers).

A daily-bar backtest does not see the auction, the spread, or a trading pause. It can still record the open, the close, and whether a session was a full session. A fill assumed at the close is an approximation. The paper books use a later observed quote, no more than 120 seconds old, with 10 bp of adverse slippage and a 5 bp fee on each side.

US settlement for stocks is T+1. A sale on Monday settles on Tuesday. The compliance date was 28 May 2024. Source: [SEC Investor Bulletin, T+1](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/new-t1-settlement-cycle-what-investors-need-know-investor-bulletin). Settlement decides when sale proceeds become cash that can fund the next purchase.

## How Nigerian stocks trade

NGX Group said trading hours became 9:00 a.m. to 4:00 p.m. West Africa Time on 27 April 2026. The open moved from 9:30 a.m., and the close moved from 2:30 p.m. Source: [NGX Group, trading-window expansion](https://ngxgroup.com/ngx-expands-trading-window-from-900-a-m-to-400-p-m/).

The exchange rulebook sets the unit of trading at one share. Equities are grouped by price. The daily price band in that rulebook is plus or minus 10% from the previous close for Groups A, B, and C. Tick sizes in the same section are 10 kobo, 5 kobo, and 1 kobo. Small trades below a stated share count do not change the published last price. Source: [NGX dealing-member market-structure amendments](https://doclib.ngxgroup.com/regulation-site/Dealing%20Members%20Rules/Amendments%20to%20Dealing%20Members%20Rules%20(Part%20XVI)%20-%20Chapter%203%20Trading%20and%20Exchange%20Operations%20-%20Market%20Structure.pdf). Those rulebook hours are older than the April 2026 schedule. The April 2026 announcement is the current hours source.

Nigerian equity settlement moved to T+2 on 28 November 2025, then to T+1 on 1 June 2026. Sources: [Nigerian SEC circular](https://www.sec.gov.ng/for-investors/keep-track-of-circulars/circular-on-the-implementation-of-a-new-settlement-cycle-for-equities-transactions-in-the-nigerian-capital-market/) and [NGX Group, 1 June 2026](https://ngxgroup.com/nigerias-capital-market-leads-africa-with-transition-to-t1-settlement-cycle/).

US stocks in this project are priced from Tiingo. Nigerian `.NG` names use NGN Market. A US result does not carry over to NGX. An NGX study needs its own prices, costs, corporate actions, and price-band rules.

## Short sales

A short sale is the sale of a stock the seller does not own, usually after borrowing it. If the price falls, the seller buys the shares back at the lower price. If the price rises, the loss can exceed the original proceeds, because a share price can keep rising. The borrower pays a fee, is subject to margin rules, and must pay any dividend to the lender. Source: [Investor.gov, short sales](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-51), updated 9 September 2026.

Regulation SHO requires a broker-dealer to have reasonable grounds to believe the shares can be borrowed for delivery before effecting a short sale, and to document that locate. Source: [SEC, key points about Regulation SHO](https://www.sec.gov/investor/pubs/regsho.htm).

Several published stock results are long-short. A long-short book needs a locate, a borrow fee, margin, and a rule for a recall. The current paper books keep single-name positions long only. The hedge code says no name other than the SPY hedge path can be short, and that hedge is currently off. Long-short research can still be done. It describes a different book from the one the accounts run now.

## Costs

A stock trade pays the spread, the broker's fee, and the price impact of the order. A short sale also pays the borrow fee. A backtest that uses the last trade price and ignores those costs overstates the result.

The paper books charge 10 bp of adverse slippage and a 5 bp fee on each side. They also limit a trade to 1% of recent average volume and one day of liquidity. Those figures are the base case for a stock test on this machine. A stress case uses twice the slippage and fee.

Published cost studies do not all describe the same trader:

- Jegadeesh and Titman assumed a 0.5% one-way cost in their 1993 momentum study.
- Frazzini, Israel, and Moskowitz measured live trades from one large manager, 1998–2011. In the 5 December 2012 draft, costs were less than one-tenth of earlier estimates. US break-even sizes for long-short size, value, and momentum were $103 billion, $83 billion, and $52 billion. Short-term reversal did not survive above $9 billion in the US. The authors say those costs describe that arbitrageur, and may differ from the average investor's costs. Source: [Frazzini, Israel, and Moskowitz, 2012 draft](https://pages.stern.nyu.edu/~afrazzin/pdf/Trading%20Cost%20of%20Asset%20Pricing%20Anomalies%20-%20Frazzini%2C%20Israel%20and%20Moskowitz.pdf).
- Chen and Velikov found that the average equal-weighted long-short anomaly nets −3 bp a month after publication and trading costs. Cost-mitigation methods left an average post-publication net return of 4 to 12 bp a month. Source: [Chen and Velikov, September 2019](https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2019/09/Accounting-for-the-Anomaly-Zoo.pdf).

French portfolio returns used below are gross of trading costs. They measure the published portfolio. They are not a net result for this fund.

## Measured market, bills, and factors

The figures in this section were computed on 23 December 2026 from the Kenneth French Data Library files built from the October 2026 CRSP database. Monthly returns run through October 2026. CAGR is the compound annual growth rate. Volatility is the monthly standard deviation times the square root of 12. The market series is the French market return, which is the value-weight return of eligible US common stocks. RF is the one-month Treasury bill rate.

### Market and bills

| Period | Market CAGR | Market volatility | Market worst fall | Bill CAGR | Market years below zero |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jan 1927–Oct 2026 | 10.29% | 18.36% | −83.65% | 3.29% | 24 of 100 |
| Jul 1963–Oct 2026 | 10.83% | 15.39% | −50.31% | 4.44% | 14 of 64 |
| Jul 1963–Dec 1999 | 12.63% | 15.21% | −46.51% | 6.32% | 8 of 37 |
| Jan 2000–Dec 2009 | −0.38% | 16.60% | −50.31% | 2.75% | 4 of 10 |
| Jan 2010–Oct 2026 | 14.02% | 14.87% | −24.83% | 1.44% | 2 of 17 |

Year counts use calendar-year buckets. 1963 starts in July, and 2026 ends in October. The 1927–2026 market fall of 83.65% is the long historical drawdown in this series. A stock model that is tested only on 2010–2026 is being tested on a strong market decade and a low bill yield.

### Long-short factor returns, gross

These are the published long-short factors. A positive figure means the long leg beat the short leg. It does not mean a long-only book beat the market.

| Factor | Jul 1963–Oct 2026 CAGR | t-statistic | Jan 2000–Dec 2009 CAGR | Jan 2010–Oct 2026 CAGR | 2010–2026 t-statistic |
| --- | ---: | ---: | ---: | ---: | ---: |
| Market minus bills | 6.13% | 3.70 | −3.07% | 12.43% | 3.55 |
| SMB, small minus big | 1.65% | 1.66 | 6.45% | −1.46% | −0.46 |
| HML, high minus low book-to-market | 3.09% | 2.77 | 7.38% | −0.97% | −0.13 |
| RMW, robust minus weak profitability | 2.63% | 2.91 | 7.65% | 1.26% | 0.80 |
| CMA, conservative minus aggressive investment | 2.80% | 3.33 | 6.50% | 0.41% | 0.38 |
| Mom, prior-return winners minus losers | 6.16% | 3.87 | −2.00% | 2.02% | 0.90 |
| Short-term reversal | 4.32% | 3.50 | 2.91% | −0.12% | 0.18 |
| Long-term reversal | 2.24% | 2.28 | 3.79% | −1.79% | −0.50 |

Over the full 1963–2026 window, momentum and the market premium have the larger t-statistics. Size is weaker even in the full window. After 2010, none of the style factors in this table has a t-statistic above 1. The 2000–2009 decade was the opposite of 2010–2026 for several styles: value, profitability, and investment were positive while the market premium was negative, and momentum was negative.

### Long-only legs, value-weight, gross

Each row is a portfolio an owner could hold without a short sale. "Excess" is that portfolio's CAGR minus the market CAGR over the same months.

| Portfolio | 1963–2026 CAGR | Excess vs market | Worst fall | 2010–2026 CAGR | Excess vs market |
| --- | ---: | ---: | ---: | ---: | ---: |
| Market | 10.83% | — | −50.31% | 14.02% | — |
| High book-to-market decile | 14.45% | +3.62 | −69.81% | 13.15% | −0.87 |
| Low book-to-market decile | 10.05% | −0.78 | −58.02% | 16.84% | +2.82 |
| High operating-profitability decile | 11.99% | +1.16 | −52.22% | 16.12% | +2.10 |
| Low operating-profitability decile | 7.32% | −3.51 | −82.97% | 10.44% | −3.58 |
| Low investment decile | 12.88% | +2.05 | −56.34% | 13.86% | −0.16 |
| High investment decile | 7.92% | −2.91 | −73.08% | 13.73% | −0.29 |
| Smallest size decile | 11.31% | +0.48 | −71.70% | 9.32% | −4.70 |
| Largest size decile | 10.41% | −0.42 | −49.23% | 14.52% | +0.50 |
| Low-beta decile | 10.98% | +0.15 | −38.53% | 11.97% | −2.05 |
| High-beta decile | 9.26% | −1.57 | −78.92% | 11.45% | −2.57 |
| Low-variance decile | 10.12% | −0.71 | −38.98% | 11.91% | −2.11 |
| High-variance decile | 0.73% | −10.10 | −94.13% | 6.25% | −7.77 |
| Low-accrual decile | 11.99% | +1.16 | −57.09% | 15.71% | +1.69 |
| High-accrual decile | 8.20% | −2.63 | −72.26% | 14.47% | +0.45 |
| Negative net issuance | 13.13% | +2.30 | −48.33% | 14.58% | +0.56 |
| High net issuance decile | 4.85% | −5.98 | −74.44% | 7.36% | −6.66 |
| High prior-return decile | 16.95% | +6.12 | −51.30% | 16.70% | +2.68 |
| Low prior-return decile | −0.06% | −10.89 | −95.06% | 6.69% | −7.33 |

Equal-weight versions are more extreme. Over 1963–2026 the equal-weight high book-to-market decile compounded at 18.76%, and the equal-weight high prior-return decile at 18.53%. Over 2010–2026 those equal-weight portfolios compounded at 13.40% and 12.54%, both below the market's 14.02%.

The high prior-return decile is the strongest long-only leg in the full window. It is also more volatile than the market: 21.76% against 15.39%. Its 2010–2026 excess over the market has a t-statistic of 1.11. The low prior-return decile is the weakest long-only leg in the table, with a worst fall of 95.06%.

High variance and low prior return show the same lesson: the stocks a model rejects can destroy capital even when the market rises.

### Industry dispersion

French 10-industry value-weight portfolios, July 1963–October 2026:

| Industry | CAGR | Volatility | Worst fall | Correlation with market |
| --- | ---: | ---: | ---: | ---: |
| Health | 12.07% | 16.57% | −47.14% | 0.75 |
| Shops | 11.82% | 17.79% | −57.64% | 0.86 |
| High tech | 11.69% | 22.00% | −79.54% | 0.86 |
| Non-durables | 11.56% | 14.62% | −51.96% | 0.80 |
| Energy | 11.12% | 21.11% | −64.74% | 0.61 |
| Manufacturing | 10.75% | 17.30% | −54.00% | 0.92 |
| Other | 10.21% | 18.21% | −67.47% | 0.92 |
| Durables | 9.58% | 25.80% | −73.70% | 0.74 |
| Utilities | 9.48% | 14.09% | −42.55% | 0.57 |
| Telecom | 8.23% | 16.60% | −72.04% | 0.72 |

Industry returns differ, and several industries fell further than the market. A stock book that concentrates in one industry takes that industry's path. Utilities and energy had the lowest correlation with the market in this set. High tech and durables had the larger falls.

## How each model is built

### Own the market

The market portfolio holds eligible US common stocks in proportion to market value. In the French series, the stocks are NYSE, AMEX, and NASDAQ firms with CRSP share codes 10 or 11 and good price data. The excess market return subtracts the one-month bill rate. Source: [French five-factor description](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/f-f_5_factors_2x3.html).

This is the first comparison for every stock rule. A rule that cannot beat this market return, after costs, has not paid for the extra selection.

### Value

Book equity is stockholders' equity, with the preferred-stock deduction described by French. From files produced in August 2016 onward, deferred taxes and the investment tax credit are no longer added for fiscal years ending in 1993 or later. The book-to-market ratio used in June of year t is book equity for the fiscal year ending in calendar year t-1, divided by market equity at the end of December of t-1. Portfolios are held from July through the following June. Firms with book-to-market at or below zero are kept in a separate portfolio. Source: [French variable definitions](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/variable_definitions.html) and the portfolio file header.

French also publishes portfolios formed on earnings-to-price, cash-flow-to-price, and dividend yield. A research rule has to name the measure before the test.

The long-only value book holds the high book-to-market stocks. The measured decile beat the market over 1963–2026 and lagged it over 2010–2026. The worst fall of that decile, 69.81%, was deeper than the market's 50.31%.

### Size

SMB buys small stocks and sells big stocks. The size breakpoint is the NYSE median. The smallest value-weight decile roughly matched the market over 1963–2026 and lagged it by 4.70 percentage points a year over 2010–2026. Small stocks also had a deeper worst fall, 71.70%.

### Profitability

Novy-Marx measured gross profit, revenue minus cost of goods sold, divided by assets. He found that this ratio predicts later returns with roughly the same power as book-to-market, and that profitable firms earned higher returns despite higher valuations. Source: [Novy-Marx 2013](https://doi.org/10.1016/j.jfineco.2013.01.003).

French operating profitability is revenue minus cost of goods sold, interest, and selling, general, and administrative expense, divided by book equity plus minority interest. The high operating-profitability decile compounded at 11.99% over 1963–2026 and at 16.12% over 2010–2026. The low-profitability decile compounded at 7.32% and 10.44%, with a full-window worst fall of 82.97%.

### Investment

French investment is the change in total assets from fiscal year t-2 to t-1, divided by t-2 assets. Conservative firms grew assets slowly. The low-investment decile compounded at 12.88% over 1963–2026 and roughly matched the market over 2010–2026. The high-investment decile compounded at 7.92% over the full window.

Fama and French's five-factor model adds profitability and investment to the market, size, and value factors. In their 2015 tests, the value factor became redundant for describing average returns once profitability and investment were included. The model's main failure was small stocks that invest a lot despite low profitability. Source: [Fama and French 2015](https://doi.org/10.1016/j.jfineco.2014.10.010).

### Quality

Asness, Frazzini, and Pedersen define quality as safe, profitable, growing, and well managed, measured from profitability, growth, safety, and payout. Their quality-minus-junk factor is long-short. Source: [Quality Minus Junk, 2013 draft](https://www.aqr.com/-/media/AQR/Documents/Insights/Working-Papers/Quality-Minus-Junk.pdf). This study did not recompute QMJ. Profitability, accruals, and issuance are the measured pieces closest to that idea in the French files.

### Accruals

French defines accruals as the change in operating working capital per split-adjusted share from t-2 to t-1, divided by book equity per split-adjusted share in t-1. Portfolios are formed at the end of June. The low-accrual decile compounded at 11.99% over 1963–2026 and at 15.71% over 2010–2026. The high-accrual decile compounded at 8.20% over the full window.

### Net issuance

French net issuance is the change in the natural log of split-adjusted shares outstanding from fiscal year-end t-2 to t-1. Firms with negative issuance, which includes many repurchasers, compounded at 13.13% over 1963–2026, 2.30 percentage points above the market, with a t-statistic against the market of 3.63. Over 2010–2026 that portfolio compounded at 14.58%, close to the market. The high-issuance decile compounded at 4.85% over the full window and had a t-statistic against the market of −4.46. Issuance is one of the clearer long-only gaps in this measurement. It still needs a point-in-time share-count history before it can be rebuilt from raw filings.

### Momentum

French momentum uses the return from month −12 to month −2. The long-short factor buys the high prior-return portfolios and sells the low prior-return portfolios, with NYSE breakpoints at the 30th and 70th percentiles, formed monthly. Source: [French momentum factor](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_mom_factor.html).

Jegadeesh and Titman, using equal-weight deciles over 1965–1989, found that 3- to 12-month winners beat losers over the next 3 to 12 months. Their 12-month, 3-month strategy earned 1.31% a month with no lag and 1.49% a month with a one-week lag. After a 0.5% one-way cost, the risk-adjusted return they reported was 9.29% a year. Part of the first-year gain dissipated in the following two years. Source: [Jegadeesh and Titman 1993](https://www.bauer.uh.edu/rsusmel/phd/jegadeesh-titman93.pdf).

The value-weight high prior-return decile compounded at 16.95% over 1963–2026. The long-short momentum factor compounded at −2.00% a year in 2000–2009, with a worst fall of 57.78%. Momentum can fail for a decade, and the failure can be sharp.

### Short-term and long-term reversal

Short-term reversal buys last month's losers and sells last month's winners. Long-term reversal uses the return from month −60 to month −13. Both factors were positive over 1963–2026 and close to zero or negative over 2010–2026. Short-term reversal also had the tightest capacity in the Frazzini, Israel, and Moskowitz cost study. A monthly stock book should treat short-term reversal as a separate, cost-sensitive rule.

### Low beta and low variance

French beta is estimated from up to 60 monthly returns, requiring at least 24 months, with the Scholes-Williams method. Portfolios are formed each June. Variance is measured over 60 trading days, requiring at least 20 daily returns, and those portfolios are formed monthly.

Frazzini and Pedersen's betting-against-beta factor levers the low-beta stocks and shorts the high-beta stocks. In their US example the zero-beta book holds $1.40 of low-beta stocks and shorts $0.70 of high-beta stocks. Source: [Frazzini and Pedersen 2014](https://doi.org/10.1016/j.jfineco.2013.10.005). The long-only low-beta decile is the unlevered version. Over 1963–2026 it matched the market's CAGR with lower volatility and a smaller worst fall, 38.53%. Over 2010–2026 it lagged the market. Low variance behaved similarly, and high variance compounded at 0.73% a year over the full window.

### Company analysis

A company analysis reads the business, the accounts, the competition, and the price. A historical test of that judgement is only honest if the rule could have been applied on the historical date, from filings that were already public. A narrative written today uses later knowledge.

### Combination

Value and momentum have often been studied together because their returns have differed by period. In this measurement, 2000–2009 favoured value and hurt momentum, and 2010–2026 favoured the market and large growth stocks more than the value decile. A combination has to be written down before it is tested. A combination chosen after these tables have been read is a new search.

## What later studies say about published patterns

- McLean and Pontiff studied 97 predictors. The average in-sample return was 0.582% a month. The average out-of-sample return before publication was 0.402%, and the average post-publication return was 0.264%. Portfolio returns were 26% lower out of sample and 58% lower after publication. Source: [McLean and Pontiff 2016](https://onlinelibrary.wiley.com/doi/10.1111/jofi.12365).
- Hou, Xue, and Zhang replicated 452 anomalies. With NYSE breakpoints and value weights, 65% failed a t-statistic of 1.96, and 82% failed a hurdle of 2.78. Microcaps were about 3.2% of market value and 60.7% of the number of stocks. Source: [Hou, Xue, and Zhang 2020](https://doi.org/10.1093/rfs/hhy131).
- Harvey, Liu, and Zhu argue that a new factor needs a t-statistic greater than 3.0. Source: [Harvey, Liu, and Zhu 2016](https://doi.org/10.1093/rfs/hhv059).

The 2010–2026 factor table is consistent with that caution. Several full-sample premia are small or negative in the later window, before trading costs.

## Data used

Checked on 23 December 2026. The working downloads were removed after the measurements below were written into this note.

| Source | What was used | Use |
| --- | --- | --- |
| Application database | 178 equities, 53,179 daily bars, 20 June 2025 through 23 December 2026. 24 ETFs over a similar window. | Too short for a stock-model study. |
| Tiingo sample | 339 stock files. Earliest start 2 January 2008. Latest end 22 December 2026. 141 files end before 2026. The saved sample omitted dividend and split fields. | A slice of the market. Used only as a method check. |
| Tiingo wider download | 12,454 price files, plus 45 tickers with no usable history. Each file carried raw and adjusted prices, volume, cash dividends, and split factors, from 2 January 2008 or the listing start through 22 December 2026. | The wider price test. |
| SPY and BIL | Daily bars through 22 December 2026, with adjusted prices and cash dividends. | Market and bill comparison. |
| French library | Monthly market, factor, portfolio, and industry returns through October 2026. | Full-universe gross measurement. |

The sample is an alphabetic draw of every 12th name from an earlier list. It includes names that later stopped trading, and it also includes files whose adjusted prices are unusable until screened. TRAW's adjusted close jumps from 5.625 to about 1,118,250 on 25 July 2013, while the raw close on that day is 19.88. An unscreened equal-weight test on these files produced impossible compound returns. Those unscreened figures are discarded.

Tiingo says its price history is the currently corrected history, and that it is not a complete survivorship-bias-free database. A delisted company can have fundamental statements while its price history predates Tiingo's approximately 2014 delisted-price coverage. Fundamentals default to restated figures dated at the fiscal period end. The `asReported=true` option returns the original filing, dated at the SEC posting or release date.

## Sample method check

This check uses the 339 sample files. It is a method check. Formation is the last session of each month. The holding return is the next month's change in the month-end price. A fill at that month-end price is more favourable than a fill on a later quote.

Screens, set before the cleaned run:

- raw close at least $5 on the formation date;
- median dollar volume over the prior 20 sessions at least $1 million, and separately at least $5 million;
- if the adjusted monthly return and the raw monthly return differ by more than 25 percentage points, and the adjusted return is larger than 40% in absolute value, the raw return is used when that raw return is within 80%, otherwise the month's return for that name is set to zero.

Rules:

- equal weight of every name that passes the screen;
- 20 names with the highest 12-1 return, skipping the latest month;
- 20 names with the lowest volatility over the prior 252 sessions.

Costs are zero, 15 bp per side, and 30 bp per side, charged on turnover. The momentum window is February 2009 through November 2026. The other sample windows start in January 2009.

| Book | Screen | CAGR after 15 bp | Volatility | Worst fall | Average monthly turnover |
| --- | --- | ---: | ---: | ---: | ---: |
| SPY, Jan 2009–Nov 2026 | — | 14.42% | 14.82% | −23.93% | — |
| SPY, Feb 2009–Nov 2026 | — | 15.04% | — | −23.93% | — |
| BIL, Jan 2009–Nov 2026 | — | 1.31% | 0.54% | −0.42% | — |
| Equal weight | $5 and $1 million | 14.69% | 18.38% | −30.82% | 0.07 |
| 12-1 momentum, 20 names | $5 and $1 million | 20.65% | 27.94% | −40.34% | 0.55 |
| Low volatility, 20 names | $5 and $1 million | 10.95% | 11.84% | −21.53% | 0.16 |
| Equal weight | $5 and $5 million | 14.29% | 18.21% | −31.05% | 0.11 |
| 12-1 momentum, 20 names | $5 and $5 million | 13.97% | 20.88% | −35.42% | 0.56 |
| Low volatility, 20 names | $5 and $5 million | 12.58% | 12.27% | −22.27% | 0.16 |

On the stricter liquidity screen, none of the three sample books beat SPY after 15 bp costs. On the looser screen, momentum beat SPY and took a deeper fall. The same rule changed its rank when the liquidity floor changed. That is a reason to rebuild the test on a wider universe, with delisting returns and later fills, before any stock rule is considered.

The sample still has data flags after the screen: 26 flagged momentum holding-months at the $1 million floor, and 22 at the $5 million floor. Those months used the fallback return rule. A production research file should carry split factors and drop a broken series before the portfolio is formed.

## Wider price test

The wider download started from Tiingo's supported-ticker list on 23 December 2026. The first cut kept US common-stock rows on NYSE, NASDAQ, AMEX, and NYSE MKT, with a USD price, a letter ticker or a share-class suffix of A, B, or C, and a history that overlaps 2009 through 2026. That list had 12,499 unique tickers. 521 of those tickers appear more than once, with different start and end dates. A price request by ticker does not recover every earlier company that used the same symbol. 634 downloaded files start more than 40 days after the earliest listed start date. Where a file itself has a gap longer than 20 calendar days, the test keeps the latest spell only.

The reported test then removed instruments that are not ordinary shares:

- 2,126 tickers with five letters ending in W, U, R, or Q;
- 612 names marked as warrants, units, rights, blank-check companies, or ETFs;
- 167 tickers that also appear as ETFs on the supported-ticker list. PULS is one of those collisions. The downloaded PULS file is the PGIM Ultra Short Bond ETF, while an older supported-ticker row lists PULS as a stock.

9,555 files remained. 1,454 of them are flagged as ADRs in Tiingo fundamentals metadata. 1,389 files have no metadata row. The main books exclude a name only when that metadata flag says it is an ADR. January coverage in the cleaned files rises from 3,576 names in 2009 to 5,606 names in 2026. Across the downloaded files, 43 had an adjusted-price break while the raw price and the split factor stayed calm. A cleaned file with that break was dropped from every formation.

Rules, written before the run:

- formation on the last SPY session of each month, from January 2009 through November 2026;
- the signal uses that session's completed prices;
- the fill is the next session's adjusted open, and the exit is the next session's adjusted open after the following month-end;
- raw close at least $5;
- at least 252 sessions of history;
- average raw dollar volume over the latest 21 sessions at least $500,000, $1 million, or $5 million;
- equal weight of every eligible domestic name;
- the 20 highest 12-1 returns, skipping the latest month;
- the 20 lowest volatilities over the prior 252 sessions;
- the highest-momentum decile and the lowest-volatility decile, equal weighted.

A missing exit price is treated as a delisting. The last available adjusted close is kept, then a further −30% is applied on NYSE, AMEX, and NYSE MKT, and −55% on NASDAQ. A second run replaces that missing exit with a total loss. Costs are 15 bp on every dollar bought and every dollar sold, matching 10 bp of slippage and a 5 bp fee on each side. The stress case is 30 bp per side. SPY and BIL use the same next-open dates and are shown before monthly trading costs.

The first formation is 30 January 2009. The first exit is 2 March 2009. The last exit is 1 December 2026. That is 214 monthly returns.

| Book, domestic names, $5 million floor | CAGR after 15 bp | Volatility | Worst fall | Worst year | CAGR without the best three months | 2009–2016 | 2017–2026 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SPY | 15.17% | 15.25% | −23.31% | −10.11% | 13.13% | 15.90% | 14.59% |
| BIL | 1.31% | 0.54% | −0.42% | −0.11% | 1.24% | −0.03% | 2.37% |
| Equal weight | 12.03% | 19.33% | −34.68% | −13.72% | 9.02% | 17.04% | 8.25% |
| Momentum decile | 8.64% | 23.96% | −38.60% | −14.15% | 5.23% | 9.35% | 8.09% |
| Low-volatility decile | 9.60% | 12.89% | −32.41% | −8.29% | 8.15% | 14.46% | 5.93% |
| Momentum, 20 names | −3.10% | 36.93% | −77.28% | −35.77% | −7.47% | −10.17% | 2.82% |
| Low volatility, 20 names | 0.53% | 14.89% | −61.76% | −35.24% | −0.98% | 11.07% | −7.02% |

At the same $5 million floor, doubling the cost to 30 bp per side lowers equal weight to 11.78%, the momentum decile to 7.42%, and the low-volatility decile to 9.17%. The 20-name momentum book stays negative.

The liquidity floor changes the level and leaves the ranking against SPY in place. At the $1 million floor, after 15 bp costs, equal weight compounded at 11.87%, the momentum decile at 8.62%, and the low-volatility decile at 8.00%. At the $500,000 floor the same three books compounded at 11.67%, 8.88%, and 7.22%.

Including ADRs at the $1 million floor leaves equal weight at 11.57% after 15 bp costs. Replacing the delisting penalty with a total loss lowers domestic equal weight at the $1 million floor from 11.87% to 9.60%.

From 2017 through the December 2026 exit, equal weight compounded at 8.25% and SPY at 14.59%. The later period is the weaker one for the equal-weight stock book.

A $1 million book is small relative to the equal-weight and decile books. In the 20-name books at the $1 million floor, about 5 momentum holdings and about 14 low-volatility holdings each month would have exceeded 1% of that name's average dollar volume. At the $5 million floor, that participation count is zero.

The 20-name momentum list is the extreme tail. On 30 June 2021 the highest 12-1 returns in the liquid domestic screen included GameStop at about 5,638% and several other names above 1,000%. A 20-name equal-weight book of that tail is a different rule from the high-momentum decile, and from the French high prior-return decile.

These price tests still have limits. Ticker reuse can hide an earlier company. Some blank-check names use labels other than the ones removed here. The fill is the next session's open, which is later than the formation close and still earlier than a live quote observed after the decision. No price rule is selected.

## Accounting dates on the current Dow

Tiingo's fundamentals endpoint on this plan returned statements for the current Dow members and refused a name outside that set. Each of the 30 current members returned 15 as-reported statements, with the first public date between 5 January 2024 and 15 March 2024. The statement date is the public date. A figure was used only when that date was on or before the month-end formation date, and only when it was no more than 400 days old.

Each month the test ranked the names with a usable figure and held the six names at the favourable end:

- high book equity divided by raw close times basic shares;
- high quarterly gross profit divided by total assets;
- low accruals, measured as net income minus operating cash flow, divided by total assets;
- low growth in basic shares from the same fiscal quarter a year earlier.

The fill is the next session's adjusted open. The figures below are before trading costs. A full replacement of six names costs 30 bp at 15 bp per side.

| Book | Months | Exit window | CAGR before costs | Worst fall |
| --- | ---: | --- | ---: | ---: |
| SPY | 31 | June 2024–December 2026 | 17.30% | −6.96% |
| Equal-weight current Dow | 31 | June 2024–December 2026 | 18.50% | −7.11% |
| High book-to-market, 6 names | 31 | June 2024–December 2026 | 27.53% | −9.47% |
| High profitability, 6 names | 31 | June 2024–December 2026 | 17.66% | −13.66% |
| Low accruals, 6 names | 31 | June 2024–December 2026 | 20.70% | −9.95% |
| Low share issuance, 6 names | 21 | April 2025–December 2026 | 29.20% | −5.95% |

The issuance rank needs a year-earlier share count, so that book starts later. Current Dow membership is known at the end of the window. Alphabet entered the Dow on 29 June 2026, and Verizon left. The test uses the members of December 2026 for the whole short window. This check shows that the as-reported date can be used. It does not measure a market-wide value, profitability, accrual, or issuance premium.

FMP statement requests for a non-Dow name returned HTTP 402, and the FMP check stopped there.

## NGX history

NGN Market is the Nigerian source. On 23 December 2026 the account plan was free, with 2,336 calls remaining until 1 January 2027. `GET /companies/identifiers` returned 152 NGX identifiers. `GET /companies/DANGCEM/chart` returned HTTP 403 and `PLAN_REQUIRED`, with Hobby as the required plan. The chart request was not repeated. No NGX return was measured.

## How to backtest a stock model

1. **Universe.** Use the stocks that were listed and liquid on the formation date, including names that later disappeared. Use a durable identifier. Tiingo's `permaTicker` is that key in Tiingo data. Keep US stocks, US-listed ADRs, and NGX stocks in separate tests.
2. **Screens.** State the price floor, the dollar-volume floor, and the treatment of microcaps before the run. Report value weights and equal weights separately.
3. **Timing.** Form the signal from a completed session. Trade on a later price. Apply the same delay the paper books require.
4. **Corporate actions.** Count splits, dividends, spin-offs, and mergers once. If an adjusted series disagrees sharply with the raw series, stop and inspect the file.
5. **Delisting.** If a performance delisting return is missing, keep the loss in the result. Shumway's combined NYSE/AMEX estimate was about −30%. Shumway and Warther's corrected Nasdaq figure was −55%. Repeat the test with a total loss.
6. **Accounting dates.** Use a figure only after it was public. Bowles, Reed, Ringgenberg, and Thornock find that the June convention forms portfolios on average 160 to 180 days after the information release. They recommend the release date, or the 10-K filing date when the release date is unavailable. Source: [Anomaly Time](https://doi.org/10.1111/jofi.13372).
7. **Costs.** Base case 10 bp slippage and 5 bp fee on each side. Stress case double. Add a borrow fee for any short sale. Apply the participation and liquidity limits.
8. **Comparison.** Report CAGR, volatility, worst fall, worst year, turnover, and the result after stressed costs. Compare with bills and with the market over the same months. Remove the three best months and read the result again.
9. **Later period.** Write the rule down, then read a later period once. Count every variant that was tried.
10. **NGX.** Repeat the sequence on Nigerian names only with NGN Market history, the 10% price band, and Nigerian corporate actions.

## Alternative comparison, 23 December 2026

The radar buys and the equal-weight price books had already failed. This comparison asks which remaining long-only stock rule is the better alternative. The figures are Kenneth French value-weight portfolio returns through October 2026, built from the October 2026 CRSP database. They are gross of trading costs. "Large" means market equity above the NYSE median. The market is the French value-weight market. Excess is the portfolio CAGR minus the market CAGR over the same months.

The rules below were compared before any one of them was named. A rule had to beat the market in January 2000–December 2009 and again in January 2010–October 2026. A rule that led only after 2010 was treated as a result of the later market, including growth stocks, low earnings yields, and the largest high-beta stocks.

| Book | 2000–2009 CAGR | Excess vs market | 2010–2026 CAGR | Excess vs market | 2010–2026 worst fall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Market | −0.38% | — | 14.02% | — | −24.83% |
| Large winners, prior 12-2 return | 0.39% | +0.77 | 14.05% | +0.03 | −24.1% |
| Largest-quintile winners | −0.70% | −0.32 | 15.04% | +1.01 | −25.8% |
| High prior-return decile | 0.16% | +0.54 | 16.70% | +2.68 | −31.2% |
| Large profitable | 1.92% | +2.30 | 15.27% | +1.25 | −24.8% |
| High operating-profitability decile | 3.37% | +3.75 | 16.12% | +2.09 | −19.5% |
| Large conservative investment | 3.66% | +4.04 | 15.51% | +1.49 | −19.7% |
| Large value, high book-to-market | 3.57% | +3.95 | 14.05% | +0.03 | −38.1% |
| Large growth, low book-to-market | −1.17% | −0.79 | 15.70% | +1.67 | −27.9% |
| Large high earnings yield | 6.91% | +7.29 | 12.85% | −1.17 | −35.1% |
| High earnings-yield decile | 11.13% | +11.51 | 11.09% | −2.93 | −35.6% |
| High cash-flow-yield decile | 9.91% | +10.29 | 9.45% | −4.57 | −48.9% |
| Large high dividend yield | 5.24% | +5.62 | 13.76% | −0.26 | −27.6% |
| Negative net issuance | 2.71% | +3.09 | 14.58% | +0.56 | −23.1% |
| Largest low accruals | −2.27% | −1.89 | 16.61% | +2.59 | −26.0% |
| Low beta decile | 4.09% | +4.47 | 11.97% | −2.05 | −16.0% |
| Largest high beta | −6.02% | −5.64 | 20.06% | +6.03 | −53.7% |

Over July 1963–October 2026, large winners compounded at 13.30%, large profitable stocks at 11.99%, and large conservative stocks at 12.81%, against the market's 10.83%. The 2010–2026 excess of large winners has a t-statistic of 0.14. The same excess for large profitable stocks is 1.27, and for the high-profitability decile it is 1.47. None of these later-period t-statistics reaches 2.

Three combinations were written down before this table was read: half large winners and half large profitable stocks; half large winners and half large high earnings yield; and half large profitable stocks and half large high earnings yield. From 2010 through October 2026 those mixes compounded at 14.72%, 13.67%, and 14.21%. Only the first beat the market, by 0.70 percentage points. None beat large profitable stocks alone.

Published cost studies change how these gross leads should be read. Israel and Moskowitz, using US data through 2011, found that long-only momentum had a larger market-adjusted return than long-only value, and that long-only value was weak among the largest stocks. Source: [Israel and Moskowitz 2013](https://doi.org/10.1016/j.jfineco.2012.11.005). The French update through October 2026 is the later reading: large winners no longer lead the market after 2010. Novy-Marx and Velikov found that equal-weight anomaly returns overstate what a trader keeps, and that profitability is among the lower-turnover styles. Source: [Novy-Marx and Velikov, August 2015 draft](https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf). Chen and Velikov found that the average long-short anomaly nets only a few basis points a month after post-publication spreads. Source: [Chen and Velikov 2019 draft](https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2019/09/Accounting-for-the-Anomaly-Zoo.pdf). That long-short result is a warning about trading costs. It is a different test from a long-only book compared with the market.

The better alternative on this comparison is profitable stocks. The high operating-profitability decile led the market in both periods, by 3.75 percentage points a year in 2000–2009 and by 2.09 percentage points a year in 2010–2026. The large-stock half of that rule also led in both periods, by 2.30 and 1.25 percentage points, and it is the version that stays in the more liquid half of the market. Both are value weighted and reformed once a year. Large conservative stocks are the next alternative if profitability fails. Neither result is a trading decision. The French returns use month-end values and no slippage or fee. A rebuild with a later fill and the paper-book costs needs market-wide statement history. On 23 December 2026, Tiingo daily market value and statements for a non-Dow name both returned the plan limit of the Dow 30. SEC company facts were reachable. That rebuild has not been run.

## What this study has measured, and what it has not

Measured:

- US market and bill returns through October 2026;
- gross long-short factor returns, including the 2000–2009 and 2010–2026 splits;
- gross long-only deciles for value, profitability, investment, size, beta, variance, accruals, issuance, and momentum;
- gross long-only portfolios formed on earnings yield, cash-flow yield, and dividend yield, including the large-stock halves;
- the large-stock comparison in the previous section, including the lost decade and the years after 2010;
- industry dispersion;
- a screened method check on the existing 339-file sample;
- a wider Tiingo download with raw and adjusted prices, dividends, split factors, and names that later stopped trading;
- next-session open fills, 15 bp and 30 bp costs, and delisting penalties, on equal weight, momentum, and low volatility;
- a short as-reported accounting check on the current Dow, using public statement dates from 2024;
- the NGN Market plan check, which found no historical chart access on the free plan;
- the Tiingo plan check, which found market value and statements limited to the Dow 30.

Still open:

- durable identifiers for reused tickers, so an earlier company is not lost when the symbol is reused;
- a market-wide point-in-time test of large profitable stocks and large conservative stocks, with a later fill and trading costs;
- borrow fees and locate constraints for any long-short book;
- an NGX price history, which needs a plan that includes the chart endpoint.

The live books stay unchanged. No stock model is selected for trading by this note. The research alternative named above is profitable stocks, held in the large-stock half of the market.

## Sources

- Investor.gov, [Stock](https://www.investor.gov/introduction-investing/investing-basics/glossary/stock), [Stocks](https://www.investor.gov/introduction-investing/investing-basics/investment-products/stocks), [ex-dividend dates](https://www.investor.gov/introduction-investing/investing-basics/glossary/ex-dividend-dates-when-are-you-entitled-stock-and), [order types](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14), [short sales](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-51), [ADRs](https://www.investor.gov/introduction-investing/investing-basics/glossary/american-depositary-receipts-adrs), [circuit breakers](https://www.investor.gov/introduction-investing/investing-basics/glossary/stock-market-circuit-breakers), [T+1](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/new-t1-settlement-cycle-what-investors-need-know-investor-bulletin).
- SEC, [Regulation SHO](https://www.sec.gov/investor/pubs/regsho.htm).
- NYSE, [holidays and trading hours](https://www.nyse.com/trade/hours-calendars).
- Kenneth French Data Library, [data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), [five factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/f-f_5_factors_2x3.html), [variable definitions](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/variable_definitions.html), [momentum](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_mom_factor.html). Files created from the October 2026 CRSP database. Summary statistics computed 23 December 2026.
- Fama and French, 1993, [Common risk factors](https://www.bauer.uh.edu/rsusmel/phd/Fama-French_JFE93.pdf); 2015, [A five-factor asset pricing model](https://doi.org/10.1016/j.jfineco.2014.10.010).
- Jegadeesh and Titman, 1993, [Returns to buying winners and selling losers](https://www.bauer.uh.edu/rsusmel/phd/jegadeesh-titman93.pdf).
- Novy-Marx, 2013, [The gross profitability premium](https://doi.org/10.1016/j.jfineco.2013.01.003).
- Asness, Frazzini, and Pedersen, [Quality Minus Junk](https://www.aqr.com/-/media/AQR/Documents/Insights/Working-Papers/Quality-Minus-Junk.pdf).
- Frazzini and Pedersen, 2014, [Betting against beta](https://doi.org/10.1016/j.jfineco.2013.10.005).
- Frazzini, Israel, and Moskowitz, [Trading costs](https://pages.stern.nyu.edu/~afrazzin/pdf/Trading%20Cost%20of%20Asset%20Pricing%20Anomalies%20-%20Frazzini%2C%20Israel%20and%20Moskowitz.pdf), 5 December 2012 draft.
- Israel and Moskowitz, 2013, [The role of shorting, firm size, and time on market anomalies](https://doi.org/10.1016/j.jfineco.2012.11.005).
- Novy-Marx and Velikov, [A taxonomy of anomalies and their trading costs](https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf), August 2015 draft.
- Chen and Velikov, [Accounting for the anomaly zoo](https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2019/09/Accounting-for-the-Anomaly-Zoo.pdf), September 2019.
- McLean and Pontiff, 2016, [Does academic research destroy stock return predictability?](https://onlinelibrary.wiley.com/doi/10.1111/jofi.12365).
- Hou, Xue, and Zhang, 2020, [Replicating anomalies](https://doi.org/10.1093/rfs/hhy131).
- Harvey, Liu, and Zhu, 2016, [Cross-section of expected returns](https://doi.org/10.1093/rfs/hhv059).
- Shumway, 1997, [Delisting bias in CRSP data](https://www.tylergshumway.org/Shumway-DelistingBiasCRSP-1997.pdf).
- Shumway and Warther, 1999, [Nasdaq delisting bias](https://www.tylergshumway.org/Shumway-DelistingBiasCRSPs-1999.pdf).
- Bowles, Reed, Ringgenberg, and Thornock, [Anomaly Time](https://doi.org/10.1111/jofi.13372).
- Tiingo, [end-of-day documentation](https://www.tiingo.com/documentation/end-of-day), [fundamentals documentation](https://www.tiingo.com/documentation/fundamentals), [pricing and usage limits](https://www.tiingo.com/about/pricing).
- NGN Market, [plans and historical depth](https://docs.ngnmarket.com/plans), [historical price series](https://docs.ngnmarket.com/companies/historical-price-series).
- S&P Dow Jones Indices, Dow membership as listed on 23 December 2026, including Alphabet's addition on 29 June 2026.
- NGX Group, [trading hours from 27 April 2026](https://ngxgroup.com/ngx-expands-trading-window-from-900-a-m-to-400-p-m/), [T+1 transition](https://ngxgroup.com/nigerias-capital-market-leads-africa-with-transition-to-t1-settlement-cycle/).
- Nigerian SEC, [T+2 circular](https://www.sec.gov.ng/for-investors/keep-track-of-circulars/circular-on-the-implementation-of-a-new-settlement-cycle-for-equities-transactions-in-the-nigerian-capital-market/).
- NGX, [market-structure rule amendments](https://doclib.ngxgroup.com/regulation-site/Dealing%20Members%20Rules/Amendments%20to%20Dealing%20Members%20Rules%20(Part%20XVI)%20-%20Chapter%203%20Trading%20and%20Exchange%20Operations%20-%20Market%20Structure.pdf).
