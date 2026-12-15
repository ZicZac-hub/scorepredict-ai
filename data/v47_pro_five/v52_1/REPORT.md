# V52.1 research: every new component tested separately

Generated 2026-12-15T00:25:55.998375+00:00. 2736 test games on 18 walk-forward days (2026-11-27 to 2026-12-14); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2736 | 3.03176 |
| market_base | 2736 | 2.9301 |
| v51 | 2736 | 2.92987 |
| v52 | 2736 | 2.92791 |

* V52 over the market base: +0.00136 (-0.00082 to +0.00347), 18 days
* V52 over V51: +0.00200 (+0.00077 to +0.00344), 18 days
* V51 over the market base: -0.00063 (-0.00377 to +0.00203), 18 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 566 | -0.00074 (-0.00160 to -0.00002), 18 days | -0.00089 (-0.00281 to +0.00044), 7 days | +0.00126 (+0.00023 to +0.00236), 18 days | +0.00063 (-0.00231 to +0.00325), 18 days | +0.00189 (-0.00121 to +0.00533), 18 days | -0.028 (-0.059 to -0.002), 18 days | p=0.9375 fail | no |
| Opponent-adjusted venue-split strength (oa) | 566 | -0.00079 (-0.00186 to +0.00007), 18 days | -0.00097 (-0.00336 to +0.00081), 7 days | +0.00120 (+0.00021 to +0.00224), 18 days | +0.00057 (-0.00260 to +0.00331), 18 days | +0.00241 (-0.00110 to +0.00629), 18 days | -0.039 (-0.079 to -0.005), 18 days | p=0.9375 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 1170 | -0.00084 (-0.00228 to +0.00021), 18 days | -0.00161 (-0.00514 to +0.00103), 7 days | +0.00116 (+0.00031 to +0.00213), 18 days | +0.00052 (-0.00288 to +0.00338), 18 days | +0.00119 (-0.00316 to +0.00587), 18 days | -0.075 (-0.163 to -0.009), 18 days | p=0.88672 fail | no |
| Change-point aware strength (cp) | 566 | -0.00079 (-0.00158 to -0.00009), 18 days | -0.00080 (-0.00226 to +0.00032), 7 days | +0.00121 (+0.00007 to +0.00243), 18 days | +0.00058 (-0.00227 to +0.00319), 18 days | +0.00174 (-0.00098 to +0.00485), 18 days | -0.022 (-0.060 to +0.010), 18 days | p=0.9375 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00134 (-0.00339 to +0.00000), 18 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00066 (-0.00204 to +0.00294), 18 days | +0.00003 (-0.00248 to +0.00227), 18 days | -0.00260 (-0.00648 to +0.00000), 18 days | +0.050 (-0.035 to +0.163), 18 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 18 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00200 (+0.00077 to +0.00344), 18 days | +0.00136 (-0.00082 to +0.00347), 18 days | +0.00000 (+0.00000 to +0.00000), 18 days | +0.000 (+0.000 to +0.000), 18 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 249 | -0.00004 (-0.00023 to +0.00010), 18 days | -0.00021 (-0.00062 to +0.00000), 7 days | +0.00196 (+0.00063 to +0.00343), 18 days | +0.00133 (-0.00088 to +0.00350), 18 days | +0.00023 (-0.00064 to +0.00136), 18 days | +0.006 (-0.000 to +0.014), 18 days | p=0.5 fail | no |
| Chronological ML stacking of every grid (stack) | 2294 | -0.00104 (-0.00277 to +0.00027), 18 days | -0.00223 (-0.00628 to +0.00097), 7 days | +0.00096 (-0.00011 to +0.00209), 18 days | +0.00032 (-0.00340 to +0.00352), 18 days | +0.00168 (-0.00343 to +0.00711), 18 days | -0.079 (-0.144 to -0.016), 18 days | p=0.86658 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00080 (-0.00173 to +0.00003), 18 days; last-day parameters null
* oa: -0.00089 (-0.00204 to +0.00011), 18 days; last-day parameters null
* ss: -0.00070 (-0.00221 to +0.00046), 18 days; last-day parameters {"w": 0.030794294195137968}
* cp: -0.00077 (-0.00165 to +0.00005), 18 days; last-day parameters null
* lhc: -0.00171 (-0.00459 to +0.00112), 18 days; last-day parameters {"d0": 0.16711, "d1": -0.21365, "d2": -0.12715, "z0": 0.02841, "z1": 0.04179, "z2": -0.00281, "t0": -0.02974, "t1": 0.02903, "t2": 0.05716}
* pi: +0.00000 (+0.00000 to +0.00000), 18 days; last-day parameters null
* ls: -0.00006 (-0.00026 to +0.00009), 18 days; last-day parameters {"kappa": 0.029417370470515215}
* stack: -0.00154 (-0.00351 to +0.00000), 18 days; last-day parameters {"c_venue": 0.01322718859157306, "c_form": 0.011994948814558263, "c_similar": 0.03715508616044257}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, five_double_not_worse
* oa: range_above_zero, holm, final_days_positive, five_double_not_worse
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive, five_double_not_worse

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1596 | 2.98142 | 2.93047 | 2.92894 |
| oa | 1596 | 2.98443 | 2.93047 | 2.92894 |
| ss | 1596 | 2.99605 | 2.93047 | 2.92894 |
| cp | 1596 | 2.98318 | 2.93047 | 2.92894 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 734/684.6 (2.2) | 734/666.3 (3.03) | 734/660.0 (3.33) | 734/657.4 (3.45) |
| all | 0-0 | 198/186.8 (0.85) | 198/182.3 (1.21) | 198/182.2 (1.21) | 198/181.4 (1.28) |
| development | draw | 488/457.3 (1.67) | 488/444.5 (2.38) | 488/436.9 (2.82) | 488/435.9 (2.87) |
| development | 0-0 | 142/125.9 (1.5) | 142/122.1 (1.87) | 142/120.9 (2.0) | 142/120.4 (2.05) |
| final | draw | 246/227.3 (1.44) | 246/221.8 (1.88) | 246/223.1 (1.77) | 246/221.5 (1.9) |
| final | 0-0 | 56/60.9 (-0.66) | 56/60.2 (-0.56) | 56/61.3 (-0.71) | 56/61.0 (-0.67) |
| big_games | draw | 54/50.3 (0.6) | 54/49.3 (0.76) | 54/48.1 (0.96) | 54/47.9 (1.01) |
| big_games | 0-0 | 13/11.4 (0.47) | 13/11.7 (0.41) | 13/11.4 (0.49) | 13/11.4 (0.47) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 89/60.6 (4.37); 2.3-2.7: 265/233.4 (2.42); 2.7-3.1: 251/242.5 (0.63); 3.1-9: 129/121.0 (0.82)
* favourite margin: 0-0.15: 298/249.8 (3.57); 0.15-0.35: 263/236.9 (1.97); 0.35-0.6: 147/139.7 (0.7); 0.6-1.1: 26/31.1 (-0.98)
* Days with more draws than V52 expected: 14 of 18.
* Day-to-day clustering: chi-square 30.11 on 18 days (draws cluster by day).
* Without the day with the largest excess (2026-12-06): V52 568/522.4 (z 2.3)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 82; gain vs V52: -0.00053 (-0.00053 to -0.00053), 1 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 525 | +0.084 | +0.0407 | 0.275 | no |
| back_three_away | 193 | +0.208 | +0.0081 | 0.0904 | no |
| unsettled_formation | 387 | -0.096 | +0.0396 | 0.2531 | no |
| back_four_away | 520 | +0.067 | +0.0290 | 0.3794 | no |
| both_settled_formations | 326 | +0.343 | +0.0040 | 0.0005 | significant |
| back_three_home | 188 | +0.164 | -0.0249 | 0.1656 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi. Draws: 734 observed; the plain market expected 684.6, V52 657.4. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (568 v 545.2, z 1.13) while V52 is not (568 v 522.4, z 2.3): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

