# V52.1 research: every new component tested separately

Generated 2026-12-24T20:26:58.335625+00:00. 3447 test games on 28 walk-forward days (2026-11-27 to 2026-12-24); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3447 | 3.05462 |
| market_base | 3447 | 2.94287 |
| v51 | 3447 | 2.94333 |
| v52 | 3447 | 2.94171 |

* V52 over the market base: +0.00034 (-0.00103 to +0.00160), 28 days
* V52 over V51: +0.00147 (+0.00069 to +0.00231), 28 days
* V51 over the market base: -0.00113 (-0.00290 to +0.00042), 28 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00069 to +0.00231), 28 days | +0.00034 (-0.00103 to +0.00160), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00069 to +0.00231), 28 days | +0.00034 (-0.00103 to +0.00160), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 76 | +0.00011 (+0.00000 to +0.00028), 28 days | +0.00043 (+0.00000 to +0.00091), 7 days | +0.00158 (+0.00077 to +0.00242), 28 days | +0.00045 (-0.00091 to +0.00170), 28 days | -0.00007 (-0.00023 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=0.25 fail | no |
| Change-point aware strength (cp) | 51 | +0.00009 (+0.00000 to +0.00026), 28 days | +0.00035 (+0.00000 to +0.00106), 7 days | +0.00156 (+0.00085 to +0.00236), 28 days | +0.00043 (-0.00096 to +0.00169), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.003 (+0.000 to +0.010), 28 days | p=0.5 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00073 (-0.00180 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00074 (-0.00067 to +0.00198), 28 days | -0.00039 (-0.00208 to +0.00111), 28 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.032 (-0.010 to +0.096), 28 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00069 to +0.00231), 28 days | +0.00034 (-0.00103 to +0.00160), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 28 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00069 to +0.00231), 28 days | +0.00034 (-0.00103 to +0.00160), 28 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 28 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1102 | +0.00017 (-0.00055 to +0.00084), 28 days | -0.00025 (-0.00271 to +0.00211), 7 days | +0.00164 (+0.00064 to +0.00266), 28 days | +0.00051 (-0.00118 to +0.00210), 28 days | -0.00052 (-0.00266 to +0.00147), 24 days | +0.012 (-0.053 to +0.065), 28 days | p=0.27441 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00010 (-0.00023 to +0.00002), 28 days; last-day parameters {"w": 0.011385950640166067}
* oa: -0.00015 (-0.00043 to +0.00008), 28 days; last-day parameters {"w": 0.016908888094818192}
* ss: +0.00007 (-0.00039 to +0.00050), 28 days; last-day parameters {"w": 0.0361465287386861}
* cp: +0.00004 (-0.00018 to +0.00028), 28 days; last-day parameters {"w": 0.02644570598037086}
* lhc: -0.00098 (-0.00311 to +0.00125), 28 days; last-day parameters {"d0": 0.11794, "d1": -0.10778, "d2": -0.08445, "z0": -0.02776, "z1": 0.07955, "z2": 0.07135, "t0": 0.03032, "t1": -0.01866, "t2": 0.07947}
* pi: +0.00014 (-0.00004 to +0.00039), 28 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 28 days; last-day parameters null
* stack: -0.00060 (-0.00227 to +0.00082), 28 days; last-day parameters {"c_venue": 0.032879415178229565, "c_similar": 0.03011506645302602}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2417 | 2.99251 | 2.94285 | 2.94245 |
| oa | 2417 | 2.99681 | 2.94285 | 2.94245 |
| ss | 2417 | 3.00935 | 2.94285 | 2.94245 |
| cp | 2417 | 2.99191 | 2.94285 | 2.94245 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 909/862.9 (1.82) | 909/848.8 (2.39) | 909/851.1 (2.3) | 909/845.6 (2.52) |
| all | 0-0 | 244/237.0 (0.47) | 244/238.2 (0.39) | 244/240.2 (0.25) | 244/239.6 (0.29) |
| development | draw | 657/618.9 (1.78) | 657/608.1 (2.29) | 657/606.7 (2.36) | 657/603.8 (2.51) |
| development | 0-0 | 180/166.0 (1.13) | 180/167.4 (1.02) | 180/167.9 (0.97) | 180/167.9 (0.97) |
| final | draw | 252/244.1 (0.59) | 252/240.7 (0.85) | 252/244.4 (0.57) | 252/241.9 (0.76) |
| final | 0-0 | 64/71.0 (-0.87) | 64/70.8 (-0.85) | 64/72.3 (-1.02) | 64/71.7 (-0.95) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.0 (0.14) | 64/62.5 (0.21) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.03) | 15/15.1 (-0.03) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 132/112.5 (2.22); 2.3-2.7: 313/288.1 (1.72); 2.7-3.1: 302/293.6 (0.56); 3.1-9: 162/151.4 (0.96)
* favourite margin: 0-0.15: 374/325.1 (3.19); 0.15-0.35: 316/303.8 (0.81); 0.35-0.6: 183/176.5 (0.55); 0.6-1.1: 36/40.2 (-0.72)
* Days with more draws than V52 expected: 18 of 28.
* Day-to-day clustering: chi-square 33.29 on 28 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 773/738.9 (z 1.45)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1202; gain vs V52: +0.00078 (-0.00044 to +0.00205), 11 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 196 | +0.208 | -0.0207 | 0.0684 | no |
| back_four_away | 573 | +0.013 | +0.0369 | 0.8562 | no |
| unsettled_formation | 450 | +0.037 | +0.0463 | 0.6419 | no |
| back_four_home | 573 | +0.062 | +0.0444 | 0.4098 | no |
| both_settled_formations | 319 | +0.187 | +0.0017 | 0.0681 | no |
| back_three_away | 196 | +0.351 | +0.0012 | 0.0065 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, pi, ls. Draws: 909 observed; the plain market expected 862.9, V52 845.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (773 v 753.6, z 0.82) while V52 is not (773 v 738.9, z 1.45): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

