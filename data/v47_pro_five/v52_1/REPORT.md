# V52.1 research: every new component tested separately

Generated 2026-12-19T14:46:32.484158+00:00. 2688 test games on 23 walk-forward days (2026-11-27 to 2026-12-19); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2688 | 3.05187 |
| market_base | 2688 | 2.94821 |
| v51 | 2688 | 2.94858 |
| v52 | 2688 | 2.94695 |

* V52 over the market base: +0.00082 (-0.00088 to +0.00238), 23 days
* V52 over V51: +0.00157 (+0.00065 to +0.00263), 23 days
* V51 over the market base: -0.00075 (-0.00299 to +0.00130), 23 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00157 (+0.00065 to +0.00263), 23 days | +0.00082 (-0.00088 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 36 | -0.00003 (-0.00008 to +0.00000), 23 days | -0.00009 (-0.00028 to +0.00000), 7 days | +0.00154 (+0.00062 to +0.00259), 23 days | +0.00079 (-0.00093 to +0.00237), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00005 (-0.00027 to +0.00012), 23 days | -0.00016 (-0.00088 to +0.00039), 7 days | +0.00152 (+0.00062 to +0.00255), 23 days | +0.00077 (-0.00103 to +0.00238), 23 days | -0.00038 (-0.00114 to +0.00000), 21 days | +0.005 (-0.010 to +0.025), 23 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00157 (+0.00065 to +0.00263), 23 days | +0.00082 (-0.00088 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 480 | -0.00105 (-0.00253 to -0.00008), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00051 (-0.00131 to +0.00215), 23 days | -0.00023 (-0.00220 to +0.00159), 23 days | -0.00188 (-0.00443 to +0.00000), 21 days | +0.019 (-0.029 to +0.078), 23 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00157 (+0.00065 to +0.00263), 23 days | +0.00082 (-0.00088 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00000), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 35 | -0.00002 (-0.00006 to +0.00000), 23 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00155 (+0.00063 to +0.00261), 23 days | +0.00080 (-0.00093 to +0.00238), 23 days | +0.00000 (+0.00000 to +0.00001), 21 days | +0.000 (+0.000 to +0.000), 23 days | p=0.75 fail | no |
| Chronological ML stacking of every grid (stack) | 856 | -0.00090 (-0.00252 to +0.00028), 23 days | -0.00058 (-0.00281 to +0.00156), 7 days | +0.00067 (-0.00043 to +0.00165), 23 days | -0.00008 (-0.00306 to +0.00237), 23 days | -0.00169 (-0.00498 to +0.00084), 21 days | -0.038 (-0.099 to +0.013), 23 days | p=0.98047 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00009 (-0.00017 to -0.00003), 23 days; last-day parameters null
* oa: -0.00027 (-0.00055 to -0.00006), 23 days; last-day parameters null
* ss: -0.00021 (-0.00067 to +0.00019), 23 days; last-day parameters {"w": 0.02040193349712691}
* cp: -0.00008 (-0.00017 to -0.00001), 23 days; last-day parameters null
* lhc: -0.00112 (-0.00408 to +0.00198), 23 days; last-day parameters {"d0": 0.13262, "d1": -0.14839, "d2": -0.07827, "z0": 0.03612, "z1": 0.0791, "z2": 0.04231, "t0": -0.01775, "t1": 0.05947, "t2": 0.05029}
* pi: +0.00000 (+0.00000 to +0.00000), 23 days; last-day parameters null
* ls: -0.00003 (-0.00010 to +0.00002), 23 days; last-day parameters null
* stack: -0.00104 (-0.00293 to +0.00045), 23 days; last-day parameters {"c_venue": 0.04994590464183102}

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
| hb | 1707 | 3.00856 | 2.94561 | 2.9456 |
| oa | 1707 | 3.01073 | 2.94561 | 2.9456 |
| ss | 1707 | 3.02809 | 2.94561 | 2.9456 |
| cp | 1707 | 3.01045 | 2.94561 | 2.9456 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 709/668.9 (1.8) | 709/651.9 (2.58) | 709/649.2 (2.71) | 709/645.2 (2.9) |
| all | 0-0 | 192/179.4 (0.98) | 192/176.1 (1.24) | 192/176.9 (1.18) | 192/175.9 (1.26) |
| development | draw | 523/483.9 (2.07) | 523/471.1 (2.76) | 523/462.8 (3.22) | 523/461.8 (3.28) |
| development | 0-0 | 144/129.6 (1.32) | 144/127.0 (1.56) | 144/125.7 (1.69) | 144/125.5 (1.71) |
| final | draw | 186/185.0 (0.08) | 186/180.8 (0.45) | 186/186.3 (-0.03) | 186/183.4 (0.22) |
| final | 0-0 | 48/49.9 (-0.27) | 48/49.1 (-0.16) | 48/51.2 (-0.46) | 48/50.4 (-0.35) |
| big_games | draw | 58/55.5 (0.39) | 58/54.5 (0.55) | 58/54.1 (0.6) | 58/53.7 (0.67) |
| big_games | 0-0 | 15/12.6 (0.68) | 15/12.9 (0.61) | 15/13.0 (0.58) | 15/12.9 (0.59) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 69/52.1 (2.82); 2.3-2.7: 258/226.0 (2.48); 2.7-3.1: 249/247.1 (0.14); 3.1-9: 133/120.0 (1.33)
* favourite margin: 0-0.15: 289/245.4 (3.26); 0.15-0.35: 250/232.1 (1.36); 0.35-0.6: 140/135.4 (0.45); 0.6-1.1: 30/32.3 (-0.44)
* Days with more draws than V52 expected: 16 of 23.
* Day-to-day clustering: chi-square 28.12 on 23 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 572/538.7 (z 1.65)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 441; gain vs V52: +0.00068 (-0.00025 to +0.00180), 6 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 132 | +0.269 | -0.0281 | 0.0684 | no |
| back_four_away | 389 | +0.014 | +0.0350 | 0.8684 | no |
| unsettled_formation | 293 | -0.059 | +0.0473 | 0.5372 | no |
| back_four_home | 395 | +0.041 | +0.0449 | 0.6461 | no |
| both_settled_formations | 234 | +0.295 | +0.0008 | 0.0156 | no |
| back_three_away | 138 | +0.334 | +0.0031 | 0.0332 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi. Draws: 709 observed; the plain market expected 668.9, V52 645.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (572 v 559.1, z 0.63) while V52 is not (572 v 538.7, z 1.65): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

