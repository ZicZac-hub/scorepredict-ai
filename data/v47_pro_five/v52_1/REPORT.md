# V52.1 research: every new component tested separately

Generated 2026-12-19T06:56:00.970607+00:00. 2546 test games on 22 walk-forward days (2026-11-27 to 2026-12-18); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2546 | 3.03659 |
| market_base | 2546 | 2.93707 |
| v51 | 2546 | 2.93718 |
| v52 | 2546 | 2.93538 |

* V52 over the market base: +0.00112 (-0.00061 to +0.00270), 22 days
* V52 over V51: +0.00171 (+0.00077 to +0.00284), 22 days
* V51 over the market base: -0.00059 (-0.00307 to +0.00156), 22 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00077 to +0.00284), 22 days | +0.00112 (-0.00061 to +0.00270), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 36 | -0.00003 (-0.00007 to +0.00000), 22 days | -0.00008 (-0.00024 to +0.00000), 7 days | +0.00168 (+0.00074 to +0.00282), 22 days | +0.00110 (-0.00064 to +0.00268), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00005 (-0.00026 to +0.00011), 22 days | -0.00016 (-0.00082 to +0.00033), 7 days | +0.00166 (+0.00071 to +0.00277), 22 days | +0.00107 (-0.00071 to +0.00268), 22 days | -0.00035 (-0.00104 to +0.00000), 20 days | -0.017 (-0.051 to +0.000), 22 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00077 to +0.00284), 22 days | +0.00112 (-0.00061 to +0.00270), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 480 | -0.00110 (-0.00273 to -0.00006), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00060 (-0.00148 to +0.00236), 22 days | +0.00002 (-0.00196 to +0.00186), 22 days | -0.00198 (-0.00468 to +0.00000), 20 days | +0.019 (-0.032 to +0.083), 22 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00077 to +0.00284), 22 days | +0.00112 (-0.00061 to +0.00270), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 22 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00077 to +0.00284), 22 days | +0.00112 (-0.00061 to +0.00270), 22 days | +0.00000 (+0.00000 to +0.00000), 20 days | +0.000 (+0.000 to +0.000), 22 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 942 | -0.00048 (-0.00232 to +0.00105), 22 days | +0.00013 (-0.00217 to +0.00214), 7 days | +0.00123 (+0.00006 to +0.00244), 22 days | +0.00064 (-0.00263 to +0.00343), 22 days | +0.00043 (-0.00419 to +0.00602), 20 days | -0.069 (-0.175 to +0.029), 22 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00006 (-0.00011 to -0.00001), 22 days; last-day parameters {"w": 0.001914186300137526}
* oa: -0.00025 (-0.00049 to -0.00007), 22 days; last-day parameters {"w": 0.010940847292710837}
* ss: -0.00022 (-0.00063 to +0.00014), 22 days; last-day parameters {"w": 0.03022590477919627}
* cp: -0.00006 (-0.00014 to -0.00000), 22 days; last-day parameters {"w": 0.007269487030331473}
* lhc: -0.00106 (-0.00408 to +0.00221), 22 days; last-day parameters {"d0": 0.13015, "d1": -0.14629, "d2": -0.08628, "z0": 0.04697, "z1": 0.03587, "z2": 0.02478, "t0": -0.00671, "t1": 0.04406, "t2": 0.05421}
* pi: +0.00000 (+0.00000 to +0.00000), 22 days; last-day parameters null
* ls: -0.00001 (-0.00002 to +0.00001), 22 days; last-day parameters null
* stack: -0.00092 (-0.00288 to +0.00077), 22 days; last-day parameters {"c_venue": 0.06516587705991192}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1566 | 2.9925 | 2.93106 | 2.93017 |
| oa | 1566 | 2.99542 | 2.93106 | 2.93017 |
| ss | 1566 | 3.01355 | 2.93106 | 2.93017 |
| cp | 1566 | 2.9953 | 2.93106 | 2.93017 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 676/633.6 (1.96) | 676/617.3 (2.73) | 676/612.9 (2.94) | 676/609.7 (3.09) |
| all | 0-0 | 185/170.2 (1.18) | 185/167.0 (1.44) | 185/167.4 (1.42) | 185/166.6 (1.48) |
| development | draw | 485/453.2 (1.73) | 485/441.1 (2.41) | 485/432.9 (2.88) | 485/432.0 (2.94) |
| development | 0-0 | 134/121.5 (1.18) | 134/119.0 (1.43) | 134/117.7 (1.56) | 134/117.5 (1.58) |
| final | draw | 191/180.3 (0.92) | 191/176.2 (1.29) | 191/180.0 (0.95) | 191/177.7 (1.15) |
| final | 0-0 | 51/48.6 (0.35) | 51/48.0 (0.45) | 51/49.6 (0.2) | 51/49.1 (0.28) |
| big_games | draw | 58/54.7 (0.52) | 58/53.7 (0.67) | 58/53.5 (0.7) | 58/53.0 (0.78) |
| big_games | 0-0 | 15/12.5 (0.73) | 15/12.7 (0.66) | 15/12.9 (0.61) | 15/12.8 (0.63) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 65/48.3 (2.87); 2.3-2.7: 248/216.3 (2.52); 2.7-3.1: 240/233.6 (0.48); 3.1-9: 123/111.5 (1.22)
* favourite margin: 0-0.15: 278/232.2 (3.52); 0.15-0.35: 233/217.1 (1.25); 0.35-0.6: 136/130.0 (0.59); 0.6-1.1: 29/30.3 (-0.26)
* Days with more draws than V52 expected: 16 of 22.
* Day-to-day clustering: chi-square 27.43 on 22 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 539/503.2 (z 1.84)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 299; gain vs V52: +0.00025 (-0.00128 to +0.00212), 5 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 118 | +0.242 | -0.0338 | 0.1168 | no |
| back_four_away | 347 | +0.017 | +0.0318 | 0.8526 | no |
| unsettled_formation | 262 | -0.064 | +0.0411 | 0.5207 | no |
| back_four_home | 348 | +0.051 | +0.0408 | 0.5833 | no |
| both_settled_formations | 204 | +0.309 | -0.0027 | 0.0162 | no |
| back_three_away | 119 | +0.341 | -0.0070 | 0.0461 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 676 observed; the plain market expected 633.6, V52 609.7. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (539 v 523.8, z 0.77) while V52 is not (539 v 503.2, z 1.84): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

