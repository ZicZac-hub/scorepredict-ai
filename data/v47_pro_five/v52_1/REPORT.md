# V52.1 research: every new component tested separately

Generated 2026-12-31T21:27:42.729813+00:00. 4078 test games on 35 walk-forward days (2026-11-27 to 2026-12-31); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4078 | 3.04962 |
| market_base | 4078 | 2.92937 |
| v51 | 4078 | 2.92974 |
| v52 | 4078 | 2.92792 |

* V52 over the market base: +0.00064 (-0.00077 to +0.00212), 35 days
* V52 over V51: +0.00164 (+0.00089 to +0.00241), 35 days
* V51 over the market base: -0.00099 (-0.00276 to +0.00075), 35 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00089 to +0.00241), 35 days | +0.00064 (-0.00077 to +0.00212), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00002 (-0.00007 to +0.00000), 35 days | -0.00012 (-0.00035 to +0.00000), 7 days | +0.00161 (+0.00086 to +0.00238), 35 days | +0.00062 (-0.00082 to +0.00211), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 466 | +0.00001 (-0.00013 to +0.00013), 35 days | -0.00026 (-0.00078 to +0.00016), 7 days | +0.00165 (+0.00092 to +0.00240), 35 days | +0.00065 (-0.00081 to +0.00217), 35 days | -0.00027 (-0.00070 to +0.00002), 29 days | -0.005 (-0.017 to +0.006), 35 days | p=0.34375 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00089 to +0.00241), 35 days | +0.00064 (-0.00077 to +0.00212), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00071 (-0.00171 to +0.00002), 35 days | +0.00040 (+0.00000 to +0.00120), 7 days | +0.00093 (-0.00043 to +0.00210), 35 days | -0.00006 (-0.00184 to +0.00168), 35 days | -0.00138 (-0.00365 to -0.00002), 29 days | -0.003 (-0.115 to +0.083), 35 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00089 to +0.00241), 35 days | +0.00064 (-0.00077 to +0.00212), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00089 to +0.00241), 35 days | +0.00064 (-0.00077 to +0.00212), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1867 | -0.00040 (-0.00153 to +0.00049), 35 days | -0.00100 (-0.00179 to -0.00030), 7 days | +0.00124 (+0.00046 to +0.00203), 35 days | +0.00024 (-0.00203 to +0.00236), 35 days | -0.00070 (-0.00423 to +0.00324), 29 days | -0.036 (-0.085 to +0.010), 35 days | p=0.74828 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00005 to -0.00000), 35 days; last-day parameters null
* oa: -0.00009 (-0.00018 to -0.00002), 35 days; last-day parameters null
* ss: -0.00009 (-0.00035 to +0.00018), 35 days; last-day parameters {"w": 0.019117804561229124}
* cp: -0.00003 (-0.00016 to +0.00011), 35 days; last-day parameters {"w": 0.0185137227610624}
* lhc: -0.00066 (-0.00247 to +0.00131), 35 days; last-day parameters {"d0": 0.10428, "d1": -0.1001, "d2": -0.06436, "z0": -0.02714, "z1": 0.03686, "z2": 0.06773, "t0": -0.00403, "t1": -0.00867, "t2": 0.14677}
* pi: -0.00016 (-0.00068 to +0.00022), 35 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 35 days; last-day parameters null
* stack: -0.00063 (-0.00187 to +0.00050), 35 days; last-day parameters {"c_venue": 0.03811818644379544}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 3038 | 2.97531 | 2.9237 | 2.92286 |
| oa | 3038 | 2.97932 | 2.9237 | 2.92286 |
| ss | 3038 | 2.99093 | 2.9237 | 2.92286 |
| cp | 3038 | 2.9732 | 2.9237 | 2.92286 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1077/1022.7 (1.97) | 1077/1006.3 (2.58) | 1077/1010.0 (2.45) | 1077/1003.2 (2.7) |
| all | 0-0 | 295/284.4 (0.66) | 295/286.0 (0.56) | 295/288.9 (0.37) | 295/288.2 (0.42) |
| development | draw | 909/862.8 (1.83) | 909/848.7 (2.4) | 909/851.7 (2.27) | 909/846.1 (2.5) |
| development | 0-0 | 244/236.9 (0.48) | 244/238.1 (0.4) | 244/240.4 (0.24) | 244/239.8 (0.29) |
| final | draw | 168/159.9 (0.75) | 168/157.6 (0.96) | 168/158.2 (0.9) | 168/157.1 (1.01) |
| final | 0-0 | 51/47.4 (0.54) | 51/47.9 (0.47) | 51/48.5 (0.38) | 51/48.5 (0.38) |
| big_games | draw | 70/68.6 (0.19) | 70/67.6 (0.34) | 70/68.0 (0.27) | 70/67.5 (0.35) |
| big_games | 0-0 | 17/15.8 (0.32) | 17/16.1 (0.22) | 17/16.4 (0.15) | 17/16.4 (0.16) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 177/152.5 (2.39); 2.3-2.7: 359/329.7 (1.89); 2.7-3.1: 361/346.9 (0.87); 3.1-9: 180/174.2 (0.49)
* favourite margin: 0-0.15: 439/380.9 (3.5); 0.15-0.35: 372/360.8 (0.68); 0.35-0.6: 224/214.6 (0.73); 0.6-1.1: 42/46.9 (-0.78)
* Days with more draws than V52 expected: 23 of 35.
* Day-to-day clustering: chi-square 39.25 on 35 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 941/896.3 (z 1.73)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1833; gain vs V52: +0.00081 (-0.00013 to +0.00177), 18 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 239 | +0.128 | +0.0038 | 0.2131 | no |
| back_four_away | 707 | -0.009 | +0.0338 | 0.8853 | no |
| unsettled_formation | 542 | +0.026 | +0.0397 | 0.7187 | no |
| back_four_home | 708 | +0.052 | +0.0409 | 0.4361 | no |
| both_settled_formations | 405 | +0.132 | +0.0206 | 0.1421 | no |
| back_three_away | 240 | +0.307 | +0.0249 | 0.0076 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1077 observed; the plain market expected 1022.7, V52 1003.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (941 v 913.4, z 1.06) while V52 is not (941 v 896.3, z 1.73): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

