# V52.1 research: every new component tested separately

Generated 2026-12-22T09:40:38.983999+00:00. 3319 test games on 25 walk-forward days (2026-11-27 to 2026-12-21); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3319 | 3.05724 |
| market_base | 3319 | 2.94111 |
| v51 | 3319 | 2.94155 |
| v52 | 3319 | 2.93982 |

* V52 over the market base: +0.00055 (-0.00098 to +0.00199), 25 days
* V52 over V51: +0.00167 (+0.00084 to +0.00261), 25 days
* V51 over the market base: -0.00112 (-0.00318 to +0.00066), 25 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00082 (-0.00202 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00086 (-0.00080 to +0.00223), 25 days | -0.00026 (-0.00216 to +0.00144), 25 days | -0.00166 (-0.00442 to +0.00000), 23 days | +0.036 (-0.011 to +0.107), 25 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00084 to +0.00261), 25 days | +0.00055 (-0.00098 to +0.00199), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 785 | -0.00014 (-0.00089 to +0.00049), 25 days | -0.00045 (-0.00296 to +0.00185), 7 days | +0.00153 (+0.00048 to +0.00260), 25 days | +0.00041 (-0.00142 to +0.00210), 25 days | -0.00058 (-0.00260 to +0.00101), 23 days | -0.013 (-0.049 to +0.010), 25 days | p=0.85547 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00016 (-0.00030 to -0.00005), 25 days; last-day parameters null
* oa: -0.00025 (-0.00056 to -0.00001), 25 days; last-day parameters null
* ss: -0.00015 (-0.00061 to +0.00025), 25 days; last-day parameters {"w": 0.021830965676105308}
* cp: -0.00013 (-0.00031 to +0.00001), 25 days; last-day parameters {"w": 0.010212286040223135}
* lhc: -0.00135 (-0.00348 to +0.00087), 25 days; last-day parameters {"d0": 0.10974, "d1": -0.12185, "d2": -0.08309, "z0": -0.03229, "z1": 0.14821, "z2": 0.02636, "t0": 0.04169, "t1": -0.04601, "t2": 0.05131}
* pi: -0.00002 (-0.00007 to +0.00000), 25 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00004 to +0.00001), 25 days; last-day parameters null
* stack: -0.00093 (-0.00281 to +0.00058), 25 days; last-day parameters {"c_venue": 0.02209277612218207, "c_similar": 0.03314004875322109}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2292 | 2.9928 | 2.93989 | 2.93935 |
| oa | 2292 | 2.99686 | 2.93989 | 2.93935 |
| ss | 2292 | 3.01063 | 2.93989 | 2.93935 |
| cp | 2292 | 2.99231 | 2.93989 | 2.93935 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 875/830.6 (1.79) | 875/816.8 (2.36) | 875/824.5 (2.04) | 875/817.3 (2.34) |
| all | 0-0 | 235/226.5 (0.59) | 235/227.6 (0.51) | 235/231.2 (0.26) | 235/230.0 (0.34) |
| development | draw | 624/583.1 (1.97) | 624/572.8 (2.48) | 624/569.1 (2.66) | 624/567.2 (2.76) |
| development | 0-0 | 168/155.4 (1.05) | 168/156.7 (0.94) | 168/156.6 (0.95) | 168/156.8 (0.93) |
| final | draw | 251/247.5 (0.26) | 251/244.0 (0.52) | 251/255.4 (-0.32) | 251/250.2 (0.06) |
| final | 0-0 | 67/71.1 (-0.5) | 67/70.9 (-0.49) | 67/74.6 (-0.92) | 67/73.3 (-0.77) |
| big_games | draw | 64/63.2 (0.12) | 64/62.2 (0.26) | 64/62.8 (0.18) | 64/62.2 (0.26) |
| big_games | 0-0 | 15/14.5 (0.14) | 15/14.8 (0.05) | 15/15.1 (-0.03) | 15/15.0 (-0.01) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 121/102.9 (2.14); 2.3-2.7: 307/277.9 (2.04); 2.7-3.1: 292/288.1 (0.26); 3.1-9: 155/148.3 (0.61)
* favourite margin: 0-0.15: 364/317.8 (3.05); 0.15-0.35: 305/293.8 (0.76); 0.35-0.6: 172/168.0 (0.35); 0.6-1.1: 34/37.7 (-0.65)
* Days with more draws than V52 expected: 15 of 25.
* Day-to-day clustering: chi-square 27.12 on 25 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 738/710.1 (z 1.21)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1072; gain vs V52: +0.00063 (-0.00008 to +0.00147), 8 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 188 | +0.217 | -0.0236 | 0.0619 | no |
| back_four_away | 539 | -0.004 | +0.0318 | 0.9564 | no |
| unsettled_formation | 426 | +0.045 | +0.0461 | 0.5811 | no |
| back_four_home | 545 | +0.052 | +0.0384 | 0.4892 | no |
| both_settled_formations | 307 | +0.164 | -0.0102 | 0.1091 | no |
| back_three_away | 194 | +0.369 | -0.0032 | 0.0045 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, oa, ss, cp, pi, ls. Draws: 875 observed; the plain market expected 830.6, V52 817.3. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (738 v 720.8, z 0.74) while V52 is not (738 v 710.1, z 1.21): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

