# V52.1 research: every new component tested separately

Generated 2026-12-30T21:09:37.459386+00:00. 4022 test games on 34 walk-forward days (2026-11-27 to 2026-12-30); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4022 | 3.05519 |
| market_base | 4022 | 2.93316 |
| v51 | 4022 | 2.93385 |
| v52 | 4022 | 2.93192 |

* V52 over the market base: +0.00082 (-0.00046 to +0.00209), 34 days
* V52 over V51: +0.00164 (+0.00088 to +0.00240), 34 days
* V51 over the market base: -0.00082 (-0.00249 to +0.00069), 34 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 118 | -0.00003 (-0.00009 to +0.00000), 34 days | -0.00015 (-0.00041 to +0.00000), 7 days | +0.00161 (+0.00085 to +0.00237), 34 days | +0.00079 (-0.00050 to +0.00207), 34 days | -0.00003 (-0.00009 to +0.00000), 28 days | -0.007 (-0.020 to +0.000), 34 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 258 | -0.00005 (-0.00015 to +0.00000), 34 days | -0.00026 (-0.00067 to +0.00000), 7 days | +0.00158 (+0.00083 to +0.00235), 34 days | +0.00076 (-0.00053 to +0.00206), 34 days | +0.00002 (+0.00000 to +0.00007), 28 days | -0.000 (-0.001 to +0.000), 34 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 566 | +0.00002 (-0.00017 to +0.00021), 34 days | -0.00036 (-0.00101 to +0.00015), 7 days | +0.00166 (+0.00094 to +0.00239), 34 days | +0.00084 (-0.00048 to +0.00217), 34 days | -0.00070 (-0.00154 to -0.00007), 28 days | -0.019 (-0.035 to -0.006), 34 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 246 | +0.00003 (-0.00012 to +0.00021), 34 days | +0.00015 (-0.00060 to +0.00100), 7 days | +0.00167 (+0.00095 to +0.00242), 34 days | +0.00085 (-0.00045 to +0.00215), 34 days | -0.00006 (-0.00017 to +0.00000), 28 days | -0.007 (-0.025 to +0.006), 34 days | p=0.3125 fail | no |
| Conditional low/high-goal calibration (lhc) | 334 | -0.00080 (-0.00179 to -0.00012), 34 days | -0.00096 (-0.00287 to +0.00000), 7 days | +0.00084 (-0.00064 to +0.00202), 34 days | +0.00002 (-0.00162 to +0.00153), 34 days | -0.00136 (-0.00362 to +0.00000), 28 days | -0.025 (-0.150 to +0.064), 34 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00088 to +0.00240), 34 days | +0.00082 (-0.00046 to +0.00209), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00164 (+0.00088 to +0.00240), 34 days | +0.00082 (-0.00046 to +0.00209), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1436 | +0.00000 (-0.00052 to +0.00050), 34 days | -0.00044 (-0.00107 to +0.00007), 7 days | +0.00164 (+0.00073 to +0.00251), 34 days | +0.00082 (-0.00061 to +0.00225), 34 days | -0.00091 (-0.00292 to +0.00096), 28 days | -0.016 (-0.037 to +0.005), 34 days | p=0.40181 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00013 (-0.00027 to -0.00001), 34 days; last-day parameters null
* oa: -0.00019 (-0.00044 to +0.00004), 34 days; last-day parameters {"w": 0.012215390234557713}
* ss: -0.00002 (-0.00044 to +0.00038), 34 days; last-day parameters {"w": 0.029644883712868088}
* cp: -0.00003 (-0.00025 to +0.00020), 34 days; last-day parameters {"w": 0.030861810748161522}
* lhc: -0.00101 (-0.00283 to +0.00097), 34 days; last-day parameters {"d0": 0.10194, "d1": -0.0972, "d2": -0.05195, "z0": -0.03099, "z1": 0.03037, "z2": 0.05114, "t0": -0.00727, "t1": 0.00347, "t2": 0.12541}
* pi: +0.00007 (-0.00011 to +0.00028), 34 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00004 to +0.00001), 34 days; last-day parameters null
* stack: -0.00070 (-0.00207 to +0.00048), 34 days; last-day parameters {"c_venue": 0.03803603278838853}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2983 | 2.97904 | 2.92844 | 2.92786 |
| oa | 2983 | 2.98265 | 2.92844 | 2.92786 |
| ss | 2983 | 2.99436 | 2.92844 | 2.92786 |
| cp | 2983 | 2.97668 | 2.92844 | 2.92786 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1057/1008.4 (1.78) | 1057/992.3 (2.38) | 1057/995.1 (2.28) | 1057/988.7 (2.52) |
| all | 0-0 | 291/280.0 (0.69) | 291/281.6 (0.59) | 291/283.8 (0.45) | 291/283.3 (0.48) |
| development | draw | 899/849.1 (1.99) | 899/835.1 (2.56) | 899/837.5 (2.46) | 899/832.1 (2.68) |
| development | 0-0 | 241/232.1 (0.61) | 241/233.2 (0.53) | 241/235.0 (0.41) | 241/234.5 (0.44) |
| final | draw | 158/159.4 (-0.13) | 158/157.2 (0.08) | 158/157.5 (0.04) | 158/156.6 (0.13) |
| final | 0-0 | 50/47.9 (0.32) | 50/48.4 (0.25) | 50/48.8 (0.18) | 50/48.8 (0.18) |
| big_games | draw | 69/66.9 (0.29) | 69/65.9 (0.44) | 69/66.3 (0.39) | 69/65.7 (0.46) |
| big_games | 0-0 | 17/15.4 (0.43) | 17/15.7 (0.34) | 17/16.0 (0.26) | 17/15.9 (0.27) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 172/147.9 (2.38); 2.3-2.7: 348/324.0 (1.56); 2.7-3.1: 358/344.6 (0.83); 3.1-9: 179/172.2 (0.58)
* favourite margin: 0-0.15: 429/375.0 (3.29); 0.15-0.35: 363/356.0 (0.43); 0.35-0.6: 222/210.7 (0.89); 0.6-1.1: 43/47.0 (-0.64)
* Days with more draws than V52 expected: 22 of 34.
* Day-to-day clustering: chi-square 36.07 on 34 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 921/881.9 (z 1.52)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1777; gain vs V52: +0.00061 (-0.00019 to +0.00149), 17 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 238 | +0.129 | +0.0052 | 0.2121 | no |
| back_four_away | 687 | -0.019 | +0.0346 | 0.7624 | no |
| unsettled_formation | 532 | +0.035 | +0.0380 | 0.6289 | no |
| back_four_home | 686 | +0.045 | +0.0399 | 0.5058 | no |
| both_settled_formations | 392 | +0.110 | +0.0214 | 0.2303 | no |
| back_three_away | 237 | +0.315 | +0.0203 | 0.0067 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp, stack improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 1057 observed; the plain market expected 1008.4, V52 988.7. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (921 v 899.1, z 0.85) while V52 is not (921 v 881.9, z 1.52): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

