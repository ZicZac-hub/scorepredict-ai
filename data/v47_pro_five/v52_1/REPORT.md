# V52.1 research: every new component tested separately

Generated 2026-12-20T08:53:08.024240+00:00. 2710 test games on 23 walk-forward days (2026-11-27 to 2026-12-19); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2710 | 3.05274 |
| market_base | 2710 | 2.94977 |
| v51 | 2710 | 2.95101 |
| v52 | 2710 | 2.94926 |

* V52 over the market base: -0.00018 (-0.00288 to +0.00204), 23 days
* V52 over V51: +0.00161 (+0.00073 to +0.00269), 23 days
* V51 over the market base: -0.00180 (-0.00492 to +0.00079), 23 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00073 to +0.00269), 23 days | -0.00018 (-0.00288 to +0.00204), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 98 | -0.00010 (-0.00026 to +0.00000), 23 days | -0.00033 (-0.00073 to +0.00000), 7 days | +0.00152 (+0.00060 to +0.00260), 23 days | -0.00028 (-0.00300 to +0.00197), 23 days | -0.00019 (-0.00057 to +0.00000), 21 days | +0.003 (+0.000 to +0.010), 23 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00007 (-0.00034 to +0.00013), 23 days | -0.00023 (-0.00110 to +0.00042), 7 days | +0.00154 (+0.00061 to +0.00265), 23 days | -0.00025 (-0.00297 to +0.00201), 23 days | -0.00045 (-0.00134 to +0.00000), 21 days | +0.010 (+0.000 to +0.030), 23 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00073 to +0.00269), 23 days | -0.00018 (-0.00288 to +0.00204), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 369 | -0.00114 (-0.00300 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00047 (-0.00174 to +0.00225), 23 days | -0.00132 (-0.00560 to +0.00179), 23 days | -0.00146 (-0.00404 to +0.00041), 21 days | +0.017 (-0.022 to +0.062), 23 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00073 to +0.00269), 23 days | -0.00018 (-0.00288 to +0.00204), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00073 to +0.00269), 23 days | -0.00018 (-0.00288 to +0.00204), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 942 | -0.00048 (-0.00247 to +0.00105), 23 days | -0.00015 (-0.00275 to +0.00236), 7 days | +0.00113 (-0.00016 to +0.00234), 23 days | -0.00067 (-0.00462 to +0.00268), 23 days | +0.00037 (-0.00504 to +0.00634), 21 days | -0.020 (-0.082 to +0.045), 23 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00016 (-0.00029 to -0.00005), 23 days; last-day parameters null
* oa: -0.00029 (-0.00067 to +0.00000), 23 days; last-day parameters null
* ss: -0.00018 (-0.00068 to +0.00027), 23 days; last-day parameters {"w": 0.021866885744959798}
* cp: -0.00014 (-0.00030 to -0.00002), 23 days; last-day parameters null
* lhc: -0.00125 (-0.00419 to +0.00168), 23 days; last-day parameters {"d0": 0.1249, "d1": -0.14482, "d2": -0.07629, "z0": 0.03828, "z1": 0.07508, "z2": 0.04417, "t0": -0.00625, "t1": 0.04568, "t2": 0.05933}
* pi: -0.00000 (-0.00000 to +0.00000), 23 days; last-day parameters null
* ls: -0.00001 (-0.00003 to +0.00000), 23 days; last-day parameters null
* stack: -0.00093 (-0.00309 to +0.00078), 23 days; last-day parameters {"c_venue": 0.05704006454236815}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1705 | 3.01498 | 2.9526 | 2.95334 |
| oa | 1705 | 3.01702 | 2.9526 | 2.95334 |
| ss | 1705 | 3.03331 | 2.9526 | 2.95334 |
| cp | 1705 | 3.01627 | 2.9526 | 2.95334 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 714/674.1 (1.78) | 714/657.0 (2.57) | 714/658.9 (2.48) | 714/653.9 (2.71) |
| all | 0-0 | 195/180.9 (1.1) | 195/177.5 (1.36) | 195/179.7 (1.19) | 195/178.5 (1.29) |
| development | draw | 523/483.9 (2.07) | 523/471.1 (2.76) | 523/466.9 (3.0) | 523/465.0 (3.1) |
| development | 0-0 | 144/129.6 (1.32) | 144/127.0 (1.56) | 144/127.1 (1.56) | 144/126.6 (1.61) |
| final | draw | 191/190.2 (0.06) | 191/185.9 (0.43) | 191/192.0 (-0.09) | 191/188.9 (0.18) |
| final | 0-0 | 51/51.3 (-0.04) | 51/50.5 (0.08) | 51/52.7 (-0.24) | 51/51.8 (-0.12) |
| big_games | draw | 58/55.5 (0.39) | 58/54.5 (0.55) | 58/54.8 (0.49) | 58/54.3 (0.57) |
| big_games | 0-0 | 15/12.6 (0.68) | 15/12.9 (0.61) | 15/13.4 (0.46) | 15/13.3 (0.49) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 69/55.4 (2.18); 2.3-2.7: 266/236.2 (2.27); 2.7-3.1: 259/247.1 (0.87); 3.1-9: 120/115.2 (0.5)
* favourite margin: 0-0.15: 291/247.7 (3.23); 0.15-0.35: 248/235.4 (0.95); 0.35-0.6: 146/139.2 (0.65); 0.6-1.1: 29/31.7 (-0.51)
* Days with more draws than V52 expected: 15 of 23.
* Day-to-day clustering: chi-square 27.4 on 23 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 577/547.4 (z 1.46)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 463; gain vs V52: +0.00020 (-0.00104 to +0.00175), 6 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 143 | +0.301 | -0.0237 | 0.0353 | no |
| back_four_away | 405 | +0.021 | +0.0344 | 0.809 | no |
| unsettled_formation | 321 | +0.007 | +0.0446 | 0.9381 | no |
| back_four_home | 412 | +0.055 | +0.0382 | 0.5348 | no |
| both_settled_formations | 234 | +0.270 | -0.0085 | 0.0264 | no |
| back_three_away | 150 | +0.381 | -0.0106 | 0.0123 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 714 observed; the plain market expected 674.1, V52 653.9. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (577 v 564.3, z 0.62) while V52 is not (577 v 547.4, z 1.46): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

