# V52.1 research: every new component tested separately

Generated 2026-12-27T19:25:21.479000+00:00. 3778 test games on 31 walk-forward days (2026-11-27 to 2026-12-27); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3778 | 3.05126 |
| market_base | 3778 | 2.93467 |
| v51 | 3778 | 2.93536 |
| v52 | 3778 | 2.93353 |

* V52 over the market base: +0.00044 (-0.00104 to +0.00182), 31 days
* V52 over V51: +0.00158 (+0.00075 to +0.00249), 31 days
* V51 over the market base: -0.00113 (-0.00315 to +0.00061), 31 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 48 | -0.00002 (-0.00007 to +0.00000), 31 days | -0.00010 (-0.00030 to +0.00000), 7 days | +0.00156 (+0.00073 to +0.00247), 31 days | +0.00042 (-0.00106 to +0.00180), 31 days | +0.00000 (+0.00000 to +0.00000), 26 days | +0.000 (+0.000 to +0.000), 31 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 31 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00158 (+0.00075 to +0.00249), 31 days | +0.00044 (-0.00104 to +0.00182), 31 days | +0.00000 (+0.00000 to +0.00000), 26 days | +0.000 (+0.000 to +0.000), 31 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 403 | +0.00002 (-0.00017 to +0.00020), 31 days | +0.00008 (-0.00075 to +0.00090), 7 days | +0.00160 (+0.00078 to +0.00249), 31 days | +0.00046 (-0.00106 to +0.00191), 31 days | -0.00023 (-0.00068 to +0.00004), 26 days | -0.005 (-0.028 to +0.016), 31 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 101 | +0.00002 (-0.00013 to +0.00019), 31 days | +0.00009 (-0.00056 to +0.00083), 7 days | +0.00160 (+0.00081 to +0.00251), 31 days | +0.00046 (-0.00102 to +0.00185), 31 days | +0.00000 (+0.00000 to +0.00000), 26 days | +0.011 (+0.000 to +0.033), 31 days | p=0.75 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00066 (-0.00163 to +0.00000), 31 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00092 (-0.00043 to +0.00218), 31 days | -0.00021 (-0.00192 to +0.00139), 31 days | -0.00147 (-0.00391 to +0.00000), 26 days | +0.029 (-0.009 to +0.087), 31 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 31 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00158 (+0.00075 to +0.00249), 31 days | +0.00044 (-0.00104 to +0.00182), 31 days | +0.00000 (+0.00000 to +0.00000), 26 days | +0.000 (+0.000 to +0.000), 31 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 31 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00158 (+0.00075 to +0.00249), 31 days | +0.00044 (-0.00104 to +0.00182), 31 days | +0.00000 (+0.00000 to +0.00000), 26 days | +0.000 (+0.000 to +0.000), 31 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 1192 | -0.00013 (-0.00078 to +0.00051), 31 days | -0.00017 (-0.00156 to +0.00176), 7 days | +0.00145 (+0.00053 to +0.00243), 31 days | +0.00032 (-0.00144 to +0.00202), 31 days | -0.00074 (-0.00259 to +0.00070), 26 days | -0.001 (-0.027 to +0.023), 31 days | p=0.86658 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00012 (-0.00021 to -0.00003), 31 days; last-day parameters {"w": 0.01158798875765341}
* oa: -0.00020 (-0.00042 to -0.00002), 31 days; last-day parameters {"w": 0.011044662581213185}
* ss: -0.00002 (-0.00042 to +0.00038), 31 days; last-day parameters {"w": 0.04277512331737225}
* cp: -0.00003 (-0.00022 to +0.00017), 31 days; last-day parameters {"w": 0.03327407134657184}
* lhc: -0.00120 (-0.00310 to +0.00080), 31 days; last-day parameters {"d0": 0.10807, "d1": -0.08759, "d2": -0.10527, "z0": -0.03782, "z1": 0.06719, "z2": 0.06821, "t0": 0.01798, "t1": 0.00612, "t2": 0.08181}
* pi: +0.00010 (-0.00010 to +0.00033), 31 days; last-day parameters {"alpha": 0.25, "beta": 0.0}
* ls: -0.00001 (-0.00002 to +0.00001), 31 days; last-day parameters null
* stack: -0.00083 (-0.00227 to +0.00049), 31 days; last-day parameters {"ss": 0.018278879199484493, "c_venue": 0.023556035522718937, "c_similar": 0.015414043992098562}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm
* cp: range_above_zero, holm, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2745 | 2.98378 | 2.9316 | 2.93113 |
| oa | 2745 | 2.98778 | 2.9316 | 2.93113 |
| ss | 2745 | 2.99852 | 2.9316 | 2.93113 |
| cp | 2745 | 2.98159 | 2.9316 | 2.93113 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 993/945.8 (1.78) | 993/930.5 (2.37) | 993/938.9 (2.05) | 993/931.0 (2.36) |
| all | 0-0 | 271/261.0 (0.65) | 271/262.4 (0.56) | 271/266.4 (0.3) | 271/265.2 (0.37) |
| development | draw | 807/766.3 (1.71) | 807/753.4 (2.26) | 807/761.8 (1.9) | 807/754.7 (2.21) |
| development | 0-0 | 211/205.7 (0.39) | 211/207.0 (0.29) | 211/210.6 (0.03) | 211/209.6 (0.1) |
| final | draw | 186/179.5 (0.56) | 186/177.1 (0.78) | 186/177.2 (0.77) | 186/176.3 (0.85) |
| final | 0-0 | 60/55.3 (0.66) | 60/55.3 (0.66) | 60/55.7 (0.6) | 60/55.6 (0.62) |
| big_games | draw | 66/65.4 (0.08) | 66/64.4 (0.22) | 66/65.1 (0.13) | 66/64.5 (0.22) |
| big_games | 0-0 | 16/15.0 (0.27) | 16/15.3 (0.18) | 16/15.7 (0.09) | 16/15.6 (0.1) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 151/131.5 (2.05); 2.3-2.7: 331/307.6 (1.56); 2.7-3.1: 336/325.0 (0.7); 3.1-9: 175/166.9 (0.71)
* favourite margin: 0-0.15: 407/356.5 (3.15); 0.15-0.35: 346/337.9 (0.51); 0.35-0.6: 199/191.6 (0.61); 0.6-1.1: 41/45.0 (-0.64)
* Days with more draws than V52 expected: 19 of 31.
* Day-to-day clustering: chi-square 33.84 on 31 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 857/824.2 (z 1.32)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1533; gain vs V52: +0.00076 (-0.00031 to +0.00186), 14 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 214 | +0.170 | -0.0044 | 0.1172 | no |
| back_four_away | 629 | -0.017 | +0.0376 | 0.8021 | no |
| unsettled_formation | 491 | +0.033 | +0.0387 | 0.662 | no |
| back_four_home | 630 | +0.050 | +0.0378 | 0.4816 | no |
| both_settled_formations | 353 | +0.146 | +0.0108 | 0.1291 | no |
| back_three_away | 215 | +0.365 | -0.0036 | 0.0029 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss, cp improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): oa, pi, ls. Draws: 993 observed; the plain market expected 945.8, V52 931.0. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (857 v 836.5, z 0.82) while V52 is not (857 v 824.2, z 1.32): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

