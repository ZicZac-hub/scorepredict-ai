# V52.1 research: every new component tested separately

Generated 2027-01-02T10:00:39.168490+00:00. 4117 test games on 36 walk-forward days (2026-11-27 to 2027-01-01); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 4117 | 3.0478 |
| market_base | 4117 | 2.92866 |
| v51 | 4117 | 2.92939 |
| v52 | 4117 | 2.92749 |

* V52 over the market base: +0.00062 (-0.00067 to +0.00187), 36 days
* V52 over V51: +0.00167 (+0.00086 to +0.00248), 36 days
* V51 over the market base: -0.00105 (-0.00262 to +0.00052), 36 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 118 | -0.00003 (-0.00009 to +0.00000), 36 days | -0.00002 (-0.00005 to +0.00000), 7 days | +0.00164 (+0.00084 to +0.00245), 36 days | +0.00059 (-0.00071 to +0.00185), 36 days | -0.00004 (-0.00013 to +0.00000), 29 days | +0.003 (-0.005 to +0.017), 36 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 258 | -0.00005 (-0.00015 to +0.00000), 36 days | -0.00006 (-0.00019 to +0.00000), 7 days | +0.00162 (+0.00082 to +0.00243), 36 days | +0.00056 (-0.00074 to +0.00184), 36 days | +0.00002 (+0.00000 to +0.00005), 29 days | +0.007 (-0.005 to +0.025), 36 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 621 | -0.00004 (-0.00025 to +0.00016), 36 days | -0.00034 (-0.00094 to +0.00017), 7 days | +0.00163 (+0.00084 to +0.00243), 36 days | +0.00058 (-0.00078 to +0.00194), 36 days | -0.00085 (-0.00173 to -0.00017), 29 days | -0.008 (-0.026 to +0.012), 36 days | p=0.63672 fail | no |
| Change-point aware strength (cp) | 246 | +0.00003 (-0.00011 to +0.00019), 36 days | +0.00003 (+0.00000 to +0.00007), 7 days | +0.00170 (+0.00094 to +0.00249), 36 days | +0.00065 (-0.00065 to +0.00190), 36 days | -0.00008 (-0.00024 to +0.00000), 29 days | +0.004 (-0.013 to +0.022), 36 days | p=0.3125 fail | no |
| Conditional low/high-goal calibration (lhc) | 373 | -0.00078 (-0.00177 to -0.00007), 36 days | -0.00003 (-0.00010 to +0.00000), 7 days | +0.00089 (-0.00055 to +0.00213), 36 days | -0.00016 (-0.00176 to +0.00134), 36 days | -0.00136 (-0.00365 to +0.00000), 29 days | -0.021 (-0.125 to +0.059), 36 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 36 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00086 to +0.00248), 36 days | +0.00062 (-0.00067 to +0.00187), 36 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 36 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 36 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00167 (+0.00086 to +0.00248), 36 days | +0.00062 (-0.00067 to +0.00187), 36 days | +0.00000 (+0.00000 to +0.00000), 29 days | +0.000 (+0.000 to +0.000), 36 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1492 | -0.00012 (-0.00062 to +0.00038), 36 days | -0.00093 (-0.00180 to -0.00018), 7 days | +0.00155 (+0.00069 to +0.00242), 36 days | +0.00050 (-0.00101 to +0.00198), 36 days | -0.00160 (-0.00426 to +0.00065), 29 days | -0.010 (-0.033 to +0.014), 36 days | p=0.5 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00024 to +0.00000), 36 days; last-day parameters null
* oa: -0.00019 (-0.00044 to +0.00004), 36 days; last-day parameters null
* ss: -0.00006 (-0.00047 to +0.00034), 36 days; last-day parameters {"w": 0.01725878935556919}
* cp: -0.00007 (-0.00028 to +0.00015), 36 days; last-day parameters {"w": 0.01481408797195145}
* lhc: -0.00068 (-0.00247 to +0.00118), 36 days; last-day parameters {"d0": 0.11271, "d1": -0.10559, "d2": -0.06332, "z0": -0.03893, "z1": 0.04897, "z2": 0.08478, "t0": -0.00691, "t1": -0.00115, "t2": 0.14113}
* pi: -0.00015 (-0.00067 to +0.00021), 36 days; last-day parameters null
* ls: -0.00001 (-0.00003 to +0.00001), 36 days; last-day parameters null
* stack: -0.00079 (-0.00214 to +0.00040), 36 days; last-day parameters {"c_venue": 0.023465707862672852}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, final_days_positive
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 3077 | 2.97413 | 2.92282 | 2.92231 |
| oa | 3077 | 2.97838 | 2.92282 | 2.92231 |
| ss | 3077 | 2.98972 | 2.92282 | 2.92231 |
| cp | 3077 | 2.97283 | 2.92282 | 2.92231 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 1087/1032.6 (1.97) | 1087/1016.0 (2.58) | 1087/1019.1 (2.47) | 1087/1012.4 (2.72) |
| all | 0-0 | 297/287.0 (0.62) | 297/288.6 (0.51) | 297/291.0 (0.37) | 297/290.4 (0.4) |
| development | draw | 920/875.8 (1.74) | 920/861.5 (2.31) | 920/862.9 (2.25) | 920/857.7 (2.46) |
| development | 0-0 | 245/241.2 (0.25) | 245/242.4 (0.18) | 245/243.9 (0.07) | 245/243.5 (0.1) |
| final | draw | 167/156.8 (0.95) | 167/154.6 (1.16) | 167/156.2 (1.0) | 167/154.6 (1.15) |
| final | 0-0 | 52/45.8 (0.97) | 52/46.3 (0.89) | 52/47.1 (0.76) | 52/46.9 (0.77) |
| big_games | draw | 70/68.6 (0.19) | 70/67.6 (0.34) | 70/67.7 (0.31) | 70/67.3 (0.38) |
| big_games | 0-0 | 17/15.8 (0.32) | 17/16.1 (0.22) | 17/16.4 (0.16) | 17/16.4 (0.16) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 176/151.6 (2.38); 2.3-2.7: 360/332.5 (1.76); 2.7-3.1: 368/352.9 (0.92); 3.1-9: 183/175.3 (0.65)
* favourite margin: 0-0.15: 444/384.5 (3.57); 0.15-0.35: 368/364.2 (0.23); 0.35-0.6: 231/216.1 (1.15); 0.6-1.1: 44/47.6 (-0.56)
* Days with more draws than V52 expected: 24 of 36.
* Day-to-day clustering: chi-square 39.5 on 36 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 951/905.6 (z 1.75)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1872; gain vs V52: +0.00061 (-0.00021 to +0.00146), 19 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 238 | +0.109 | +0.0050 | 0.2837 | no |
| back_four_away | 711 | -0.010 | +0.0324 | 0.8685 | no |
| unsettled_formation | 544 | +0.027 | +0.0387 | 0.6998 | no |
| back_four_home | 713 | +0.058 | +0.0390 | 0.3753 | no |
| both_settled_formations | 407 | +0.130 | +0.0195 | 0.1453 | no |
| back_three_away | 240 | +0.313 | +0.0247 | 0.0064 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): pi, ls. Draws: 1087 observed; the plain market expected 1032.6, V52 1012.4. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (951 v 923.3, z 1.06) while V52 is not (951 v 905.6, z 1.75): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

