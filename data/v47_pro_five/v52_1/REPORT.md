# V52.1 research: every new component tested separately

Generated 2026-12-26T09:15:15.010735+00:00. 3498 test games on 29 walk-forward days (2026-11-27 to 2026-12-25); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3498 | 3.04966 |
| market_base | 3498 | 2.93959 |
| v51 | 3498 | 2.9401 |
| v52 | 3498 | 2.9385 |

* V52 over the market base: +0.00031 (-0.00122 to +0.00173), 29 days
* V52 over V51: +0.00137 (+0.00053 to +0.00231), 29 days
* V51 over the market base: -0.00106 (-0.00322 to +0.00085), 29 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 48 | -0.00003 (-0.00007 to +0.00000), 29 days | -0.00010 (-0.00031 to +0.00000), 7 days | +0.00135 (+0.00049 to +0.00229), 29 days | +0.00029 (-0.00125 to +0.00172), 29 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.003 (+0.000 to +0.010), 29 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 29 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00137 (+0.00053 to +0.00231), 29 days | +0.00031 (-0.00122 to +0.00173), 29 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 29 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 124 | +0.00003 (-0.00015 to +0.00021), 29 days | +0.00014 (-0.00062 to +0.00087), 7 days | +0.00141 (+0.00055 to +0.00235), 29 days | +0.00034 (-0.00125 to +0.00184), 29 days | -0.00007 (-0.00020 to +0.00000), 24 days | +0.005 (+0.000 to +0.015), 29 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 101 | +0.00002 (-0.00014 to +0.00020), 29 days | +0.00009 (-0.00056 to +0.00084), 7 days | +0.00139 (+0.00056 to +0.00232), 29 days | +0.00033 (-0.00120 to +0.00177), 29 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.009 (+0.000 to +0.023), 29 days | p=0.75 fail | no |
| Conditional low/high-goal calibration (lhc) | 334 | -0.00093 (-0.00209 to -0.00007), 29 days | -0.00092 (-0.00277 to +0.00000), 7 days | +0.00045 (-0.00112 to +0.00183), 29 days | -0.00061 (-0.00256 to +0.00107), 29 days | -0.00159 (-0.00412 to +0.00000), 24 days | -0.025 (-0.162 to +0.077), 29 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 29 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00137 (+0.00053 to +0.00231), 29 days | +0.00031 (-0.00122 to +0.00173), 29 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 29 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 29 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00137 (+0.00053 to +0.00231), 29 days | +0.00031 (-0.00122 to +0.00173), 29 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 29 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 911 | -0.00003 (-0.00071 to +0.00063), 29 days | +0.00028 (-0.00094 to +0.00205), 7 days | +0.00135 (+0.00032 to +0.00236), 29 days | +0.00029 (-0.00159 to +0.00203), 29 days | -0.00052 (-0.00232 to +0.00093), 24 days | +0.007 (-0.011 to +0.027), 29 days | p=0.72559 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00011 (-0.00022 to -0.00001), 29 days; last-day parameters {"w": 0.01933417561960918}
* oa: -0.00019 (-0.00045 to +0.00001), 29 days; last-day parameters {"w": 0.024096019310615373}
* ss: -0.00001 (-0.00046 to +0.00040), 29 days; last-day parameters {"w": 0.045594581298090256}
* cp: -0.00002 (-0.00022 to +0.00019), 29 days; last-day parameters {"w": 0.03847895895821297}
* lhc: -0.00108 (-0.00309 to +0.00098), 29 days; last-day parameters {"d0": 0.11067, "d1": -0.09005, "d2": -0.09114, "z0": -0.03255, "z1": 0.09592, "z2": 0.08221, "t0": 0.03166, "t1": -0.0062, "t2": 0.07644}
* pi: +0.00012 (-0.00004 to +0.00034), 29 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00002 to +0.00001), 29 days; last-day parameters null
* stack: -0.00079 (-0.00246 to +0.00052), 29 days; last-day parameters {"ss": 0.008912821328161834, "c_venue": 0.03747547246808449, "c_similar": 0.0201074114343585}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2467 | 2.98871 | 2.93793 | 2.93761 |
| oa | 2467 | 2.99319 | 2.93793 | 2.93761 |
| ss | 2467 | 3.00504 | 2.93793 | 2.93761 |
| cp | 2467 | 2.98801 | 2.93793 | 2.93761 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 920/876.1 (1.72) | 920/861.8 (2.3) | 920/864.4 (2.19) | 920/858.8 (2.42) |
| all | 0-0 | 245/241.4 (0.24) | 245/242.5 (0.16) | 245/244.8 (0.01) | 245/244.1 (0.06) |
| development | draw | 675/633.1 (1.93) | 675/622.2 (2.45) | 675/622.1 (2.45) | 675/618.6 (2.62) |
| development | 0-0 | 185/170.1 (1.19) | 185/171.4 (1.08) | 185/172.4 (1.0) | 185/172.2 (1.01) |
| final | draw | 245/243.0 (0.15) | 245/239.6 (0.41) | 245/242.3 (0.2) | 245/240.2 (0.36) |
| final | 0-0 | 60/71.3 (-1.41) | 60/71.2 (-1.39) | 60/72.3 (-1.52) | 60/71.9 (-1.47) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.1 (0.13) | 64/62.6 (0.2) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.2 (-0.04) | 15/15.1 (-0.03) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 134/117.7 (1.81); 2.3-2.7: 316/290.6 (1.75); 2.7-3.1: 307/297.3 (0.65); 3.1-9: 163/153.2 (0.88)
* favourite margin: 0-0.15: 380/330.8 (3.18); 0.15-0.35: 322/309.3 (0.84); 0.35-0.6: 182/177.5 (0.38); 0.6-1.1: 36/41.1 (-0.87)
* Days with more draws than V52 expected: 18 of 29.
* Day-to-day clustering: chi-square 33.64 on 29 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 784/752.0 (z 1.35)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1253; gain vs V52: +0.00086 (-0.00037 to +0.00203), 12 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 196 | +0.211 | -0.0209 | 0.0644 | no |
| back_four_away | 576 | +0.016 | +0.0367 | 0.8252 | no |
| unsettled_formation | 453 | +0.033 | +0.0441 | 0.6779 | no |
| back_four_home | 578 | +0.061 | +0.0433 | 0.4094 | no |
| both_settled_formations | 321 | +0.193 | +0.0030 | 0.0581 | no |
| back_three_away | 198 | +0.342 | -0.0009 | 0.0075 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): oa, pi, ls. Draws: 920 observed; the plain market expected 876.1, V52 858.8. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (784 v 766.8, z 0.72) while V52 is not (784 v 752.0, z 1.35): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

