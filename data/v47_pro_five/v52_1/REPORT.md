# V52.1 research: every new component tested separately

Generated 2026-12-17T08:53:05.902109+00:00. 2873 test games on 20 walk-forward days (2026-11-27 to 2026-12-16); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2873 | 3.02346 |
| market_base | 2873 | 2.92665 |
| v51 | 2873 | 2.9258 |
| v52 | 2873 | 2.92415 |

* V52 over the market base: +0.00138 (-0.00081 to +0.00350), 20 days
* V52 over V51: +0.00173 (+0.00054 to +0.00307), 20 days
* V51 over the market base: -0.00036 (-0.00349 to +0.00254), 20 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 155 | -0.00013 (-0.00034 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00040 to +0.00297), 20 days | +0.00125 (-0.00104 to +0.00343), 20 days | -0.00033 (-0.00277 to +0.00178), 19 days | -0.000 (-0.001 to +0.000), 20 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 220 | -0.00005 (-0.00036 to +0.00024), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00051 to +0.00301), 20 days | +0.00133 (-0.00105 to +0.00364), 20 days | +0.00051 (-0.00270 to +0.00375), 19 days | -0.007 (-0.017 to +0.000), 20 days | p=0.875 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 307 | -0.00053 (-0.00146 to +0.00011), 20 days | -0.00150 (-0.00373 to +0.00000), 7 days | +0.00120 (+0.00038 to +0.00200), 20 days | +0.00085 (-0.00200 to +0.00348), 20 days | -0.00017 (-0.00480 to +0.00436), 19 days | -0.036 (-0.079 to -0.000), 20 days | p=0.96875 fail | no |
| Change-point aware strength (cp) | 155 | -0.00012 (-0.00032 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00162 (+0.00040 to +0.00298), 20 days | +0.00126 (-0.00102 to +0.00343), 20 days | -0.00030 (-0.00273 to +0.00183), 19 days | +0.002 (-0.002 to +0.006), 20 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00119 (-0.00292 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00054 (-0.00179 to +0.00250), 20 days | +0.00019 (-0.00232 to +0.00265), 20 days | -0.00248 (-0.00617 to +0.00000), 19 days | +0.027 (-0.054 to +0.121), 20 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00054 to +0.00307), 20 days | +0.00138 (-0.00081 to +0.00350), 20 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00054 to +0.00307), 20 days | +0.00138 (-0.00081 to +0.00350), 20 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1418 | -0.00065 (-0.00255 to +0.00089), 20 days | -0.00207 (-0.00675 to +0.00112), 7 days | +0.00109 (-0.00001 to +0.00217), 20 days | +0.00073 (-0.00299 to +0.00412), 20 days | -0.00268 (-0.01431 to +0.00589), 19 days | -0.019 (-0.075 to +0.030), 20 days | p=0.62305 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00035 (-0.00082 to +0.00002), 20 days; last-day parameters null
* oa: -0.00050 (-0.00120 to +0.00005), 20 days; last-day parameters null
* ss: -0.00044 (-0.00140 to +0.00028), 20 days; last-day parameters {"w": 0.03400245670300989}
* cp: -0.00033 (-0.00073 to +0.00001), 20 days; last-day parameters {"w": 0.004314461162369651}
* lhc: -0.00071 (-0.00382 to +0.00240), 20 days; last-day parameters {"d0": 0.16393, "d1": -0.24143, "d2": -0.10794, "z0": 0.03722, "z1": 0.03893, "z2": -0.01523, "t0": -0.01457, "t1": 0.01662, "t2": 0.08817}
* pi: -0.00011 (-0.00025 to +0.00000), 20 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00000 (-0.00001 to +0.00001), 20 days; last-day parameters null
* stack: -0.00102 (-0.00301 to +0.00062), 20 days; last-day parameters {"c_venue": 0.04282492644844068, "c_form": 0.027118476918758117}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1669 | 2.98413 | 2.9316 | 2.92947 |
| oa | 1669 | 2.98699 | 2.9316 | 2.92947 |
| ss | 1669 | 3.00146 | 2.9316 | 2.92947 |
| cp | 1669 | 2.98656 | 2.9316 | 2.92947 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 767/718.9 (2.08) | 767/699.8 (2.93) | 767/695.2 (3.15) | 767/691.6 (3.31) |
| all | 0-0 | 210/196.6 (1.0) | 210/191.9 (1.36) | 210/192.2 (1.33) | 210/191.2 (1.42) |
| development | draw | 528/498.6 (1.53) | 528/484.9 (2.27) | 528/476.4 (2.73) | 528/475.3 (2.78) |
| development | 0-0 | 149/136.6 (1.11) | 149/132.8 (1.47) | 149/131.3 (1.61) | 149/130.8 (1.65) |
| final | draw | 239/220.3 (1.46) | 239/215.0 (1.89) | 239/218.8 (1.58) | 239/216.3 (1.78) |
| final | 0-0 | 61/60.0 (0.13) | 61/59.2 (0.25) | 61/61.0 (0.01) | 61/60.3 (0.09) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/49.1 (0.96) | 55/48.8 (1.02) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.7 (0.4) | 13/11.7 (0.39) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 99/66.9 (4.7); 2.3-2.7: 279/247.0 (2.38); 2.7-3.1: 260/251.3 (0.63); 3.1-9: 129/126.4 (0.26)
* favourite margin: 0-0.15: 314/262.5 (3.73); 0.15-0.35: 270/246.5 (1.74); 0.35-0.6: 155/148.7 (0.59); 0.6-1.1: 28/34.0 (-1.12)
* Days with more draws than V52 expected: 14 of 20.
* Day-to-day clustering: chi-square 30.97 on 20 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 601/556.7 (z 2.17)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 219; gain vs V52: +0.00060 (+0.00000 to +0.00171), 3 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 134 | +0.210 | -0.0316 | 0.1376 | no |
| back_four_away | 397 | +0.039 | +0.0110 | 0.6468 | no |
| unsettled_formation | 308 | -0.034 | +0.0238 | 0.7182 | no |
| back_four_home | 403 | +0.053 | +0.0137 | 0.5336 | no |
| back_three_away | 140 | +0.244 | -0.0220 | 0.0932 | no |
| both_settled_formations | 229 | +0.261 | -0.0263 | 0.023 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 767 observed; the plain market expected 718.9, V52 691.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (601 v 579.6, z 1.03) while V52 is not (601 v 556.7, z 2.17): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

