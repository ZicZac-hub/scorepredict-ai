# V52.1 research: every new component tested separately

Generated 2026-12-21T09:53:04.975762+00:00. 3076 test games on 24 walk-forward days (2026-11-27 to 2026-12-20); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3076 | 3.06857 |
| market_base | 3076 | 2.95244 |
| v51 | 3076 | 2.95254 |
| v52 | 3076 | 2.95075 |

* V52 over the market base: +0.00058 (-0.00122 to +0.00225), 24 days
* V52 over V51: +0.00176 (+0.00089 to +0.00274), 24 days
* V51 over the market base: -0.00118 (-0.00360 to +0.00089), 24 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00176 (+0.00089 to +0.00274), 24 days | +0.00058 (-0.00122 to +0.00225), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 36 | -0.00002 (-0.00006 to +0.00000), 24 days | -0.00007 (-0.00020 to +0.00000), 7 days | +0.00174 (+0.00088 to +0.00273), 24 days | +0.00056 (-0.00125 to +0.00222), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 62 | -0.00007 (-0.00022 to +0.00000), 24 days | -0.00025 (-0.00075 to +0.00000), 7 days | +0.00169 (+0.00082 to +0.00268), 24 days | +0.00051 (-0.00134 to +0.00220), 24 days | -0.00029 (-0.00087 to +0.00000), 22 days | -0.006 (-0.019 to +0.000), 24 days | p=1.0 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00176 (+0.00089 to +0.00274), 24 days | +0.00058 (-0.00122 to +0.00225), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00091 (-0.00224 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00085 (-0.00086 to +0.00238), 24 days | -0.00032 (-0.00250 to +0.00164), 24 days | -0.00191 (-0.00486 to +0.00000), 22 days | +0.038 (-0.020 to +0.114), 24 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00176 (+0.00089 to +0.00274), 24 days | +0.00058 (-0.00122 to +0.00225), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 45 | -0.00001 (-0.00002 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00176 (+0.00089 to +0.00274), 24 days | +0.00058 (-0.00124 to +0.00225), 24 days | +0.00000 (+0.00000 to +0.00001), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 942 | -0.00040 (-0.00211 to +0.00095), 24 days | +0.00014 (-0.00227 to +0.00223), 7 days | +0.00136 (+0.00022 to +0.00246), 24 days | +0.00018 (-0.00292 to +0.00288), 24 days | +0.00037 (-0.00388 to +0.00573), 22 days | -0.039 (-0.112 to +0.023), 24 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00004 to +0.00000), 24 days; last-day parameters null
* oa: -0.00017 (-0.00035 to -0.00005), 24 days; last-day parameters null
* ss: -0.00017 (-0.00047 to +0.00009), 24 days; last-day parameters {"w": 0.008282056829585249}
* cp: -0.00002 (-0.00006 to +0.00000), 24 days; last-day parameters null
* lhc: -0.00149 (-0.00412 to +0.00140), 24 days; last-day parameters {"d0": 0.11034, "d1": -0.15424, "d2": -0.06492, "z0": 0.03544, "z1": 0.09915, "z2": 0.04022, "t0": -0.00099, "t1": 0.04163, "t2": 0.04167}
* pi: +0.00000 (+0.00000 to +0.00000), 24 days; last-day parameters null
* ls: -0.00002 (-0.00005 to +0.00001), 24 days; last-day parameters null
* stack: -0.00089 (-0.00275 to +0.00067), 24 days; last-day parameters {"c_venue": 0.04265167505032188}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2065 | 3.01335 | 2.9574 | 2.95649 |
| oa | 2065 | 3.01723 | 2.9574 | 2.95649 |
| ss | 2065 | 3.03197 | 2.9574 | 2.95649 |
| cp | 2065 | 3.01263 | 2.9574 | 2.95649 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 808/766.8 (1.73) | 808/747.6 (2.55) | 808/757.2 (2.14) | 808/749.8 (2.46) |
| all | 0-0 | 211/205.9 (0.37) | 211/202.0 (0.66) | 211/206.0 (0.36) | 211/204.1 (0.5) |
| development | draw | 604/561.9 (2.06) | 604/547.2 (2.81) | 604/544.0 (2.97) | 604/542.2 (3.06) |
| development | 0-0 | 166/150.2 (1.34) | 166/147.4 (1.59) | 166/147.5 (1.58) | 166/147.2 (1.61) |
| final | draw | 204/205.0 (-0.08) | 204/200.5 (0.29) | 204/213.1 (-0.73) | 204/207.6 (-0.29) |
| final | 0-0 | 45/55.7 (-1.5) | 45/54.6 (-1.35) | 45/58.4 (-1.83) | 45/56.9 (-1.65) |
| big_games | draw | 62/59.3 (0.41) | 62/58.2 (0.57) | 62/58.9 (0.47) | 62/58.3 (0.56) |
| big_games | 0-0 | 15/13.5 (0.43) | 15/13.7 (0.37) | 15/13.9 (0.31) | 15/13.8 (0.32) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 73/61.9 (1.69); 2.3-2.7: 294/263.4 (2.21); 2.7-3.1: 294/283.7 (0.7); 3.1-9: 147/140.8 (0.59)
* favourite margin: 0-0.15: 337/288.0 (3.39); 0.15-0.35: 283/271.5 (0.81); 0.35-0.6: 156/156.1 (-0.01); 0.6-1.1: 32/34.3 (-0.42)
* Days with more draws than V52 expected: 15 of 24.
* Day-to-day clustering: chi-square 28.01 on 24 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 671/643.4 (z 1.26)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 829; gain vs V52: +0.00055 (-0.00073 to +0.00198), 7 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 175 | +0.258 | -0.0276 | 0.0362 | no |
| back_four_away | 486 | +0.004 | +0.0335 | 0.955 | no |
| unsettled_formation | 392 | +0.014 | +0.0441 | 0.8719 | no |
| back_four_home | 495 | +0.038 | +0.0424 | 0.6364 | no |
| both_settled_formations | 278 | +0.210 | -0.0041 | 0.0525 | no |
| back_three_away | 184 | +0.335 | -0.0008 | 0.0124 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi. Draws: 808 observed; the plain market expected 766.8, V52 749.8. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (671 v 657.0, z 0.63) while V52 is not (671 v 643.4, z 1.26): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

