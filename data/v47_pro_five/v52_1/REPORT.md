# V52.1 research: every new component tested separately

Generated 2026-12-27T00:14:06.729378+00:00. 3567 test games on 30 walk-forward days (2026-11-27 to 2026-12-26); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3567 | 3.05015 |
| market_base | 3567 | 2.93469 |
| v51 | 3567 | 2.93515 |
| v52 | 3567 | 2.93352 |

* V52 over the market base: +0.00047 (-0.00105 to +0.00188), 30 days
* V52 over V51: +0.00143 (+0.00060 to +0.00238), 30 days
* V51 over the market base: -0.00096 (-0.00306 to +0.00077), 30 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 48 | -0.00002 (-0.00007 to +0.00000), 30 days | -0.00010 (-0.00031 to +0.00000), 7 days | +0.00141 (+0.00057 to +0.00237), 30 days | +0.00045 (-0.00109 to +0.00187), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.003 (+0.000 to +0.010), 30 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00143 (+0.00060 to +0.00238), 30 days | +0.00047 (-0.00105 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 193 | +0.00006 (-0.00012 to +0.00023), 30 days | +0.00026 (-0.00052 to +0.00096), 7 days | +0.00149 (+0.00066 to +0.00244), 30 days | +0.00053 (-0.00104 to +0.00196), 30 days | -0.00026 (-0.00070 to +0.00000), 25 days | -0.003 (-0.023 to +0.014), 30 days | p=0.3125 fail | no |
| Change-point aware strength (cp) | 170 | +0.00003 (-0.00012 to +0.00020), 30 days | +0.00012 (-0.00052 to +0.00086), 7 days | +0.00146 (+0.00066 to +0.00238), 30 days | +0.00050 (-0.00105 to +0.00190), 30 days | -0.00003 (-0.00008 to +0.00000), 25 days | +0.006 (-0.006 to +0.021), 30 days | p=0.5 fail | no |
| Conditional low/high-goal calibration (lhc) | 334 | -0.00089 (-0.00199 to -0.00007), 30 days | -0.00092 (-0.00277 to +0.00000), 7 days | +0.00054 (-0.00099 to +0.00193), 30 days | -0.00042 (-0.00235 to +0.00127), 30 days | -0.00153 (-0.00407 to +0.00000), 25 days | -0.024 (-0.157 to +0.076), 30 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00143 (+0.00060 to +0.00238), 30 days | +0.00047 (-0.00105 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 30 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00143 (+0.00060 to +0.00238), 30 days | +0.00047 (-0.00105 to +0.00188), 30 days | +0.00000 (+0.00000 to +0.00000), 25 days | +0.000 (+0.000 to +0.000), 30 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 980 | -0.00005 (-0.00069 to +0.00060), 30 days | +0.00016 (-0.00109 to +0.00199), 7 days | +0.00138 (+0.00041 to +0.00238), 30 days | +0.00042 (-0.00141 to +0.00213), 30 days | -0.00088 (-0.00276 to +0.00072), 25 days | +0.007 (-0.009 to +0.026), 30 days | p=0.80615 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00011 (-0.00021 to -0.00002), 30 days; last-day parameters {"w": 0.013081298953483762}
* oa: -0.00020 (-0.00044 to -0.00001), 30 days; last-day parameters {"w": 0.016441176210675965}
* ss: +0.00002 (-0.00041 to +0.00042), 30 days; last-day parameters {"w": 0.040131227450861076}
* cp: -0.00001 (-0.00020 to +0.00019), 30 days; last-day parameters {"w": 0.03274818974203519}
* lhc: -0.00117 (-0.00311 to +0.00092), 30 days; last-day parameters {"d0": 0.11306, "d1": -0.08316, "d2": -0.1085, "z0": -0.04616, "z1": 0.10356, "z2": 0.08699, "t0": 0.02813, "t1": -0.00865, "t2": 0.07705}
* pi: +0.00015 (-0.00002 to +0.00036), 30 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00002 to +0.00001), 30 days; last-day parameters null
* stack: -0.00080 (-0.00232 to +0.00052), 30 days; last-day parameters {"ss": 0.007955283762123835, "c_venue": 0.030794414322680208, "c_similar": 0.020519455152118938}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2536 | 2.9817 | 2.93108 | 2.93062 |
| oa | 2536 | 2.9866 | 2.93108 | 2.93062 |
| ss | 2536 | 2.99749 | 2.93108 | 2.93062 |
| cp | 2536 | 2.98077 | 2.93108 | 2.93062 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 938/893.8 (1.72) | 938/879.2 (2.3) | 938/882.0 (2.19) | 938/876.2 (2.42) |
| all | 0-0 | 252/247.1 (0.33) | 252/248.3 (0.25) | 252/250.6 (0.09) | 252/249.9 (0.14) |
| development | draw | 713/673.6 (1.76) | 713/662.2 (2.29) | 713/664.9 (2.16) | 713/660.2 (2.38) |
| development | 0-0 | 195/180.7 (1.11) | 195/182.1 (1.0) | 195/183.9 (0.85) | 195/183.4 (0.89) |
| final | draw | 225/220.2 (0.38) | 225/217.1 (0.63) | 225/217.1 (0.62) | 225/216.1 (0.71) |
| final | 0-0 | 57/66.4 (-1.21) | 57/66.2 (-1.18) | 57/66.6 (-1.24) | 57/66.4 (-1.22) |
| big_games | draw | 64/64.0 (0.01) | 64/63.0 (0.15) | 64/63.4 (0.09) | 64/62.9 (0.16) |
| big_games | 0-0 | 15/14.6 (0.1) | 15/15.0 (0.01) | 15/15.2 (-0.06) | 15/15.2 (-0.05) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 143/123.5 (2.11); 2.3-2.7: 319/294.9 (1.64); 2.7-3.1: 310/302.3 (0.51); 3.1-9: 166/155.5 (0.94)
* favourite margin: 0-0.15: 388/336.3 (3.32); 0.15-0.35: 326/316.2 (0.64); 0.35-0.6: 188/181.8 (0.52); 0.6-1.1: 36/41.8 (-0.98)
* Days with more draws than V52 expected: 19 of 30.
* Day-to-day clustering: chi-square 33.66 on 30 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 802/769.5 (z 1.36)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1322; gain vs V52: +0.00081 (-0.00031 to +0.00198), 13 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 197 | +0.211 | -0.0221 | 0.0626 | no |
| back_four_away | 585 | +0.014 | +0.0342 | 0.8416 | no |
| unsettled_formation | 458 | +0.029 | +0.0409 | 0.711 | no |
| back_four_home | 587 | +0.057 | +0.0407 | 0.436 | no |
| both_settled_formations | 326 | +0.190 | +0.0026 | 0.0592 | no |
| back_three_away | 199 | +0.337 | -0.0022 | 0.0082 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): oa, pi, ls. Draws: 938 observed; the plain market expected 893.8, V52 876.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (802 v 784.5, z 0.73) while V52 is not (802 v 769.5, z 1.36): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

