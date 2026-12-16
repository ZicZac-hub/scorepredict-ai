# V52.1 research: every new component tested separately

Generated 2026-12-16T07:12:43.122783+00:00. 2809 test games on 19 walk-forward days (2026-11-27 to 2026-12-15); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2809 | 3.02849 |
| market_base | 2809 | 2.92939 |
| v51 | 2809 | 2.92885 |
| v52 | 2809 | 2.92701 |

* V52 over the market base: +0.00117 (-0.00113 to +0.00320), 19 days
* V52 over V51: +0.00200 (+0.00074 to +0.00360), 19 days
* V51 over the market base: -0.00084 (-0.00421 to +0.00204), 19 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 155 | -0.00015 (-0.00041 to +0.00000), 19 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00185 (+0.00055 to +0.00348), 19 days | +0.00102 (-0.00133 to +0.00317), 19 days | -0.00040 (-0.00320 to +0.00198), 19 days | +0.000 (+0.000 to +0.000), 19 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 220 | -0.00005 (-0.00042 to +0.00032), 19 days | +0.00031 (+0.00000 to +0.00093), 7 days | +0.00196 (+0.00068 to +0.00357), 19 days | +0.00112 (-0.00133 to +0.00340), 19 days | +0.00057 (-0.00305 to +0.00417), 19 days | -0.008 (-0.025 to +0.004), 19 days | p=0.875 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 307 | -0.00060 (-0.00168 to +0.00012), 19 days | -0.00131 (-0.00403 to +0.00059), 7 days | +0.00140 (+0.00052 to +0.00230), 19 days | +0.00057 (-0.00252 to +0.00320), 19 days | -0.00023 (-0.00512 to +0.00449), 19 days | -0.030 (-0.076 to -0.001), 19 days | p=0.96875 fail | no |
| Change-point aware strength (cp) | 155 | -0.00014 (-0.00037 to +0.00000), 19 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00186 (+0.00057 to +0.00348), 19 days | +0.00103 (-0.00132 to +0.00316), 19 days | -0.00037 (-0.00313 to +0.00203), 19 days | +0.000 (+0.000 to +0.000), 19 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00126 (-0.00306 to +0.00000), 19 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00075 (-0.00165 to +0.00304), 19 days | -0.00009 (-0.00270 to +0.00226), 19 days | -0.00248 (-0.00617 to +0.00000), 19 days | +0.028 (-0.061 to +0.128), 19 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 19 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00200 (+0.00074 to +0.00360), 19 days | +0.00117 (-0.00113 to +0.00320), 19 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 19 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 19 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00200 (+0.00074 to +0.00360), 19 days | +0.00117 (-0.00113 to +0.00320), 19 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 19 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1354 | -0.00087 (-0.00292 to +0.00071), 19 days | -0.00163 (-0.00667 to +0.00231), 7 days | +0.00113 (-0.00005 to +0.00227), 19 days | +0.00030 (-0.00369 to +0.00366), 19 days | -0.00279 (-0.01459 to +0.00585), 19 days | -0.023 (-0.094 to +0.041), 19 days | p=0.5 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00042 (-0.00104 to +0.00004), 19 days; last-day parameters null
* oa: -0.00058 (-0.00146 to +0.00006), 19 days; last-day parameters null
* ss: -0.00051 (-0.00163 to +0.00028), 19 days; last-day parameters {"w": 0.027251500980450604}
* cp: -0.00041 (-0.00094 to +0.00001), 19 days; last-day parameters null
* lhc: -0.00076 (-0.00409 to +0.00251), 19 days; last-day parameters {"d0": 0.16487, "d1": -0.21677, "d2": -0.10866, "z0": 0.02673, "z1": 0.03217, "z2": -0.02454, "t0": -0.01434, "t1": 0.00578, "t2": 0.06542}
* pi: -0.00010 (-0.00028 to +0.00000), 19 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00002 (-0.00007 to +0.00001), 19 days; last-day parameters null
* stack: -0.00117 (-0.00346 to +0.00051), 19 days; last-day parameters {"c_venue": 0.04773718053575895, "c_form": 0.016412648009777406, "c_similar": 0.012088603169076406}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, enough_active_games
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1608 | 2.99068 | 2.93584 | 2.93394 |
| oa | 1608 | 2.99377 | 2.93584 | 2.93394 |
| ss | 1608 | 3.00644 | 2.93584 | 2.93394 |
| cp | 1608 | 2.99247 | 2.93584 | 2.93394 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 753/703.1 (2.19) | 753/684.3 (3.04) | 753/677.1 (3.37) | 753/674.7 (3.48) |
| all | 0-0 | 207/192.1 (1.12) | 207/187.5 (1.48) | 207/187.1 (1.51) | 207/186.4 (1.57) |
| development | draw | 502/475.6 (1.41) | 502/462.4 (2.13) | 502/453.5 (2.63) | 502/452.8 (2.67) |
| development | 0-0 | 144/130.6 (1.22) | 144/126.9 (1.58) | 144/125.2 (1.75) | 144/124.8 (1.79) |
| final | draw | 251/227.5 (1.81) | 251/221.9 (2.26) | 251/223.7 (2.12) | 251/221.9 (2.26) |
| final | 0-0 | 63/61.5 (0.2) | 63/60.6 (0.32) | 63/62.0 (0.14) | 63/61.5 (0.19) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/49.0 (0.98) | 55/48.7 (1.02) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.7 (0.4) | 13/11.7 (0.39) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 94/62.7 (4.73); 2.3-2.7: 274/240.3 (2.54); 2.7-3.1: 257/247.3 (0.71); 3.1-9: 128/124.4 (0.36)
* favourite margin: 0-0.15: 304/255.6 (3.55); 0.15-0.35: 272/241.4 (2.28); 0.35-0.6: 147/143.4 (0.34); 0.6-1.1: 30/34.3 (-0.8)
* Days with more draws than V52 expected: 14 of 19.
* Day-to-day clustering: chi-square 30.75 on 19 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 587/539.8 (z 2.34)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 155; gain vs V52: +0.00007 (-0.00019 to +0.00034), 2 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 386 | +0.037 | +0.0141 | 0.669 | no |
| back_three_away | 134 | +0.233 | -0.0179 | 0.1136 | no |
| unsettled_formation | 296 | -0.060 | +0.0217 | 0.5184 | no |
| back_four_away | 382 | +0.034 | +0.0091 | 0.6917 | no |
| both_settled_formations | 220 | +0.281 | -0.0243 | 0.0165 | no |
| back_three_home | 130 | +0.230 | -0.0334 | 0.1092 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 753 observed; the plain market expected 703.1, V52 674.7. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (587 v 563.7, z 1.14) while V52 is not (587 v 539.8, z 2.34): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

