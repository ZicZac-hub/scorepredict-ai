# V52.1 research: every new component tested separately

Generated 2026-12-15T11:44:20.566641+00:00. 2751 test games on 18 walk-forward days (2026-11-27 to 2026-12-14); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2751 | 3.03125 |
| market_base | 2751 | 2.93015 |
| v51 | 2751 | 2.92966 |
| v52 | 2751 | 2.92781 |

* V52 over the market base: +0.00108 (-0.00097 to +0.00317), 18 days
* V52 over V51: +0.00205 (+0.00081 to +0.00347), 18 days
* V51 over the market base: -0.00098 (-0.00396 to +0.00166), 18 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 1023 | -0.00020 (-0.00062 to +0.00022), 18 days | -0.00013 (-0.00104 to +0.00083), 7 days | +0.00185 (+0.00049 to +0.00337), 18 days | +0.00088 (-0.00137 to +0.00317), 18 days | +0.00171 (-0.00132 to +0.00514), 18 days | -0.031 (-0.091 to +0.007), 18 days | p=0.85547 fail | no |
| Opponent-adjusted venue-split strength (oa) | 1202 | -0.00070 (-0.00184 to +0.00017), 18 days | -0.00150 (-0.00411 to +0.00075), 7 days | +0.00135 (+0.00023 to +0.00245), 18 days | +0.00038 (-0.00260 to +0.00314), 18 days | +0.00134 (-0.00364 to +0.00614), 18 days | -0.029 (-0.095 to +0.014), 18 days | p=0.88672 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 1004 | -0.00069 (-0.00202 to +0.00030), 18 days | -0.00158 (-0.00480 to +0.00101), 7 days | +0.00136 (+0.00048 to +0.00226), 18 days | +0.00039 (-0.00271 to +0.00319), 18 days | +0.00113 (-0.00253 to +0.00538), 18 days | -0.044 (-0.107 to +0.007), 18 days | p=0.94531 fail | no |
| Change-point aware strength (cp) | 1023 | -0.00023 (-0.00063 to +0.00018), 18 days | -0.00010 (-0.00085 to +0.00068), 7 days | +0.00183 (+0.00048 to +0.00333), 18 days | +0.00085 (-0.00141 to +0.00314), 18 days | +0.00144 (-0.00200 to +0.00521), 18 days | -0.028 (-0.095 to +0.014), 18 days | p=0.85547 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00131 (-0.00335 to +0.00000), 18 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00074 (-0.00193 to +0.00297), 18 days | -0.00024 (-0.00270 to +0.00206), 18 days | -0.00260 (-0.00647 to +0.00000), 18 days | +0.047 (-0.044 to +0.165), 18 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 18 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00205 (+0.00081 to +0.00347), 18 days | +0.00108 (-0.00097 to +0.00317), 18 days | +0.00000 (+0.00000 to +0.00000), 18 days | +0.000 (+0.000 to +0.000), 18 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 18 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00205 (+0.00081 to +0.00347), 18 days | +0.00108 (-0.00097 to +0.00317), 18 days | +0.00000 (+0.00000 to +0.00000), 18 days | +0.000 (+0.000 to +0.000), 18 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 2244 | -0.00078 (-0.00209 to +0.00018), 18 days | -0.00197 (-0.00492 to +0.00047), 7 days | +0.00128 (+0.00036 to +0.00223), 18 days | +0.00030 (-0.00281 to +0.00312), 18 days | +0.00200 (-0.00201 to +0.00638), 18 days | -0.048 (-0.124 to +0.014), 18 days | p=0.927 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00066 (-0.00154 to +0.00006), 18 days; last-day parameters null
* oa: -0.00073 (-0.00187 to +0.00019), 18 days; last-day parameters null
* ss: -0.00059 (-0.00196 to +0.00044), 18 days; last-day parameters {"w": 0.03487931155396537}
* cp: -0.00068 (-0.00151 to +0.00003), 18 days; last-day parameters {"w": 0.001204866182534299}
* lhc: -0.00161 (-0.00449 to +0.00126), 18 days; last-day parameters {"d0": 0.16744, "d1": -0.21588, "d2": -0.12476, "z0": 0.03079, "z1": 0.04575, "z2": -0.01066, "t0": -0.02976, "t1": 0.02736, "t2": 0.05654}
* pi: +0.00000 (+0.00000 to +0.00000), 18 days; last-day parameters null
* ls: -0.00001 (-0.00003 to +0.00001), 18 days; last-day parameters null
* stack: -0.00117 (-0.00321 to +0.00040), 18 days; last-day parameters {"c_venue": 0.014138450989138216, "c_form": 0.002764602113002443, "c_similar": 0.059074451339445104}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive
* oa: range_above_zero, holm, final_days_positive
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1568 | 2.98693 | 2.93473 | 2.9329 |
| oa | 1568 | 2.9903 | 2.93473 | 2.9329 |
| ss | 1568 | 3.0032 | 2.93473 | 2.9329 |
| cp | 1568 | 2.98885 | 2.93473 | 2.9329 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 737/688.6 (2.15) | 737/670.2 (2.98) | 737/662.9 (3.32) | 737/660.8 (3.42) |
| all | 0-0 | 200/188.0 (0.91) | 200/183.5 (1.27) | 200/182.8 (1.32) | 200/182.2 (1.37) |
| development | draw | 488/457.3 (1.67) | 488/444.5 (2.38) | 488/436.5 (2.84) | 488/435.7 (2.89) |
| development | 0-0 | 142/125.9 (1.5) | 142/122.1 (1.87) | 142/120.6 (2.03) | 142/120.2 (2.07) |
| final | draw | 249/231.3 (1.35) | 249/225.7 (1.79) | 249/226.4 (1.74) | 249/225.0 (1.85) |
| final | 0-0 | 58/62.1 (-0.55) | 58/61.4 (-0.45) | 58/62.3 (-0.56) | 58/62.0 (-0.53) |
| big_games | draw | 54/50.3 (0.6) | 54/49.3 (0.76) | 54/47.7 (1.04) | 54/47.6 (1.06) |
| big_games | 0-0 | 13/11.4 (0.47) | 13/11.7 (0.41) | 13/11.3 (0.52) | 13/11.4 (0.5) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 90/60.9 (4.46); 2.3-2.7: 268/233.9 (2.6); 2.7-3.1: 253/245.6 (0.54); 3.1-9: 126/120.3 (0.58)
* favourite margin: 0-0.15: 302/250.6 (3.81); 0.15-0.35: 261/237.2 (1.79); 0.35-0.6: 146/140.4 (0.54); 0.6-1.1: 28/32.6 (-0.87)
* Days with more draws than V52 expected: 13 of 18.
* Day-to-day clustering: chi-square 30.36 on 18 days (draws cluster by day).
* Without the day with the largest excess (2026-12-06): V52 571/525.8 (z 2.27)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 97; gain vs V52: +0.00035 (+0.00035 to +0.00035), 1 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_four_home | 443 | +0.028 | +0.0343 | 0.7342 | no |
| back_three_away | 161 | +0.174 | -0.0074 | 0.202 | no |
| unsettled_formation | 315 | -0.148 | +0.0295 | 0.0941 | no |
| back_four_away | 444 | +0.021 | +0.0242 | 0.7969 | no |
| both_settled_formations | 290 | +0.289 | +0.0010 | 0.0071 | significant |
| back_three_home | 162 | +0.154 | -0.0348 | 0.2342 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 737 observed; the plain market expected 688.6, V52 660.8. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (571 v 549.2, z 1.08) while V52 is not (571 v 525.8, z 2.27): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

