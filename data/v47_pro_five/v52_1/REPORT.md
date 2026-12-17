# V52.1 research: every new component tested separately

Generated 2026-12-17T19:23:21.938038+00:00. 2903 test games on 21 walk-forward days (2026-11-27 to 2026-12-17); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2903 | 3.02267 |
| market_base | 2903 | 2.92676 |
| v51 | 2903 | 2.92624 |
| v52 | 2903 | 2.92449 |

* V52 over the market base: +0.00084 (-0.00132 to +0.00289), 21 days
* V52 over V51: +0.00206 (+0.00076 to +0.00346), 21 days
* V51 over the market base: -0.00122 (-0.00448 to +0.00175), 21 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 155 | -0.00013 (-0.00035 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00194 (+0.00060 to +0.00340), 21 days | +0.00072 (-0.00148 to +0.00283), 21 days | -0.00039 (-0.00295 to +0.00178), 19 days | +0.005 (-0.007 to +0.024), 21 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 220 | -0.00005 (-0.00036 to +0.00022), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00202 (+0.00070 to +0.00344), 21 days | +0.00080 (-0.00147 to +0.00297), 21 days | +0.00053 (-0.00288 to +0.00384), 19 days | -0.003 (-0.026 to +0.021), 21 days | p=0.875 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 363 | -0.00052 (-0.00138 to +0.00011), 21 days | -0.00109 (-0.00327 to +0.00000), 7 days | +0.00154 (+0.00048 to +0.00276), 21 days | +0.00032 (-0.00239 to +0.00280), 21 days | -0.00007 (-0.00497 to +0.00476), 19 days | -0.017 (-0.061 to +0.034), 21 days | p=0.98438 fail | no |
| Change-point aware strength (cp) | 211 | -0.00015 (-0.00036 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00191 (+0.00057 to +0.00337), 21 days | +0.00069 (-0.00150 to +0.00281), 21 days | -0.00049 (-0.00302 to +0.00169), 19 days | +0.007 (-0.004 to +0.024), 21 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00114 (-0.00289 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00093 (-0.00141 to +0.00299), 21 days | -0.00029 (-0.00276 to +0.00202), 21 days | -0.00249 (-0.00617 to +0.00000), 19 days | +0.027 (-0.050 to +0.117), 21 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00206 (+0.00076 to +0.00346), 21 days | +0.00084 (-0.00132 to +0.00289), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 21 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00206 (+0.00076 to +0.00346), 21 days | +0.00084 (-0.00132 to +0.00289), 21 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 21 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1533 | -0.00098 (-0.00287 to +0.00066), 21 days | -0.00267 (-0.00713 to +0.00110), 7 days | +0.00108 (-0.00013 to +0.00223), 21 days | -0.00014 (-0.00395 to +0.00322), 21 days | -0.00261 (-0.01473 to +0.00644), 19 days | -0.025 (-0.099 to +0.051), 21 days | p=0.61279 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00038 (-0.00083 to -0.00002), 21 days; last-day parameters {"w": 0.009076115520063693}
* oa: -0.00055 (-0.00121 to -0.00002), 21 days; last-day parameters {"w": 0.016845446911540364}
* ss: -0.00051 (-0.00143 to +0.00021), 21 days; last-day parameters {"w": 0.03735518092701823}
* cp: -0.00040 (-0.00082 to -0.00003), 21 days; last-day parameters {"w": 0.017899025253434626}
* lhc: -0.00171 (-0.00515 to +0.00172), 21 days; last-day parameters {"d0": 0.16298, "d1": -0.24903, "d2": -0.10505, "z0": 0.03049, "z1": 0.03668, "z2": -0.02984, "t0": -0.02573, "t1": 0.01311, "t2": 0.09983}
* pi: -0.00011 (-0.00026 to +0.00000), 21 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00000 (-0.00001 to +0.00001), 21 days; last-day parameters null
* stack: -0.00129 (-0.00324 to +0.00037), 21 days; last-day parameters {"c_venue": 0.06301164751922625, "c_form": 0.011130048454585314, "c_similar": 0.0075340145862378425}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1697 | 2.9847 | 2.93058 | 2.92878 |
| oa | 1697 | 2.98744 | 2.93058 | 2.92878 |
| ss | 1697 | 3.0012 | 2.93058 | 2.92878 |
| cp | 1697 | 2.98698 | 2.93058 | 2.92878 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 772/726.8 (1.95) | 772/707.6 (2.8) | 772/702.5 (3.03) | 772/699.0 (3.19) |
| all | 0-0 | 213/199.3 (1.01) | 213/194.6 (1.38) | 213/195.0 (1.34) | 213/193.9 (1.43) |
| development | draw | 552/514.6 (1.92) | 552/500.4 (2.67) | 552/491.9 (3.13) | 552/490.8 (3.19) |
| development | 0-0 | 159/141.1 (1.57) | 159/137.2 (1.94) | 159/135.8 (2.07) | 159/135.4 (2.12) |
| final | draw | 220/212.2 (0.62) | 220/207.2 (1.03) | 220/210.6 (0.75) | 220/208.3 (0.94) |
| final | 0-0 | 54/58.2 (-0.58) | 54/57.3 (-0.46) | 54/59.2 (-0.7) | 54/58.5 (-0.61) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/48.8 (1.01) | 55/48.6 (1.05) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.6 (0.41) | 13/11.7 (0.4) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 102/70.3 (4.53); 2.3-2.7: 276/245.5 (2.28); 2.7-3.1: 262/255.5 (0.47); 3.1-9: 132/127.8 (0.42)
* favourite margin: 0-0.15: 315/265.8 (3.54); 0.15-0.35: 273/249.9 (1.69); 0.35-0.6: 158/149.0 (0.84); 0.6-1.1: 26/34.4 (-1.54)
* Days with more draws than V52 expected: 14 of 21.
* Day-to-day clustering: chi-square 32.71 on 21 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 606/564.1 (z 2.04)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 249; gain vs V52: +0.00103 (+0.00012 to +0.00194), 4 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 135 | +0.204 | -0.0332 | 0.1453 | no |
| back_four_away | 403 | +0.021 | +0.0094 | 0.8047 | no |
| unsettled_formation | 313 | -0.049 | +0.0224 | 0.5971 | no |
| back_four_home | 408 | +0.034 | +0.0129 | 0.6864 | no |
| back_three_away | 140 | +0.237 | -0.0214 | 0.1021 | no |
| both_settled_formations | 230 | +0.247 | -0.0271 | 0.0304 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 772 observed; the plain market expected 726.8, V52 699.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (606 v 587.5, z 0.89) while V52 is not (606 v 564.1, z 2.04): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

