# V52.1 research: every new component tested separately

Generated 2026-12-17T01:38:38.303742+00:00. 2865 test games on 20 walk-forward days (2026-11-27 to 2026-12-16); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 2865 | 3.02536 |
| market_base | 2865 | 2.92825 |
| v51 | 2865 | 2.9276 |
| v52 | 2865 | 2.92591 |

* V52 over the market base: +0.00132 (-0.00083 to +0.00331), 20 days
* V52 over V51: +0.00169 (+0.00056 to +0.00296), 20 days
* V51 over the market base: -0.00037 (-0.00336 to +0.00232), 20 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 155 | -0.00013 (-0.00037 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00156 (+0.00040 to +0.00285), 20 days | +0.00119 (-0.00103 to +0.00323), 20 days | -0.00036 (-0.00298 to +0.00192), 19 days | +0.000 (+0.000 to +0.001), 20 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 220 | -0.00004 (-0.00038 to +0.00029), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00165 (+0.00053 to +0.00291), 20 days | +0.00128 (-0.00101 to +0.00344), 20 days | +0.00067 (-0.00286 to +0.00418), 19 days | -0.013 (-0.035 to +0.000), 20 days | p=0.875 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 307 | -0.00054 (-0.00149 to +0.00013), 20 days | -0.00155 (-0.00380 to +0.00000), 7 days | +0.00116 (+0.00033 to +0.00193), 20 days | +0.00078 (-0.00207 to +0.00330), 20 days | +0.00002 (-0.00494 to +0.00497), 19 days | -0.029 (-0.061 to -0.003), 20 days | p=0.96875 fail | no |
| Change-point aware strength (cp) | 155 | -0.00013 (-0.00034 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00157 (+0.00041 to +0.00287), 20 days | +0.00120 (-0.00102 to +0.00324), 20 days | -0.00032 (-0.00293 to +0.00196), 19 days | -0.000 (-0.001 to +0.000), 20 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 284 | -0.00119 (-0.00292 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00050 (-0.00181 to +0.00242), 20 days | +0.00013 (-0.00234 to +0.00248), 20 days | -0.00248 (-0.00617 to +0.00000), 19 days | +0.027 (-0.054 to +0.121), 20 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00056 to +0.00296), 20 days | +0.00132 (-0.00083 to +0.00331), 20 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 20 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00169 (+0.00056 to +0.00296), 20 days | +0.00132 (-0.00083 to +0.00331), 20 days | +0.00000 (+0.00000 to +0.00000), 19 days | +0.000 (+0.000 to +0.000), 20 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1410 | -0.00059 (-0.00246 to +0.00097), 20 days | -0.00201 (-0.00659 to +0.00119), 7 days | +0.00110 (-0.00004 to +0.00224), 20 days | +0.00073 (-0.00293 to +0.00397), 20 days | -0.00243 (-0.01423 to +0.00644), 19 days | -0.031 (-0.090 to +0.016), 20 days | p=0.37695 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00037 (-0.00088 to +0.00003), 20 days; last-day parameters null
* oa: -0.00051 (-0.00124 to +0.00008), 20 days; last-day parameters {"w": 0.00257040146871471}
* ss: -0.00042 (-0.00140 to +0.00034), 20 days; last-day parameters {"w": 0.036677139469057485}
* cp: -0.00034 (-0.00077 to +0.00005), 20 days; last-day parameters {"w": 0.00876820585936108}
* lhc: -0.00073 (-0.00382 to +0.00237), 20 days; last-day parameters {"d0": 0.16445, "d1": -0.23892, "d2": -0.10471, "z0": 0.03642, "z1": 0.03688, "z2": -0.01494, "t0": -0.01749, "t1": 0.01783, "t2": 0.08821}
* pi: -0.00011 (-0.00026 to +0.00000), 20 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00000 (-0.00001 to +0.00001), 20 days; last-day parameters null
* stack: -0.00101 (-0.00298 to +0.00062), 20 days; last-day parameters {"c_venue": 0.045177163832971136, "c_form": 0.027842138427003907}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive, five_double_not_worse
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 1664 | 2.98564 | 2.93366 | 2.93173 |
| oa | 1664 | 2.9884 | 2.93366 | 2.93173 |
| ss | 1664 | 3.00308 | 2.93366 | 2.93173 |
| cp | 1664 | 2.98803 | 2.93366 | 2.93173 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 766/717.3 (2.12) | 766/698.2 (2.97) | 766/692.4 (3.23) | 766/689.2 (3.37) |
| all | 0-0 | 210/196.1 (1.03) | 210/191.5 (1.39) | 210/191.5 (1.39) | 210/190.6 (1.47) |
| development | draw | 528/498.6 (1.53) | 528/484.9 (2.27) | 528/476.2 (2.74) | 528/475.2 (2.79) |
| development | 0-0 | 149/136.6 (1.11) | 149/132.8 (1.47) | 149/131.2 (1.62) | 149/130.8 (1.66) |
| final | draw | 238/218.6 (1.52) | 238/213.4 (1.95) | 238/216.2 (1.72) | 238/214.1 (1.89) |
| final | 0-0 | 61/59.6 (0.19) | 61/58.7 (0.31) | 61/60.3 (0.09) | 61/59.8 (0.17) |
| big_games | draw | 55/51.3 (0.59) | 55/50.3 (0.76) | 55/48.9 (1.0) | 55/48.6 (1.04) |
| big_games | 0-0 | 13/11.7 (0.38) | 13/11.9 (0.32) | 13/11.6 (0.41) | 13/11.7 (0.4) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 97/66.0 (4.57); 2.3-2.7: 278/245.1 (2.46); 2.7-3.1: 260/251.2 (0.64); 3.1-9: 131/127.0 (0.4)
* favourite margin: 0-0.15: 314/262.8 (3.7); 0.15-0.35: 273/246.8 (1.94); 0.35-0.6: 152/145.7 (0.59); 0.6-1.1: 27/34.0 (-1.3)
* Days with more draws than V52 expected: 14 of 20.
* Day-to-day clustering: chi-square 31.04 on 20 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 600/554.3 (z 2.24)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 211; gain vs V52: +0.00050 (+0.00002 to +0.00133), 3 days; status: waiting for games.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 134 | +0.206 | -0.0315 | 0.1452 | no |
| back_four_away | 397 | +0.036 | +0.0116 | 0.6663 | no |
| unsettled_formation | 308 | -0.034 | +0.0243 | 0.7124 | no |
| back_four_home | 403 | +0.050 | +0.0145 | 0.5557 | no |
| back_three_away | 140 | +0.238 | -0.0215 | 0.1004 | no |
| both_settled_formations | 229 | +0.255 | -0.0257 | 0.0265 | no |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, none improved on V52 on average. Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 766 observed; the plain market expected 717.3, V52 689.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (600 v 577.9, z 1.07) while V52 is not (600 v 554.3, z 2.24): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

