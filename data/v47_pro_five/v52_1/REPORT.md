# V52.1 research: every new component tested separately

Generated 2026-12-20T23:59:49.025337+00:00. 3059 test games on 24 walk-forward days (2026-11-27 to 2026-12-20); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3059 | 3.06049 |
| market_base | 3059 | 2.95217 |
| v51 | 3059 | 2.95328 |
| v52 | 3059 | 2.95144 |

* V52 over the market base: -0.00013 (-0.00270 to +0.00200), 24 days
* V52 over V51: +0.00168 (+0.00085 to +0.00266), 24 days
* V51 over the market base: -0.00181 (-0.00469 to +0.00060), 24 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00168 (+0.00085 to +0.00266), 24 days | -0.00013 (-0.00270 to +0.00200), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 98 | -0.00008 (-0.00022 to +0.00000), 24 days | -0.00029 (-0.00069 to +0.00000), 7 days | +0.00160 (+0.00077 to +0.00260), 24 days | -0.00021 (-0.00281 to +0.00194), 24 days | -0.00015 (-0.00045 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00006 (-0.00029 to +0.00012), 24 days | -0.00020 (-0.00099 to +0.00039), 7 days | +0.00162 (+0.00080 to +0.00259), 24 days | -0.00018 (-0.00279 to +0.00197), 24 days | -0.00038 (-0.00113 to +0.00000), 22 days | -0.003 (-0.009 to +0.000), 24 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00168 (+0.00085 to +0.00266), 24 days | -0.00013 (-0.00270 to +0.00200), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 369 | -0.00109 (-0.00283 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00059 (-0.00151 to +0.00227), 24 days | -0.00122 (-0.00532 to +0.00176), 24 days | -0.00141 (-0.00391 to +0.00037), 22 days | +0.016 (-0.021 to +0.057), 24 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00168 (+0.00085 to +0.00266), 24 days | -0.00013 (-0.00270 to +0.00200), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 24 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00168 (+0.00085 to +0.00266), 24 days | -0.00013 (-0.00270 to +0.00200), 24 days | +0.00000 (+0.00000 to +0.00000), 22 days | +0.000 (+0.000 to +0.000), 24 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 942 | -0.00042 (-0.00221 to +0.00100), 24 days | +0.00012 (-0.00243 to +0.00235), 7 days | +0.00126 (+0.00008 to +0.00237), 24 days | -0.00055 (-0.00415 to +0.00253), 24 days | +0.00041 (-0.00405 to +0.00611), 22 days | -0.043 (-0.126 to +0.030), 24 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00021 to -0.00004), 24 days; last-day parameters null
* oa: -0.00026 (-0.00060 to -0.00002), 24 days; last-day parameters null
* ss: -0.00018 (-0.00061 to +0.00021), 24 days; last-day parameters {"w": 0.017903533038854648}
* cp: -0.00010 (-0.00021 to -0.00001), 24 days; last-day parameters null
* lhc: -0.00134 (-0.00415 to +0.00157), 24 days; last-day parameters {"d0": 0.11376, "d1": -0.15617, "d2": -0.06061, "z0": 0.03813, "z1": 0.1003, "z2": 0.03949, "t0": 0.0139, "t1": 0.02932, "t2": 0.04715}
* pi: +0.00000 (+0.00000 to +0.00000), 24 days; last-day parameters null
* ls: -0.00001 (-0.00003 to +0.00000), 24 days; last-day parameters null
* stack: -0.00087 (-0.00280 to +0.00076), 24 days; last-day parameters {"c_venue": 0.04546284548589919}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2050 | 3.01391 | 2.95652 | 2.95683 |
| oa | 2050 | 3.01766 | 2.95652 | 2.95683 |
| ss | 2050 | 3.03261 | 2.95652 | 2.95683 |
| cp | 2050 | 3.01311 | 2.95652 | 2.95683 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 803/762.5 (1.7) | 803/743.4 (2.53) | 803/750.1 (2.24) | 803/743.0 (2.54) |
| all | 0-0 | 210/204.5 (0.4) | 210/200.6 (0.69) | 210/204.1 (0.43) | 210/202.3 (0.56) |
| development | draw | 604/561.9 (2.06) | 604/547.2 (2.81) | 604/542.8 (3.03) | 604/540.6 (3.14) |
| development | 0-0 | 166/150.2 (1.34) | 166/147.4 (1.59) | 166/147.6 (1.58) | 166/147.1 (1.62) |
| final | draw | 199/200.6 (-0.13) | 199/196.3 (0.23) | 199/207.3 (-0.67) | 199/202.4 (-0.27) |
| final | 0-0 | 44/54.3 (-1.45) | 44/53.2 (-1.31) | 44/56.5 (-1.74) | 44/55.2 (-1.57) |
| big_games | draw | 62/59.3 (0.41) | 62/58.2 (0.57) | 62/58.7 (0.49) | 62/58.1 (0.58) |
| big_games | 0-0 | 15/13.5 (0.43) | 15/13.7 (0.37) | 15/14.2 (0.22) | 15/14.1 (0.24) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 73/62.8 (1.55); 2.3-2.7: 300/267.7 (2.31); 2.7-3.1: 290/279.3 (0.74); 3.1-9: 140/133.2 (0.67)
* favourite margin: 0-0.15: 334/286.3 (3.31); 0.15-0.35: 283/267.5 (1.1); 0.35-0.6: 155/155.7 (-0.06); 0.6-1.1: 31/33.5 (-0.47)
* Days with more draws than V52 expected: 15 of 24.
* Day-to-day clustering: chi-square 27.4 on 24 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 666/636.4 (z 1.36)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 812; gain vs V52: +0.00013 (-0.00110 to +0.00154), 7 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 175 | +0.271 | -0.0271 | 0.0285 | no |
| back_four_away | 486 | +0.016 | +0.0341 | 0.8325 | no |
| unsettled_formation | 392 | +0.024 | +0.0447 | 0.7743 | no |
| back_four_home | 495 | +0.048 | +0.0429 | 0.5418 | no |
| both_settled_formations | 278 | +0.222 | -0.0036 | 0.0401 | no |
| back_three_away | 184 | +0.345 | -0.0002 | 0.0104 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 803 observed; the plain market expected 762.5, V52 743.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (666 v 652.7, z 0.6) while V52 is not (666 v 636.4, z 1.36): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

