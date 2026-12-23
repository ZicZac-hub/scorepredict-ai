# V52.1 research: every new component tested separately

Generated 2026-12-23T09:14:12.415733+00:00. 3361 test games on 26 walk-forward days (2026-11-27 to 2026-12-22); every parameter fitted on earlier days only. Gains are in nats of log loss per game (positive = better than the reference), daily means with 95% day-bootstrap ranges.

## 1. Baselines on the same games

| Model | Games | Log loss |
| --- | --- | --- |
| market | 3361 | 3.05781 |
| market_base | 3361 | 2.94315 |
| v51 | 3361 | 2.94379 |
| v52 | 3361 | 2.94205 |

* V52 over the market base: +0.00015 (-0.00150 to +0.00165), 26 days
* V52 over V51: +0.00177 (+0.00097 to +0.00269), 26 days
* V51 over the market base: -0.00162 (-0.00379 to +0.00028), 26 days

## 2. Each challenger added to V52

| Challenger | Active test games | Gain vs V52 | Final 7 days | vs V51 | vs market base | Big games vs V52 | Five-double pts/day vs V52 | Holm | Activate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hierarchical Bayesian attack/defence (hb) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00097 to +0.00269), 26 days | +0.00015 (-0.00150 to +0.00165), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Opponent-adjusted venue-split strength (oa) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00097 to +0.00269), 26 days | +0.00015 (-0.00150 to +0.00165), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Dynamic state-space strength (Kalman) (ss) | 41 | +0.00007 (+0.00000 to +0.00021), 26 days | +0.00027 (+0.00000 to +0.00080), 7 days | +0.00185 (+0.00102 to +0.00276), 26 days | +0.00022 (-0.00139 to +0.00169), 26 days | -0.00007 (-0.00022 to +0.00000), 24 days | +0.005 (+0.000 to +0.016), 26 days | p=0.5 fail | no |
| Change-point aware strength (cp) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00097 to +0.00269), 26 days | +0.00015 (-0.00150 to +0.00165), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Conditional low/high-goal calibration (lhc) | 281 | -0.00078 (-0.00201 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00099 (-0.00059 to +0.00233), 26 days | -0.00064 (-0.00252 to +0.00113), 26 days | -0.00159 (-0.00412 to +0.00000), 24 days | +0.035 (-0.011 to +0.103), 26 days | p=1.0 fail | no |
| Player impact (attack, defence, goalkeeper) (pi) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00097 to +0.00269), 26 days | +0.00015 (-0.00150 to +0.00165), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Line-up scenario mixture (ls) | 0 | +0.00000 (+0.00000 to +0.00000), 26 days | +0.00000 (+0.00000 to +0.00000), 7 days | +0.00177 (+0.00097 to +0.00269), 26 days | +0.00015 (-0.00150 to +0.00165), 26 days | +0.00000 (+0.00000 to +0.00000), 24 days | +0.000 (+0.000 to +0.000), 26 days | p=1.0 fail | no |
| Chronological ML stacking of every grid (stack) | 828 | -0.00016 (-0.00084 to +0.00044), 26 days | -0.00059 (-0.00294 to +0.00169), 7 days | +0.00161 (+0.00071 to +0.00261), 26 days | -0.00002 (-0.00205 to +0.00180), 26 days | -0.00042 (-0.00228 to +0.00114), 24 days | -0.019 (-0.062 to +0.016), 26 days | p=0.91016 fail | no |

Diagnostic (never used for activation): the same component fitted on every earlier day without the inner unseen-days switch:

* hb: -0.00013 (-0.00023 to -0.00004), 26 days; last-day parameters null
* oa: -0.00023 (-0.00049 to -0.00002), 26 days; last-day parameters {"w": 0.006030294945765425}
* ss: -0.00006 (-0.00052 to +0.00034), 26 days; last-day parameters {"w": 0.026913976810931627}
* cp: -0.00008 (-0.00025 to +0.00004), 26 days; last-day parameters {"w": 0.01888101167255961}
* lhc: -0.00124 (-0.00325 to +0.00077), 26 days; last-day parameters {"d0": 0.11257, "d1": -0.11566, "d2": -0.08393, "z0": -0.02362, "z1": 0.08897, "z2": 0.06953, "t0": 0.03681, "t1": -0.02751, "t2": 0.05694}
* pi: +0.00006 (-0.00007 to +0.00025), 26 days; last-day parameters {"alpha": 0.25, "beta": 0.25}
* ls: -0.00001 (-0.00003 to +0.00001), 26 days; last-day parameters null
* stack: -0.00101 (-0.00278 to +0.00042), 26 days; last-day parameters {"c_venue": 0.04303006800118896, "c_similar": 0.013090217060503955}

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
| hb | 2332 | 2.99577 | 2.94306 | 2.94278 |
| oa | 2332 | 3.00008 | 2.94306 | 2.94278 |
| ss | 2332 | 3.01245 | 2.94306 | 2.94278 |
| cp | 2332 | 2.99515 | 2.94306 | 2.94278 |

