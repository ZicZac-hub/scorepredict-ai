# V52.1 research: every new component tested separately

Generated 2026-12-12T23:42:49.342564+00:00. 2207 test games on 16 walk-forward days (2026-11-27 to 2026-12-12); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2207 | 3.02678 |
| market_base | 2207 | 2.93496 |
| v51 | 2207 | 2.9347 |
| v52 | 2207 | 2.93251 |

* V52 over the market base: +0.00035 (-0.00322 to +0.00362), 16 days
* V52 over V51: +0.00210 (+0.00040 to +0.00443), 16 days
* V51 over the market base: -0.00175 (-0.00731 to +0.00243), 16 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 713 | -0.00115 (-0.00247 to -0.00006), 16 days | -0.00148 (-0.00376 to +0.00003), 7 days | +0.00095 (-0.00056 to +0.00254), 16 days | -0.00080 (-0.00547 to +0.00331), 16 days | +0.00164 (-0.00288 to +0.00671), 16 days | -0.046 (-0.123 to +0.007), 16 days | p=0.85547 fail | no |
| Opponent-adjusted venue-split strength (oa) | 814 | -0.00150 (-0.00333 to -0.00006), 16 days | -0.00210 (-0.00571 to +0.00060), 7 days | +0.00060 (-0.00079 to +0.00197), 16 days | -0.00115 (-0.00633 to +0.00332), 16 days | +0.00096 (-0.00679 to +0.00871), 16 days | -0.058 (-0.140 to +0.008), 16 days | p=0.94531 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 882 | -0.00068 (-0.00258 to +0.00076), 16 days | -0.00183 (-0.00548 to +0.00097), 7 days | +0.00142 (+0.00026 to +0.00267), 16 days | -0.00033 (-0.00555 to +0.00386), 16 days | +0.00217 (-0.00387 to +0.00878), 16 days | -0.091 (-0.174 to -0.020), 16 days | p=0.82812 fail | no |
| Change-point aware strength (cp) | 750 | -0.00134 (-0.00247 to -0.00031), 16 days | -0.00153 (-0.00323 to -0.00019), 7 days | +0.00076 (-0.00078 to +0.00253), 16 days | -0.00099 (-0.00553 to +0.00306), 16 days | +0.00043 (-0.00474 to +0.00578), 16 days | -0.062 (-0.137 to +0.002), 16 days | p=0.98047 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00146 (-0.00353 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00064 (-0.00231 to +0.00364), 16 days | -0.00111 (-0.00483 to +0.00227), 16 days | -0.00293 (-0.00724 to +0.00000), 16 days | +0.063 (-0.054 to +0.207), 16 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00210 (+0.00040 to +0.00443), 16 days | +0.00035 (-0.00322 to +0.00362), 16 days | +0.00000 (+0.00000 to +0.00000), 16 days | +0.000 (+0.000 to +0.000), 16 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 16 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00210 (+0.00040 to +0.00443), 16 days | +0.00035 (-0.00322 to +0.00362), 16 days | +0.00000 (+0.00000 to +0.00000), 16 days | +0.000 (+0.000 to +0.000), 16 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1923 | -0.00119 (-0.00396 to +0.00085), 16 days | -0.00276 (-0.00812 to +0.00089), 7 days | +0.00091 (-0.00040 to +0.00235), 16 days | -0.00084 (-0.00687 to +0.00388), 16 days | -0.00727 (-0.02132 to +0.00333), 16 days | -0.077 (-0.228 to +0.063), 16 days | p=0.70947 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00081 (-0.00226 to +0.00054), 16 days; last-day parameters {"w": 0.03753103399122665}
* oa: -0.00106 (-0.00301 to +0.00060), 16 days; last-day parameters {"w": 0.07000907932086706}
* ss: -0.00073 (-0.00273 to +0.00102), 16 days; last-day parameters {"w": 0.06618846293292224}
* cp: -0.00075 (-0.00209 to +0.00057), 16 days; last-day parameters {"w": 0.025804126928313267}
* lhc: -0.00169 (-0.00476 to +0.00144), 16 days; last-day parameters {"d0": 0.13668, "d1": -0.16245, "d2": -0.12765, "z0": 0.05851, "z1": 0.00914, "z2": 0.02797, "t0": -0.00518, "t1": -0.03002, "t2": 0.06737}
* pi: +0.00000 (+0.00000 to +0.00000), 16 days; last-day parameters null
* ls: -0.00007 (-0.00022 to +0.00002), 16 days; last-day parameters null
* stack: -0.00202 (-0.00466 to -0.00000), 16 days; last-day parameters {"c_venue": 0.05298331766131362, "c_similar": 0.08334326977373584}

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
| hb | 1244 | 3.00174 | 2.96204 | 2.96036 |
| oa | 1244 | 3.00221 | 2.96204 | 2.96036 |
| ss | 1244 | 3.01262 | 2.96204 | 2.96036 |
| cp | 1244 | 3.00582 | 2.96204 | 2.96036 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 596/553.4 (2.11) | 596/538.3 (2.88) | 596/530.0 (3.31) | 596/528.3 (3.39) |
| all | 0-0 | 165/151.5 (1.14) | 165/147.6 (1.49) | 165/147.6 (1.49) | 165/146.7 (1.57) |
| development | draw | 222/223.1 (-0.08) | 222/217.3 (0.37) | 222/207.1 (1.18) | 222/207.7 (1.14) |
| development | 0-0 | 70/59.3 (1.44) | 70/58.1 (1.63) | 70/56.1 (1.93) | 70/56.1 (1.92) |
| final | draw | 374/330.3 (2.8) | 374/321.0 (3.42) | 374/322.8 (3.3) | 374/320.7 (3.45) |
| final | 0-0 | 95/92.2 (0.3) | 95/89.6 (0.6) | 95/91.5 (0.38) | 95/90.6 (0.49) |
| big_games | draw | 43/40.7 (0.42) | 43/40.0 (0.55) | 43/38.9 (0.76) | 43/38.6 (0.81) |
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
| back_four_home | 457 | +0.063 | +0.0572 | 0.4583 | no |
| back_three_away | 166 | +0.237 | +0.0006 | 0.0899 | no |
| unsettled_formation | 344 | -0.030 | +0.0251 | 0.7612 | no |
| back_four_away | 447 | +0.072 | +0.0516 | 0.4007 | no |
| both_settled_formations | 269 | +0.304 | +0.0540 | 0.0046 | significant |
| back_three_home | 156 | +0.272 | -0.0190 | 0.0508 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 596 observed; the plain market expected 553.4, V52 528.3. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (430 v 414.0, z 0.91) while V52 is not (430 v 393.3, z 2.13): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

