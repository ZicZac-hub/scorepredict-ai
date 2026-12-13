# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 2821 (2026-11-19 to 2026-12-12). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

2821 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 185.1 | 210 | 1.135 | 1.9 |
| 0-1 | 207.9 | 221 | 1.063 | 0.95 |
| 0-2 | 140.19 | 125 | 0.892 | -1.33 |
| 0-3 | 67.68 | 66 | 0.975 | -0.21 |
| 0-4 | 27.3 | 19 | 0.696 | -1.61 |
| 1-0 | 252.64 | 278 | 1.1 | 1.68 |
| 1-1 | 319.11 | 339 | 1.062 | 1.18 |
| 1-2 | 193.62 | 170 | 0.878 | -1.77 |
| 1-3 | 87.43 | 86 | 0.984 | -0.16 |
| 1-4 | 32.74 | 27 | 0.825 | -1.01 |
| 2-0 | 201.57 | 170 | 0.843 | -2.32 |
| 2-1 | 232.27 | 224 | 0.964 | -0.57 |
| 2-2 | 143.79 | 148 | 1.029 | 0.36 |
| 2-3 | 61.04 | 53 | 0.868 | -1.04 |
| 2-4 | 21.56 | 24 | 1.113 | 0.53 |
| 3-0 | 114.14 | 117 | 1.025 | 0.28 |
| 3-1 | 123.89 | 117 | 0.944 | -0.64 |
| 3-2 | 72.71 | 97 | 1.334 | 2.89 |
| 3-3 | 30.92 | 35 | 1.132 | 0.74 |
| 3-4 | 10.66 | 6 | 0.563 | -1.43 |
| 4-0 | 52.82 | 61 | 1.155 | 1.15 |
| 4-1 | 53.99 | 48 | 0.889 | -0.83 |
| 4-2 | 29.88 | 34 | 1.138 | 0.76 |
| 4-3 | 12.39 | 7 | 0.565 | -1.54 |
| 4-4 | 4.95 | 4 | 0.808 | -0.43 |
| other | 140.71 | 135 | 0.959 | -0.5 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 185.1 | 210 | 1.89 |
| 1 | 460.54 | 499 | 1.96 |
| 2 | 660.87 | 634 | -1.19 |
| 3 | 607.71 | 577 | -1.41 |
| 4 | 435.23 | 431 | -0.22 |
| 5 | 252.12 | 254 | 0.12 |
| 6+ | 219.43 | 216 | -0.24 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 504.21 | 549 | 2.2 |
| draw 2-2+ | 180.01 | 187 | 0.54 |
| home by 1 | 571.2 | 606 | 1.63 |
| home by 2 | 359.33 | 322 | -2.11 |
| home by 3 | 180.39 | 172 | -0.65 |
| home by 4+ | 126.78 | 133 | 0.57 |
| away by 1 | 474.27 | 453 | -1.07 |
| away by 2 | 252.12 | 239 | -0.87 |
| away by 3 | 108.37 | 100 | -0.82 |
| away by 4+ | 64.32 | 60 | -0.54 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 203 | 0.2777 | 0.2217 | -1.78 |
| 0.3–0.4 | 1769 | 0.3494 | 0.3284 | -1.85 |
| 0.4–0.5 | 562 | 0.4384 | 0.411 | -1.31 |
| 0.5–1.0 | 287 | 0.5942 | 0.5889 | -0.19 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1226 expected, 0.1255 observed
* top 3: 0.3229 expected, 0.3332 observed
* top 5: 0.4842 expected, 0.4973 observed
* top 7: 0.6125 expected, 0.6133 observed
* top 10: 0.7527 expected, 0.7675 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 903 | 3.02509 | 0.19983 | 0.4917 / 0.4992 | 0.05901 / 0.07168 | 49451 |
| v47_calibrated | 903 | 3.02533 | 0.19989 | 0.4917 / 0.4921 | 0.05897 / 0.06881 | 49451 |
| v49_smoothed_v51_base | 903 | 2.94439 | 0.20001 | 0.4828 / 0.4823 | 0.05804 / 0.06488 | 49451 |
| dixon_coles | 903 | 2.93915 | 0.20017 | 0.4762 / 0.4737 | 0.05751 / 0.06154 | 49451 |
| bivariate_poisson | 903 | 2.94174 | 0.19991 | 0.4817 / 0.4806 | 0.05992 / 0.06281 | 49451 |
| neg_binomial_dc | 903 | 2.93817 | 0.20004 | 0.4862 / 0.4731 | 0.05812 / 0.06218 | 49451 |
| cell_recalibration | 903 | 2.94924 | 0.2002 | 0.4795 / 0.493 | 0.05802 / 0.0669 | 49451 |
| cell_recalibration_by_total_ml | 903 | 2.94964 | 0.20014 | 0.4751 / 0.4935 | 0.05868 / 0.06882 | 49451 |
| league_total_hierarchical | 903 | 2.94806 | 0.19984 | 0.4773 / 0.4993 | 0.05828 / 0.06974 | 49451 |
| subset_v51_base | 495 | 2.95209 | 0.19901 | 0.5192 / 0.4803 | 0.06001 / 0.064 | 14430 |
| v51_pooled_bugfix | 495 | 2.94832 | 0.19893 | 0.5152 / 0.4812 | 0.05967 / 0.06243 | 14430 |
| history_poisson_only | 495 | 2.98947 | 0.21128 | 0.4808 / 0.483 | 0.04768 / 0.06413 | 14430 |
| elo_only | 495 | 3.00108 | 0.21347 | 0.4687 / 0.4679 | 0.04872 / 0.06072 | 14430 |
| venue_only | 495 | 3.03189 | 0.21446 | 0.4828 / 0.5031 | 0.05024 / 0.07125 | 14430 |
| form_only | 495 | 3.04636 | 0.21979 | 0.4667 / 0.4999 | 0.04075 / 0.07106 | 14430 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0528 (-0.1210 to -0.0021), 9 days; Bet 1 +0.16 (+0.00 to +0.34), 9 days
* v47_calibrated: log loss -0.0538 (-0.1215 to -0.0036), 9 days; Bet 1 +0.16 (-0.03 to +0.36), 9 days
* dixon_coles: log loss +0.0032 (-0.0014 to +0.0073), 9 days; Bet 1 -0.14 (-0.38 to +0.05), 9 days
* bivariate_poisson: log loss -0.0020 (-0.0087 to +0.0051), 9 days; Bet 1 -0.28 (-0.65 to +0.09), 9 days
* neg_binomial_dc: log loss +0.0038 (-0.0008 to +0.0082), 9 days; Bet 1 -0.20 (-0.54 to +0.12), 9 days
* cell_recalibration: log loss -0.0068 (-0.0154 to -0.0002), 9 days; Bet 1 -0.34 (-0.71 to +0.03), 9 days
* cell_recalibration_by_total_ml: log loss -0.0078 (-0.0148 to -0.0012), 9 days; Bet 1 -0.24 (-0.87 to +0.30), 9 days
* league_total_hierarchical: log loss -0.0038 (-0.0125 to +0.0047), 9 days; Bet 1 -0.10 (-0.70 to +0.51), 9 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0009 (-0.0105 to +0.0109), 9 days; Bet 1 +0.54 (-0.36 to +1.47), 9 days
* history_poisson_only (games with V51 evidence only): log loss -0.0473 (-0.0911 to -0.0051), 9 days; Bet 1 -1.18 (-3.00 to +0.45), 9 days
* elo_only (games with V51 evidence only): log loss -0.0603 (-0.0890 to -0.0317), 9 days; Bet 1 -1.39 (-2.73 to -0.36), 9 days
* venue_only (games with V51 evidence only): log loss -0.0875 (-0.1326 to -0.0389), 9 days; Bet 1 -1.34 (-3.60 to +0.44), 9 days
* form_only (games with V51 evidence only): log loss -0.1014 (-0.1412 to -0.0621), 9 days; Bet 1 -2.74 (-4.76 to -1.11), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1382 | 2.98053 | 0.19552 | 0.5051 / 0.5069 | 0.07753 / 0.07291 | 174016 |
| v47_calibrated | 1382 | 2.9819 | 0.19563 | 0.5051 / 0.4985 | 0.0779 / 0.06981 | 174016 |
| v49_smoothed_v51_base | 1382 | 2.92635 | 0.19573 | 0.5036 / 0.4895 | 0.07684 / 0.06633 | 174016 |
| dixon_coles | 1382 | 2.92589 | 0.19587 | 0.5036 / 0.4811 | 0.0751 / 0.06319 | 174016 |
| bivariate_poisson | 1382 | 2.92861 | 0.19555 | 0.5014 / 0.4888 | 0.0734 / 0.06455 | 174016 |
| neg_binomial_dc | 1382 | 2.92631 | 0.19587 | 0.4986 / 0.4802 | 0.07614 / 0.06372 | 174016 |
| cell_recalibration | 1382 | 2.92816 | 0.19572 | 0.4978 / 0.4987 | 0.07141 / 0.06829 | 174016 |
| cell_recalibration_by_total_ml | 1382 | 2.92932 | 0.1959 | 0.5043 / 0.4984 | 0.07149 / 0.07024 | 174016 |
| league_total_hierarchical | 1382 | 2.93161 | 0.19586 | 0.5 / 0.505 | 0.07601 / 0.07073 | 174016 |
| subset_v51_base | 932 | 2.93978 | 0.1938 | 0.4936 / 0.4864 | 0.0736 / 0.0655 | 71048 |
| v51_pooled_bugfix | 932 | 2.9416 | 0.19408 | 0.4914 / 0.4887 | 0.0734 / 0.06594 | 71048 |
| history_poisson_only | 740 | 3.01908 | 0.2023 | 0.4716 / 0.4867 | 0.07843 / 0.0646 | 50934 |
| elo_only | 740 | 3.00155 | 0.20384 | 0.4662 / 0.4725 | 0.07147 / 0.06104 | 50934 |
| venue_only | 734 | 3.0534 | 0.20319 | 0.4632 / 0.5071 | 0.06932 / 0.07275 | 50113 |
| form_only | 740 | 3.08628 | 0.20851 | 0.4527 / 0.5029 | 0.07457 / 0.07159 | 50934 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0768 (-0.1500 to -0.0121), 7 days; Bet 1 +0.04 (-0.12 to +0.17), 7 days
* v47_calibrated: log loss -0.0772 (-0.1507 to -0.0118), 7 days; Bet 1 +0.09 (-0.06 to +0.21), 7 days
* dixon_coles: log loss +0.0004 (-0.0036 to +0.0041), 7 days; Bet 1 -0.03 (-0.13 to +0.06), 7 days
* bivariate_poisson: log loss -0.0034 (-0.0093 to +0.0016), 7 days; Bet 1 -0.04 (-0.27 to +0.19), 7 days
* neg_binomial_dc: log loss -0.0003 (-0.0042 to +0.0035), 7 days; Bet 1 +0.01 (-0.22 to +0.25), 7 days
* cell_recalibration: log loss -0.0007 (-0.0095 to +0.0089), 7 days; Bet 1 -0.12 (-0.55 to +0.39), 7 days
* cell_recalibration_by_total_ml: log loss -0.0027 (-0.0106 to +0.0043), 7 days; Bet 1 -0.34 (-0.88 to +0.18), 7 days
* league_total_hierarchical: log loss -0.0111 (-0.0235 to +0.0002), 7 days; Bet 1 -0.06 (-0.50 to +0.47), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0054 (-0.0182 to +0.0047), 7 days; Bet 1 -0.12 (-0.42 to +0.20), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0971 (-0.1716 to -0.0384), 7 days; Bet 1 +0.86 (+0.86 to +0.86), 1 days
* elo_only (games with V51 evidence only): log loss -0.0753 (-0.1422 to -0.0243), 7 days; Bet 1 -0.41 (-0.41 to -0.41), 1 days
* venue_only (games with V51 evidence only): log loss -0.1379 (-0.2271 to -0.0743), 7 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1794 (-0.2736 to -0.1021), 7 days; Bet 1 +1.04 (+1.04 to +1.04), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2285 | 2.99814 | 0.19722 | 0.4998 / 0.5038 | 0.07343 / 0.07264 | 223467 |
| v47_calibrated | 2285 | 2.99907 | 0.19731 | 0.4998 / 0.496 | 0.07371 / 0.06959 | 223467 |
| v49_smoothed_v51_base | 2285 | 2.93348 | 0.19742 | 0.4954 / 0.4866 | 0.07268 / 0.06601 | 223467 |
| dixon_coles | 2285 | 2.93113 | 0.19757 | 0.4928 / 0.4782 | 0.07121 / 0.06283 | 223467 |
| bivariate_poisson | 2285 | 2.9338 | 0.19728 | 0.4937 / 0.4856 | 0.07041 / 0.06417 | 223467 |
| neg_binomial_dc | 2285 | 2.931 | 0.19751 | 0.4937 / 0.4774 | 0.07215 / 0.06337 | 223467 |
| cell_recalibration | 2285 | 2.93649 | 0.19749 | 0.4906 / 0.4965 | 0.06844 / 0.06798 | 223467 |
| cell_recalibration_by_total_ml | 2285 | 2.93735 | 0.19757 | 0.4928 / 0.4965 | 0.06866 / 0.06992 | 223467 |
| league_total_hierarchical | 2285 | 2.93811 | 0.19744 | 0.491 / 0.5027 | 0.07209 / 0.07051 | 223467 |
| subset_v51_base | 1427 | 2.94405 | 0.19561 | 0.5025 / 0.4843 | 0.0713 / 0.06524 | 85478 |
| v51_pooled_bugfix | 1427 | 2.94393 | 0.19576 | 0.4996 / 0.4861 | 0.07108 / 0.06534 | 85478 |
| history_poisson_only | 1235 | 3.00721 | 0.2059 | 0.4753 / 0.4852 | 0.07164 / 0.0645 | 65364 |
| elo_only | 1235 | 3.00136 | 0.2077 | 0.4672 / 0.4707 | 0.06644 / 0.06097 | 65364 |
| venue_only | 1229 | 3.04474 | 0.20773 | 0.4711 / 0.5055 | 0.06506 / 0.07242 | 64543 |
| form_only | 1235 | 3.07028 | 0.21303 | 0.4583 / 0.5017 | 0.0671 / 0.07147 | 65364 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0633 (-0.1154 to -0.0191), 16 days; Bet 1 +0.11 (-0.01 to +0.23), 16 days
* v47_calibrated: log loss -0.0640 (-0.1160 to -0.0195), 16 days; Bet 1 +0.13 (+0.00 to +0.26), 16 days
* dixon_coles: log loss +0.0020 (-0.0011 to +0.0051), 16 days; Bet 1 -0.09 (-0.23 to +0.03), 16 days
* bivariate_poisson: log loss -0.0026 (-0.0072 to +0.0022), 16 days; Bet 1 -0.18 (-0.43 to +0.06), 16 days
* neg_binomial_dc: log loss +0.0020 (-0.0011 to +0.0053), 16 days; Bet 1 -0.11 (-0.34 to +0.10), 16 days
* cell_recalibration: log loss -0.0041 (-0.0104 to +0.0016), 16 days; Bet 1 -0.24 (-0.55 to +0.07), 16 days
* cell_recalibration_by_total_ml: log loss -0.0056 (-0.0109 to -0.0006), 16 days; Bet 1 -0.29 (-0.73 to +0.11), 16 days
* league_total_hierarchical: log loss -0.0070 (-0.0146 to +0.0002), 16 days; Bet 1 -0.08 (-0.49 to +0.32), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0105 to +0.0058), 16 days; Bet 1 +0.25 (-0.28 to +0.84), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0691 (-0.1124 to -0.0313), 16 days; Bet 1 -0.98 (-2.69 to +0.58), 10 days
* elo_only (games with V51 evidence only): log loss -0.0669 (-0.1020 to -0.0385), 16 days; Bet 1 -1.29 (-2.46 to -0.35), 10 days
* venue_only (games with V51 evidence only): log loss -0.1095 (-0.1594 to -0.0677), 16 days; Bet 1 -1.34 (-3.60 to +0.44), 9 days
* form_only (games with V51 evidence only): log loss -0.1355 (-0.1899 to -0.0913), 16 days; Bet 1 -2.36 (-4.28 to -0.73), 10 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 32036 | 2098 | 0.06549 | 0.06324 | +0.00 (+0.00 to +0.00), 17 days |
| calibrated_ranking (V47 grid) | development | 32036 | 2104 | 0.06568 | 0.06313 | -0.07 (-0.27 to +0.12), 17 days |
| uncertainty_adjusted | development | 32036 | 2077 | 0.06483 | 0.06277 | -0.07 (-0.40 to +0.26), 17 days |
| diversified (cap 2) | development | 32036 | 2067 | 0.06452 | 0.05924 | -0.35 (-1.02 to +0.21), 17 days |
| diversified (cap 3) | development | 32036 | 2100 | 0.06555 | 0.06282 | -0.12 (-0.43 to +0.15), 17 days |
| winning_margin_first | development | 32036 | 2040 | 0.06368 | 0.06092 | -0.22 (-0.64 to +0.20), 17 days |
| model_consensus | development | 32036 | 2068 | 0.06455 | 0.06306 | -0.16 (-0.40 to +0.06), 17 days |
| robust_max_min | development | 32036 | 2049 | 0.06396 | 0.06224 | -0.13 (-0.53 to +0.28), 17 days |
| top5_joint (live) | final | 16426 | 1181 | 0.0719 | 0.06638 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1182 | 0.07196 | 0.0663 | +0.02 (-0.12 to +0.16), 7 days |
| uncertainty_adjusted | final | 16426 | 1179 | 0.07178 | 0.06598 | +0.00 (-0.26 to +0.26), 7 days |
| diversified (cap 2) | final | 16426 | 1025 | 0.0624 | 0.06221 | -0.96 (-1.50 to -0.49), 7 days |
| diversified (cap 3) | final | 16426 | 1168 | 0.07111 | 0.06596 | -0.04 (-0.31 to +0.26), 7 days |
| winning_margin_first | final | 16426 | 1144 | 0.06965 | 0.06394 | -0.23 (-0.86 to +0.39), 7 days |
| model_consensus | final | 16426 | 1181 | 0.0719 | 0.06621 | +0.02 (-0.21 to +0.23), 7 days |
| robust_max_min | final | 16426 | 1169 | 0.07117 | 0.06549 | -0.06 (-0.42 to +0.30), 7 days |
| top5_joint (live) | all | 48462 | 3279 | 0.06766 | 0.0643 | +0.00 (+0.00 to +0.00), 24 days |
| calibrated_ranking (V47 grid) | all | 48462 | 3286 | 0.06781 | 0.06421 | -0.04 (-0.20 to +0.10), 24 days |
| uncertainty_adjusted | all | 48462 | 3256 | 0.06719 | 0.06386 | -0.05 (-0.29 to +0.19), 24 days |
| diversified (cap 2) | all | 48462 | 3092 | 0.0638 | 0.06025 | -0.53 (-1.02 to -0.07), 24 days |
| diversified (cap 3) | all | 48462 | 3268 | 0.06743 | 0.06389 | -0.10 (-0.34 to +0.11), 24 days |
| winning_margin_first | all | 48462 | 3184 | 0.0657 | 0.06194 | -0.22 (-0.58 to +0.14), 24 days |
| model_consensus | all | 48462 | 3249 | 0.06704 | 0.06413 | -0.11 (-0.29 to +0.06), 24 days |
| robust_max_min | all | 48462 | 3218 | 0.0664 | 0.06334 | -0.11 (-0.41 to +0.19), 24 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 19 | 5 | 1 / 1.333 | 4 / 2.4 | 0.0702 | +0.000 (+0.000 to +0.000), 19 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.501 | 0 / 0.908 | 0.0715 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 19 | 5 | 0 / 1.365 | 4 / 2.461 | 0.0719 | -0.053 (-0.158 to +0.000), 19 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.514 | 0 / 0.932 | 0.0734 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 24 | 0 | 4 / 2.722 | 8 / 4.898 | 0.1134 | +0.105 (-0.105 to +0.316), 19 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.889 | 3 / 1.579 | 0.127 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 24 | 0 | 1 / 2.745 | 5 / 4.93 | 0.1144 | +0.000 (-0.158 to +0.158), 19 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.9 | 2 / 1.585 | 0.1285 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 23 | 1 | 2 / 2.089 | 3 / 3.77 | 0.0908 | +0.053 (-0.105 to +0.263), 19 days |
| world_8_books | final | 7 | 0 | 1 / 0.705 | 1 / 1.277 | 0.1007 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 24 | 0 | 5 / 2.688 | 8 / 4.822 | 0.112 | +0.158 (-0.053 to +0.368), 19 days |
| world_reliability | final | 7 | 0 | 2 / 0.868 | 3 / 1.536 | 0.124 | +0.286 (+0.000 to +0.571), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 24 | 0.16667 | 0.1134 | +5.33 (-7.49 to +21.81), 24 days |
| ranks 2-10 | 216 | 0.15278 | 0.10464 | +4.81 (-1.61 to +11.81), 24 days |
| ranks 11-100 | 2126 | 0.10395 | 0.09027 | +1.30 (-1.08 to +3.63), 24 days |
| rank 101+ | 195834 | 0.07398 | 0.0652 | +1.11 (-0.05 to +2.42), 23 days |

