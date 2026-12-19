# V52.1 research: every new component tested separately

Generated 2026-12-19T18:56:36.802381+00:00. 2690 test games on 23 walk-forward days (2026-11-27 to 2026-12-19); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2690 | 3.05241 |
| market_base | 2690 | 2.9488 |
| v51 | 2690 | 2.94924 |
| v52 | 2690 | 2.94758 |

* V52 over the market base: +0.00079 (-0.00095 to +0.00238), 23 days
* V52 over V51: +0.00160 (+0.00068 to +0.00265), 23 days
* V51 over the market base: -0.00081 (-0.00312 to +0.00125), 23 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00068 to +0.00265), 23 days | +0.00079 (-0.00095 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 36 | -0.00003 (-0.00009 to +0.00000), 23 days | -0.00009 (-0.00028 to +0.00000), 7 days | +0.00157 (+0.00065 to +0.00262), 23 days | +0.00076 (-0.00098 to +0.00236), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00005 (-0.00028 to +0.00012), 23 days | -0.00017 (-0.00090 to +0.00040), 7 days | +0.00155 (+0.00066 to +0.00258), 23 days | +0.00074 (-0.00111 to +0.00238), 23 days | -0.00039 (-0.00116 to +0.00000), 21 days | -0.008 (-0.049 to +0.025), 23 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00068 to +0.00265), 23 days | +0.00079 (-0.00095 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 480 | -0.00105 (-0.00253 to -0.00008), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00055 (-0.00130 to +0.00218), 23 days | -0.00027 (-0.00227 to +0.00157), 23 days | -0.00188 (-0.00443 to +0.00000), 21 days | +0.019 (-0.029 to +0.078), 23 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00160 (+0.00068 to +0.00265), 23 days | +0.00079 (-0.00095 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 35 | -0.00002 (-0.00006 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00158 (+0.00066 to +0.00264), 23 days | +0.00077 (-0.00099 to +0.00236), 23 days | +0.00000 (+0.00000 to +0.00001), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 856 | -0.00090 (-0.00253 to +0.00029), 23 days | -0.00056 (-0.00283 to +0.00163), 7 days | +0.00071 (-0.00038 to +0.00167), 23 days | -0.00011 (-0.00312 to +0.00238), 23 days | -0.00170 (-0.00498 to +0.00084), 21 days | -0.032 (-0.081 to +0.014), 23 days | p=0.98047 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00009 (-0.00017 to -0.00003), 23 days; last-day parameters null
* oa: -0.00027 (-0.00055 to -0.00006), 23 days; last-day parameters null
* ss: -0.00021 (-0.00068 to +0.00019), 23 days; last-day parameters {"w": 0.02098282411177048}
* cp: -0.00009 (-0.00019 to -0.00001), 23 days; last-day parameters null
* lhc: -0.00112 (-0.00409 to +0.00197), 23 days; last-day parameters {"d0": 0.13268, "d1": -0.14858, "d2": -0.07846, "z0": 0.03611, "z1": 0.07935, "z2": 0.04221, "t0": -0.01775, "t1": 0.05945, "t2": 0.05044}
* pi: +0.00000 (+0.00000 to +0.00000), 23 days; last-day parameters {"alpha": 0.0, "beta": 0.0}
* ls: -0.00003 (-0.00010 to +0.00002), 23 days; last-day parameters null
* stack: -0.00103 (-0.00294 to +0.00045), 23 days; last-day parameters {"c_venue": 0.04816603781650757}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1709 | 3.00961 | 2.94655 | 2.94659 |
| oa | 1709 | 3.01182 | 2.94655 | 2.94659 |
| ss | 1709 | 3.02903 | 2.94655 | 2.94659 |
| cp | 1709 | 3.01119 | 2.94655 | 2.94659 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 709/669.4 (1.78) | 709/652.4 (2.56) | 709/649.7 (2.69) | 709/645.8 (2.87) |
| all | 0-0 | 192/179.5 (0.97) | 192/176.2 (1.24) | 192/177.0 (1.17) | 192/176.1 (1.25) |
| development | draw | 523/483.9 (2.07) | 523/471.1 (2.76) | 523/462.8 (3.22) | 523/461.8 (3.28) |
| development | 0-0 | 144/129.6 (1.32) | 144/127.0 (1.56) | 144/125.7 (1.69) | 144/125.5 (1.71) |
| final | draw | 186/185.5 (0.04) | 186/181.3 (0.4) | 186/186.9 (-0.07) | 186/184.0 (0.17) |
| final | 0-0 | 48/50.0 (-0.29) | 48/49.2 (-0.18) | 48/51.3 (-0.48) | 48/50.5 (-0.37) |
| big_games | draw | 58/55.5 (0.39) | 58/54.5 (0.55) | 58/54.1 (0.6) | 58/53.7 (0.66) |
| big_games | 0-0 | 15/12.6 (0.68) | 15/12.9 (0.61) | 15/13.0 (0.58) | 15/12.9 (0.59) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 69/52.1 (2.82); 2.3-2.7: 258/226.1 (2.48); 2.7-3.1: 249/247.4 (0.12); 3.1-9: 133/120.3 (1.3)
* favourite margin: 0-0.15: 289/245.7 (3.23); 0.15-0.35: 250/232.4 (1.34); 0.35-0.6: 140/135.4 (0.45); 0.6-1.1: 30/32.3 (-0.44)
* Days with more draws than V52 expected: 16 of 23.
* Day-to-day clustering: chi-square 28.23 on 23 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 572/539.2 (z 1.63)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 443; gain vs V52: +0.00066 (-0.00024 to +0.00181), 6 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 132 | +0.269 | -0.0281 | 0.0683 | no |
| back_four_away | 389 | +0.015 | +0.0350 | 0.8675 | no |
| unsettled_formation | 293 | -0.059 | +0.0473 | 0.5379 | no |
| back_four_home | 395 | +0.041 | +0.0449 | 0.6453 | no |
| both_settled_formations | 234 | +0.295 | +0.0008 | 0.0155 | no |
| back_three_away | 138 | +0.334 | +0.0031 | 0.0331 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi. Draws: 709 observed; the plain market expected 669.4, V52 645.8. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (572 v 559.6, z 0.61) while V52 is not (572 v 539.2, z 1.63): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

