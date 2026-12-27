# V52.1 research: every new component tested separately

Generated 2026-12-27T09:37:52.459953+00:00. 3568 test games on 30 walk-forward days (2026-11-27 to 2026-12-26); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3568 | 3.05004 |
| market_base | 3568 | 2.93461 |
| v51 | 3568 | 2.93507 |
| v52 | 3568 | 2.93341 |

* V52 over the market base: +0.00046 (-0.00111 to +0.00188), 30 days
* V52 over V51: +0.00147 (+0.00064 to +0.00240), 30 days
* V51 over the market base: -0.00101 (-0.00308 to +0.00076), 30 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 48 | -0.00002 (-0.00007 to +0.00000), 30 days | -0.00010 (-0.00031 to +0.00000), 7 days | +0.00145 (+0.00062 to +0.00238), 30 days | +0.00044 (-0.00114 to +0.00186), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00064 to +0.00240), 30 days | +0.00046 (-0.00111 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 194 | +0.00005 (-0.00013 to +0.00023), 30 days | +0.00023 (-0.00054 to +0.00097), 7 days | +0.00152 (+0.00071 to +0.00245), 30 days | +0.00052 (-0.00109 to +0.00198), 30 days | -0.00030 (-0.00078 to +0.00000), 25 days | -0.001 (-0.018 to +0.014), 30 days | p=0.3125 fail | no |
| Change-point aware strength (cp) | 171 | +0.00003 (-0.00013 to +0.00021), 30 days | +0.00012 (-0.00055 to +0.00089), 7 days | +0.00150 (+0.00071 to +0.00241), 30 days | +0.00049 (-0.00107 to +0.00192), 30 days | -0.00006 (-0.00017 to +0.00000), 25 days | +0.004 (-0.011 to +0.024), 30 days | p=0.5 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00068 (-0.00168 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00079 (-0.00060 to +0.00204), 30 days | -0.00022 (-0.00208 to +0.00143), 30 days | -0.00153 (-0.00407 to +0.00000), 25 days | +0.030 (-0.009 to +0.094), 30 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00064 to +0.00240), 30 days | +0.00046 (-0.00111 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00064 to +0.00240), 30 days | +0.00046 (-0.00111 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 982 | -0.00006 (-0.00073 to +0.00060), 30 days | +0.00014 (-0.00114 to +0.00198), 7 days | +0.00140 (+0.00047 to +0.00238), 30 days | +0.00040 (-0.00147 to +0.00218), 30 days | -0.00094 (-0.00288 to +0.00067), 25 days | +0.009 (-0.015 to +0.034), 30 days | p=0.80615 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00011 (-0.00021 to -0.00002), 30 days; last-day parameters {"w": 0.012934541014627675}
* oa: -0.00020 (-0.00044 to -0.00001), 30 days; last-day parameters {"w": 0.016359734681183402}
* ss: +0.00002 (-0.00042 to +0.00043), 30 days; last-day parameters {"w": 0.0409644194578943}
* cp: -0.00001 (-0.00021 to +0.00020), 30 days; last-day parameters {"w": 0.03368054219109627}
* lhc: -0.00120 (-0.00311 to +0.00086), 30 days; last-day parameters {"d0": 0.10816, "d1": -0.08747, "d2": -0.10287, "z0": -0.04671, "z1": 0.10346, "z2": 0.08901, "t0": 0.02807, "t1": -0.00929, "t2": 0.07729}
* pi: +0.00015 (-0.00002 to +0.00036), 30 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00002 to +0.00001), 30 days; last-day parameters null
* stack: -0.00082 (-0.00234 to +0.00050), 30 days; last-day parameters {"ss": 0.011365958542801976, "c_venue": 0.03012864171598241, "c_similar": 0.019313603986770518}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2536 | 2.98176 | 2.9311 | 2.9306 |
| oa | 2536 | 2.98665 | 2.9311 | 2.9306 |
| ss | 2536 | 2.99762 | 2.9311 | 2.9306 |
| cp | 2536 | 2.98075 | 2.9311 | 2.9306 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 938/893.8 (1.72) | 938/879.2 (2.3) | 938/887.8 (1.96) | 938/880.0 (2.27) |
| all | 0-0 | 252/247.0 (0.33) | 252/248.2 (0.25) | 252/252.1 (-0.01) | 252/250.8 (0.08) |
| development | draw | 713/673.3 (1.78) | 713/661.8 (2.3) | 713/664.5 (2.18) | 713/659.8 (2.39) |
| development | 0-0 | 195/180.6 (1.12) | 195/181.9 (1.01) | 195/183.8 (0.86) | 195/183.3 (0.9) |
| final | draw | 225/220.5 (0.36) | 225/217.4 (0.6) | 225/223.3 (0.14) | 225/220.2 (0.38) |
| final | 0-0 | 57/66.4 (-1.22) | 57/66.3 (-1.19) | 57/68.3 (-1.44) | 57/67.6 (-1.35) |
| big_games | draw | 64/64.0 (0.01) | 64/63.0 (0.15) | 64/63.7 (0.05) | 64/63.0 (0.14) |
| big_games | 0-0 | 15/14.6 (0.1) | 15/15.0 (0.01) | 15/15.3 (-0.08) | 15/15.2 (-0.06) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 143/123.6 (2.11); 2.3-2.7: 319/297.0 (1.49); 2.7-3.1: 311/303.6 (0.49); 3.1-9: 165/155.8 (0.83)
* favourite margin: 0-0.15: 390/339.9 (3.2); 0.15-0.35: 324/316.8 (0.47); 0.35-0.6: 188/181.3 (0.56); 0.6-1.1: 36/42.0 (-1.0)
* Days with more draws than V52 expected: 18 of 30.
* Day-to-day clustering: chi-square 33.45 on 30 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 802/773.2 (z 1.2)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1323; gain vs V52: +0.00088 (-0.00022 to +0.00203), 13 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 197 | +0.212 | -0.0238 | 0.0614 | no |
| back_four_away | 585 | +0.015 | +0.0327 | 0.8275 | no |
| unsettled_formation | 458 | +0.030 | +0.0393 | 0.7013 | no |
| back_four_home | 587 | +0.059 | +0.0393 | 0.4265 | no |
| both_settled_formations | 326 | +0.192 | +0.0012 | 0.0575 | no |
| back_three_away | 199 | +0.338 | -0.0040 | 0.008 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): oa, pi, ls. Draws: 938 observed; the plain market expected 893.8, V52 880.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (802 v 784.4, z 0.73) while V52 is not (802 v 773.2, z 1.2): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

