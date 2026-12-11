# V51 lock-timing and accuracy audit (replay of the live policy)

Generated 2026-12-11T13:12:20.013093+00:00. Replayed Sydney days: 21 (2026-11-21 to 2026-12-11); final segment, chosen on nothing: 2026-12-05, 2026-12-06, 2026-12-07, 2026-12-08, 2026-12-09, 2026-12-10, 2026-12-11.

Every slate is replayed with the live code path: one decision cutoff per pair (first kickoff - 60 minutes), V49 bookmaker eligibility, the core-evidence gate and the deterministic ranking, with forecasts and prices received by each instant. Evidence before V51's live collection is reconstructed (lists fetched later; a result counts 2h15m after its kickoff; back-filled line-ups unused).

Training games for the weights: 1586 (each fit uses earlier days only). Deployed weights: fitted 2026-12-11T08:02:08.731109+00:00 through 2026-12-10 (1515 games), non-zero {'c_cong': 0.020128, 'c_rest': 0.078693, 'w_venue': 0.247009}; they are in-sample for most replayed days.

No pick: no eligible pair with core evidence locked that day. Missed locks cannot happen in a replay (every instant is evaluated on time); live missed locks are counted from v51_outcomes. Market pre-processing settings (V47 temper and rules files) are today's, the same for every method.

## All replayed days: Bet 1, five lines (primary), end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.31 | 0.0689 |
| Current v51 weights (in-sample) | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.316 | 0.0693 |
| Bug-fix build (weights from earlier days) | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.305 | 0.0687 |
| Challenger: venue only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.317 | 0.0693 |
| Challenger: rest only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.313 | 0.0691 |

## All replayed days: Bet 2, ten lines, end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.357 | 0.124 |
| Current v51 weights (in-sample) | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.369 | 0.1247 |
| Bug-fix build (weights from earlier days) | 19 | 2 | 17 | 0 | 0 | 2 | 10.5% (3–31%) | 2.347 | 0.1235 |
| Challenger: venue only | 19 | 2 | 17 | 0 | 0 | 2 | 10.5% (3–31%) | 2.369 | 0.1247 |
| Challenger: rest only | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.363 | 0.1244 |

Paired against the market, end-to-end (each method picks its own pair), per Sydney day (b - a; bootstrap 95% range). End-to-end log-probability differences mix pair choice with score ranking; the fixed-pair table isolates score ranking.

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 19 | +0.0000 (+0.0000 to +0.0000) | -0.0526 (-0.1579 to +0.0000) | +0.3988 (-0.0887 to +1.1343) |
| Current v51 weights (in-sample) | 19 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.4440 (-0.0479 to +1.1908) |
| Challenger: rest only | 19 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | -0.0059 (-0.0518 to +0.0271) |
| Challenger: venue only | 19 | +0.0000 (+0.0000 to +0.0000) | -0.0526 (-0.1579 to +0.0000) | +0.2637 (-0.0594 to +0.8636) |

## All replayed days: Bet 1, five lines (primary), fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.31 | 0.0689 |
| Current v51 weights (in-sample) | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.314 | 0.0692 |
| Bug-fix build (weights from earlier days) | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.301 | 0.0685 |
| Challenger: venue only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.316 | 0.0693 |
| Challenger: rest only | 19 | 1 | 18 | 0 | 0 | 2 | 5.3% (1–25%) | 1.313 | 0.0691 |

## All replayed days: Bet 2, ten lines, fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.357 | 0.124 |
| Current v51 weights (in-sample) | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.368 | 0.1246 |
| Bug-fix build (weights from earlier days) | 19 | 2 | 17 | 0 | 0 | 2 | 10.5% (3–31%) | 2.342 | 0.1233 |
| Challenger: venue only | 19 | 2 | 17 | 0 | 0 | 2 | 10.5% (3–31%) | 2.367 | 0.1246 |
| Challenger: rest only | 19 | 3 | 16 | 0 | 0 | 2 | 15.8% (6–38%) | 2.359 | 0.1241 |

