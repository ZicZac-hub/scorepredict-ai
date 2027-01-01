# V52.1 research: every new component tested separately

Generated 2027-01-01T10:30:03.698219+00:00. 4078 test games on 35 walk-forward days (2026-11-27 to 2026-12-31); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4078 | 3.04962 |
| market_base | 4078 | 2.92937 |
| v51 | 4078 | 2.92985 |
| v52 | 4078 | 2.92798 |

* V52 over the market base: +0.00057 (-0.00076 to +0.00191), 35 days
* V52 over V51: +0.00169 (+0.00088 to +0.00252), 35 days
* V51 over the market base: -0.00112 (-0.00285 to +0.00048), 35 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00088 to +0.00252), 35 days | +0.00057 (-0.00076 to +0.00191), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00002 (-0.00006 to +0.00000), 35 days | -0.00010 (-0.00031 to +0.00000), 7 days | +0.00168 (+0.00085 to +0.00250), 35 days | +0.00055 (-0.00078 to +0.00189), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 194 | +0.00003 (-0.00010 to +0.00014), 35 days | -0.00015 (-0.00063 to +0.00020), 7 days | +0.00172 (+0.00091 to +0.00254), 35 days | +0.00060 (-0.00076 to +0.00199), 35 days | -0.00019 (-0.00055 to +0.00000), 29 days | -0.005 (-0.015 to +0.000), 35 days | p=0.3125 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00088 to +0.00252), 35 days | +0.00057 (-0.00076 to +0.00191), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00070 (-0.00171 to +0.00003), 35 days | +0.00042 (+0.00000 to +0.00125), 7 days | +0.00099 (-0.00042 to +0.00219), 35 days | -0.00013 (-0.00178 to +0.00147), 35 days | -0.00137 (-0.00365 to -0.00001), 29 days | -0.008 (-0.124 to +0.079), 35 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00088 to +0.00252), 35 days | +0.00057 (-0.00076 to +0.00191), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 35 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00088 to +0.00252), 35 days | +0.00057 (-0.00076 to +0.00191), 35 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 35 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1804 | -0.00041 (-0.00154 to +0.00049), 35 days | -0.00102 (-0.00178 to -0.00033), 7 days | +0.00129 (+0.00043 to +0.00215), 35 days | +0.00016 (-0.00206 to +0.00218), 35 days | -0.00064 (-0.00415 to +0.00328), 29 days | -0.031 (-0.075 to +0.012), 35 days | p=0.82036 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00004 to -0.00000), 35 days; last-day parameters null
* oa: -0.00008 (-0.00016 to -0.00002), 35 days; last-day parameters null
* ss: -0.00009 (-0.00034 to +0.00016), 35 days; last-day parameters {"w": 0.018151504502344117}
* cp: -0.00003 (-0.00015 to +0.00009), 35 days; last-day parameters {"w": 0.017648750069125516}
* lhc: -0.00067 (-0.00248 to +0.00127), 35 days; last-day parameters {"d0": 0.1044, "d1": -0.10074, "d2": -0.06348, "z0": -0.02738, "z1": 0.0379, "z2": 0.06721, "t0": -0.00483, "t1": -0.00821, "t2": 0.14657}
* pi: -0.00015 (-0.00068 to +0.00023), 35 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 35 days; last-day parameters null
* stack: -0.00064 (-0.00188 to +0.00049), 35 days; last-day parameters {"c_venue": 0.038627668014221406}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 3038 | 2.97539 | 2.9237 | 2.92292 |
| oa | 3038 | 2.97939 | 2.9237 | 2.92292 |
| ss | 3038 | 2.99111 | 2.9237 | 2.92292 |
| cp | 3038 | 2.97333 | 2.9237 | 2.92292 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1077/1022.7 (1.97) | 1077/1006.3 (2.58) | 1077/1010.5 (2.43) | 1077/1003.6 (2.69) |
| all | 0-0 | 295/284.4 (0.66) | 295/286.0 (0.56) | 295/289.1 (0.36) | 295/288.3 (0.41) |
| development | draw | 909/862.8 (1.83) | 909/848.7 (2.4) | 909/852.1 (2.26) | 909/846.3 (2.5) |
| development | 0-0 | 244/236.9 (0.48) | 244/238.1 (0.4) | 244/240.5 (0.23) | 244/239.8 (0.28) |
| final | draw | 168/159.9 (0.75) | 168/157.6 (0.96) | 168/158.5 (0.88) | 168/157.3 (0.99) |
| final | 0-0 | 51/47.4 (0.54) | 51/47.9 (0.47) | 51/48.6 (0.36) | 51/48.5 (0.38) |
| big_games | draw | 70/68.6 (0.19) | 70/67.6 (0.34) | 70/68.2 (0.26) | 70/67.5 (0.34) |
| big_games | 0-0 | 17/15.8 (0.32) | 17/16.1 (0.22) | 17/16.4 (0.14) | 17/16.4 (0.16) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 177/151.9 (2.45); 2.3-2.7: 361/330.1 (1.99); 2.7-3.1: 358/347.5 (0.65); 3.1-9: 181/174.1 (0.59)
* favourite margin: 0-0.15: 439/381.0 (3.5); 0.15-0.35: 372/361.7 (0.63); 0.35-0.6: 223/213.3 (0.76); 0.6-1.1: 43/47.5 (-0.71)
* Days with more draws than V52 expected: 23 of 35.
* Day-to-day clustering: chi-square 38.82 on 35 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 941/896.6 (z 1.72)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1833; gain vs V52: +0.00064 (-0.00020 to +0.00150), 18 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 239 | +0.128 | +0.0037 | 0.2135 | no |
| back_four_away | 706 | -0.006 | +0.0326 | 0.9234 | no |
| unsettled_formation | 541 | +0.030 | +0.0383 | 0.6754 | no |
| back_four_home | 707 | +0.055 | +0.0397 | 0.4093 | no |
| both_settled_formations | 405 | +0.131 | +0.0204 | 0.1432 | no |
| back_three_away | 240 | +0.307 | +0.0248 | 0.0077 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1077 observed; the plain market expected 1022.7, V52 1003.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (941 v 913.4, z 1.06) while V52 is not (941 v 896.6, z 1.72): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

