# V52.1 research: every new component tested separately

Generated 2026-12-18T08:49:57.638587+00:00. 2919 test games on 21 walk-forward days (2026-11-27 to 2026-12-17); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2919 | 3.02284 |
| market_base | 2919 | 2.92749 |
| v51 | 2919 | 2.92723 |
| v52 | 2919 | 2.92551 |

* V52 over the market base: +0.00093 (-0.00092 to +0.00275), 21 days
* V52 over V51: +0.00173 (+0.00069 to +0.00286), 21 days
* V51 over the market base: -0.00080 (-0.00335 to +0.00158), 21 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00116 (-0.00292 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00058 (-0.00161 to +0.00238), 21 days | -0.00022 (-0.00258 to +0.00194), 21 days | -0.00246 (-0.00613 to +0.00000), 19 days | +0.052 (-0.012 to +0.149), 21 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00069 to +0.00286), 21 days | +0.00093 (-0.00092 to +0.00275), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 796 | +0.00001 (-0.00044 to +0.00050), 21 days | +0.00004 (-0.00127 to +0.00140), 7 days | +0.00175 (+0.00070 to +0.00291), 21 days | +0.00095 (-0.00106 to +0.00290), 21 days | +0.00008 (-0.00147 to +0.00155), 19 days | -0.001 (-0.024 to +0.022), 21 days | p=0.34375 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00016 (-0.00034 to -0.00001), 21 days; last-day parameters null
* oa: -0.00029 (-0.00071 to +0.00004), 21 days; last-day parameters {"w": 0.006523865005142069}
* ss: -0.00035 (-0.00107 to +0.00023), 21 days; last-day parameters {"w": 0.025535158078745915}
* cp: -0.00013 (-0.00028 to -0.00002), 21 days; last-day parameters {"w": 0.0028641386868415945}
* lhc: -0.00140 (-0.00451 to +0.00184), 21 days; last-day parameters {"d0": 0.16266, "d1": -0.2505, "d2": -0.10398, "z0": 0.03118, "z1": 0.03951, "z2": -0.0283, "t0": -0.02509, "t1": 0.01481, "t2": 0.09938}
* pi: -0.00011 (-0.00026 to +0.00000), 21 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00000 (-0.00000 to +0.00000), 21 days; last-day parameters null
* stack: -0.00091 (-0.00259 to +0.00056), 21 days; last-day parameters {"c_venue": 0.06917242197043136}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1695 | 2.98519 | 2.92905 | 2.92753 |
| oa | 1695 | 2.98764 | 2.92905 | 2.92753 |
| ss | 1695 | 3.00132 | 2.92905 | 2.92753 |
| cp | 1695 | 2.98754 | 2.92905 | 2.92753 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 776/730.7 (1.95) | 776/711.3 (2.81) | 776/706.4 (3.02) | 776/702.7 (3.19) |
| all | 0-0 | 214/200.5 (0.99) | 214/195.7 (1.36) | 214/195.9 (1.35) | 214/194.8 (1.43) |
| development | draw | 552/514.6 (1.92) | 552/500.4 (2.67) | 552/491.0 (3.17) | 552/490.0 (3.23) |
| development | 0-0 | 159/141.1 (1.57) | 159/137.2 (1.94) | 159/135.5 (2.1) | 159/135.1 (2.14) |
| final | draw | 224/216.0 (0.63) | 224/210.9 (1.04) | 224/215.4 (0.68) | 224/212.7 (0.9) |
| final | 0-0 | 55/59.4 (-0.59) | 55/58.5 (-0.47) | 55/60.4 (-0.73) | 55/59.7 (-0.63) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/49.4 (0.91) | 55/49.1 (0.96) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.8 (0.37) | 13/11.8 (0.36) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 101/70.4 (4.36); 2.3-2.7: 279/247.8 (2.31); 2.7-3.1: 266/256.5 (0.68); 3.1-9: 130/127.9 (0.21)
* favourite margin: 0-0.15: 318/269.4 (3.48); 0.15-0.35: 277/249.0 (2.06); 0.35-0.6: 153/148.6 (0.41); 0.6-1.1: 28/35.7 (-1.4)
* Days with more draws than V52 expected: 14 of 21.
* Day-to-day clustering: chi-square 32.37 on 21 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 610/567.8 (z 2.05)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 265; gain vs V52: +0.00110 (+0.00006 to +0.00215), 4 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 136 | +0.231 | -0.0356 | 0.1011 | no |
| back_four_away | 406 | +0.031 | +0.0140 | 0.7126 | no |
| unsettled_formation | 315 | -0.046 | +0.0292 | 0.6186 | no |
| back_four_home | 411 | +0.036 | +0.0197 | 0.6694 | no |
| back_three_away | 141 | +0.239 | -0.0171 | 0.097 | no |
| both_settled_formations | 232 | +0.262 | -0.0256 | 0.0215 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, ss, cp, pi, ls. Draws: 776 observed; the plain market expected 730.7, V52 702.7. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (610 v 591.3, z 0.89) while V52 is not (610 v 567.8, z 2.05): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

