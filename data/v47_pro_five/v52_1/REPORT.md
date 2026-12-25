# V52.1 research: every new component tested separately

Generated 2026-12-25T09:39:11.954686+00:00. 3449 test games on 28 walk-forward days (2026-11-27 to 2026-12-24); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3449 | 3.05431 |
| market_base | 3449 | 2.94263 |
| v51 | 3449 | 2.94295 |
| v52 | 3449 | 2.94139 |

* V52 over the market base: +0.00057 (-0.00088 to +0.00196), 28 days
* V52 over V51: +0.00129 (+0.00045 to +0.00222), 28 days
* V51 over the market base: -0.00072 (-0.00270 to +0.00104), 28 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00129 (+0.00045 to +0.00222), 28 days | +0.00057 (-0.00088 to +0.00196), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00129 (+0.00045 to +0.00222), 28 days | +0.00057 (-0.00088 to +0.00196), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 76 | +0.00010 (+0.00000 to +0.00025), 28 days | +0.00038 (+0.00000 to +0.00082), 7 days | +0.00138 (+0.00057 to +0.00230), 28 days | +0.00067 (-0.00079 to +0.00208), 28 days | -0.00007 (-0.00020 to +0.00000), 24 days | -0.005 (-0.015 to +0.000), 28 days | p=0.25 fail | no |
| Change-point aware strength (cp) | 53 | +0.00007 (+0.00000 to +0.00020), 28 days | +0.00026 (+0.00000 to +0.00080), 7 days | +0.00136 (+0.00058 to +0.00225), 28 days | +0.00064 (-0.00082 to +0.00202), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=0.5 fail | no |
| Conditional low/high-goal calibration (lhc) | 334 | -0.00096 (-0.00213 to -0.00007), 28 days | -0.00094 (-0.00282 to +0.00000), 7 days | +0.00032 (-0.00130 to +0.00179), 28 days | -0.00039 (-0.00222 to +0.00132), 28 days | -0.00159 (-0.00412 to +0.00000), 24 days | -0.029 (-0.180 to +0.080), 28 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00129 (+0.00045 to +0.00222), 28 days | +0.00057 (-0.00088 to +0.00196), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00129 (+0.00045 to +0.00222), 28 days | +0.00057 (-0.00088 to +0.00196), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1104 | +0.00014 (-0.00053 to +0.00076), 28 days | -0.00038 (-0.00261 to +0.00184), 7 days | +0.00143 (+0.00042 to +0.00248), 28 days | +0.00071 (-0.00107 to +0.00241), 28 days | -0.00046 (-0.00247 to +0.00142), 24 days | +0.007 (-0.031 to +0.040), 28 days | p=0.27441 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00008 (-0.00018 to +0.00000), 28 days; last-day parameters {"w": 0.009392337167407718}
* oa: -0.00016 (-0.00040 to +0.00003), 28 days; last-day parameters {"w": 0.01507503653371196}
* ss: +0.00004 (-0.00037 to +0.00042), 28 days; last-day parameters {"w": 0.03465919638762866}
* cp: +0.00003 (-0.00014 to +0.00022), 28 days; last-day parameters {"w": 0.02444366667865637}
* lhc: -0.00096 (-0.00309 to +0.00129), 28 days; last-day parameters {"d0": 0.11858, "d1": -0.10851, "d2": -0.08711, "z0": -0.02742, "z1": 0.07994, "z2": 0.06987, "t0": 0.03077, "t1": -0.01912, "t2": 0.07847}
* pi: +0.00014 (-0.00004 to +0.00039), 28 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 28 days; last-day parameters null
* stack: -0.00064 (-0.00227 to +0.00075), 28 days; last-day parameters {"c_venue": 0.03365691630890161, "c_similar": 0.02568113390576337}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2419 | 2.99254 | 2.9425 | 2.94201 |
| oa | 2419 | 2.99686 | 2.9425 | 2.94201 |
| ss | 2419 | 3.00913 | 2.9425 | 2.94201 |
| cp | 2419 | 2.99188 | 2.9425 | 2.94201 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 909/863.2 (1.81) | 909/849.0 (2.38) | 909/851.4 (2.29) | 909/845.9 (2.51) |
| all | 0-0 | 244/237.1 (0.47) | 244/238.3 (0.39) | 244/240.3 (0.25) | 244/239.7 (0.29) |
| development | draw | 657/618.9 (1.78) | 657/608.1 (2.29) | 657/606.7 (2.36) | 657/603.8 (2.5) |
| development | 0-0 | 180/166.0 (1.13) | 180/167.4 (1.02) | 180/168.0 (0.97) | 180/167.9 (0.97) |
| final | draw | 252/244.3 (0.57) | 252/240.9 (0.83) | 252/244.7 (0.55) | 252/242.2 (0.74) |
| final | 0-0 | 64/71.1 (-0.88) | 64/70.9 (-0.86) | 64/72.3 (-1.03) | 64/71.8 (-0.96) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.0 (0.14) | 64/62.5 (0.21) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.03) | 15/15.1 (-0.02) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 133/112.5 (2.33); 2.3-2.7: 312/288.6 (1.62); 2.7-3.1: 302/293.4 (0.58); 3.1-9: 162/151.5 (0.96)
* favourite margin: 0-0.15: 374/325.4 (3.17); 0.15-0.35: 316/303.2 (0.86); 0.35-0.6: 183/176.9 (0.52); 0.6-1.1: 36/40.4 (-0.76)
* Days with more draws than V52 expected: 18 of 28.
* Day-to-day clustering: chi-square 33.36 on 28 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 773/739.2 (z 1.44)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1204; gain vs V52: +0.00059 (-0.00061 to +0.00183), 11 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 196 | +0.209 | -0.0208 | 0.0679 | no |
| back_four_away | 573 | +0.014 | +0.0369 | 0.8497 | no |
| unsettled_formation | 450 | +0.038 | +0.0463 | 0.6366 | no |
| back_four_home | 573 | +0.062 | +0.0444 | 0.4053 | no |
| both_settled_formations | 319 | +0.187 | +0.0017 | 0.0675 | no |
| back_three_away | 196 | +0.351 | +0.0012 | 0.0065 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, pi, ls. Draws: 909 observed; the plain market expected 863.2, V52 845.9. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (773 v 753.8, z 0.81) while V52 is not (773 v 739.2, z 1.44): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

