# V47 Pro Five Doubles (live, bookmaker-calibrated)

**5 December 2026 (Sydney).** V47 is now the recommended five exact-score
double. Open **💎 Pro Five Doubles** in Matchday Studio. The scheduled workflow
`v47-pro-five.yml` runs every ten minutes. It prices the forecast fixtures,
refreshes the chosen pair's prices after lineups, freezes one write-once set
per Sydney day 35 minutes before kickoff, and grades it against verified
regulation-time finals.

## What was missing and what changed

| Gap found | Evidence | V47 change |
| --- | --- | --- |
| Bookmaker correct-score prices were saved but never used as probabilities | Prices for about 1,400 fixtures, but `fair_probability: None` everywhere | Margin removed with the power method; median across bookmakers; 85% market + 15% V8 |
| Too few draws / 1-1 | V8 averaged 23.3% draws; 26.8% happened (231 matches). Live Dixon–Coles correction is off (`rho=0`) | Draw lift ×1.2 on V8 and ×1.1 on market before blending |
| Market data stopped matching forecast fixtures | V24 status on 4 Dec: `v8_with_catalog: 0` of 247 | V47 requests `/odds` by league and date for the fixtures it forecasts, plus a per-fixture refresh of the chosen pair |
| Lineups were never used | 0 confirmed lineups in evaluated snapshots; V45 froze 2 h before kickoff | Refresh 30–62 min before kickoff (after lineups are normally out) and freeze at 35 min, so prices include team news |
| Pair ranking used an unvalidated evidence multiplier | V45 ranking = coverage × quality/100 | Rank purely by calibrated five-cell coverage; both legs must have real prices |
| Cohere reviews failed with a ValueError | v2 Chat expects `json_schema`, code sent `schema` | Fixed field name (AI opinions still carry zero numerical weight) |

## Measured on settled matches (`python v47_backtest.py`)

231 independently verified fixtures (19 Nov – 5 Dec), using the newest V8-family
forecast and only the prices that existed 35 minutes before kickoff. The
settings were chosen on the first half of the Sydney dates. The second half
(129 fixtures) is the hold-out.

| | V8 (old) | Bookmakers only | **V47** |
| --- | --- | --- | --- |
| Hold-out score log loss (lower is better) | 2.984 | 2.927 | **2.926** |
| Hold-out top-5 single-score hit | 45.7% | 55.8% | 53.5% |
| Five-double win rate, every same-day pair (all) | 5.8% | 7.4% | **7.2%** |
| Five-double win rate, hold-out pairs | 5.3% | 7.5% | **7.4%** |

Pairs share matches, so the pair win rates are averages, not independent
trials. With only 15 decision days, the best-pair-per-day record (V47 1/15)
cannot rank the methods.

## Honest limits

* Five exact-score combinations on two matches can realistically win about
  **6–8%** of the time, or roughly 1 day in 13–16. Even bookmakers rarely
  give one scoreline more than 11–14%. Reaching 70% would need about 140–220
  combinations per pair.
* V47 improves the probability quality and the expected hit rate. It does not
  guarantee wins. The live record on the page counts only sets frozen before
  kickoff.
* Odds requests are capped at `V47_DAILY_ODDS_REQUESTS` (default 30 per UTC
  day). Disable everything with the repository variable `V47_ENABLED=false`.
* Claude/Grok 400 and OpenAI 429 errors in the AI panel come from the
  configured model IDs and account quota in repository settings, not from this
  code.
