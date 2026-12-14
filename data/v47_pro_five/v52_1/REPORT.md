# V52.1 research: every new component tested separately

Generated 2026-12-14T09:13:48.770869+00:00. 2654 test games on 17 walk-forward days (2026-11-27 to 2026-12-13); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2654 | 3.01916 |
| market_base | 2654 | 2.92384 |
| v51 | 2654 | 2.92367 |
| v52 | 2654 | 2.9218 |

* V52 over the market base: +0.00094 (-0.00135 to +0.00325), 17 days
* V52 over V51: +0.00183 (+0.00072 to +0.00326), 17 days
* V51 over the market base: -0.00089 (-0.00415 to +0.00186), 17 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 566 | -0.00081 (-0.00179 to -0.00001), 17 days | -0.00114 (-0.00301 to +0.00027), 7 days | +0.00102 (+0.00019 to +0.00192), 17 days | +0.00013 (-0.00299 to +0.00304), 17 days | +0.00196 (-0.00155 to +0.00583), 17 days | -0.043 (-0.090 to -0.002), 17 days | p=0.9375 fail | no |
| Opponent-adjusted venue-split strength (oa) | 566 | -0.00088 (-0.00211 to +0.00009), 17 days | -0.00116 (-0.00365 to +0.00072), 7 days | +0.00096 (+0.00014 to +0.00183), 17 days | +0.00006 (-0.00327 to +0.00307), 17 days | +0.00249 (-0.00142 to +0.00689), 17 days | -0.052 (-0.107 to -0.007), 17 days | p=0.9375 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 1265 | -0.00082 (-0.00251 to +0.00037), 17 days | -0.00182 (-0.00535 to +0.00087), 7 days | +0.00101 (+0.00020 to +0.00196), 17 days | +0.00012 (-0.00347 to +0.00329), 17 days | +0.00134 (-0.00347 to +0.00658), 17 days | -0.087 (-0.169 to -0.011), 17 days | p=0.80615 fail | no |
| Change-point aware strength (cp) | 566 | -0.00085 (-0.00175 to -0.00010), 17 days | -0.00108 (-0.00255 to +0.00018), 7 days | +0.00098 (+0.00004 to +0.00202), 17 days | +0.00009 (-0.00294 to +0.00297), 17 days | +0.00178 (-0.00130 to +0.00527), 17 days | -0.029 (-0.070 to +0.002), 17 days | p=0.9375 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00142 (-0.00344 to +0.00000), 17 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00041 (-0.00225 to +0.00263), 17 days | -0.00048 (-0.00306 to +0.00209), 17 days | -0.00275 (-0.00686 to +0.00000), 17 days | +0.055 (-0.033 to +0.168), 17 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 17 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00183 (+0.00072 to +0.00326), 17 days | +0.00094 (-0.00135 to +0.00325), 17 days | +0.00000 (+0.00000 to +0.00000), 17 days | +0.000 (+0.000 to +0.000), 17 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 248 | -0.00005 (-0.00027 to +0.00010), 17 days | -0.00026 (-0.00069 to +0.00000), 7 days | +0.00178 (+0.00060 to +0.00325), 17 days | +0.00089 (-0.00145 to +0.00325), 17 days | +0.00019 (-0.00077 to +0.00133), 17 days | +0.001 (-0.005 to +0.008), 17 days | p=0.5 fail | no |
| Chronological ML stacking of every grid (stack) | 2212 | -0.00107 (-0.00308 to +0.00037), 17 days | -0.00242 (-0.00659 to +0.00082), 7 days | +0.00076 (-0.00034 to +0.00193), 17 days | -0.00013 (-0.00409 to +0.00328), 17 days | +0.00155 (-0.00417 to +0.00769), 17 days | -0.113 (-0.196 to -0.037), 17 days | p=0.80615 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00085 (-0.00193 to +0.00005), 17 days; last-day parameters {"w": 0.03469038098643367}
* oa: -0.00094 (-0.00226 to +0.00015), 17 days; last-day parameters {"w": 0.03544271094070312}
* ss: -0.00078 (-0.00246 to +0.00047), 17 days; last-day parameters {"w": 0.07999559213497734}
* cp: -0.00081 (-0.00183 to +0.00008), 17 days; last-day parameters {"w": 0.029166572730634686}
* lhc: -0.00164 (-0.00461 to +0.00138), 17 days; last-day parameters {"d0": 0.15514, "d1": -0.1991, "d2": -0.10149, "z0": 0.04744, "z1": 0.00577, "z2": 0.02009, "t0": -0.00288, "t1": -0.02595, "t2": 0.05925}
* pi: +0.00000 (+0.00000 to +0.00000), 17 days; last-day parameters null
* ls: -0.00005 (-0.00028 to +0.00010), 17 days; last-day parameters null
* stack: -0.00162 (-0.00388 to +0.00005), 17 days; last-day parameters {"ss": 0.053401625373550435, "c_venue": 0.010962375376338544, "c_similar": 0.031230836493969773}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, five_double_not_worse
* oa: range_above_zero, holm, final_days_positive, five_double_not_worse
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive, five_double_not_worse

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1514 | 2.97262 | 2.91951 | 2.91828 |
| oa | 1514 | 2.97574 | 2.91951 | 2.91828 |
| ss | 1514 | 2.98698 | 2.91951 | 2.91828 |
| cp | 1514 | 2.97477 | 2.91951 | 2.91828 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 715/665.4 (2.24) | 715/647.5 (3.07) | 715/640.2 (3.41) | 715/638.0 (3.52) |
| all | 0-0 | 196/182.1 (1.08) | 196/177.5 (1.44) | 196/177.2 (1.47) | 196/176.4 (1.53) |
| development | draw | 388/362.4 (1.56) | 388/352.5 (2.19) | 388/343.8 (2.74) | 388/343.7 (2.75) |
| development | 0-0 | 112/97.3 (1.55) | 112/94.7 (1.85) | 112/93.1 (2.04) | 112/92.9 (2.06) |
| final | draw | 327/303.0 (1.61) | 327/295.0 (2.15) | 327/296.4 (2.06) | 327/294.4 (2.2) |
| final | 0-0 | 84/84.7 (-0.08) | 84/82.9 (0.13) | 84/84.2 (-0.02) | 84/83.6 (0.05) |
| big_games | draw | 49/45.9 (0.52) | 49/45.1 (0.67) | 49/43.6 (0.92) | 49/43.4 (0.96) |
| big_games | 0-0 | 13/10.4 (0.84) | 13/10.6 (0.77) | 13/10.3 (0.88) | 13/10.3 (0.86) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 89/60.2 (4.44); 2.3-2.7: 254/224.6 (2.29); 2.7-3.1: 247/237.2 (0.73); 3.1-9: 125/116.0 (0.93)
* favourite margin: 0-0.15: 293/243.5 (3.72); 0.15-0.35: 256/229.6 (2.02); 0.35-0.6: 141/135.0 (0.59); 0.6-1.1: 25/29.9 (-0.98)
* Days with more draws than V52 expected: 13 of 17.
* Day-to-day clustering: chi-square 30.27 on 17 days (draws cluster by day).
* Without the day with the largest excess (2026-12-06): V52 549/503.0 (z 2.37)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 0; gain vs V52: n/a; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 482 | +0.040 | +0.0438 | 0.6149 | no |
| back_three_away | 175 | +0.160 | +0.0031 | 0.2159 | no |
| unsettled_formation | 355 | -0.141 | +0.0442 | 0.1108 | no |
| back_four_away | 473 | +0.019 | +0.0384 | 0.8088 | no |
| both_settled_formations | 293 | +0.297 | +0.0103 | 0.0033 | significant |
| back_three_home | 166 | +0.106 | -0.0144 | 0.3839 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 715 observed; the plain market expected 665.4, V52 638.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (549 v 526.0, z 1.16) while V52 is not (549 v 503.0, z 2.37): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

