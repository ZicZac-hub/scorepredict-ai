# V52.1 research: every new component tested separately

Generated 2026-12-23T20:19:26.775554+00:00. 3397 test games on 27 walk-forward days (2026-11-27 to 2026-12-23); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3397 | 3.05449 |
| market_base | 3397 | 2.94101 |
| v51 | 3397 | 2.94156 |
| v52 | 3397 | 2.93986 |

* V52 over the market base: +0.00034 (-0.00126 to +0.00179), 27 days
* V52 over V51: +0.00165 (+0.00086 to +0.00255), 27 days
* V51 over the market base: -0.00131 (-0.00344 to +0.00054), 27 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00086 to +0.00255), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00086 to +0.00255), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 76 | +0.00012 (+0.00000 to +0.00028), 27 days | +0.00044 (+0.00000 to +0.00101), 7 days | +0.00177 (+0.00099 to +0.00265), 27 days | +0.00045 (-0.00114 to +0.00192), 27 days | -0.00007 (-0.00021 to +0.00000), 24 days | +0.005 (+0.000 to +0.016), 27 days | p=0.25 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00086 to +0.00255), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00076 (-0.00190 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00090 (-0.00062 to +0.00225), 27 days | -0.00042 (-0.00227 to +0.00133), 27 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.033 (-0.010 to +0.099), 27 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00086 to +0.00255), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 27 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00086 to +0.00255), 27 days | +0.00034 (-0.00126 to +0.00179), 27 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 27 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 864 | +0.00002 (-0.00069 to +0.00071), 27 days | -0.00052 (-0.00300 to +0.00177), 7 days | +0.00168 (+0.00078 to +0.00260), 27 days | +0.00036 (-0.00166 to +0.00221), 27 days | -0.00040 (-0.00224 to +0.00115), 24 days | -0.021 (-0.083 to +0.026), 27 days | p=0.82812 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00022 to -0.00003), 27 days; last-day parameters {"w": 0.002334025597986812}
* oa: -0.00019 (-0.00046 to +0.00001), 27 days; last-day parameters {"w": 0.007630807987794395}
* ss: -0.00001 (-0.00043 to +0.00038), 27 days; last-day parameters {"w": 0.03455508940029175}
* cp: -0.00004 (-0.00020 to +0.00010), 27 days; last-day parameters {"w": 0.02183649804235792}
* lhc: -0.00074 (-0.00288 to +0.00155), 27 days; last-day parameters {"d0": 0.11197, "d1": -0.10473, "d2": -0.08604, "z0": -0.02417, "z1": 0.0729, "z2": 0.06463, "t0": 0.03415, "t1": -0.02578, "t2": 0.07616}
* pi: +0.00013 (-0.00004 to +0.00035), 27 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00003 to +0.00001), 27 days; last-day parameters null
* stack: -0.00071 (-0.00245 to +0.00080), 27 days; last-day parameters {"ss": 0.0037380349410259103, "c_venue": 0.03273596876969511, "c_similar": 0.015121179066378585}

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
| hb | 2367 | 2.99169 | 2.94047 | 2.9401 |
| oa | 2367 | 2.99593 | 2.94047 | 2.9401 |
| ss | 2367 | 3.009 | 2.94047 | 2.9401 |
| cp | 2367 | 2.99159 | 2.94047 | 2.9401 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 900/849.7 (2.01) | 900/835.7 (2.58) | 900/837.3 (2.51) | 900/832.2 (2.72) |
| all | 0-0 | 241/232.3 (0.59) | 241/233.5 (0.51) | 241/235.4 (0.38) | 241/234.8 (0.42) |
| development | draw | 650/609.1 (1.93) | 650/598.4 (2.44) | 650/596.6 (2.53) | 650/593.8 (2.66) |
| development | 0-0 | 176/162.7 (1.08) | 176/164.1 (0.97) | 176/164.5 (0.93) | 176/164.6 (0.93) |
| final | draw | 250/240.6 (0.71) | 250/237.2 (0.96) | 250/240.7 (0.7) | 250/238.3 (0.88) |
| final | 0-0 | 65/69.6 (-0.58) | 65/69.3 (-0.55) | 65/70.8 (-0.73) | 65/70.2 (-0.66) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/62.8 (0.17) | 64/62.4 (0.23) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.02) | 15/15.1 (-0.02) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 127/107.4 (2.27); 2.3-2.7: 311/282.6 (1.98); 2.7-3.1: 302/291.5 (0.71); 3.1-9: 160/150.6 (0.86)
* favourite margin: 0-0.15: 369/320.1 (3.21); 0.15-0.35: 317/299.0 (1.21); 0.35-0.6: 179/173.7 (0.45); 0.6-1.1: 35/39.3 (-0.74)
* Days with more draws than V52 expected: 18 of 27.
* Day-to-day clustering: chi-square 33.02 on 27 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 763/725.2 (z 1.63)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1151; gain vs V52: +0.00136 (+0.00050 to +0.00235), 10 days; status: meets range condition.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 194 | +0.209 | -0.0180 | 0.0685 | no |
| back_four_away | 564 | +0.012 | +0.0346 | 0.8732 | no |
| unsettled_formation | 445 | +0.040 | +0.0476 | 0.617 | no |
| back_four_home | 566 | +0.062 | +0.0410 | 0.4107 | no |
| both_settled_formations | 315 | +0.183 | -0.0046 | 0.0736 | no |
| back_three_away | 196 | +0.352 | +0.0013 | 0.0063 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, cp, pi, ls. Draws: 900 observed; the plain market expected 849.7, V52 832.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (763 v 740.1, z 0.98) while V52 is not (763 v 725.2, z 1.63): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

