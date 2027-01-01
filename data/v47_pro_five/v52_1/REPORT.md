# V52.1 research: every new component tested separately

Generated 2027-01-01T21:54:44.989567+00:00. 4116 test games on 36 walk-forward days (2026-11-27 to 2027-01-01); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4116 | 3.04793 |
| market_base | 4116 | 2.92874 |
| v51 | 4116 | 2.92942 |
| v52 | 4116 | 2.92753 |

* V52 over the market base: +0.00073 (-0.00050 to +0.00191), 36 days
* V52 over V51: +0.00163 (+0.00076 to +0.00249), 36 days
* V51 over the market base: -0.00090 (-0.00247 to +0.00064), 36 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 118 | -0.00003 (-0.00008 to +0.00000), 36 days | -0.00002 (-0.00005 to +0.00000), 7 days | +0.00161 (+0.00073 to +0.00246), 36 days | +0.00071 (-0.00053 to +0.00191), 36 days | -0.00003 (-0.00008 to +0.00000), 29 days | +0.004 (-0.002 to +0.017), 36 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 36 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00163 (+0.00076 to +0.00249), 36 days | +0.00073 (-0.00050 to +0.00191), 36 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 36 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 621 | -0.00003 (-0.00023 to +0.00016), 36 days | -0.00032 (-0.00088 to +0.00015), 7 days | +0.00160 (+0.00074 to +0.00244), 36 days | +0.00070 (-0.00061 to +0.00197), 36 days | -0.00080 (-0.00163 to -0.00016), 29 days | -0.001 (-0.018 to +0.017), 36 days | p=0.63672 fail | no |
| Change-point aware strength (cp) | 246 | +0.00002 (-0.00011 to +0.00018), 36 days | +0.00003 (+0.00000 to +0.00005), 7 days | +0.00166 (+0.00084 to +0.00248), 36 days | +0.00076 (-0.00051 to +0.00197), 36 days | -0.00006 (-0.00018 to +0.00000), 29 days | -0.004 (-0.015 to +0.003), 36 days | p=0.3125 fail | no |
| Conditional low/high-goal calibration (lhc) | 372 | -0.00081 (-0.00181 to -0.00013), 36 days | -0.00023 (-0.00070 to +0.00000), 7 days | +0.00082 (-0.00068 to +0.00208), 36 days | -0.00008 (-0.00162 to +0.00135), 36 days | -0.00136 (-0.00365 to +0.00000), 29 days | -0.028 (-0.149 to +0.059), 36 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 36 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00163 (+0.00076 to +0.00249), 36 days | +0.00073 (-0.00050 to +0.00191), 36 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 36 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 36 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00163 (+0.00076 to +0.00249), 36 days | +0.00073 (-0.00050 to +0.00191), 36 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 36 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1492 | -0.00003 (-0.00051 to +0.00045), 36 days | -0.00047 (-0.00094 to -0.00005), 7 days | +0.00161 (+0.00063 to +0.00257), 36 days | +0.00071 (-0.00069 to +0.00209), 36 days | -0.00101 (-0.00303 to +0.00081), 29 days | -0.011 (-0.034 to +0.012), 36 days | p=0.5 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00024 to -0.00001), 36 days; last-day parameters null
* oa: -0.00019 (-0.00043 to +0.00002), 36 days; last-day parameters null
* ss: -0.00006 (-0.00047 to +0.00033), 36 days; last-day parameters {"w": 0.015897207292134834}
* cp: -0.00008 (-0.00031 to +0.00014), 36 days; last-day parameters {"w": 0.014920010092109325}
* lhc: -0.00074 (-0.00251 to +0.00111), 36 days; last-day parameters {"d0": 0.11215, "d1": -0.10544, "d2": -0.06405, "z0": -0.03855, "z1": 0.04834, "z2": 0.08322, "t0": -0.00754, "t1": -0.00194, "t2": 0.14421}
* pi: -0.00014 (-0.00067 to +0.00023), 36 days; last-day parameters null
* ls: -0.00001 (-0.00003 to +0.00001), 36 days; last-day parameters null
* stack: -0.00081 (-0.00213 to +0.00036), 36 days; last-day parameters {"c_venue": 0.022137514869817874}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 3076 | 2.97416 | 2.92293 | 2.92237 |
| oa | 3076 | 2.97845 | 2.92293 | 2.92237 |
| ss | 3076 | 2.98993 | 2.92293 | 2.92237 |
| cp | 3076 | 2.97256 | 2.92293 | 2.92237 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1087/1032.5 (1.97) | 1087/1016.0 (2.58) | 1087/1020.2 (2.43) | 1087/1013.0 (2.69) |
| all | 0-0 | 297/287.0 (0.62) | 297/288.6 (0.52) | 297/291.3 (0.35) | 297/290.6 (0.39) |
| development | draw | 920/875.8 (1.74) | 920/861.5 (2.31) | 920/864.0 (2.21) | 920/858.4 (2.43) |
| development | 0-0 | 245/241.2 (0.25) | 245/242.4 (0.18) | 245/244.2 (0.05) | 245/243.7 (0.09) |
| final | draw | 167/156.7 (0.96) | 167/154.5 (1.17) | 167/156.2 (1.01) | 167/154.6 (1.16) |
| final | 0-0 | 52/45.7 (0.97) | 52/46.2 (0.89) | 52/47.0 (0.76) | 52/46.9 (0.78) |
| big_games | draw | 70/68.6 (0.19) | 70/67.6 (0.34) | 70/68.0 (0.27) | 70/67.4 (0.36) |
| big_games | 0-0 | 17/15.8 (0.32) | 17/16.1 (0.22) | 17/16.5 (0.13) | 17/16.4 (0.15) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 177/152.8 (2.35); 2.3-2.7: 361/332.1 (1.86); 2.7-3.1: 366/353.3 (0.77); 3.1-9: 183/174.8 (0.7)
* favourite margin: 0-0.15: 443/385.5 (3.45); 0.15-0.35: 371/364.4 (0.41); 0.35-0.6: 229/215.7 (1.03); 0.6-1.1: 44/47.5 (-0.54)
* Days with more draws than V52 expected: 24 of 36.
* Day-to-day clustering: chi-square 39.09 on 36 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 951/906.2 (z 1.72)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1871; gain vs V52: +0.00046 (-0.00035 to +0.00131), 19 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 239 | +0.125 | +0.0041 | 0.2255 | no |
| back_four_away | 712 | -0.005 | +0.0318 | 0.9392 | no |
| unsettled_formation | 546 | +0.030 | +0.0377 | 0.6738 | no |
| back_four_home | 714 | +0.055 | +0.0384 | 0.4 | no |
| both_settled_formations | 407 | +0.130 | +0.0191 | 0.1438 | no |
| back_three_away | 241 | +0.302 | +0.0237 | 0.0085 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): oa, pi, ls. Draws: 1087 observed; the plain market expected 1032.5, V52 1013.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (951 v 923.2, z 1.06) while V52 is not (951 v 906.2, z 1.72): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

