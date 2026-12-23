# V52.1 research: every new component tested separately

Generated 2026-12-23T00:56:26.381608+00:00. 3362 test games on 26 walk-forward days (2026-11-27 to 2026-12-22); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3362 | 3.05791 |
| market_base | 3362 | 2.94328 |
| v51 | 3362 | 2.94384 |
| v52 | 3362 | 2.94209 |

* V52 over the market base: +0.00033 (-0.00118 to +0.00173), 26 days
* V52 over V51: +0.00171 (+0.00091 to +0.00261), 26 days
* V51 over the market base: -0.00138 (-0.00336 to +0.00035), 26 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00091 to +0.00261), 26 days | +0.00033 (-0.00118 to +0.00173), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00091 to +0.00261), 26 days | +0.00033 (-0.00118 to +0.00173), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 41 | +0.00007 (+0.00000 to +0.00021), 26 days | +0.00026 (+0.00000 to +0.00076), 7 days | +0.00178 (+0.00096 to +0.00267), 26 days | +0.00040 (-0.00111 to +0.00178), 26 days | -0.00006 (-0.00018 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00091 to +0.00261), 26 days | +0.00033 (-0.00118 to +0.00173), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00078 (-0.00201 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00092 (-0.00064 to +0.00225), 26 days | -0.00046 (-0.00227 to +0.00123), 26 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.035 (-0.011 to +0.103), 26 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00091 to +0.00261), 26 days | +0.00033 (-0.00118 to +0.00173), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00171 (+0.00091 to +0.00261), 26 days | +0.00033 (-0.00118 to +0.00173), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 828 | -0.00019 (-0.00089 to +0.00042), 26 days | -0.00067 (-0.00305 to +0.00160), 7 days | +0.00152 (+0.00057 to +0.00254), 26 days | +0.00014 (-0.00175 to +0.00181), 26 days | -0.00040 (-0.00227 to +0.00117), 24 days | -0.046 (-0.121 to +0.010), 26 days | p=0.91016 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00015 (-0.00028 to -0.00005), 26 days; last-day parameters null
* oa: -0.00024 (-0.00053 to -0.00001), 26 days; last-day parameters {"w": 0.005712087402128342}
* ss: -0.00007 (-0.00055 to +0.00034), 26 days; last-day parameters {"w": 0.02672764166305414}
* cp: -0.00010 (-0.00028 to +0.00003), 26 days; last-day parameters {"w": 0.018327431097079783}
* lhc: -0.00133 (-0.00333 to +0.00069), 26 days; last-day parameters {"d0": 0.10775, "d1": -0.11799, "d2": -0.08427, "z0": -0.02459, "z1": 0.08979, "z2": 0.06967, "t0": 0.03517, "t1": -0.02561, "t2": 0.0545}
* pi: +0.00006 (-0.00007 to +0.00025), 26 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00003 to +0.00001), 26 days; last-day parameters null
* stack: -0.00104 (-0.00282 to +0.00042), 26 days; last-day parameters {"c_venue": 0.042257236411098915, "c_similar": 0.014236542624200361}

Failed activation conditions:

* hb: range_above_zero, holm, final_days_positive, enough_active_games
* oa: range_above_zero, holm, final_days_positive, enough_active_games
* ss: range_above_zero, holm, enough_active_games
* cp: range_above_zero, holm, final_days_positive, enough_active_games
* lhc: range_above_zero, holm, final_days_positive, enough_active_games
* pi: range_above_zero, holm, final_days_positive, enough_active_games
* ls: range_above_zero, holm, final_days_positive, enough_active_games
* stack: range_above_zero, holm, final_days_positive

## 3. Standalone models (no market) on the games they cover

| Model | Games | Log loss | Market base, same games | V52, same games |
| --- | --- | --- | --- | --- |
| hb | 2333 | 2.99571 | 2.94325 | 2.94284 |
| oa | 2333 | 3.00009 | 2.94325 | 2.94284 |
| ss | 2333 | 3.01251 | 2.94325 | 2.94284 |
| cp | 2333 | 2.99522 | 2.94325 | 2.94284 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 885/840.6 (1.78) | 885/826.8 (2.35) | 885/835.1 (2.0) | 885/827.6 (2.31) |
| all | 0-0 | 237/229.4 (0.53) | 237/230.5 (0.45) | 237/234.3 (0.19) | 237/233.0 (0.27) |
| development | draw | 637/595.5 (1.98) | 637/585.0 (2.49) | 637/582.1 (2.63) | 637/579.9 (2.74) |
| development | 0-0 | 174/159.0 (1.24) | 174/160.3 (1.13) | 174/160.4 (1.12) | 174/160.5 (1.11) |
| final | draw | 248/245.1 (0.21) | 248/241.7 (0.47) | 248/252.9 (-0.36) | 248/247.8 (0.02) |
| final | 0-0 | 63/70.4 (-0.92) | 63/70.2 (-0.9) | 63/73.9 (-1.32) | 63/72.5 (-1.17) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.3 (0.1) | 64/62.7 (0.18) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.2 (-0.05) | 15/15.1 (-0.04) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 122/104.2 (2.1); 2.3-2.7: 310/281.7 (1.97); 2.7-3.1: 294/290.5 (0.24); 3.1-9: 159/151.2 (0.71)
* favourite margin: 0-0.15: 366/320.5 (2.99); 0.15-0.35: 310/297.4 (0.85); 0.35-0.6: 174/170.8 (0.27); 0.6-1.1: 35/38.9 (-0.68)
* Days with more draws than V52 expected: 15 of 26.
* Day-to-day clustering: chi-square 27.09 on 26 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 748/720.4 (z 1.19)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1115; gain vs V52: +0.00067 (-0.00008 to +0.00151), 9 days; status: not better than V52.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 191 | +0.219 | -0.0218 | 0.0592 | no |
| back_four_away | 555 | +0.014 | +0.0317 | 0.8505 | no |
| unsettled_formation | 437 | +0.044 | +0.0460 | 0.5892 | no |
| back_four_home | 559 | +0.064 | +0.0373 | 0.3981 | no |
| both_settled_formations | 313 | +0.187 | -0.0109 | 0.0694 | no |
| back_three_away | 195 | +0.359 | -0.0047 | 0.0055 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, cp, pi, ls. Draws: 885 observed; the plain market expected 840.6, V52 827.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (748 v 730.8, z 0.74) while V52 is not (748 v 720.4, z 1.19): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

