import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import ts from 'typescript';

const require = createRequire(import.meta.url);
function compile(file, imports = {}) {
  const source = readFileSync(new URL(file, import.meta.url), 'utf8');
  const { outputText } = ts.transpileModule(source, {
    fileName: file,
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX },
  });
  const loaded = { exports: {} };
  new Function('exports', 'module', 'require', outputText)(
    loaded.exports, loaded, (name) => imports[name] ?? require(name),
  );
  return loaded.exports;
}

const { TradingDesk, PracticeResults } = compile('../src/app/fx/TradingDesk.tsx', {
  '@/lib/api': {},
  '@/components/ui/theme': compile('../src/components/ui/theme.ts'),
});

const at = '2026-12-22T14:35:20Z';
const desk = {
  generated_at: at, last_cycle_at: at, trading_mode: 'automatic',
  starting_cash: '10000', balance: '10000', available: '10000', equity: '10000',
  realized: '0', unrealized: '0', exposure: '0', positions: [], history: [], closed_count: 0,
  diagnostics: { fresh: 1, minutes: 15, paused: 'Position limit reached' },
  policy: { strategy: '15-minute breakout', min_pair_pct: 1, max_pair_pct: 20, max_currency_pct: 40,
    max_gross_pct: 60, max_positions: 3, risk_pct: 0.25, daily_loss_pct: 1, max_hours: 4,
    max_spread_bps: 3, cooldown_minutes: 60 },
  quotes: [{ pair: 'EURGBP', source: 'stream', as_of: at, bid: '0.8500', ask: '0.8501', usd_ask: '1.25' }],
};
const render = (changes) => renderToStaticMarkup(createElement(TradingDesk, { initial: { ...desk, ...changes } }));

test('automatic shows worker status and hides the manual ticket', () => {
  const html = render({});
  assert.match(html, /Position limit reached/);
  assert.match(html, /1 of 1 fresh pairs/);
  assert.match(html, /14:35:20 UTC/);
  assert.doesNotMatch(html, /Review paper trade|NaN|undefined/);
});

test('a stale worker cannot appear to be checking positions', () => {
  const html = render({ last_cycle_at: '2026-12-22T14:34:00Z' });
  assert.match(html, /Worker delayed/);
  assert.doesNotMatch(html, /Position limit reached/);
});

test('manual ticket converts the cross trade and spread to USD', () => {
  const html = render({ trading_mode: 'manual' });
  assert.match(html, /Review paper trade/);
  assert.ok(html.includes('$1,062.63'));
  assert.ok(html.includes('$0.13'));
  assert.doesNotMatch(html, /15-minute breakout/);
});

test('practice separates missing outcomes from matched P/L and idle cash', () => {
  const data = {
    coverage: { day: '2027-01-04', minutes: 54, expected: 60, complete: 0 },
    sessions: [{ day: '2027-01-04', count: 1, finished: false, issues: ['Exit overdue'],
      covered: 27, touches: 0, spread: '0.55', delayed: null,
      account: null, shadow: null, stress: null }],
    weeks: [], all_priced: null, without_best_three: null, drawdown: { account: null, shadow: null },
    latest: { opening: '10000', pairs: { EURUSD: { reason: 'Missing minutes' } } },
    totals: { account: null, shadow: null, stress: null }, matched: 0, missed: [],
  };
  const show = () => renderToStaticMarkup(createElement(PracticeResults, { data }));
  assert.match(show(), /Exit overdue/);
  assert.match(show(), /27\/28/);
  assert.match(show(), /54 of 60 elapsed minutes/);
  assert.match(show(), /No pair eligible/);
  assert.match(show(), /Missing minutes/);
  assert.doesNotMatch(show(), /\$0\.00|NaN|undefined/);
  data.matched = 1;
  data.weeks.push({ monday: '2027-01-04', count: 1, account: '3.00', shadow: '-0.18', stress: '-0.36' });
  data.all_priced = '-9.80';
  assert.match(show(), /Matched hours by week/);
  assert.match(show(), /-\$9\.80/);
  data.totals = { account: '3.00', shadow: '-0.18', stress: '-0.36' };
  assert.match(show(), /-\$0\.36/);
  assert.match(show(), /\$0\.00/);
  assert.match(render({}), /New York practice/);
});
