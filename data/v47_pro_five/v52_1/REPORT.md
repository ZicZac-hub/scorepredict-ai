# V52.1 research: every new component tested separately

Generated 2026-12-29T10:20:56.014211+00:00. 3842 test games on 32 walk-forward days (2026-11-27 to 2026-12-28); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3842 | 3.04532 |
| market_base | 3842 | 2.93066 |
| v51 | 3842 | 2.93101 |
| v52 | 3842 | 2.92928 |

* V52 over the market base: +0.00061 (-0.00081 to +0.00193), 32 days
* V52 over V51: +0.00147 (+0.00071 to +0.00230), 32 days
* V51 over the market base: -0.00087 (-0.00271 to +0.00077), 32 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 32 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00071 to +0.00230), 32 days | +0.00061 (-0.00081 to +0.00193), 32 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 32 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 48 | -0.00003 (-0.00008 to +0.00000), 32 days | -0.00012 (-0.00035 to +0.00000), 7 days | +0.00145 (+0.00068 to +0.00229), 32 days | +0.00058 (-0.00083 to +0.00192), 32 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.003 (+0.000 to +0.009), 32 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 466 | +0.00001 (-0.00015 to +0.00014), 32 days | +0.00003 (-0.00066 to +0.00064), 7 days | +0.00148 (+0.00072 to +0.00229), 32 days | +0.00061 (-0.00085 to +0.00197), 32 days | -0.00027 (-0.00069 to +0.00003), 27 days | -0.015 (-0.034 to +0.000), 32 days | p=0.34375 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 32 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00071 to +0.00230), 32 days | +0.00061 (-0.00081 to +0.00193), 32 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 32 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 397 | -0.00076 (-0.00182 to +0.00002), 32 days | -0.00056 (-0.00284 to +0.00116), 7 days | +0.00072 (-0.00069 to +0.00200), 32 days | -0.00015 (-0.00195 to +0.00154), 32 days | -0.00144 (-0.00378 to -0.00003), 27 days | -0.002 (-0.123 to +0.096), 32 days | p=0.96875 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 32 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00071 to +0.00230), 32 days | +0.00061 (-0.00081 to +0.00193), 32 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 32 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 32 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00147 (+0.00071 to +0.00230), 32 days | +0.00061 (-0.00081 to +0.00193), 32 days | +0.00000 (+0.00000 to +0.00000), 27 days | +0.000 (+0.000 to +0.000), 32 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1710 | -0.00034 (-0.00160 to +0.00061), 32 days | -0.00009 (-0.00109 to +0.00130), 7 days | +0.00114 (+0.00025 to +0.00194), 32 days | +0.00027 (-0.00212 to +0.00230), 32 days | -0.00010 (-0.00373 to +0.00414), 27 days | -0.020 (-0.083 to +0.041), 32 days | p=0.59274 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00002 (-0.00006 to -0.00000), 32 days; last-day parameters null
* oa: -0.00010 (-0.00020 to -0.00002), 32 days; last-day parameters null
* ss: -0.00005 (-0.00035 to +0.00023), 32 days; last-day parameters {"w": 0.02290891076635016}
* cp: +0.00001 (-0.00011 to +0.00013), 32 days; last-day parameters {"w": 0.012577985573846609}
* lhc: -0.00102 (-0.00288 to +0.00088), 32 days; last-day parameters {"d0": 0.1025, "d1": -0.07662, "d2": -0.07444, "z0": -0.01501, "z1": 0.02451, "z2": 0.05256, "t0": 0.00972, "t1": 0.01206, "t2": 0.10323}
* pi: +0.00009 (-0.00010 to +0.00030), 32 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00004 to +0.00001), 32 days; last-day parameters null
* stack: -0.00054 (-0.00191 to +0.00061), 32 days; last-day parameters {"c_venue": 0.035756601384661156}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2808 | 2.97802 | 2.92638 | 2.92562 |
| oa | 2808 | 2.98173 | 2.92638 | 2.92562 |
| ss | 2808 | 2.99339 | 2.92638 | 2.92562 |
| cp | 2808 | 2.97575 | 2.92638 | 2.92562 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1013/962.4 (1.9) | 1013/946.9 (2.49) | 1013/950.4 (2.36) | 1013/944.0 (2.6) |
| all | 0-0 | 276/266.6 (0.6) | 276/267.9 (0.52) | 276/270.6 (0.35) | 276/269.9 (0.39) |
| development | draw | 874/829.8 (1.78) | 874/816.0 (2.35) | 874/819.1 (2.23) | 874/813.6 (2.45) |
| development | 0-0 | 235/226.2 (0.61) | 235/227.3 (0.53) | 235/229.6 (0.37) | 235/228.9 (0.42) |
| final | draw | 139/132.6 (0.65) | 139/130.8 (0.83) | 139/131.3 (0.78) | 139/130.5 (0.87) |
| final | 0-0 | 41/40.4 (0.1) | 41/40.6 (0.06) | 41/41.0 (0.0) | 41/41.0 (0.01) |
| big_games | draw | 67/66.1 (0.12) | 67/65.1 (0.27) | 67/65.6 (0.2) | 67/65.0 (0.28) |
| big_games | 0-0 | 16/15.1 (0.23) | 16/15.5 (0.13) | 16/15.7 (0.08) | 16/15.7 (0.09) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 160/138.6 (2.19); 2.3-2.7: 335/310.7 (1.62); 2.7-3.1: 344/328.1 (1.01); 3.1-9: 174/166.7 (0.63)
* favourite margin: 0-0.15: 413/360.1 (3.28); 0.15-0.35: 352/339.7 (0.77); 0.35-0.6: 207/198.6 (0.67); 0.6-1.1: 41/45.5 (-0.73)
* Days with more draws than V52 expected: 21 of 32.
* Day-to-day clustering: chi-square 34.62 on 32 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 877/837.1 (z 1.6)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1597; gain vs V52: +0.00068 (-0.00035 to +0.00170), 15 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 220 | +0.133 | -0.0012 | 0.2139 | no |
| back_four_away | 641 | -0.022 | +0.0394 | 0.7373 | no |
| unsettled_formation | 498 | +0.032 | +0.0432 | 0.6672 | no |
| back_four_home | 640 | +0.045 | +0.0417 | 0.5176 | no |
| both_settled_formations | 362 | +0.117 | +0.0134 | 0.2182 | no |
| back_three_away | 219 | +0.331 | +0.0053 | 0.0064 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, cp, pi, ls. Draws: 1013 observed; the plain market expected 962.4, V52 944.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (877 v 853.1, z 0.95) while V52 is not (877 v 837.1, z 1.6): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

