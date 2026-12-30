# V52.1 research: every new component tested separately

Generated 2026-12-30T10:06:53.256606+00:00. 3921 test games on 33 walk-forward days (2026-11-27 to 2026-12-29); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3921 | 3.05021 |
| market_base | 3921 | 2.93088 |
| v51 | 3921 | 2.93116 |
| v52 | 3921 | 2.92938 |

* V52 over the market base: +0.00074 (-0.00069 to +0.00207), 33 days
* V52 over V51: +0.00161 (+0.00082 to +0.00248), 33 days
* V51 over the market base: -0.00087 (-0.00277 to +0.00072), 33 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00082 to +0.00248), 33 days | +0.00074 (-0.00069 to +0.00207), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00002 (-0.00007 to +0.00000), 33 days | -0.00011 (-0.00032 to +0.00000), 7 days | +0.00159 (+0.00080 to +0.00246), 33 days | +0.00072 (-0.00073 to +0.00205), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 466 | +0.00001 (-0.00012 to +0.00015), 33 days | -0.00011 (-0.00069 to +0.00042), 7 days | +0.00162 (+0.00085 to +0.00246), 33 days | +0.00075 (-0.00071 to +0.00212), 33 days | -0.00028 (-0.00071 to +0.00002), 27 days | +0.002 (-0.013 to +0.018), 33 days | p=0.34375 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00082 to +0.00248), 33 days | +0.00074 (-0.00069 to +0.00207), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00073 (-0.00178 to +0.00002), 33 days | -0.00056 (-0.00283 to +0.00115), 7 days | +0.00088 (-0.00061 to +0.00214), 33 days | +0.00001 (-0.00176 to +0.00161), 33 days | -0.00143 (-0.00378 to -0.00002), 27 days | -0.007 (-0.129 to +0.090), 33 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00082 to +0.00248), 33 days | +0.00074 (-0.00069 to +0.00207), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00161 (+0.00082 to +0.00248), 33 days | +0.00074 (-0.00069 to +0.00207), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1710 | -0.00032 (-0.00156 to +0.00061), 33 days | +0.00005 (-0.00099 to +0.00142), 7 days | +0.00129 (+0.00036 to +0.00212), 33 days | +0.00042 (-0.00201 to +0.00240), 33 days | -0.00011 (-0.00374 to +0.00413), 27 days | -0.025 (-0.075 to +0.021), 33 days | p=0.59274 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00005 to -0.00000), 33 days; last-day parameters null
* oa: -0.00010 (-0.00019 to -0.00002), 33 days; last-day parameters null
* ss: -0.00005 (-0.00033 to +0.00023), 33 days; last-day parameters {"w": 0.023616375439344937}
* cp: +0.00001 (-0.00010 to +0.00013), 33 days; last-day parameters {"w": 0.019929007820091636}
* lhc: -0.00113 (-0.00296 to +0.00085), 33 days; last-day parameters {"d0": 0.10685, "d1": -0.08826, "d2": -0.06406, "z0": -0.02813, "z1": 0.04117, "z2": 0.05373, "t0": 0.00189, "t1": 0.01903, "t2": 0.10615}
* pi: +0.00008 (-0.00010 to +0.00030), 33 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00004 to +0.00001), 33 days; last-day parameters null
* stack: -0.00049 (-0.00187 to +0.00070), 33 days; last-day parameters {"c_venue": 0.045229655728378615}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2883 | 2.97664 | 2.92574 | 2.92484 |
| oa | 2883 | 2.98016 | 2.92574 | 2.92484 |
| ss | 2883 | 2.99213 | 2.92574 | 2.92484 |
| cp | 2883 | 2.97426 | 2.92574 | 2.92484 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1029/982.3 (1.73) | 1029/966.4 (2.33) | 1029/969.9 (2.2) | 1029/963.4 (2.45) |
| all | 0-0 | 280/271.7 (0.53) | 280/273.1 (0.43) | 280/275.8 (0.26) | 280/275.2 (0.3) |
| development | draw | 884/839.8 (1.77) | 884/826.0 (2.34) | 884/829.0 (2.21) | 884/823.5 (2.44) |
| development | 0-0 | 237/229.1 (0.55) | 237/230.2 (0.47) | 237/232.5 (0.31) | 237/231.8 (0.36) |
| final | draw | 145/142.4 (0.25) | 145/140.5 (0.45) | 145/140.9 (0.4) | 145/140.0 (0.49) |
| final | 0-0 | 43/42.6 (0.06) | 43/43.0 (0.0) | 43/43.4 (-0.06) | 43/43.4 (-0.06) |
| big_games | draw | 67/66.1 (0.12) | 67/65.1 (0.27) | 67/65.5 (0.21) | 67/65.0 (0.28) |
| big_games | 0-0 | 16/15.1 (0.23) | 16/15.5 (0.13) | 16/15.7 (0.08) | 16/15.7 (0.08) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 164/141.3 (2.29); 2.3-2.7: 340/316.4 (1.55); 2.7-3.1: 349/335.4 (0.85); 3.1-9: 176/170.3 (0.49)
* favourite margin: 0-0.15: 420/369.3 (3.1); 0.15-0.35: 356/344.8 (0.7); 0.35-0.6: 212/203.3 (0.69); 0.6-1.1: 41/46.0 (-0.8)
* Days with more draws than V52 expected: 21 of 33.
* Day-to-day clustering: chi-square 35.5 on 33 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 893/856.5 (z 1.45)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1676; gain vs V52: +0.00061 (-0.00033 to +0.00154), 16 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 220 | +0.134 | -0.0012 | 0.2132 | no |
| back_four_away | 647 | -0.022 | +0.0381 | 0.74 | no |
| unsettled_formation | 501 | +0.034 | +0.0418 | 0.6435 | no |
| back_four_home | 647 | +0.046 | +0.0401 | 0.5079 | no |
| both_settled_formations | 366 | +0.114 | +0.0130 | 0.2237 | no |
| back_three_away | 220 | +0.333 | +0.0048 | 0.006 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1029 observed; the plain market expected 982.3, V52 963.4. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (893 v 872.9, z 0.79) while V52 is not (893 v 856.5, z 1.45): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

