# V52.1 research: every new component tested separately

Generated 2026-12-31T10:15:37.407669+00:00. 4022 test games on 34 walk-forward days (2026-11-27 to 2026-12-30); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4022 | 3.05519 |
| market_base | 4022 | 2.93316 |
| v51 | 4022 | 2.93361 |
| v52 | 4022 | 2.9317 |

* V52 over the market base: +0.00078 (-0.00053 to +0.00206), 34 days
* V52 over V51: +0.00173 (+0.00093 to +0.00255), 34 days
* V51 over the market base: -0.00095 (-0.00275 to +0.00067), 34 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00093 to +0.00255), 34 days | +0.00078 (-0.00053 to +0.00206), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00002 (-0.00007 to +0.00000), 34 days | -0.00012 (-0.00035 to +0.00000), 7 days | +0.00171 (+0.00089 to +0.00253), 34 days | +0.00075 (-0.00057 to +0.00204), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.003 (+0.000 to +0.009), 34 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 466 | +0.00001 (-0.00014 to +0.00014), 34 days | -0.00026 (-0.00080 to +0.00015), 7 days | +0.00173 (+0.00097 to +0.00254), 34 days | +0.00078 (-0.00057 to +0.00210), 34 days | -0.00026 (-0.00067 to +0.00002), 28 days | -0.014 (-0.032 to +0.000), 34 days | p=0.34375 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00093 to +0.00255), 34 days | +0.00078 (-0.00053 to +0.00206), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00073 (-0.00176 to +0.00002), 34 days | -0.00056 (-0.00288 to +0.00120), 7 days | +0.00100 (-0.00048 to +0.00221), 34 days | +0.00005 (-0.00171 to +0.00164), 34 days | -0.00143 (-0.00374 to -0.00002), 28 days | -0.003 (-0.113 to +0.084), 34 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00093 to +0.00255), 34 days | +0.00078 (-0.00053 to +0.00206), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 34 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00173 (+0.00093 to +0.00255), 34 days | +0.00078 (-0.00053 to +0.00206), 34 days | +0.00000 (+0.00000 to +0.00000), 28 days | +0.000 (+0.000 to +0.000), 34 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1811 | -0.00041 (-0.00156 to +0.00049), 34 days | -0.00089 (-0.00173 to -0.00014), 7 days | +0.00132 (+0.00045 to +0.00217), 34 days | +0.00037 (-0.00185 to +0.00235), 34 days | -0.00067 (-0.00418 to +0.00332), 28 days | -0.023 (-0.079 to +0.031), 34 days | p=0.6762 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00005 to -0.00000), 34 days; last-day parameters null
* oa: -0.00009 (-0.00018 to -0.00002), 34 days; last-day parameters {"w": 0.0007201773213727312}
* ss: -0.00006 (-0.00032 to +0.00019), 34 days; last-day parameters {"w": 0.021113450586282778}
* cp: +0.00001 (-0.00010 to +0.00012), 34 days; last-day parameters {"w": 0.020355853090070295}
* lhc: -0.00097 (-0.00283 to +0.00102), 34 days; last-day parameters {"d0": 0.10372, "d1": -0.09866, "d2": -0.05506, "z0": -0.03251, "z1": 0.02735, "z2": 0.04875, "t0": -0.00848, "t1": 0.00728, "t2": 0.12535}
* pi: +0.00007 (-0.00010 to +0.00029), 34 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00003 to +0.00001), 34 days; last-day parameters null
* stack: -0.00057 (-0.00182 to +0.00057), 34 days; last-day parameters {"c_venue": 0.04815211894349836}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2983 | 2.97902 | 2.92844 | 2.92758 |
| oa | 2983 | 2.98266 | 2.92844 | 2.92758 |
| ss | 2983 | 2.99442 | 2.92844 | 2.92758 |
| cp | 2983 | 2.97674 | 2.92844 | 2.92758 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1057/1008.4 (1.78) | 1057/992.3 (2.38) | 1057/995.9 (2.25) | 1057/989.3 (2.5) |
| all | 0-0 | 291/280.0 (0.69) | 291/281.6 (0.59) | 291/284.3 (0.41) | 291/283.7 (0.45) |
| development | draw | 899/849.1 (1.99) | 899/835.1 (2.56) | 899/838.2 (2.43) | 899/832.6 (2.66) |
| development | 0-0 | 241/232.1 (0.61) | 241/233.2 (0.53) | 241/235.5 (0.37) | 241/234.9 (0.42) |
| final | draw | 158/159.4 (-0.13) | 158/157.2 (0.08) | 158/157.6 (0.03) | 158/156.7 (0.13) |
| final | 0-0 | 50/47.9 (0.32) | 50/48.4 (0.25) | 50/48.8 (0.18) | 50/48.8 (0.17) |
| big_games | draw | 69/66.9 (0.29) | 69/65.9 (0.44) | 69/66.3 (0.37) | 69/65.8 (0.45) |
| big_games | 0-0 | 17/15.4 (0.43) | 17/15.7 (0.34) | 17/15.9 (0.28) | 17/15.9 (0.29) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 169/148.0 (2.08); 2.3-2.7: 352/325.2 (1.74); 2.7-3.1: 359/343.7 (0.95); 3.1-9: 177/172.4 (0.39)
* favourite margin: 0-0.15: 428/375.2 (3.21); 0.15-0.35: 369/356.7 (0.76); 0.35-0.6: 218/210.4 (0.59); 0.6-1.1: 42/46.9 (-0.77)
* Days with more draws than V52 expected: 22 of 34.
* Day-to-day clustering: chi-square 35.67 on 34 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 921/882.3 (z 1.51)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1777; gain vs V52: +0.00057 (-0.00033 to +0.00149), 17 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 238 | +0.129 | +0.0051 | 0.2099 | no |
| back_four_away | 687 | -0.019 | +0.0344 | 0.7705 | no |
| unsettled_formation | 532 | +0.035 | +0.0378 | 0.6249 | no |
| back_four_home | 686 | +0.045 | +0.0397 | 0.5045 | no |
| both_settled_formations | 392 | +0.110 | +0.0212 | 0.2301 | no |
| back_three_away | 237 | +0.314 | +0.0202 | 0.0068 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1057 observed; the plain market expected 1008.4, V52 989.3. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (921 v 899.1, z 0.85) while V52 is not (921 v 882.3, z 1.51): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

