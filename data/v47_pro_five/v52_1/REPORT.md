# V52.1 research: every new component tested separately

Generated 2026-12-29T21:44:13.750239+00:00. 3921 test games on 33 walk-forward days (2026-11-27 to 2026-12-29); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3921 | 3.05021 |
| market_base | 3921 | 2.93088 |
| v51 | 3921 | 2.93121 |
| v52 | 3921 | 2.92941 |

* V52 over the market base: +0.00076 (-0.00070 to +0.00206), 33 days
* V52 over V51: +0.00160 (+0.00084 to +0.00246), 33 days
* V51 over the market base: -0.00083 (-0.00275 to +0.00081), 33 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00084 to +0.00246), 33 days | +0.00076 (-0.00070 to +0.00206), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00003 (-0.00007 to +0.00000), 33 days | -0.00012 (-0.00035 to +0.00000), 7 days | +0.00157 (+0.00079 to +0.00243), 33 days | +0.00074 (-0.00073 to +0.00205), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.003 (+0.000 to +0.009), 33 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 466 | +0.00001 (-0.00013 to +0.00014), 33 days | -0.00013 (-0.00073 to +0.00040), 7 days | +0.00160 (+0.00083 to +0.00244), 33 days | +0.00077 (-0.00072 to +0.00213), 33 days | -0.00027 (-0.00069 to +0.00003), 27 days | -0.014 (-0.033 to +0.000), 33 days | p=0.34375 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00084 to +0.00246), 33 days | +0.00076 (-0.00070 to +0.00206), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00074 (-0.00179 to +0.00002), 33 days | -0.00056 (-0.00284 to +0.00116), 7 days | +0.00086 (-0.00059 to +0.00210), 33 days | +0.00003 (-0.00177 to +0.00167), 33 days | -0.00144 (-0.00378 to -0.00003), 27 days | -0.001 (-0.111 to +0.090), 33 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00084 to +0.00246), 33 days | +0.00076 (-0.00070 to +0.00206), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 33 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00084 to +0.00246), 33 days | +0.00076 (-0.00070 to +0.00206), 33 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 33 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1710 | -0.00033 (-0.00156 to +0.00060), 33 days | +0.00006 (-0.00099 to +0.00138), 7 days | +0.00127 (+0.00038 to +0.00208), 33 days | +0.00044 (-0.00200 to +0.00242), 33 days | -0.00010 (-0.00373 to +0.00414), 27 days | -0.020 (-0.078 to +0.040), 33 days | p=0.59274 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00005 to -0.00000), 33 days; last-day parameters null
* oa: -0.00010 (-0.00019 to -0.00002), 33 days; last-day parameters null
* ss: -0.00006 (-0.00034 to +0.00022), 33 days; last-day parameters {"w": 0.02332012342513883}
* cp: +0.00001 (-0.00010 to +0.00013), 33 days; last-day parameters {"w": 0.019348512481442242}
* lhc: -0.00113 (-0.00295 to +0.00085), 33 days; last-day parameters {"d0": 0.10707, "d1": -0.08891, "d2": -0.06462, "z0": -0.02797, "z1": 0.04145, "z2": 0.05301, "t0": 0.00182, "t1": 0.01883, "t2": 0.10644}
* pi: +0.00009 (-0.00009 to +0.00030), 33 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00004 to +0.00001), 33 days; last-day parameters null
* stack: -0.00049 (-0.00187 to +0.00068), 33 days; last-day parameters {"c_venue": 0.04501025231036064}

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
| hb | 2883 | 2.97661 | 2.92574 | 2.92488 |
| oa | 2883 | 2.98017 | 2.92574 | 2.92488 |
| ss | 2883 | 2.99219 | 2.92574 | 2.92488 |
| cp | 2883 | 2.97432 | 2.92574 | 2.92488 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1029/982.3 (1.73) | 1029/966.4 (2.33) | 1029/969.9 (2.2) | 1029/963.4 (2.45) |
| all | 0-0 | 280/271.7 (0.53) | 280/273.1 (0.43) | 280/275.8 (0.26) | 280/275.1 (0.31) |
| development | draw | 884/839.8 (1.77) | 884/826.0 (2.34) | 884/829.1 (2.21) | 884/823.5 (2.44) |
| development | 0-0 | 237/229.1 (0.55) | 237/230.2 (0.47) | 237/232.5 (0.31) | 237/231.8 (0.36) |
| final | draw | 145/142.4 (0.25) | 145/140.5 (0.45) | 145/140.8 (0.41) | 145/139.9 (0.5) |
| final | 0-0 | 43/42.6 (0.06) | 43/43.0 (0.0) | 43/43.3 (-0.05) | 43/43.4 (-0.06) |
| big_games | draw | 67/66.1 (0.12) | 67/65.1 (0.27) | 67/65.6 (0.2) | 67/65.0 (0.28) |
| big_games | 0-0 | 16/15.1 (0.23) | 16/15.5 (0.13) | 16/15.7 (0.08) | 16/15.7 (0.09) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 163/141.0 (2.23); 2.3-2.7: 341/316.4 (1.62); 2.7-3.1: 349/336.0 (0.82); 3.1-9: 176/170.1 (0.51)
* favourite margin: 0-0.15: 420/369.0 (3.13); 0.15-0.35: 357/345.3 (0.73); 0.35-0.6: 211/203.1 (0.63); 0.6-1.1: 41/46.0 (-0.8)
* Days with more draws than V52 expected: 21 of 33.
* Day-to-day clustering: chi-square 35.42 on 33 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 893/856.5 (z 1.45)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1676; gain vs V52: +0.00054 (-0.00042 to +0.00149), 16 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 220 | +0.133 | -0.0012 | 0.2139 | no |
| back_four_away | 647 | -0.022 | +0.0381 | 0.739 | no |
| unsettled_formation | 501 | +0.034 | +0.0418 | 0.6441 | no |
| back_four_home | 647 | +0.046 | +0.0401 | 0.5088 | no |
| both_settled_formations | 366 | +0.114 | +0.0130 | 0.2246 | no |
| back_three_away | 220 | +0.332 | +0.0049 | 0.006 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1029 observed; the plain market expected 982.3, V52 963.4. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (893 v 872.9, z 0.79) while V52 is not (893 v 856.5, z 1.45): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

