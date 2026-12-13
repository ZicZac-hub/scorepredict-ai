# V52.1 research: every new component tested separately

Generated 2026-12-13T16:41:58.387472+00:00. 2654 test games on 17 walk-forward days (2026-11-27 to 2026-12-13); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2654 | 3.01917 |
| market_base | 2654 | 2.92385 |
| v51 | 2654 | 2.92395 |
| v52 | 2654 | 2.92162 |

* V52 over the market base: +0.00034 (-0.00393 to +0.00428), 17 days
* V52 over V51: +0.00263 (+0.00102 to +0.00501), 17 days
* V51 over the market base: -0.00228 (-0.00847 to +0.00286), 17 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 578 | -0.00095 (-0.00207 to -0.00000), 17 days | -0.00056 (-0.00125 to +0.00000), 7 days | +0.00168 (-0.00011 to +0.00425), 17 days | -0.00060 (-0.00556 to +0.00395), 17 days | +0.00141 (-0.00233 to +0.00536), 17 days | -0.010 (-0.047 to +0.019), 17 days | p=0.9375 fail | no |
| Opponent-adjusted venue-split strength (oa) | 771 | -0.00166 (-0.00330 to -0.00031), 17 days | -0.00251 (-0.00545 to -0.00015), 7 days | +0.00097 (-0.00054 to +0.00252), 17 days | -0.00131 (-0.00706 to +0.00371), 17 days | +0.00068 (-0.00689 to +0.00813), 17 days | -0.026 (-0.075 to +0.025), 17 days | p=0.94531 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 814 | -0.00052 (-0.00179 to +0.00047), 17 days | -0.00050 (-0.00150 to +0.00033), 7 days | +0.00211 (-0.00001 to +0.00484), 17 days | -0.00017 (-0.00492 to +0.00409), 17 days | -0.00133 (-0.00956 to +0.00600), 17 days | -0.051 (-0.128 to +0.028), 17 days | p=0.62305 fail | no |
| Change-point aware strength (cp) | 543 | -0.00086 (-0.00194 to +0.00004), 17 days | -0.00028 (-0.00085 to +0.00000), 7 days | +0.00177 (-0.00003 to +0.00436), 17 days | -0.00051 (-0.00547 to +0.00401), 17 days | -0.00014 (-0.00441 to +0.00412), 17 days | -0.012 (-0.044 to +0.022), 17 days | p=0.89062 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00147 (-0.00356 to +0.00000), 17 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00115 (-0.00200 to +0.00418), 17 days | -0.00113 (-0.00538 to +0.00285), 17 days | -0.00278 (-0.00692 to +0.00000), 17 days | +0.024 (-0.053 to +0.105), 17 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 17 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00263 (+0.00102 to +0.00501), 17 days | +0.00034 (-0.00393 to +0.00428), 17 days | +0.00000 (+0.00000 to +0.00000), 17 days | +0.000 (+0.000 to +0.000), 17 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 191 | +0.00003 (-0.00001 to +0.00006), 17 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00265 (+0.00104 to +0.00503), 17 days | +0.00037 (-0.00391 to +0.00432), 17 days | +0.00035 (+0.00000 to +0.00093), 17 days | +0.000 (-0.001 to +0.002), 17 days | p=0.1875 fail | no |
| Chronological ML stacking of every grid (stack) | 2442 | -0.00178 (-0.00456 to +0.00042), 17 days | -0.00460 (-0.00962 to -0.00122), 7 days | +0.00084 (-0.00065 to +0.00232), 17 days | -0.00144 (-0.00811 to +0.00443), 17 days | -0.00609 (-0.02267 to +0.00689), 17 days | -0.127 (-0.258 to -0.015), 17 days | p=0.94077 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00095 (-0.00248 to +0.00044), 17 days; last-day parameters {"w": 0.037006867114458726}
* oa: -0.00121 (-0.00301 to +0.00041), 17 days; last-day parameters {"w": 0.054233644179554424}
* ss: -0.00091 (-0.00304 to +0.00105), 17 days; last-day parameters {"w": 0.0866458473721525}
* cp: -0.00082 (-0.00214 to +0.00045), 17 days; last-day parameters {"w": 0.022110577107658715}
* lhc: -0.00167 (-0.00469 to +0.00137), 17 days; last-day parameters {"d0": 0.15512, "d1": -0.19376, "d2": -0.10436, "z0": 0.04621, "z1": -0.01454, "z2": 0.01815, "t0": -0.00028, "t1": -0.02691, "t2": 0.06274}
* pi: +0.00000 (+0.00000 to +0.00000), 17 days; last-day parameters null
* ls: -0.00010 (-0.00031 to +0.00004), 17 days; last-day parameters null
* stack: -0.00206 (-0.00473 to +0.00002), 17 days; last-day parameters {"c_venue": 0.04788278452994997, "c_similar": 0.09912398761231951}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive
* oa: range_above_zero, holm, final_days_positive
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive, five_double_not_worse

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1610 | 2.9785 | 2.93241 | 2.9308 |
| oa | 1610 | 2.98003 | 2.93241 | 2.9308 |
| ss | 1610 | 2.99142 | 2.93241 | 2.9308 |
| cp | 1610 | 2.98218 | 2.93241 | 2.9308 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 715/665.4 (2.24) | 715/647.5 (3.07) | 715/641.0 (3.37) | 715/638.4 (3.5) |
| all | 0-0 | 196/182.1 (1.08) | 196/177.5 (1.44) | 196/178.7 (1.35) | 196/177.4 (1.46) |
| development | draw | 388/362.4 (1.56) | 388/352.5 (2.19) | 388/343.5 (2.77) | 388/343.3 (2.77) |
| development | 0-0 | 112/97.3 (1.55) | 112/94.7 (1.85) | 112/93.4 (2.0) | 112/93.1 (2.03) |
| final | draw | 327/303.0 (1.61) | 327/295.0 (2.15) | 327/297.6 (1.98) | 327/295.1 (2.15) |
| final | 0-0 | 84/84.7 (-0.08) | 84/82.9 (0.13) | 84/85.3 (-0.14) | 84/84.2 (-0.03) |
| big_games | draw | 49/45.9 (0.52) | 49/45.1 (0.67) | 49/43.8 (0.89) | 49/43.6 (0.93) |
| big_games | 0-0 | 13/10.4 (0.84) | 13/10.6 (0.77) | 13/10.3 (0.86) | 13/10.3 (0.85) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 90/61.9 (4.28); 2.3-2.7: 256/228.3 (2.14); 2.7-3.1: 247/234.5 (0.94); 3.1-9: 122/113.7 (0.87)
* favourite margin: 0-0.15: 289/244.1 (3.37); 0.15-0.35: 261/232.4 (2.17); 0.35-0.6: 141/132.9 (0.8); 0.6-1.1: 24/29.0 (-1.01)
* Days with more draws than V52 expected: 13 of 17.
* Day-to-day clustering: chi-square 30.07 on 17 days (draws cluster by day).
* Without the day with the largest excess (2026-12-06): V52 549/503.4 (z 2.34)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 0; gain vs V52: n/a; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 569 | +0.013 | +0.0409 | 0.8648 | no |
| back_three_away | 192 | +0.174 | -0.0079 | 0.1599 | no |
| unsettled_formation | 430 | -0.098 | +0.0387 | 0.2472 | no |
| back_four_away | 566 | +0.013 | +0.0438 | 0.8641 | no |
| both_settled_formations | 328 | +0.253 | +0.0202 | 0.007 | significant |
| back_three_home | 189 | +0.177 | +0.0000 | 0.1396 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ls improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 715 observed; the plain market expected 665.4, V52 638.4. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (549 v 526.0, z 1.16) while V52 is not (549 v 503.4, z 2.34): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

