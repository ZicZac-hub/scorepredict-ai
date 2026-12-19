# V52.1 research: every new component tested separately

Generated 2026-12-19T00:02:40.059895+00:00. 2538 test games on 22 walk-forward days (2026-11-27 to 2026-12-18); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2538 | 3.02392 |
| market_base | 2538 | 2.93507 |
| v51 | 2538 | 2.93593 |
| v52 | 2538 | 2.93417 |

* V52 over the market base: +0.00022 (-0.00188 to +0.00202), 22 days
* V52 over V51: +0.00144 (+0.00055 to +0.00245), 22 days
* V51 over the market base: -0.00122 (-0.00350 to +0.00078), 22 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 36 | -0.00005 (-0.00015 to +0.00000), 22 days | -0.00015 (-0.00046 to +0.00000), 7 days | +0.00139 (+0.00049 to +0.00241), 22 days | +0.00018 (-0.00192 to +0.00197), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 91 | -0.00012 (-0.00032 to +0.00000), 22 days | -0.00039 (-0.00092 to +0.00000), 7 days | +0.00132 (+0.00038 to +0.00238), 22 days | +0.00010 (-0.00211 to +0.00197), 22 days | -0.00020 (-0.00061 to +0.00000), 20 days | -0.007 (-0.021 to +0.000), 22 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 91 | -0.00009 (-0.00040 to +0.00011), 22 days | -0.00030 (-0.00124 to +0.00030), 7 days | +0.00135 (+0.00037 to +0.00241), 22 days | +0.00013 (-0.00220 to +0.00204), 22 days | -0.00040 (-0.00121 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 91 | -0.00014 (-0.00036 to +0.00000), 22 days | -0.00043 (-0.00101 to +0.00000), 7 days | +0.00131 (+0.00036 to +0.00236), 22 days | +0.00009 (-0.00216 to +0.00198), 22 days | -0.00029 (-0.00088 to +0.00000), 20 days | -0.004 (-0.011 to +0.000), 22 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 480 | -0.00115 (-0.00275 to -0.00008), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00029 (-0.00171 to +0.00191), 22 days | -0.00093 (-0.00325 to +0.00123), 22 days | -0.00212 (-0.00549 to +0.00004), 20 days | +0.059 (-0.012 to +0.156), 22 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00144 (+0.00055 to +0.00245), 22 days | +0.00022 (-0.00188 to +0.00202), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 79 | -0.00000 (-0.00001 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00144 (+0.00054 to +0.00245), 22 days | +0.00022 (-0.00189 to +0.00202), 22 days | +0.00004 (+0.00000 to +0.00010), 20 days | +0.000 (+0.000 to +0.001), 22 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 722 | -0.00010 (-0.00082 to +0.00061), 22 days | -0.00030 (-0.00260 to +0.00193), 7 days | +0.00135 (+0.00011 to +0.00259), 22 days | +0.00013 (-0.00247 to +0.00230), 22 days | -0.00069 (-0.00308 to +0.00133), 20 days | -0.049 (-0.127 to -0.003), 22 days | p=0.9375 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00036 (-0.00080 to +0.00000), 22 days; last-day parameters {"w": 0.0195034582994699}
* oa: -0.00042 (-0.00107 to +0.00010), 22 days; last-day parameters {"w": 0.024298854324305848}
* ss: -0.00039 (-0.00119 to +0.00028), 22 days; last-day parameters {"w": 0.036351768627081435}
* cp: -0.00032 (-0.00072 to +0.00003), 22 days; last-day parameters {"w": 0.02619862864602937}
* lhc: -0.00151 (-0.00445 to +0.00169), 22 days; last-day parameters {"d0": 0.12611, "d1": -0.14751, "d2": -0.0799, "z0": 0.04533, "z1": 0.03793, "z2": 0.03072, "t0": -0.0118, "t1": 0.04356, "t2": 0.05751}
* pi: -0.00009 (-0.00025 to +0.00002), 22 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00000 (-0.00001 to +0.00001), 22 days; last-day parameters null
* stack: -0.00104 (-0.00286 to +0.00056), 22 days; last-day parameters {"c_venue": 0.06891088873959114, "c_form": 0.004501947198157625}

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
| hb | 1570 | 2.98954 | 2.92964 | 2.9297 |
| oa | 1570 | 2.99346 | 2.92964 | 2.9297 |
| ss | 1570 | 3.00965 | 2.92964 | 2.9297 |
| cp | 1570 | 2.99255 | 2.92964 | 2.9297 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 670/631.7 (1.77) | 670/615.5 (2.54) | 670/610.2 (2.8) | 670/607.6 (2.92) |
| all | 0-0 | 182/169.6 (0.99) | 182/166.5 (1.25) | 182/166.3 (1.26) | 182/165.8 (1.31) |
| development | draw | 485/453.2 (1.73) | 485/441.1 (2.41) | 485/432.5 (2.91) | 485/431.9 (2.94) |
| development | 0-0 | 134/121.5 (1.18) | 134/119.0 (1.43) | 134/117.3 (1.6) | 134/117.2 (1.61) |
| final | draw | 185/178.5 (0.57) | 185/174.3 (0.93) | 185/177.7 (0.63) | 185/175.6 (0.82) |
| final | 0-0 | 48/48.1 (-0.02) | 48/47.5 (0.07) | 48/49.0 (-0.15) | 48/48.5 (-0.08) |
| big_games | draw | 58/54.7 (0.52) | 58/53.7 (0.67) | 58/53.2 (0.76) | 58/52.8 (0.82) |
| big_games | 0-0 | 15/12.5 (0.73) | 15/12.7 (0.66) | 15/12.8 (0.64) | 15/12.8 (0.65) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 64/48.3 (2.7); 2.3-2.7: 247/215.5 (2.5); 2.7-3.1: 232/231.7 (0.03); 3.1-9: 127/112.0 (1.58)
* favourite margin: 0-0.15: 276/233.0 (3.3); 0.15-0.35: 232/214.6 (1.38); 0.35-0.6: 133/128.0 (0.5); 0.6-1.1: 29/31.9 (-0.55)
* Days with more draws than V52 expected: 15 of 22.
* Day-to-day clustering: chi-square 26.59 on 22 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 533/501.2 (z 1.64)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 291; gain vs V52: +0.00006 (-0.00126 to +0.00140), 5 days; status: waiting for games.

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

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 670 observed; the plain market expected 631.7, V52 607.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (533 v 521.9, z 0.56) while V52 is not (533 v 501.2, z 1.64): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

