# V52.1 research: every new component tested separately

Generated 2026-12-16T23:56:11.621962+00:00. 2865 test games on 20 walk-forward days (2026-11-27 to 2026-12-16); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2865 | 3.02536 |
| market_base | 2865 | 2.92825 |
| v51 | 2865 | 2.92761 |
| v52 | 2865 | 2.92582 |

* V52 over the market base: +0.00135 (-0.00085 to +0.00341), 20 days
* V52 over V51: +0.00186 (+0.00058 to +0.00333), 20 days
* V51 over the market base: -0.00052 (-0.00374 to +0.00235), 20 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 155 | -0.00014 (-0.00039 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00172 (+0.00044 to +0.00320), 20 days | +0.00121 (-0.00106 to +0.00334), 20 days | -0.00040 (-0.00320 to +0.00198), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 220 | -0.00004 (-0.00040 to +0.00030), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00182 (+0.00056 to +0.00329), 20 days | +0.00130 (-0.00105 to +0.00357), 20 days | +0.00057 (-0.00305 to +0.00417), 19 days | -0.008 (-0.024 to +0.004), 20 days | p=0.875 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 307 | -0.00057 (-0.00157 to +0.00011), 20 days | -0.00161 (-0.00403 to +0.00000), 7 days | +0.00130 (+0.00042 to +0.00212), 20 days | +0.00078 (-0.00216 to +0.00343), 20 days | -0.00023 (-0.00512 to +0.00449), 19 days | -0.029 (-0.071 to -0.000), 20 days | p=0.96875 fail | no |
| Change-point aware strength (cp) | 155 | -0.00013 (-0.00036 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00046 to +0.00320), 20 days | +0.00122 (-0.00104 to +0.00334), 20 days | -0.00037 (-0.00313 to +0.00203), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00119 (-0.00292 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00067 (-0.00171 to +0.00272), 20 days | +0.00015 (-0.00234 to +0.00254), 20 days | -0.00248 (-0.00617 to +0.00000), 19 days | +0.027 (-0.054 to +0.121), 20 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00186 (+0.00058 to +0.00333), 20 days | +0.00135 (-0.00085 to +0.00341), 20 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 79 | +0.00000 (-0.00001 to +0.00001), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00186 (+0.00058 to +0.00334), 20 days | +0.00135 (-0.00085 to +0.00341), 20 days | +0.00005 (+0.00000 to +0.00013), 19 days | +0.000 (+0.000 to +0.001), 20 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 1410 | -0.00063 (-0.00259 to +0.00096), 20 days | -0.00208 (-0.00694 to +0.00119), 7 days | +0.00124 (+0.00012 to +0.00235), 20 days | +0.00072 (-0.00309 to +0.00411), 20 days | -0.00279 (-0.01459 to +0.00585), 19 days | -0.018 (-0.088 to +0.043), 20 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00040 (-0.00098 to +0.00004), 20 days; last-day parameters null
* oa: -0.00054 (-0.00135 to +0.00009), 20 days; last-day parameters {"w": 0.003304170169880701}
* ss: -0.00045 (-0.00149 to +0.00032), 20 days; last-day parameters {"w": 0.036157322302666994}
* cp: -0.00037 (-0.00085 to +0.00005), 20 days; last-day parameters {"w": 0.008927940896488207}
* lhc: -0.00071 (-0.00382 to +0.00238), 20 days; last-day parameters {"d0": 0.16584, "d1": -0.23795, "d2": -0.11079, "z0": 0.03615, "z1": 0.0395, "z2": -0.01422, "t0": -0.01734, "t1": 0.01673, "t2": 0.0859}
* pi: -0.00009 (-0.00025 to +0.00002), 20 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00002 (-0.00007 to +0.00002), 20 days; last-day parameters null
* stack: -0.00104 (-0.00307 to +0.00064), 20 days; last-day parameters {"c_venue": 0.04507005749893891, "c_form": 0.02738237601669129, "c_similar": 0.0011464756364236153}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1664 | 2.98564 | 2.93366 | 2.93167 |
| oa | 1664 | 2.98839 | 2.93366 | 2.93167 |
| ss | 1664 | 3.00308 | 2.93366 | 2.93167 |
| cp | 1664 | 2.98803 | 2.93366 | 2.93167 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 766/717.3 (2.12) | 766/698.2 (2.97) | 766/692.0 (3.25) | 766/689.1 (3.38) |
| all | 0-0 | 210/196.1 (1.03) | 210/191.5 (1.39) | 210/191.4 (1.4) | 210/190.5 (1.47) |
| development | draw | 528/498.6 (1.53) | 528/484.9 (2.27) | 528/476.1 (2.75) | 528/475.2 (2.79) |
| development | 0-0 | 149/136.6 (1.11) | 149/132.8 (1.47) | 149/131.2 (1.62) | 149/130.8 (1.66) |
| final | draw | 238/218.6 (1.52) | 238/213.4 (1.95) | 238/215.9 (1.74) | 238/213.9 (1.91) |
| final | 0-0 | 61/59.6 (0.19) | 61/58.7 (0.31) | 61/60.2 (0.1) | 61/59.7 (0.17) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/49.0 (0.98) | 55/48.7 (1.02) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.7 (0.4) | 13/11.7 (0.39) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 98/65.7 (4.76); 2.3-2.7: 277/244.5 (2.43); 2.7-3.1: 260/251.4 (0.63); 3.1-9: 131/127.5 (0.35)
* favourite margin: 0-0.15: 312/261.6 (3.65); 0.15-0.35: 274/245.8 (2.09); 0.35-0.6: 149/146.8 (0.21); 0.6-1.1: 31/35.0 (-0.72)
* Days with more draws than V52 expected: 14 of 20.
* Day-to-day clustering: chi-square 30.93 on 20 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 600/554.2 (z 2.24)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 211; gain vs V52: +0.00047 (-0.00019 to +0.00128), 3 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 132 | +0.220 | -0.0282 | 0.1235 | no |
| back_four_away | 393 | +0.032 | +0.0141 | 0.7073 | no |
| unsettled_formation | 305 | -0.041 | +0.0265 | 0.6558 | no |
| back_four_home | 401 | +0.041 | +0.0157 | 0.6267 | no |
| back_three_away | 140 | +0.236 | -0.0211 | 0.1042 | no |
| both_settled_formations | 228 | +0.255 | -0.0241 | 0.0273 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ls improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 766 observed; the plain market expected 717.3, V52 689.1. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (600 v 577.9, z 1.07) while V52 is not (600 v 554.2, z 2.24): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