Paired against the market, fixed pair (the market method's pair, same instant), per Sydney day (b - a; bootstrap 95% range).

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 19 | +0.0000 (+0.0000 to +0.0000) | -0.0526 (-0.1579 to +0.0000) | -0.0173 (-0.0799 to +0.0456) |
| Current v51 weights (in-sample) | 19 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0052 (-0.0614 to +0.0759) |
| Challenger: rest only | 19 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0149 (-0.0008 to +0.0339) |
| Challenger: venue only | 19 | +0.0000 (+0.0000 to +0.0000) | -0.0526 (-0.1579 to +0.0000) | -0.0026 (-0.0623 to +0.0607) |

Bet 1 calibration (All replayed days, end-to-end): predicted coverage band, slates, mean predicted, observed.

* Market only: 0.00–0.05: 1 slates, 3.9% vs 0%; 0.05–0.07: 9 slates, 6.2% vs 11%; 0.07–0.09: 9 slates, 7.9% vs 0%
* Current v51 weights (in-sample): 0.00–0.05: 2 slates, 4.5% vs 0%; 0.05–0.07: 7 slates, 6.2% vs 14%; 0.07–0.09: 9 slates, 7.8% vs 0%; 0.09–1.00: 1 slates, 9.0% vs 0%
* Bug-fix build (weights from earlier days): 0.00–0.05: 2 slates, 4.3% vs 0%; 0.05–0.07: 7 slates, 6.2% vs 14%; 0.07–0.09: 9 slates, 7.7% vs 0%; 0.09–1.00: 1 slates, 9.1% vs 0%
* Challenger: venue only: 0.00–0.05: 2 slates, 4.5% vs 0%; 0.05–0.07: 7 slates, 6.3% vs 14%; 0.07–0.09: 10 slates, 7.9% vs 0%
* Challenger: rest only: 0.00–0.05: 1 slates, 3.9% vs 0%; 0.05–0.07: 9 slates, 6.3% vs 11%; 0.07–0.09: 9 slates, 7.9% vs 0%

## Development days: Bet 1, five lines (primary), end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.824 | 0.0687 |
| Current v51 weights (in-sample) | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.823 | 0.0686 |
| Bug-fix build (weights from earlier days) | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.807 | 0.0673 |
| Challenger: venue only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.824 | 0.0686 |
| Challenger: rest only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.827 | 0.0689 |

## Development days: Bet 2, ten lines, end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.479 | 0.1233 |
| Current v51 weights (in-sample) | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.482 | 0.1235 |
| Bug-fix build (weights from earlier days) | 12 | 2 | 10 | 0 | 0 | 2 | 16.7% (5–45%) | 1.451 | 0.1209 |
| Challenger: venue only | 12 | 2 | 10 | 0 | 0 | 2 | 16.7% (5–45%) | 1.481 | 0.1234 |
| Challenger: rest only | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.482 | 0.1235 |

Paired against the market, end-to-end (each method picks its own pair), per Sydney day (b - a; bootstrap 95% range). End-to-end log-probability differences mix pair choice with score ranking; the fixed-pair table isolates score ranking.

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 12 | +0.0000 (+0.0000 to +0.0000) | -0.0833 (-0.2500 to +0.0000) | +0.2468 (-0.0533 to +0.7979) |
| Current v51 weights (in-sample) | 12 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.2880 (-0.0362 to +0.8796) |
| Challenger: rest only | 12 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0121 (-0.0087 to +0.0402) |
| Challenger: venue only | 12 | +0.0000 (+0.0000 to +0.0000) | -0.0833 (-0.2500 to +0.0000) | -0.0005 (-0.0338 to +0.0290) |

## Development days: Bet 1, five lines (primary), fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.824 | 0.0687 |
| Current v51 weights (in-sample) | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.822 | 0.0685 |
| Bug-fix build (weights from earlier days) | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.806 | 0.0672 |
| Challenger: venue only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.824 | 0.0686 |
| Challenger: rest only | 12 | 1 | 11 | 0 | 0 | 2 | 8.3% (1–35%) | 0.827 | 0.0689 |

## Development days: Bet 2, ten lines, fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.479 | 0.1233 |
| Current v51 weights (in-sample) | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.482 | 0.1235 |
| Bug-fix build (weights from earlier days) | 12 | 2 | 10 | 0 | 0 | 2 | 16.7% (5–45%) | 1.45 | 0.1208 |
| Challenger: venue only | 12 | 2 | 10 | 0 | 0 | 2 | 16.7% (5–45%) | 1.481 | 0.1234 |
| Challenger: rest only | 12 | 3 | 9 | 0 | 0 | 2 | 25.0% (9–53%) | 1.482 | 0.1235 |

Paired against the market, fixed pair (the market method's pair, same instant), per Sydney day (b - a; bootstrap 95% range).

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 12 | +0.0000 (+0.0000 to +0.0000) | -0.0833 (-0.2500 to +0.0000) | -0.0236 (-0.0642 to +0.0134) |
| Current v51 weights (in-sample) | 12 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0153 (-0.0406 to +0.0685) |
| Challenger: rest only | 12 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0121 (-0.0087 to +0.0402) |
| Challenger: venue only | 12 | +0.0000 (+0.0000 to +0.0000) | -0.0833 (-0.2500 to +0.0000) | -0.0005 (-0.0338 to +0.0290) |

Bet 1 calibration (Development days, end-to-end): predicted coverage band, slates, mean predicted, observed.

* Market only: 0.00–0.05: 1 slates, 3.9% vs 0%; 0.05–0.07: 5 slates, 6.2% vs 20%; 0.07–0.09: 6 slates, 7.9% vs 0%
* Current v51 weights (in-sample): 0.00–0.05: 2 slates, 4.5% vs 0%; 0.05–0.07: 4 slates, 6.3% vs 25%; 0.07–0.09: 6 slates, 8.0% vs 0%
* Bug-fix build (weights from earlier days): 0.00–0.05: 2 slates, 4.3% vs 0%; 0.05–0.07: 4 slates, 6.2% vs 25%; 0.07–0.09: 6 slates, 7.9% vs 0%
* Challenger: venue only: 0.00–0.05: 2 slates, 4.5% vs 0%; 0.05–0.07: 4 slates, 6.4% vs 25%; 0.07–0.09: 6 slates, 8.0% vs 0%
* Challenger: rest only: 0.00–0.05: 1 slates, 3.9% vs 0%; 0.05–0.07: 5 slates, 6.2% vs 20%; 0.07–0.09: 6 slates, 8.0% vs 0%

## Final segment (untouched): Bet 1, five lines (primary), end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.486 | 0.0694 |
| Current v51 weights (in-sample) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.493 | 0.0704 |
| Bug-fix build (weights from earlier days) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.497 | 0.071 |
| Challenger: venue only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.493 | 0.0704 |
| Challenger: rest only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.486 | 0.0694 |

## Final segment (untouched): Bet 2, ten lines, end-to-end (each method picks its own pair)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.878 | 0.1254 |
| Current v51 weights (in-sample) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.887 | 0.1267 |
| Bug-fix build (weights from earlier days) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.896 | 0.128 |
| Challenger: venue only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.887 | 0.1268 |
| Challenger: rest only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.881 | 0.1259 |

Paired against the market, end-to-end (each method picks its own pair), per Sydney day (b - a; bootstrap 95% range). End-to-end log-probability differences mix pair choice with score ranking; the fixed-pair table isolates score ranking.

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.6594 (-0.2580 to +2.2843) |
| Current v51 weights (in-sample) | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.7114 (-0.1712 to +2.3213) |
| Challenger: rest only | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | -0.0367 (-0.1507 to +0.0342) |
| Challenger: venue only | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.7167 (-0.1682 to +2.3266) |

## Final segment (untouched): Bet 1, five lines (primary), fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.486 | 0.0694 |
| Current v51 weights (in-sample) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.492 | 0.0702 |
| Bug-fix build (weights from earlier days) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.495 | 0.0707 |
| Challenger: venue only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.492 | 0.0703 |
| Challenger: rest only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.486 | 0.0694 |

## Final segment (untouched): Bet 2, ten lines, fixed pair (the market method's pair, same instant)

| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Market only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.878 | 0.1254 |
| Current v51 weights (in-sample) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.886 | 0.1265 |
| Bug-fix build (weights from earlier days) | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.892 | 0.1275 |
| Challenger: venue only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.886 | 0.1266 |
| Challenger: rest only | 7 | 0 | 7 | 0 | 0 | 0 | 0.0% (0–35%) | 0.877 | 0.1252 |

Paired against the market, fixed pair (the market method's pair, same instant), per Sydney day (b - a; bootstrap 95% range).

| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |
| --- | --- | --- | --- | --- |
| Bug-fix build (weights from earlier days) | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | -0.0066 (-0.1614 to +0.1616) |
| Current v51 weights (in-sample) | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | -0.0122 (-0.1746 to +0.1563) |
| Challenger: rest only | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | +0.0197 (-0.0023 to +0.0425) |
| Challenger: venue only | 7 | +0.0000 (+0.0000 to +0.0000) | +0.0000 (+0.0000 to +0.0000) | -0.0061 (-0.1696 to +0.1585) |

Bet 1 calibration (Final segment (untouched), end-to-end): predicted coverage band, slates, mean predicted, observed.

* Market only: 0.05–0.07: 4 slates, 6.3% vs 0%; 0.07–0.09: 3 slates, 7.8% vs 0%
* Current v51 weights (in-sample): 0.05–0.07: 3 slates, 6.1% vs 0%; 0.07–0.09: 3 slates, 7.3% vs 0%; 0.09–1.00: 1 slates, 9.0% vs 0%
* Bug-fix build (weights from earlier days): 0.05–0.07: 3 slates, 6.1% vs 0%; 0.07–0.09: 3 slates, 7.4% vs 0%; 0.09–1.00: 1 slates, 9.1% vs 0%
* Challenger: venue only: 0.05–0.07: 3 slates, 6.1% vs 0%; 0.07–0.09: 4 slates, 7.8% vs 0%
* Challenger: rest only: 0.05–0.07: 4 slates, 6.3% vs 0%; 0.07–0.09: 3 slates, 7.8% vs 0%

## Live frozen records (genuine pre-kickoff)

| Record | Settled | Wins | Pending | Void |
| --- | --- | --- | --- | --- |
| V47 pro five (sets) | 7 | 1 | 0 | 0 |
| Official daily pair (V48, big games from 11 Dec) | 4 | 0 | 0 | 0 |
| V49 challenger | 3 | 0 | 0 | 0 |
| V50 big-game double | 2 | 0 | 0 | 0 |
| V50 strong-team double | 2 | 1 | 0 | 0 |
| V50 Champions League Pro | 1 | 0 | 0 | 0 |
| V51 full evidence | 0 | 0 | 0 | 0 |
| V8 (original) | 22 | 1 | 0 | 0 |
| V25 | 22 | 2 | 0 | 0 |
| V45 daily selection | 5 | 1 | 0 | 0 |
| V47 Exact70 (many lines, a different bet) | 5 | 3 | 0 | 0 |

## Sources chosen per day (bug-fix build, nested on earlier days)

* from 2026-11-21: market_only_too_few_earlier_games
* from 2026-11-23: []
* from 2026-11-25: ['history', 'form', 'elo', 'draw']
* from 2026-11-27: ['draw']
* from 2026-11-28: ['history', 'draw']
* from 2026-11-29: ['history', 'venue', 'rest', 'draw', 'temperature']
* from 2026-11-30: ['history', 'venue', 'draw']
* from 2026-12-02: ['venue', 'draw']
* from 2026-12-03: ['history', 'venue']
* from 2026-12-04: ['history', 'venue', 'form', 'temperature']
* from 2026-12-05: ['venue', 'form', 'elo']
* from 2026-12-06: ['history', 'venue', 'form', 'rest']
* from 2026-12-08: ['history', 'venue', 'rest']
* from 2026-12-09: ['history', 'venue', 'temperature']
* from 2026-12-10: ['history', 'venue']
* from 2026-12-11: ['history', 'venue', 'rest']