## 4. Why draws and 0-0 come in more often than predicted

| Segment | Outcome | Market (plain) obs/exp (z) | Market base | V51 | V52 |
| --- | --- | --- | --- | --- | --- |
| all | draw | 885/840.4 (1.79) | 885/826.6 (2.36) | 885/828.2 (2.29) | 885/823.2 (2.5) |
| all | 0-0 | 237/229.3 (0.53) | 237/230.4 (0.45) | 237/232.4 (0.32) | 237/231.8 (0.36) |
| development | draw | 637/595.3 (1.99) | 637/584.8 (2.5) | 637/582.0 (2.64) | 637/579.7 (2.75) |
| development | 0-0 | 174/158.9 (1.25) | 174/160.2 (1.13) | 174/160.3 (1.12) | 174/160.5 (1.11) |
| final | draw | 248/245.1 (0.21) | 248/241.7 (0.47) | 248/246.3 (0.13) | 248/243.5 (0.34) |
| final | 0-0 | 63/70.4 (-0.92) | 63/70.2 (-0.9) | 63/72.0 (-1.11) | 63/71.3 (-1.03) |
| big_games | draw | 64/63.7 (0.05) | 64/62.7 (0.19) | 64/62.8 (0.17) | 64/62.4 (0.23) |
| big_games | 0-0 | 15/14.6 (0.12) | 15/14.9 (0.03) | 15/15.1 (-0.02) | 15/15.1 (-0.02) |

Draws by V52's expected total goals and by how lopsided the match is (observed/expected, z):

* expected goals: 0-2.3: 122/104.4 (2.08); 2.3-2.7: 310/280.0 (2.1); 2.7-3.1: 294/288.6 (0.36); 3.1-9: 159/150.2 (0.81)
* favourite margin: 0-0.15: 363/316.9 (3.05); 0.15-0.35: 313/296.4 (1.12); 0.35-0.6: 174/171.2 (0.24); 0.6-1.1: 35/38.7 (-0.64)
* Days with more draws than V52 expected: 17 of 26.
* Day-to-day clustering: chi-square 27.77 on 26 days (no clear clustering by day).
* Without the day with the largest excess (2026-12-06): V52 748/716.1 (z 1.38)

## 5. Registered prospective hypothesis: draw-preserving market

Registered 2026-12-13; counted only on games from 2026-12-14. Games so far: 1115; gain vs V52: +0.00098 (+0.00033 to +0.00175), 9 days; status: meets range condition.

## 6. Tactical evidence (formations) against V52's residuals

| Group | Games | Goals above V52's expectation | Draws above V52's chance | p | Holm |
| --- | --- | --- | --- | --- | --- |
| back_three_home | 191 | +0.219 | -0.0197 | 0.059 | no |
| back_four_away | 555 | +0.014 | +0.0336 | 0.8452 | no |
| unsettled_formation | 437 | +0.044 | +0.0480 | 0.5876 | no |
| back_four_home | 559 | +0.065 | +0.0391 | 0.3947 | no |
| both_settled_formations | 313 | +0.188 | -0.0092 | 0.0684 | no |
| back_three_away | 195 | +0.359 | -0.0028 | 0.0055 | significant |

## 7. Reading

Challengers that meet every activation condition: none. Of the challengers that were switched on for some test days, ss improved on V52 on average (range not above zero). Never switched on (no gain on the inner earlier days, or too few games): hb, oa, cp, pi, ls. Draws: 885 observed; the plain market expected 840.4, V52 823.2. The bookmaker prices themselves fall short, and V51's smoothing and evidence pooling lower the draw share further. Without 2026-12-06 (the day with the most extra draws), the plain market is close (748 v 730.8, z 0.74) while V52 is not (748 v 716.1, z 1.38): the market's own shortfall comes mostly from one clustered weekend, the pipeline's is steadier. A draw-preserving correction is registered and counted only on games after 13 Dec.

