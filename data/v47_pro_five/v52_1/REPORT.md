# V52.1 research: every new component tested separately

Generated 2026-12-22T20:42:55.316902+00:00. 3362 test games on 26 walk-forward days (2026-11-27 to 2026-12-22); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3362 | 3.05791 |
| market_base | 3362 | 2.94328 |
| v51 | 3362 | 2.94386 |
| v52 | 3362 | 2.9421 |

* V52 over the market base: +0.00027 (-0.00123 to +0.00171), 26 days
* V52 over V51: +0.00177 (+0.00094 to +0.00266), 26 days
* V51 over the market base: -0.00150 (-0.00350 to +0.00032), 26 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00094 to +0.00266), 26 days | +0.00027 (-0.00123 to +0.00171), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00094 to +0.00266), 26 days | +0.00027 (-0.00123 to +0.00171), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 41 | +0.00007 (+0.00000 to +0.00022), 26 days | +0.00028 (+0.00000 to +0.00084), 7 days | +0.00184 (+0.00098 to +0.00277), 26 days | +0.00035 (-0.00113 to +0.00175), 26 days | -0.00007 (-0.00021 to +0.00000), 24 days | +0.005 (+0.000 to +0.016), 26 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00094 to +0.00266), 26 days | +0.00027 (-0.00123 to +0.00171), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00078 (-0.00201 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00098 (-0.00061 to +0.00230), 26 days | -0.00051 (-0.00234 to +0.00120), 26 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.035 (-0.011 to +0.103), 26 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00094 to +0.00266), 26 days | +0.00027 (-0.00123 to +0.00171), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00094 to +0.00266), 26 days | +0.00027 (-0.00123 to +0.00171), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 828 | -0.00018 (-0.00090 to +0.00044), 26 days | -0.00065 (-0.00318 to +0.00168), 7 days | +0.00158 (+0.00057 to +0.00263), 26 days | +0.00009 (-0.00178 to +0.00181), 26 days | -0.00047 (-0.00243 to +0.00115), 24 days | +0.012 (-0.042 to +0.080), 26 days | p=0.91016 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00016 (-0.00029 to -0.00005), 26 days; last-day parameters null
* oa: -0.00024 (-0.00053 to -0.00001), 26 days; last-day parameters {"w": 0.00499929947767036}
* ss: -0.00007 (-0.00056 to +0.00036), 26 days; last-day parameters {"w": 0.02653415348199279}
* cp: -0.00011 (-0.00029 to +0.00004), 26 days; last-day parameters {"w": 0.01839550417324748}
* lhc: -0.00134 (-0.00333 to +0.00068), 26 days; last-day parameters {"d0": 0.10781, "d1": -0.11767, "d2": -0.08459, "z0": -0.02462, "z1": 0.08958, "z2": 0.07005, "t0": 0.035, "t1": -0.02534, "t2": 0.05526}
* pi: +0.00006 (-0.00007 to +0.00026), 26 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00003 to +0.00001), 26 days; last-day parameters null
* stack: -0.00103 (-0.00283 to +0.00043), 26 days; last-day parameters {"c_venue": 0.041533905485714936, "c_similar": 0.015260643869787502}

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
| hb | 2333 | 2.99574 | 2.94325 | 2.94285 |
| oa | 2333 | 3.00008 | 2.94325 | 2.94285 |
| ss | 2333 | 3.01244 | 2.94325 | 2.94285 |
| cp | 2333 | 2.99514 | 2.94325 | 2.94285 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 885/840.6 (1.78) | 885/826.8 (2.35) | 885/835.0 (2.01) | 885/827.6 (2.31) |
| all | 0-0 | 237/229.4 (0.53) | 237/230.5 (0.45) | 237/234.2 (0.19) | 237/233.0 (0.27) |
| development | draw | 637/595.5 (1.98) | 637/585.0 (2.49) | 637/582.2 (2.63) | 637/579.9 (2.74) |
| development | 0-0 | 174/159.0 (1.24) | 174/160.3 (1.13) | 174/160.4 (1.12) | 174/160.5 (1.11) |
| final | draw | 248/245.1 (0.21) | 248/241.7 (0.47) | 248/252.8 (-0.35) | 248/247.7 (0.02) |
| final | 0-0 | 63/70.4 (-0.92) | 63/70.2 (-0.9) | 63/73.8 (-1.32) | 63/72.5 (-1.17) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/63.3 (0.1) | 64/62.7 (0.18) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.2 (-0.05) | 15/15.1 (-0.04) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 122/104.2 (2.1); 2.3-2.7: 309/281.4 (1.93); 2.7-3.1: 295/290.9 (0.27); 3.1-9: 159/151.0 (0.73)
* favourite margin: 0-0.15: 366/319.6 (3.06); 0.15-0.35: 310/298.3 (0.79); 0.35-0.6: 174/170.8 (0.28); 0.6-1.1: 35/38.9 (-0.68)
* Days with more draws than V52 expected: 15 of 26.
* Day-to-day clustering: chi-square 27.1 on 26 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 748/720.3 (z 1.19)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1115; gain vs V52: +0.00097 (+0.00012 to +0.00196), 9 days; status: meets range condition.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 191 | +0.219 | -0.0217 | 0.0592 | no |
| back_four_away | 555 | +0.014 | +0.0318 | 0.8526 | no |
| unsettled_formation | 437 | +0.044 | +0.0461 | 0.5897 | no |
| back_four_home | 559 | +0.064 | +0.0373 | 0.3984 | no |
| both_settled_formations | 313 | +0.187 | -0.0109 | 0.0694 | no |
| back_three_away | 195 | +0.360 | -0.0047 | 0.0054 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, cp, pi, ls. Draws: 885 observed; the plain market expected 840.6, V52 827.6. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (748 v 730.8, z 0.74) while V52 is not (748 v 720.3, z 1.19): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

