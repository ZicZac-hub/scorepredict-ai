# V52.1 research: every new component tested separately

Generated 2026-12-24T09:35:35.237970+00:00. 3396 test games on 27 walk-forward days (2026-11-27 to 2026-12-23); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3396 | 3.05479 |
| market_base | 3396 | 2.94126 |
| v51 | 3396 | 2.94182 |
| v52 | 3396 | 2.94011 |

* V52 over the market base: +0.00034 (-0.00126 to +0.00179), 27 days
* V52 over V51: +0.00166 (+0.00086 to +0.00256), 27 days
* V51 over the market base: -0.00131 (-0.00344 to +0.00054), 27 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00166 (+0.00086 to +0.00256), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00166 (+0.00086 to +0.00256), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 76 | +0.00012 (+0.00000 to +0.00028), 27 days | +0.00044 (+0.00000 to +0.00101), 7 days | +0.00177 (+0.00099 to +0.00266), 27 days | +0.00046 (-0.00113 to +0.00193), 27 days | -0.00007 (-0.00021 to +0.00000), 24 days | +0.005 (+0.000 to +0.016), 27 days | p=0.25 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00166 (+0.00086 to +0.00256), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00076 (-0.00190 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00090 (-0.00062 to +0.00225), 27 days | -0.00041 (-0.00227 to +0.00133), 27 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.033 (-0.010 to +0.099), 27 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00166 (+0.00086 to +0.00256), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00166 (+0.00086 to +0.00256), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 864 | +0.00003 (-0.00069 to +0.00071), 27 days | -0.00052 (-0.00300 to +0.00177), 7 days | +0.00168 (+0.00079 to +0.00261), 27 days | +0.00037 (-0.00165 to +0.00221), 27 days | -0.00040 (-0.00224 to +0.00115), 24 days | -0.021 (-0.083 to +0.026), 27 days | p=0.82812 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00022 to -0.00003), 27 days; last-day parameters {"w": 0.002319687524516544}
* oa: -0.00019 (-0.00046 to +0.00001), 27 days; last-day parameters {"w": 0.007619756692551667}
* ss: -0.00001 (-0.00043 to +0.00037), 27 days; last-day parameters {"w": 0.03453953741267673}
* cp: -0.00004 (-0.00019 to +0.00010), 27 days; last-day parameters {"w": 0.0218201887214943}
* lhc: -0.00074 (-0.00288 to +0.00153), 27 days; last-day parameters {"d0": 0.11079, "d1": -0.1041, "d2": -0.08697, "z0": -0.02288, "z1": 0.07268, "z2": 0.06516, "t0": 0.03462, "t1": -0.02617, "t2": 0.07631}
* pi: +0.00013 (-0.00004 to +0.00035), 27 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00003 to +0.00001), 27 days; last-day parameters null
* stack: -0.00071 (-0.00244 to +0.00080), 27 days; last-day parameters {"ss": 0.0037018524529899943, "c_venue": 0.03276157059136108, "c_similar": 0.015124056322960776}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2367 | 2.99169 | 2.94047 | 2.94009 |
| oa | 2367 | 2.99593 | 2.94047 | 2.94009 |
| ss | 2367 | 3.009 | 2.94047 | 2.94009 |
| cp | 2367 | 2.99159 | 2.94047 | 2.94009 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 899/849.4 (1.98) | 899/835.4 (2.55) | 899/837.0 (2.48) | 899/831.9 (2.69) |
| all | 0-0 | 241/232.3 (0.6) | 241/233.4 (0.52) | 241/235.3 (0.39) | 241/234.8 (0.43) |
| development | draw | 649/608.8 (1.89) | 649/598.2 (2.4) | 649/596.3 (2.5) | 649/593.6 (2.63) |
| development | 0-0 | 176/162.7 (1.09) | 176/164.0 (0.97) | 176/164.5 (0.94) | 176/164.5 (0.93) |
| final | draw | 250/240.6 (0.71) | 250/237.2 (0.96) | 250/240.7 (0.7) | 250/238.3 (0.88) |
| final | 0-0 | 65/69.6 (-0.58) | 65/69.3 (-0.55) | 65/70.8 (-0.73) | 65/70.2 (-0.66) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/62.8 (0.17) | 64/62.4 (0.23) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.02) | 15/15.1 (-0.02) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 127/107.4 (2.27); 2.3-2.7: 311/282.6 (1.98); 2.7-3.1: 301/291.3 (0.66); 3.1-9: 160/150.6 (0.86)
* favourite margin: 0-0.15: 369/320.1 (3.21); 0.15-0.35: 316/298.8 (1.16); 0.35-0.6: 179/173.7 (0.45); 0.6-1.1: 35/39.3 (-0.74)
* Days with more draws than V52 expected: 18 of 27.
* Day-to-day clustering: chi-square 32.49 on 27 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 763/725.1 (z 1.63)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1151; gain vs V52: +0.00136 (+0.00050 to +0.00235), 10 days; status: meets range condition.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 194 | +0.209 | -0.0180 | 0.0685 | no |
| back_four_away | 564 | +0.012 | +0.0346 | 0.8732 | no |
| unsettled_formation | 445 | +0.040 | +0.0476 | 0.6171 | no |
| back_four_home | 566 | +0.062 | +0.0411 | 0.4107 | no |
| both_settled_formations | 315 | +0.183 | -0.0046 | 0.0736 | no |
| back_three_away | 196 | +0.352 | +0.0013 | 0.0063 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, cp, pi, ls. Draws: 899 observed; the plain market expected 849.4, V52 831.9. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (763 v 740.1, z 0.98) while V52 is not (763 v 725.1, z 1.63): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

