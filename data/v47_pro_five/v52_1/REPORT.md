# V52.1 research: every new component tested separately

Generated 2026-12-18T13:24:14.973762+00:00. 2526 test games on 22 walk-forward days (2026-11-27 to 2026-12-18); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2526 | 3.02615 |
| market_base | 2526 | 2.93684 |
| v51 | 2526 | 2.93769 |
| v52 | 2526 | 2.93594 |

* V52 over the market base: +0.00004 (-0.00240 to +0.00201), 22 days
* V52 over V51: +0.00138 (+0.00045 to +0.00241), 22 days
* V51 over the market base: -0.00134 (-0.00377 to +0.00075), 22 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 36 | -0.00005 (-0.00015 to +0.00000), 22 days | -0.00015 (-0.00046 to +0.00000), 7 days | +0.00133 (+0.00040 to +0.00239), 22 days | -0.00001 (-0.00245 to +0.00197), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 79 | -0.00014 (-0.00036 to +0.00000), 22 days | -0.00045 (-0.00105 to +0.00000), 7 days | +0.00124 (+0.00023 to +0.00232), 22 days | -0.00011 (-0.00271 to +0.00197), 22 days | -0.00020 (-0.00061 to +0.00000), 20 days | -0.012 (-0.037 to +0.000), 22 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 79 | -0.00015 (-0.00056 to +0.00011), 22 days | -0.00047 (-0.00175 to +0.00024), 7 days | +0.00123 (+0.00008 to +0.00238), 22 days | -0.00011 (-0.00290 to +0.00204), 22 days | -0.00040 (-0.00121 to +0.00000), 20 days | -0.006 (-0.018 to +0.000), 22 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 79 | -0.00016 (-0.00045 to +0.00000), 22 days | -0.00052 (-0.00128 to +0.00000), 7 days | +0.00121 (+0.00016 to +0.00231), 22 days | -0.00013 (-0.00280 to +0.00197), 22 days | -0.00029 (-0.00088 to +0.00000), 20 days | -0.006 (-0.018 to +0.000), 22 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 480 | -0.00115 (-0.00275 to -0.00008), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00022 (-0.00177 to +0.00185), 22 days | -0.00112 (-0.00364 to +0.00119), 22 days | -0.00212 (-0.00549 to +0.00004), 20 days | +0.059 (-0.012 to +0.156), 22 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00138 (+0.00045 to +0.00241), 22 days | +0.00004 (-0.00240 to +0.00201), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 79 | -0.00000 (-0.00001 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00138 (+0.00045 to +0.00240), 22 days | +0.00003 (-0.00241 to +0.00201), 22 days | +0.00004 (+0.00000 to +0.00010), 20 days | +0.000 (+0.000 to +0.001), 22 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 710 | -0.00019 (-0.00111 to +0.00060), 22 days | -0.00060 (-0.00350 to +0.00192), 7 days | +0.00119 (-0.00034 to +0.00254), 22 days | -0.00015 (-0.00330 to +0.00230), 22 days | -0.00069 (-0.00308 to +0.00133), 20 days | -0.063 (-0.167 to -0.003), 22 days | p=0.9375 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00037 (-0.00082 to -0.00001), 22 days; last-day parameters {"w": 0.0195034582994699}
* oa: -0.00044 (-0.00110 to +0.00009), 22 days; last-day parameters {"w": 0.024298854324305848}
* ss: -0.00045 (-0.00129 to +0.00027), 22 days; last-day parameters {"w": 0.036351768627081435}
* cp: -0.00035 (-0.00078 to +0.00002), 22 days; last-day parameters {"w": 0.02619862864602937}
* lhc: -0.00131 (-0.00427 to +0.00195), 22 days; last-day parameters {"d0": 0.12611, "d1": -0.14751, "d2": -0.0799, "z0": 0.04533, "z1": 0.03793, "z2": 0.03072, "t0": -0.0118, "t1": 0.04356, "t2": 0.05751}
* pi: -0.00009 (-0.00025 to +0.00003), 22 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00000 (-0.00001 to +0.00001), 22 days; last-day parameters null
* stack: -0.00114 (-0.00303 to +0.00052), 22 days; last-day parameters {"c_venue": 0.06891088873959114, "c_form": 0.004501947198157625}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive, five_double_not_worse

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1558 | 2.99262 | 2.93247 | 2.93253 |
| oa | 1558 | 2.99651 | 2.93247 | 2.93253 |
| ss | 1558 | 3.01307 | 2.93247 | 2.93253 |
| cp | 1558 | 2.9957 | 2.93247 | 2.93253 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 668/628.5 (1.83) | 668/612.4 (2.6) | 668/606.8 (2.87) | 668/604.3 (2.99) |
| all | 0-0 | 182/168.5 (1.08) | 182/165.5 (1.34) | 182/165.2 (1.36) | 182/164.7 (1.4) |
| development | draw | 485/453.2 (1.73) | 485/441.1 (2.41) | 485/432.5 (2.91) | 485/431.9 (2.94) |
| development | 0-0 | 134/121.5 (1.18) | 134/119.0 (1.43) | 134/117.3 (1.6) | 134/117.2 (1.61) |
| final | draw | 183/175.3 (0.67) | 183/171.3 (1.04) | 183/174.4 (0.76) | 183/172.4 (0.93) |
| final | 0-0 | 48/47.0 (0.15) | 48/46.5 (0.23) | 48/47.9 (0.02) | 48/47.4 (0.09) |
| big_games | draw | 58/54.7 (0.52) | 58/53.7 (0.67) | 58/53.2 (0.76) | 58/52.8 (0.82) |
| big_games | 0-0 | 15/12.5 (0.73) | 15/12.7 (0.66) | 15/12.8 (0.64) | 15/12.8 (0.65) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 64/47.1 (2.96); 2.3-2.7: 245/214.5 (2.43); 2.7-3.1: 232/230.9 (0.08); 3.1-9: 127/111.8 (1.61)
* favourite margin: 0-0.15: 276/231.8 (3.4); 0.15-0.35: 232/213.7 (1.45); 0.35-0.6: 131/126.9 (0.42); 0.6-1.1: 29/31.9 (-0.55)
* Days with more draws than V52 expected: 16 of 22.
* Day-to-day clustering: chi-square 26.57 on 22 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 531/498.0 (z 1.7)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 279; gain vs V52: +0.00006 (-0.00125 to +0.00140), 5 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 135 | +0.195 | -0.0263 | 0.1711 | no |
| back_four_away | 403 | -0.021 | +0.0201 | 0.8021 | no |
| unsettled_formation | 307 | -0.098 | +0.0348 | 0.2821 | no |
| back_four_home | 406 | -0.007 | +0.0246 | 0.935 | no |
| back_three_away | 138 | +0.231 | -0.0119 | 0.1149 | no |
| both_settled_formations | 234 | +0.229 | -0.0181 | 0.0462 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 668 observed; the plain market expected 628.5, V52 604.3. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (531 v 518.7, z 0.63) while V52 is not (531 v 498.0, z 1.7): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

