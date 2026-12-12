# V52.1 research: every new component tested separately

Generated 2026-12-12T22:40:03.179094+00:00. 2207 test games on 16 walk-forward days (2026-11-27 to 2026-12-12); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2207 | 3.02678 |
| market_base | 2207 | 2.93496 |
| v51 | 2207 | 2.93473 |
| v52 | 2207 | 2.93253 |

* V52 over the market base: +0.00031 (-0.00324 to +0.00358), 16 days
* V52 over V51: +0.00212 (+0.00042 to +0.00444), 16 days
* V51 over the market base: -0.00181 (-0.00733 to +0.00236), 16 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 713 | -0.00115 (-0.00248 to -0.00005), 16 days | -0.00148 (-0.00378 to +0.00005), 7 days | +0.00097 (-0.00054 to +0.00253), 16 days | -0.00084 (-0.00550 to +0.00324), 16 days | +0.00163 (-0.00289 to +0.00670), 16 days | -0.048 (-0.125 to +0.003), 16 days | p=0.85547 fail | no |
| Opponent-adjusted venue-split strength (oa) | 814 | -0.00150 (-0.00335 to -0.00006), 16 days | -0.00210 (-0.00574 to +0.00062), 7 days | +0.00062 (-0.00077 to +0.00199), 16 days | -0.00119 (-0.00635 to +0.00328), 16 days | +0.00095 (-0.00684 to +0.00871), 16 days | -0.056 (-0.139 to +0.010), 16 days | p=0.94531 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 882 | -0.00068 (-0.00258 to +0.00076), 16 days | -0.00183 (-0.00551 to +0.00099), 7 days | +0.00144 (+0.00028 to +0.00267), 16 days | -0.00037 (-0.00562 to +0.00383), 16 days | +0.00217 (-0.00388 to +0.00878), 16 days | -0.095 (-0.179 to -0.022), 16 days | p=0.82812 fail | no |
| Change-point aware strength (cp) | 750 | -0.00134 (-0.00247 to -0.00030), 16 days | -0.00153 (-0.00325 to -0.00019), 7 days | +0.00078 (-0.00076 to +0.00253), 16 days | -0.00103 (-0.00555 to +0.00302), 16 days | +0.00042 (-0.00476 to +0.00577), 16 days | -0.062 (-0.137 to +0.002), 16 days | p=0.98047 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00146 (-0.00353 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00066 (-0.00228 to +0.00365), 16 days | -0.00115 (-0.00485 to +0.00223), 16 days | -0.00293 (-0.00724 to +0.00000), 16 days | +0.063 (-0.054 to +0.207), 16 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00212 (+0.00042 to +0.00444), 16 days | +0.00031 (-0.00324 to +0.00358), 16 days | +0.00000 (+0.00000 to +0.00000), 16 days | +0.000 (+0.000 to +0.000), 16 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00212 (+0.00042 to +0.00444), 16 days | +0.00031 (-0.00324 to +0.00358), 16 days | +0.00000 (+0.00000 to +0.00000), 16 days | +0.000 (+0.000 to +0.000), 16 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1923 | -0.00119 (-0.00396 to +0.00086), 16 days | -0.00275 (-0.00814 to +0.00090), 7 days | +0.00094 (-0.00037 to +0.00238), 16 days | -0.00087 (-0.00691 to +0.00384), 16 days | -0.00728 (-0.02132 to +0.00332), 16 days | -0.077 (-0.228 to +0.063), 16 days | p=0.70947 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00081 (-0.00226 to +0.00054), 16 days; last-day parameters {"w": 0.03768585962272482}
* oa: -0.00106 (-0.00302 to +0.00060), 16 days; last-day parameters {"w": 0.0701890852062888}
* ss: -0.00073 (-0.00274 to +0.00102), 16 days; last-day parameters {"w": 0.06625771791613215}
* cp: -0.00075 (-0.00209 to +0.00058), 16 days; last-day parameters {"w": 0.025946896465213372}
* lhc: -0.00169 (-0.00476 to +0.00143), 16 days; last-day parameters {"d0": 0.13668, "d1": -0.16248, "d2": -0.12764, "z0": 0.0585, "z1": 0.00912, "z2": 0.02802, "t0": -0.00509, "t1": -0.03008, "t2": 0.06715}
* pi: +0.00000 (+0.00000 to +0.00000), 16 days; last-day parameters null
* ls: -0.00007 (-0.00022 to +0.00002), 16 days; last-day parameters null
* stack: -0.00202 (-0.00468 to +0.00001), 16 days; last-day parameters {"c_venue": 0.0528311199921474, "c_similar": 0.08380046926317979}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive
* oa: range_above_zero, holm, final_days_positive
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1244 | 3.00173 | 2.96204 | 2.96039 |
| oa | 1244 | 3.0022 | 2.96204 | 2.96039 |
| ss | 1244 | 3.01262 | 2.96204 | 2.96039 |
| cp | 1244 | 3.00582 | 2.96204 | 2.96039 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 596/553.4 (2.11) | 596/538.3 (2.88) | 596/530.0 (3.31) | 596/528.3 (3.39) |
| all | 0-0 | 165/151.5 (1.14) | 165/147.6 (1.49) | 165/147.6 (1.5) | 165/146.7 (1.58) |
| development | draw | 222/223.1 (-0.08) | 222/217.3 (0.37) | 222/207.1 (1.18) | 222/207.7 (1.14) |
| development | 0-0 | 70/59.3 (1.44) | 70/58.1 (1.63) | 70/56.1 (1.93) | 70/56.1 (1.92) |
| final | draw | 374/330.3 (2.8) | 374/321.0 (3.42) | 374/322.8 (3.3) | 374/320.7 (3.45) |
| final | 0-0 | 95/92.2 (0.3) | 95/89.6 (0.6) | 95/91.5 (0.38) | 95/90.6 (0.49) |
| big_games | draw | 43/40.7 (0.42) | 43/40.0 (0.55) | 43/38.9 (0.75) | 43/38.6 (0.81) |
| big_games | 0-0 | 11/9.3 (0.59) | 11/9.4 (0.52) | 11/9.3 (0.59) | 11/9.3 (0.59) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 66/50.2 (2.68); 2.3-2.7: 217/188.1 (2.46); 2.7-3.1: 210/194.1 (1.31); 3.1-9: 103/96.0 (0.8)
* favourite margin: 0-0.15: 232/198.9 (2.75); 0.15-0.35: 218/191.7 (2.2); 0.35-0.6: 125/111.6 (1.43); 0.6-1.1: 21/26.2 (-1.09)
* Days with more draws than V52 expected: 12 of 16.
* Day-to-day clustering: chi-square 30.26 on 16 days (draws cluster by day).
* Without the day with the largest excess (2026-12-06): V52 430/393.3 (z 2.13)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 0; gain vs V52: n/a; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 457 | +0.063 | +0.0572 | 0.4579 | no |
| back_three_away | 166 | +0.237 | +0.0006 | 0.0899 | no |
| unsettled_formation | 344 | -0.030 | +0.0251 | 0.7612 | no |
| back_four_away | 447 | +0.072 | +0.0516 | 0.4004 | no |
| both_settled_formations | 269 | +0.304 | +0.0539 | 0.0046 | significant |
| back_three_home | 156 | +0.272 | -0.0190 | 0.0508 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 596 observed; the plain market expected 553.4, V52 528.3. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (430 v 414.0, z 0.91) while V52 is not (430 v 393.3, z 2.13): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

