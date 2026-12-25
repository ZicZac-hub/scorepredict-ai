# V52.1 research: every new component tested separately

Generated 2026-12-25T00:54:27.910481+00:00. 3447 test games on 28 walk-forward days (2026-11-27 to 2026-12-24); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3447 | 3.05462 |
| market_base | 3447 | 2.94287 |
| v51 | 3447 | 2.94323 |
| v52 | 3447 | 2.94165 |

* V52 over the market base: +0.00054 (-0.00087 to +0.00186), 28 days
* V52 over V51: +0.00132 (+0.00051 to +0.00219), 28 days
* V51 over the market base: -0.00078 (-0.00267 to +0.00084), 28 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00132 (+0.00051 to +0.00219), 28 days | +0.00054 (-0.00087 to +0.00186), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00132 (+0.00051 to +0.00219), 28 days | +0.00054 (-0.00087 to +0.00186), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 76 | +0.00010 (+0.00000 to +0.00025), 28 days | +0.00039 (+0.00000 to +0.00083), 7 days | +0.00141 (+0.00065 to +0.00226), 28 days | +0.00064 (-0.00081 to +0.00200), 28 days | -0.00007 (-0.00021 to +0.00000), 24 days | -0.005 (-0.015 to +0.000), 28 days | p=0.25 fail | no |
| Change-point aware strength (cp) | 51 | +0.00009 (+0.00000 to +0.00026), 28 days | +0.00035 (+0.00000 to +0.00106), 7 days | +0.00140 (+0.00066 to +0.00224), 28 days | +0.00063 (-0.00077 to +0.00194), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.003 (+0.000 to +0.010), 28 days | p=0.5 fail | no |
| Conditional low/high-goal calibration (lhc) | 332 | -0.00097 (-0.00215 to -0.00007), 28 days | -0.00097 (-0.00292 to +0.00000), 7 days | +0.00034 (-0.00123 to +0.00175), 28 days | -0.00043 (-0.00227 to +0.00125), 28 days | -0.00159 (-0.00412 to +0.00000), 24 days | -0.031 (-0.187 to +0.080), 28 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00132 (+0.00051 to +0.00219), 28 days | +0.00054 (-0.00087 to +0.00186), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00132 (+0.00051 to +0.00219), 28 days | +0.00054 (-0.00087 to +0.00186), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1102 | +0.00016 (-0.00057 to +0.00083), 28 days | -0.00033 (-0.00272 to +0.00193), 7 days | +0.00148 (+0.00049 to +0.00247), 28 days | +0.00070 (-0.00105 to +0.00235), 28 days | -0.00053 (-0.00267 to +0.00147), 24 days | +0.006 (-0.059 to +0.054), 28 days | p=0.27441 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00011 (-0.00023 to +0.00001), 28 days; last-day parameters {"w": 0.00966860489957622}
* oa: -0.00016 (-0.00044 to +0.00007), 28 days; last-day parameters {"w": 0.015599585249211578}
* ss: +0.00006 (-0.00040 to +0.00049), 28 days; last-day parameters {"w": 0.035374912954000116}
* cp: +0.00003 (-0.00020 to +0.00027), 28 days; last-day parameters {"w": 0.025740160017356652}
* lhc: -0.00097 (-0.00310 to +0.00126), 28 days; last-day parameters {"d0": 0.11846, "d1": -0.10778, "d2": -0.08726, "z0": -0.02791, "z1": 0.07993, "z2": 0.07232, "t0": 0.03039, "t1": -0.01933, "t2": 0.07973}
* pi: +0.00014 (-0.00004 to +0.00039), 28 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 28 days; last-day parameters null
* stack: -0.00061 (-0.00228 to +0.00083), 28 days; last-day parameters {"c_venue": 0.03337278006346182, "c_similar": 0.02841657487252056}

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
| hb | 2417 | 2.99253 | 2.94285 | 2.94237 |
| oa | 2417 | 2.9968 | 2.94285 | 2.94237 |
| ss | 2417 | 3.00927 | 2.94285 | 2.94237 |
| cp | 2417 | 2.99184 | 2.94285 | 2.94237 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 909/862.9 (1.82) | 909/848.8 (2.39) | 909/851.0 (2.31) | 909/845.6 (2.52) |
| all | 0-0 | 244/237.0 (0.47) | 244/238.2 (0.39) | 244/240.2 (0.26) | 244/239.6 (0.3) |
| development | draw | 657/618.9 (1.78) | 657/608.1 (2.29) | 657/606.7 (2.36) | 657/603.8 (2.51) |
| development | 0-0 | 180/166.0 (1.13) | 180/167.4 (1.02) | 180/167.9 (0.97) | 180/167.9 (0.97) |
| final | draw | 252/244.1 (0.59) | 252/240.7 (0.85) | 252/244.3 (0.57) | 252/241.8 (0.76) |
| final | 0-0 | 64/71.0 (-0.87) | 64/70.8 (-0.85) | 64/72.2 (-1.02) | 64/71.7 (-0.95) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.0 (0.14) | 64/62.5 (0.21) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.04) | 15/15.1 (-0.03) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 131/111.9 (2.17); 2.3-2.7: 315/288.7 (1.81); 2.7-3.1: 301/293.6 (0.5); 3.1-9: 162/151.4 (0.96)
* favourite margin: 0-0.15: 375/325.3 (3.24); 0.15-0.35: 315/303.6 (0.76); 0.35-0.6: 183/176.7 (0.54); 0.6-1.1: 36/40.0 (-0.68)
* Days with more draws than V52 expected: 18 of 28.
* Day-to-day clustering: chi-square 33.2 on 28 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 773/738.8 (z 1.46)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1202; gain vs V52: +0.00061 (-0.00070 to +0.00193), 11 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 196 | +0.208 | -0.0208 | 0.0683 | no |
| back_four_away | 573 | +0.013 | +0.0369 | 0.8552 | no |
| unsettled_formation | 450 | +0.037 | +0.0463 | 0.6413 | no |
| back_four_home | 573 | +0.062 | +0.0444 | 0.4095 | no |
| both_settled_formations | 319 | +0.187 | +0.0017 | 0.0682 | no |
| back_three_away | 196 | +0.351 | +0.0012 | 0.0065 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, pi, ls. Draws: 909 observed; the plain market expected 862.9, V52 845.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (773 v 753.6, z 0.82) while V52 is not (773 v 738.8, z 1.46): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

