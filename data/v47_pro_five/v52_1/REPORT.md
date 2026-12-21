# V52.1 research: every new component tested separately

Generated 2026-12-21T22:25:06.325735+00:00. 3313 test games on 25 walk-forward days (2026-11-27 to 2026-12-21); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3313 | 3.05793 |
| market_base | 3313 | 2.94264 |
| v51 | 3313 | 2.94282 |
| v52 | 3313 | 2.94102 |

* V52 over the market base: +0.00075 (-0.00085 to +0.00229), 25 days
* V52 over V51: +0.00170 (+0.00083 to +0.00268), 25 days
* V51 over the market base: -0.00095 (-0.00316 to +0.00105), 25 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00170 (+0.00083 to +0.00268), 25 days | +0.00075 (-0.00085 to +0.00229), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 98 | -0.00011 (-0.00028 to +0.00000), 25 days | -0.00038 (-0.00090 to +0.00000), 7 days | +0.00159 (+0.00070 to +0.00261), 25 days | +0.00064 (-0.00099 to +0.00220), 25 days | -0.00021 (-0.00062 to +0.00000), 23 days | -0.006 (-0.018 to +0.000), 25 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 98 | -0.00007 (-0.00037 to +0.00015), 25 days | -0.00025 (-0.00131 to +0.00055), 7 days | +0.00163 (+0.00068 to +0.00269), 25 days | +0.00068 (-0.00095 to +0.00223), 25 days | -0.00049 (-0.00147 to +0.00000), 23 days | +0.005 (-0.009 to +0.023), 25 days | p=0.75 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00170 (+0.00083 to +0.00268), 25 days | +0.00075 (-0.00085 to +0.00229), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00087 (-0.00216 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00083 (-0.00091 to +0.00230), 25 days | -0.00012 (-0.00210 to +0.00169), 25 days | -0.00182 (-0.00472 to +0.00000), 23 days | +0.038 (-0.018 to +0.113), 25 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00170 (+0.00083 to +0.00268), 25 days | +0.00075 (-0.00085 to +0.00229), 25 days | +0.00000 (+0.00000 to +0.00000), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 33 | -0.00000 (-0.00000 to +0.00000), 25 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00170 (+0.00083 to +0.00268), 25 days | +0.00075 (-0.00085 to +0.00229), 25 days | +0.00000 (+0.00000 to +0.00001), 23 days | +0.000 (+0.000 to +0.000), 25 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 942 | -0.00057 (-0.00249 to +0.00092), 25 days | -0.00041 (-0.00335 to +0.00229), 7 days | +0.00113 (-0.00031 to +0.00237), 25 days | +0.00018 (-0.00299 to +0.00289), 25 days | +0.00001 (-0.00475 to +0.00528), 23 days | -0.030 (-0.079 to +0.011), 25 days | p=0.82812 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00022 (-0.00042 to -0.00005), 25 days; last-day parameters null
* oa: -0.00028 (-0.00067 to +0.00002), 25 days; last-day parameters null
* ss: -0.00015 (-0.00069 to +0.00033), 25 days; last-day parameters {"w": 0.025063641993382298}
* cp: -0.00017 (-0.00042 to +0.00002), 25 days; last-day parameters {"w": 0.012885275446032959}
* lhc: -0.00143 (-0.00393 to +0.00140), 25 days; last-day parameters {"d0": 0.11777, "d1": -0.12693, "d2": -0.09412, "z0": -0.01188, "z1": 0.10514, "z2": 0.03173, "t0": 0.0138, "t1": 0.00622, "t2": 0.03398}
* pi: +0.00003 (+0.00000 to +0.00008), 25 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00004 to +0.00001), 25 days; last-day parameters null
* stack: -0.00096 (-0.00307 to +0.00073), 25 days; last-day parameters {"c_venue": 0.030282032533785554, "c_similar": 0.030995238192662238}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2288 | 2.99274 | 2.94138 | 2.94052 |
| oa | 2288 | 2.99669 | 2.94138 | 2.94052 |
| ss | 2288 | 3.01031 | 2.94138 | 2.94052 |
| cp | 2288 | 2.99217 | 2.94138 | 2.94052 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 872/829.0 (1.73) | 872/808.1 (2.6) | 872/818.3 (2.17) | 872/810.5 (2.5) |
| all | 0-0 | 233/225.9 (0.49) | 233/221.0 (0.84) | 233/225.3 (0.54) | 233/223.1 (0.69) |
| development | draw | 624/583.1 (1.97) | 624/567.9 (2.72) | 624/564.8 (2.88) | 624/562.9 (2.97) |
| development | 0-0 | 168/155.4 (1.05) | 168/152.7 (1.29) | 168/152.6 (1.29) | 168/152.4 (1.32) |
| final | draw | 248/245.9 (0.15) | 248/240.2 (0.58) | 248/253.5 (-0.41) | 248/247.6 (0.03) |
| final | 0-0 | 65/70.5 (-0.68) | 65/68.4 (-0.42) | 65/72.6 (-0.94) | 65/70.8 (-0.72) |
| big_games | draw | 64/63.2 (0.12) | 64/62.0 (0.29) | 64/62.7 (0.19) | 64/62.1 (0.28) |
| big_games | 0-0 | 15/14.5 (0.14) | 15/14.7 (0.09) | 15/14.9 (0.03) | 15/14.8 (0.05) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 86/72.6 (1.88); 2.3-2.7: 329/294.2 (2.38); 2.7-3.1: 300/296.7 (0.22); 3.1-9: 157/147.0 (0.93)
* favourite margin: 0-0.15: 366/315.6 (3.33); 0.15-0.35: 301/291.5 (0.65); 0.35-0.6: 173/166.6 (0.56); 0.6-1.1: 32/36.8 (-0.86)
* Days with more draws than V52 expected: 15 of 25.
* Day-to-day clustering: chi-square 28.48 on 25 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 735/704.2 (z 1.34)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1066; gain vs V52: +0.00077 (-0.00027 to +0.00191), 8 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 188 | +0.207 | -0.0228 | 0.0751 | no |
| back_four_away | 539 | -0.015 | +0.0326 | 0.8327 | no |
| unsettled_formation | 426 | +0.033 | +0.0470 | 0.6799 | no |
| back_four_home | 545 | +0.043 | +0.0392 | 0.5736 | no |
| both_settled_formations | 307 | +0.156 | -0.0096 | 0.127 | no |
| back_three_away | 194 | +0.363 | -0.0027 | 0.0051 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi. Draws: 872 observed; the plain market expected 829.0, V52 810.5. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (735 v 719.2, z 0.68) while V52 is not (735 v 704.2, z 1.34): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

