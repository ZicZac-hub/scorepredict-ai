# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4613 (2026-11-19 to 2026-12-31). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4613 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 318.63 | 334 | 1.048 | 0.9 |
| 0-1 | 350.39 | 353 | 1.007 | 0.15 |
| 0-2 | 232.59 | 208 | 0.894 | -1.67 |
| 0-3 | 111.08 | 118 | 1.062 | 0.67 |
| 0-4 | 44.58 | 44 | 0.987 | -0.09 |
| 1-0 | 424.51 | 451 | 1.062 | 1.36 |
| 1-1 | 528.53 | 541 | 1.024 | 0.58 |
| 1-2 | 315.11 | 280 | 0.889 | -2.06 |
| 1-3 | 140.8 | 134 | 0.952 | -0.59 |
| 1-4 | 52.56 | 49 | 0.932 | -0.5 |
| 2-0 | 331.69 | 301 | 0.907 | -1.76 |
| 2-1 | 376.64 | 378 | 1.004 | 0.07 |
| 2-2 | 230.08 | 257 | 1.117 | 1.82 |
| 2-3 | 96.91 | 98 | 1.011 | 0.11 |
| 2-4 | 34.14 | 33 | 0.967 | -0.2 |
| 3-0 | 184.53 | 187 | 1.013 | 0.19 |
| 3-1 | 197.61 | 177 | 0.896 | -1.51 |
| 3-2 | 114.9 | 145 | 1.262 | 2.85 |
| 3-3 | 48.74 | 58 | 1.19 | 1.33 |
| 3-4 | 16.71 | 14 | 0.838 | -0.67 |
| 4-0 | 84.31 | 89 | 1.056 | 0.52 |
| 4-1 | 85.31 | 80 | 0.938 | -0.58 |
| 4-2 | 47.0 | 51 | 1.085 | 0.59 |
| 4-3 | 19.39 | 13 | 0.671 | -1.45 |
| 4-4 | 7.63 | 7 | 0.918 | -0.23 |
| other | 218.63 | 213 | 0.974 | -0.4 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 318.63 | 334 | 0.89 |
| 1 | 774.9 | 804 | 1.15 |
| 2 | 1092.81 | 1050 | -1.48 |
| 3 | 987.37 | 963 | -0.87 |
| 4 | 697.38 | 701 | 0.15 |
| 5 | 400.36 | 423 | 1.18 |
| 6+ | 341.55 | 338 | -0.2 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 847.16 | 875 | 1.06 |
| draw 2-2+ | 286.87 | 322 | 2.14 |
| home by 1 | 937.07 | 989 | 1.9 |
| home by 2 | 582.39 | 531 | -2.28 |
| home by 3 | 288.82 | 279 | -0.6 |
| home by 4+ | 199.36 | 194 | -0.39 |
| away by 1 | 780.55 | 748 | -1.28 |
| away by 2 | 411.99 | 381 | -1.6 |
| away by 3 | 176.0 | 180 | 0.31 |
| away by 4+ | 102.8 | 114 | 1.12 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 574 | 0.2732 | 0.2108 | -3.36 |
| 0.3–0.4 | 2675 | 0.3495 | 0.3406 | -0.97 |
| 0.4–0.5 | 917 | 0.439 | 0.4209 | -1.1 |
| 0.5–1.0 | 447 | 0.5973 | 0.5839 | -0.59 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1254 expected, 0.1257 observed
* top 3: 0.33 expected, 0.3321 observed
* top 5: 0.4936 expected, 0.4927 observed
* top 7: 0.6222 expected, 0.6165 observed
* top 10: 0.7606 expected, 0.7661 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3448 | 3.02437 | 0.20099 | 0.4869 / 0.5015 | 0.06745 / 0.07008 | 272706 |
| v47_calibrated | 3448 | 3.02437 | 0.20099 | 0.4869 / 0.5015 | 0.06745 / 0.07008 | 272706 |
| v49_smoothed_v51_base | 3448 | 2.94271 | 0.20103 | 0.4838 / 0.493 | 0.06707 / 0.06657 | 272706 |
| dixon_coles | 3448 | 2.94067 | 0.2011 | 0.4832 / 0.485 | 0.06636 / 0.06332 | 272706 |
| bivariate_poisson | 3448 | 2.94306 | 0.20088 | 0.482 / 0.4926 | 0.06482 / 0.06467 | 272706 |
| neg_binomial_dc | 3448 | 2.94096 | 0.20109 | 0.4811 / 0.4843 | 0.06666 / 0.0636 | 272706 |
| cell_recalibration | 3448 | 2.94475 | 0.20108 | 0.482 / 0.498 | 0.06402 / 0.068 | 272706 |
| cell_recalibration_by_total_ml | 3448 | 2.94638 | 0.20117 | 0.4843 / 0.4975 | 0.06348 / 0.06934 | 272706 |
| league_total_hierarchical | 3448 | 2.95143 | 0.20108 | 0.4849 / 0.5031 | 0.06482 / 0.06935 | 272706 |
| subset_v51_base | 2479 | 2.94919 | 0.20241 | 0.482 / 0.4908 | 0.06323 / 0.06508 | 159991 |
| v51_pooled_bugfix | 2479 | 2.94914 | 0.20233 | 0.4837 / 0.491 | 0.06328 / 0.06486 | 159991 |
| history_poisson_only | 2408 | 2.99597 | 0.21058 | 0.456 / 0.495 | 0.05639 / 0.06551 | 155872 |
| elo_only | 2408 | 2.99943 | 0.21401 | 0.4589 / 0.4816 | 0.05487 / 0.06273 | 155872 |
| venue_only | 2406 | 3.02726 | 0.21253 | 0.468 / 0.5077 | 0.0537 / 0.07028 | 155550 |
| form_only | 2408 | 3.06572 | 0.21833 | 0.4448 / 0.506 | 0.04995 / 0.06974 | 155872 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0707 (-0.1094 to -0.0362), 28 days; Bet 1 +0.16 (+0.00 to +0.32), 28 days
* v47_calibrated: log loss -0.0707 (-0.1094 to -0.0362), 28 days; Bet 1 +0.16 (+0.00 to +0.32), 28 days
* dixon_coles: log loss +0.0014 (-0.0011 to +0.0039), 28 days; Bet 1 -0.01 (-0.13 to +0.11), 28 days
* bivariate_poisson: log loss -0.0017 (-0.0057 to +0.0022), 28 days; Bet 1 -0.20 (-0.36 to -0.05), 28 days
* neg_binomial_dc: log loss +0.0012 (-0.0015 to +0.0038), 28 days; Bet 1 -0.02 (-0.21 to +0.16), 28 days
* cell_recalibration: log loss -0.0008 (-0.0049 to +0.0029), 28 days; Bet 1 +0.05 (-0.22 to +0.34), 28 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0071 to -0.0009), 28 days; Bet 1 -0.16 (-0.46 to +0.13), 28 days
* league_total_hierarchical: log loss -0.0100 (-0.0184 to -0.0021), 28 days; Bet 1 -0.02 (-0.34 to +0.31), 28 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0043 to +0.0014), 28 days; Bet 1 +0.13 (-0.05 to +0.33), 28 days
* history_poisson_only (games with V51 evidence only): log loss -0.0608 (-0.0907 to -0.0319), 28 days; Bet 1 +0.77 (-0.26 to +1.94), 16 days
* elo_only (games with V51 evidence only): log loss -0.0638 (-0.0957 to -0.0336), 28 days; Bet 1 +0.56 (-0.43 to +1.69), 16 days
* venue_only (games with V51 evidence only): log loss -0.0898 (-0.1244 to -0.0580), 28 days; Bet 1 +0.33 (-0.66 to +1.36), 15 days
* form_only (games with V51 evidence only): log loss -0.1427 (-0.1844 to -0.1032), 28 days; Bet 1 -0.61 (-1.67 to +0.67), 16 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 630 | 2.97945 | 0.19818 | 0.5222 / 0.518 | 0.06754 / 0.07408 | 33682 |
| v47_calibrated | 630 | 2.97945 | 0.19818 | 0.5222 / 0.518 | 0.06754 / 0.07408 | 33682 |
| v49_smoothed_v51_base | 630 | 2.85636 | 0.19827 | 0.5302 / 0.5106 | 0.06938 / 0.07102 | 33682 |
| dixon_coles | 630 | 2.85217 | 0.1984 | 0.5302 / 0.5037 | 0.07016 / 0.06814 | 33682 |
| bivariate_poisson | 630 | 2.85688 | 0.19829 | 0.5254 / 0.51 | 0.06552 / 0.06983 | 33682 |
| neg_binomial_dc | 630 | 2.85241 | 0.1984 | 0.5286 / 0.5038 | 0.07051 / 0.06848 | 33682 |
| cell_recalibration | 630 | 2.85978 | 0.19848 | 0.5206 / 0.5117 | 0.06561 / 0.07261 | 33682 |
| cell_recalibration_by_total_ml | 630 | 2.86256 | 0.19852 | 0.5111 / 0.5117 | 0.06253 / 0.07346 | 33682 |
| league_total_hierarchical | 630 | 2.86917 | 0.19851 | 0.5206 / 0.5136 | 0.06772 / 0.07242 | 33682 |
| subset_v51_base | 622 | 2.85319 | 0.19778 | 0.5322 / 0.5104 | 0.06952 / 0.07101 | 33615 |
| v51_pooled_bugfix | 622 | 2.85491 | 0.19802 | 0.5241 / 0.5079 | 0.06777 / 0.07006 | 33615 |
| history_poisson_only | 620 | 2.89712 | 0.20674 | 0.4935 / 0.5042 | 0.06653 / 0.06915 | 33446 |
| elo_only | 620 | 2.91018 | 0.2139 | 0.4952 / 0.5032 | 0.06339 / 0.06911 | 33446 |
| venue_only | 620 | 2.92748 | 0.20733 | 0.4806 / 0.5169 | 0.06739 / 0.07416 | 33446 |
| form_only | 620 | 2.95491 | 0.21035 | 0.471 / 0.5121 | 0.05735 / 0.07406 | 33446 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1128 (-0.1993 to -0.0330), 7 days; Bet 1 -0.08 (-0.24 to +0.07), 7 days
* v47_calibrated: log loss -0.1128 (-0.1993 to -0.0330), 7 days; Bet 1 -0.08 (-0.24 to +0.07), 7 days
* dixon_coles: log loss +0.0026 (-0.0026 to +0.0076), 7 days; Bet 1 +0.10 (-0.04 to +0.24), 7 days
* bivariate_poisson: log loss +0.0008 (-0.0041 to +0.0056), 7 days; Bet 1 -0.40 (-0.73 to -0.06), 7 days
* neg_binomial_dc: log loss +0.0022 (-0.0035 to +0.0073), 7 days; Bet 1 +0.16 (-0.03 to +0.35), 7 days
* cell_recalibration: log loss -0.0023 (-0.0083 to +0.0040), 7 days; Bet 1 -0.39 (-0.99 to +0.17), 7 days
* cell_recalibration_by_total_ml: log loss -0.0058 (-0.0105 to +0.0015), 7 days; Bet 1 -0.85 (-1.52 to -0.17), 7 days
* league_total_hierarchical: log loss -0.0168 (-0.0281 to -0.0085), 7 days; Bet 1 -0.33 (-1.02 to +0.33), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0008 (-0.0039 to +0.0025), 7 days; Bet 1 -0.04 (-0.18 to +0.10), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0459 (-0.0657 to -0.0264), 7 days; Bet 1 -1.36 (-2.97 to +0.25), 5 days
* elo_only (games with V51 evidence only): log loss -0.0568 (-0.0756 to -0.0382), 7 days; Bet 1 -1.78 (-3.50 to -0.06), 5 days
* venue_only (games with V51 evidence only): log loss -0.0870 (-0.1293 to -0.0439), 7 days; Bet 1 -1.51 (-3.99 to +1.07), 5 days
* form_only (games with V51 evidence only): log loss -0.1054 (-0.1320 to -0.0780), 7 days; Bet 1 -1.38 (-3.40 to +0.48), 5 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 4078 | 3.01743 | 0.20056 | 0.4924 / 0.504 | 0.06746 / 0.07052 | 306388 |
| v47_calibrated | 4078 | 3.01743 | 0.20056 | 0.4924 / 0.504 | 0.06746 / 0.07052 | 306388 |
| v49_smoothed_v51_base | 4078 | 2.92937 | 0.2006 | 0.4909 / 0.4957 | 0.06733 / 0.06706 | 306388 |
| dixon_coles | 4078 | 2.92699 | 0.20068 | 0.4904 / 0.4879 | 0.06677 / 0.06385 | 306388 |
| bivariate_poisson | 4078 | 2.92975 | 0.20048 | 0.4887 / 0.4953 | 0.0649 / 0.06523 | 306388 |
| neg_binomial_dc | 4078 | 2.92728 | 0.20068 | 0.4885 / 0.4873 | 0.06708 / 0.06413 | 306388 |
| cell_recalibration | 4078 | 2.93163 | 0.20068 | 0.488 / 0.5001 | 0.06419 / 0.06851 | 306388 |
| cell_recalibration_by_total_ml | 4078 | 2.93343 | 0.20076 | 0.4885 / 0.4997 | 0.06337 / 0.0698 | 306388 |
| league_total_hierarchical | 4078 | 2.93872 | 0.20068 | 0.4904 / 0.5047 | 0.06514 / 0.06969 | 306388 |
| subset_v51_base | 3101 | 2.92994 | 0.20148 | 0.4921 / 0.4948 | 0.06433 / 0.06611 | 193606 |
| v51_pooled_bugfix | 3101 | 2.93024 | 0.20147 | 0.4918 / 0.4944 | 0.06406 / 0.06577 | 193606 |
| history_poisson_only | 3028 | 2.97573 | 0.20979 | 0.4637 / 0.4969 | 0.05818 / 0.06615 | 189318 |
| elo_only | 3028 | 2.98115 | 0.21399 | 0.4663 / 0.4861 | 0.05637 / 0.06386 | 189318 |
| venue_only | 3026 | 3.00682 | 0.21147 | 0.4706 / 0.5096 | 0.05612 / 0.07097 | 188996 |
| form_only | 3028 | 3.04303 | 0.2167 | 0.4501 / 0.5073 | 0.05126 / 0.07051 | 189318 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0791 (-0.1137 to -0.0462), 35 days; Bet 1 +0.11 (-0.02 to +0.25), 35 days
* v47_calibrated: log loss -0.0791 (-0.1137 to -0.0462), 35 days; Bet 1 +0.11 (-0.02 to +0.25), 35 days
* dixon_coles: log loss +0.0017 (-0.0006 to +0.0038), 35 days; Bet 1 +0.01 (-0.09 to +0.11), 35 days
* bivariate_poisson: log loss -0.0012 (-0.0045 to +0.0019), 35 days; Bet 1 -0.24 (-0.39 to -0.11), 35 days
* neg_binomial_dc: log loss +0.0014 (-0.0010 to +0.0037), 35 days; Bet 1 +0.01 (-0.15 to +0.16), 35 days
* cell_recalibration: log loss -0.0011 (-0.0046 to +0.0022), 35 days; Bet 1 -0.04 (-0.29 to +0.23), 35 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0072 to -0.0015), 35 days; Bet 1 -0.30 (-0.59 to -0.03), 35 days
* league_total_hierarchical: log loss -0.0114 (-0.0187 to -0.0047), 35 days; Bet 1 -0.08 (-0.38 to +0.21), 35 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0012 (-0.0037 to +0.0010), 35 days; Bet 1 +0.09 (-0.05 to +0.25), 35 days
* history_poisson_only (games with V51 evidence only): log loss -0.0578 (-0.0826 to -0.0347), 35 days; Bet 1 +0.26 (-0.74 to +1.32), 21 days
* elo_only (games with V51 evidence only): log loss -0.0624 (-0.0885 to -0.0389), 35 days; Bet 1 +0.00 (-1.00 to +0.97), 21 days
* venue_only (games with V51 evidence only): log loss -0.0892 (-0.1186 to -0.0631), 35 days; Bet 1 -0.13 (-1.22 to +0.96), 20 days
* form_only (games with V51 evidence only): log loss -0.1352 (-0.1703 to -0.1034), 35 days; Bet 1 -0.79 (-1.73 to +0.22), 21 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 64895 | 4448 | 0.06854 | 0.06638 | +0.00 (+0.00 to +0.00), 36 days |
| calibrated_ranking (V47 grid) | development | 64895 | 4490 | 0.06919 | 0.0663 | +0.03 (-0.13 to +0.20), 36 days |
| uncertainty_adjusted | development | 64895 | 4390 | 0.06765 | 0.06592 | -0.10 (-0.29 to +0.09), 36 days |
| diversified (cap 2) | development | 64895 | 4182 | 0.06444 | 0.06219 | -0.51 (-0.85 to -0.22), 36 days |
| diversified (cap 3) | development | 64895 | 4478 | 0.069 | 0.06597 | -0.01 (-0.14 to +0.11), 36 days |
| winning_margin_first | development | 64895 | 4362 | 0.06722 | 0.06392 | -0.06 (-0.45 to +0.29), 36 days |
| model_consensus | development | 64895 | 4406 | 0.06789 | 0.06618 | -0.08 (-0.22 to +0.05), 36 days |
| robust_max_min | development | 64895 | 4297 | 0.06621 | 0.06538 | -0.19 (-0.44 to +0.06), 36 days |
| top5_joint (live) | final | 13474 | 1123 | 0.08335 | 0.07439 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13474 | 1099 | 0.08156 | 0.07432 | -0.13 (-0.30 to +0.03), 7 days |
| uncertainty_adjusted | final | 13474 | 1110 | 0.08238 | 0.07393 | -0.07 (-0.30 to +0.24), 7 days |
| diversified (cap 2) | final | 13474 | 1041 | 0.07726 | 0.0698 | -0.90 (-1.61 to -0.16), 7 days |
| diversified (cap 3) | final | 13474 | 1150 | 0.08535 | 0.074 | +0.09 (-0.26 to +0.42), 7 days |
| winning_margin_first | final | 13474 | 1069 | 0.07934 | 0.07149 | -0.32 (-0.81 to +0.25), 7 days |
| model_consensus | final | 13474 | 1113 | 0.0826 | 0.07419 | -0.01 (-0.24 to +0.25), 7 days |
| robust_max_min | final | 13474 | 1117 | 0.0829 | 0.07339 | -0.00 (-0.25 to +0.28), 7 days |
| top5_joint (live) | all | 78369 | 5571 | 0.07109 | 0.06776 | +0.00 (+0.00 to +0.00), 43 days |
| calibrated_ranking (V47 grid) | all | 78369 | 5589 | 0.07132 | 0.06768 | +0.01 (-0.13 to +0.15), 43 days |
| uncertainty_adjusted | all | 78369 | 5500 | 0.07018 | 0.0673 | -0.10 (-0.27 to +0.06), 43 days |
| diversified (cap 2) | all | 78369 | 5223 | 0.06665 | 0.0635 | -0.58 (-0.88 to -0.29), 43 days |
| diversified (cap 3) | all | 78369 | 5628 | 0.07181 | 0.06736 | +0.00 (-0.11 to +0.12), 43 days |
| winning_margin_first | all | 78369 | 5431 | 0.0693 | 0.06522 | -0.11 (-0.43 to +0.20), 43 days |
| model_consensus | all | 78369 | 5519 | 0.07042 | 0.06756 | -0.07 (-0.19 to +0.05), 43 days |
| robust_max_min | all | 78369 | 5414 | 0.06908 | 0.06675 | -0.16 (-0.38 to +0.05), 43 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 31 | 12 | 1 / 2.246 | 4 / 4.024 | 0.0724 | +0.000 (+0.000 to +0.000), 31 days |
| big_v49_rule | final | 4 | 3 | 0 / 0.286 | 0 / 0.519 | 0.0715 | +0.000 (+0.000 to +0.000), 4 days |
| big_no_20_rule | all | 31 | 12 | 0 / 2.318 | 4 / 4.153 | 0.0748 | -0.032 (-0.097 to +0.000), 31 days |
| big_no_20_rule | final | 4 | 3 | 0 / 0.287 | 0 / 0.522 | 0.0718 | +0.000 (+0.000 to +0.000), 4 days |
| world_v49_rule | all | 43 | 0 | 4 / 5.542 | 7 / 9.805 | 0.1289 | +0.065 (-0.065 to +0.194), 31 days |
| world_v49_rule | final | 7 | 0 | 0 / 1.03 | 0 / 1.785 | 0.1472 | +0.000 (+0.000 to +0.000), 4 days |
| world_no_20_rule | all | 43 | 0 | 4 / 5.588 | 8 / 9.857 | 0.13 | +0.065 (-0.065 to +0.194), 31 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.03 | 0 / 1.785 | 0.1472 | +0.000 (+0.000 to +0.000), 4 days |
| world_8_books | all | 37 | 6 | 4 / 3.78 | 10 / 6.726 | 0.1022 | +0.038 (-0.077 to +0.154), 26 days |
| world_8_books | final | 7 | 0 | 1 / 0.823 | 2 / 1.476 | 0.1176 | +0.000 (+0.000 to +0.000), 4 days |
| world_reliability | all | 43 | 0 | 3 / 5.401 | 8 / 9.594 | 0.1256 | +0.032 (-0.065 to +0.129), 31 days |
| world_reliability | final | 7 | 0 | 0 / 0.993 | 1 / 1.762 | 0.1418 | +0.000 (+0.000 to +0.000), 4 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 43 | 0.09302 | 0.12889 | -3.59 (-10.90 to +5.88), 43 days |
| ranks 2-10 | 387 | 0.11111 | 0.11841 | -0.73 (-4.68 to +3.76), 43 days |
| ranks 11-100 | 3836 | 0.09828 | 0.10053 | -0.24 (-2.01 to +1.64), 43 days |
| rank 101+ | 263847 | 0.06848 | 0.06601 | +0.94 (+0.03 to +1.93), 42 days |

