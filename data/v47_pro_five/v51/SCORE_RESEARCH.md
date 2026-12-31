# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4557 (2026-11-19 to 2026-12-30). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4557 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 314.21 | 330 | 1.05 | 0.93 |
| 0-1 | 345.35 | 350 | 1.013 | 0.26 |
| 0-2 | 229.18 | 207 | 0.903 | -1.52 |
| 0-3 | 109.44 | 117 | 1.069 | 0.74 |
| 0-4 | 43.94 | 43 | 0.979 | -0.14 |
| 1-0 | 419.3 | 444 | 1.059 | 1.27 |
| 1-1 | 522.01 | 529 | 1.013 | 0.33 |
| 1-2 | 311.1 | 275 | 0.884 | -2.13 |
| 1-3 | 138.95 | 133 | 0.957 | -0.52 |
| 1-4 | 51.85 | 49 | 0.945 | -0.4 |
| 2-0 | 327.99 | 299 | 0.912 | -1.67 |
| 2-1 | 372.57 | 374 | 1.004 | 0.08 |
| 2-2 | 227.54 | 254 | 1.116 | 1.8 |
| 2-3 | 95.78 | 97 | 1.013 | 0.13 |
| 2-4 | 33.72 | 33 | 0.979 | -0.12 |
| 3-0 | 182.55 | 185 | 1.013 | 0.19 |
| 3-1 | 195.69 | 175 | 0.894 | -1.52 |
| 3-2 | 113.78 | 144 | 1.266 | 2.87 |
| 3-3 | 48.24 | 57 | 1.182 | 1.27 |
| 3-4 | 16.52 | 14 | 0.847 | -0.62 |
| 4-0 | 83.37 | 88 | 1.056 | 0.52 |
| 4-1 | 84.52 | 78 | 0.923 | -0.72 |
| 4-2 | 46.58 | 51 | 1.095 | 0.65 |
| 4-3 | 19.2 | 13 | 0.677 | -1.42 |
| 4-4 | 7.55 | 7 | 0.927 | -0.2 |
| other | 216.05 | 211 | 0.977 | -0.36 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 314.21 | 330 | 0.92 |
| 1 | 764.65 | 794 | 1.16 |
| 2 | 1079.18 | 1035 | -1.54 |
| 3 | 975.67 | 951 | -0.89 |
| 4 | 689.49 | 693 | 0.14 |
| 5 | 395.96 | 419 | 1.21 |
| 6+ | 337.84 | 335 | -0.16 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 836.22 | 859 | 0.87 |
| draw 2-2+ | 283.76 | 318 | 2.1 |
| home by 1 | 926.49 | 977 | 1.86 |
| home by 2 | 576.3 | 527 | -2.2 |
| home by 3 | 285.89 | 275 | -0.67 |
| home by 4+ | 197.02 | 193 | -0.29 |
| away by 1 | 770.16 | 739 | -1.23 |
| away by 2 | 406.25 | 379 | -1.42 |
| away by 3 | 173.49 | 177 | 0.27 |
| away by 4+ | 101.42 | 113 | 1.16 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 562 | 0.2732 | 0.2153 | -3.08 |
| 0.3–0.4 | 2645 | 0.3495 | 0.341 | -0.92 |
| 0.4–0.5 | 907 | 0.439 | 0.4212 | -1.08 |
| 0.5–1.0 | 443 | 0.5965 | 0.5847 | -0.52 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1253 expected, 0.1253 observed
* top 3: 0.3298 expected, 0.3311 observed
* top 5: 0.4933 expected, 0.4911 observed
* top 7: 0.6218 expected, 0.6144 observed
* top 10: 0.7603 expected, 0.7652 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3395 | 3.02439 | 0.20063 | 0.4851 / 0.5006 | 0.0672 / 0.06998 | 271530 |
| v47_calibrated | 3395 | 3.02439 | 0.20063 | 0.4851 / 0.5006 | 0.0672 / 0.06998 | 271530 |
| v49_smoothed_v51_base | 3395 | 2.94135 | 0.20067 | 0.4822 / 0.492 | 0.0668 / 0.06647 | 271530 |
| dixon_coles | 3395 | 2.93914 | 0.20075 | 0.4819 / 0.484 | 0.06608 / 0.06322 | 271530 |
| bivariate_poisson | 3395 | 2.94152 | 0.20052 | 0.4801 / 0.4916 | 0.06457 / 0.06456 | 271530 |
| neg_binomial_dc | 3395 | 2.93935 | 0.20074 | 0.4798 / 0.4834 | 0.06641 / 0.0635 | 271530 |
| cell_recalibration | 3395 | 2.94351 | 0.20072 | 0.4801 / 0.4971 | 0.06375 / 0.06789 | 271530 |
| cell_recalibration_by_total_ml | 3395 | 2.94492 | 0.2008 | 0.4834 / 0.4966 | 0.06325 / 0.06924 | 271530 |
| league_total_hierarchical | 3395 | 2.95055 | 0.20072 | 0.4834 / 0.5022 | 0.06457 / 0.06925 | 271530 |
| subset_v51_base | 2426 | 2.94743 | 0.20194 | 0.4798 / 0.4895 | 0.06273 / 0.0649 | 158815 |
| v51_pooled_bugfix | 2426 | 2.94835 | 0.202 | 0.4827 / 0.4903 | 0.06283 / 0.06512 | 158815 |
| history_poisson_only | 2355 | 3.00609 | 0.21193 | 0.4544 / 0.4883 | 0.05463 / 0.06405 | 154696 |
| elo_only | 2355 | 2.99733 | 0.21347 | 0.4565 / 0.4802 | 0.05435 / 0.06254 | 154696 |
| venue_only | 2353 | 3.06132 | 0.21581 | 0.4586 / 0.5106 | 0.04863 / 0.07227 | 154374 |
| form_only | 2355 | 3.0797 | 0.22012 | 0.4331 / 0.5061 | 0.04786 / 0.07023 | 154696 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0735 (-0.1138 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* v47_calibrated: log loss -0.0735 (-0.1138 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0041), 27 days; Bet 1 -0.01 (-0.14 to +0.11), 27 days
* bivariate_poisson: log loss -0.0013 (-0.0054 to +0.0028), 27 days; Bet 1 -0.18 (-0.35 to -0.04), 27 days
* neg_binomial_dc: log loss +0.0018 (-0.0008 to +0.0042), 27 days; Bet 1 -0.00 (-0.20 to +0.18), 27 days
* cell_recalibration: log loss -0.0010 (-0.0052 to +0.0030), 27 days; Bet 1 +0.08 (-0.20 to +0.38), 27 days
* cell_recalibration_by_total_ml: log loss -0.0038 (-0.0071 to -0.0005), 27 days; Bet 1 -0.11 (-0.40 to +0.17), 27 days
* league_total_hierarchical: log loss -0.0112 (-0.0194 to -0.0033), 27 days; Bet 1 +0.01 (-0.30 to +0.34), 27 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0050 to +0.0004), 27 days; Bet 1 +0.12 (-0.06 to +0.32), 27 days
* history_poisson_only (games with V51 evidence only): log loss -0.0754 (-0.1073 to -0.0452), 27 days; Bet 1 +0.73 (-0.29 to +1.95), 15 days
* elo_only (games with V51 evidence only): log loss -0.0638 (-0.0984 to -0.0333), 27 days; Bet 1 +0.64 (-0.36 to +1.78), 15 days
* venue_only (games with V51 evidence only): log loss -0.1242 (-0.1641 to -0.0896), 27 days; Bet 1 -0.06 (-1.16 to +1.01), 14 days
* form_only (games with V51 evidence only): log loss -0.1604 (-0.2036 to -0.1203), 27 days; Bet 1 -0.49 (-1.53 to +0.81), 15 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 627 | 3.01265 | 0.2041 | 0.5215 / 0.5205 | 0.06688 / 0.07447 | 33583 |
| v47_calibrated | 627 | 3.01265 | 0.2041 | 0.5215 / 0.5205 | 0.06688 / 0.07447 | 33583 |
| v49_smoothed_v51_base | 627 | 2.88884 | 0.20411 | 0.5263 / 0.5132 | 0.06902 / 0.07139 | 33583 |
| dixon_coles | 627 | 2.88457 | 0.20414 | 0.5231 / 0.5062 | 0.06965 / 0.06852 | 33583 |
| bivariate_poisson | 627 | 2.89039 | 0.20414 | 0.5215 / 0.5125 | 0.06518 / 0.07024 | 33583 |
| neg_binomial_dc | 627 | 2.88519 | 0.20418 | 0.5215 / 0.5063 | 0.06989 / 0.06885 | 33583 |
| cell_recalibration | 627 | 2.89236 | 0.20438 | 0.5199 / 0.5145 | 0.06518 / 0.07305 | 33583 |
| cell_recalibration_by_total_ml | 627 | 2.89531 | 0.20444 | 0.504 / 0.5142 | 0.06206 / 0.07385 | 33583 |
| league_total_hierarchical | 627 | 2.89564 | 0.20431 | 0.5152 / 0.5158 | 0.0667 / 0.07276 | 33583 |
| subset_v51_base | 620 | 2.88486 | 0.20363 | 0.529 / 0.5131 | 0.06916 / 0.07139 | 33516 |
| v51_pooled_bugfix | 620 | 2.88574 | 0.20403 | 0.521 / 0.5118 | 0.06704 / 0.07075 | 33516 |
| history_poisson_only | 618 | 2.92718 | 0.21122 | 0.4935 / 0.5062 | 0.06603 / 0.06933 | 33347 |
| elo_only | 618 | 2.943 | 0.21942 | 0.4903 / 0.5063 | 0.06336 / 0.0695 | 33347 |
| venue_only | 618 | 2.97301 | 0.21142 | 0.4595 / 0.5278 | 0.06312 / 0.07874 | 33347 |
| form_only | 618 | 2.98282 | 0.21554 | 0.4547 / 0.5198 | 0.05779 / 0.07636 | 33347 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1130 (-0.1972 to -0.0341), 7 days; Bet 1 -0.20 (-0.41 to -0.01), 7 days
* v47_calibrated: log loss -0.1130 (-0.1972 to -0.0341), 7 days; Bet 1 -0.20 (-0.41 to -0.01), 7 days
* dixon_coles: log loss +0.0027 (-0.0025 to +0.0075), 7 days; Bet 1 +0.05 (-0.07 to +0.16), 7 days
* bivariate_poisson: log loss -0.0010 (-0.0069 to +0.0048), 7 days; Bet 1 -0.40 (-0.73 to -0.06), 7 days
* neg_binomial_dc: log loss +0.0016 (-0.0051 to +0.0073), 7 days; Bet 1 +0.05 (-0.21 to +0.31), 7 days
* cell_recalibration: log loss -0.0024 (-0.0082 to +0.0038), 7 days; Bet 1 -0.42 (-1.03 to +0.16), 7 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0107 to +0.0011), 7 days; Bet 1 -0.90 (-1.60 to -0.16), 7 days
* league_total_hierarchical: log loss -0.0069 (-0.0148 to +0.0035), 7 days; Bet 1 -0.59 (-1.21 to +0.00), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0002 (-0.0031 to +0.0033), 7 days; Bet 1 -0.08 (-0.31 to +0.12), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0388 (-0.0541 to -0.0224), 7 days; Bet 1 -0.88 (-1.99 to +0.22), 5 days
* elo_only (games with V51 evidence only): log loss -0.0585 (-0.0771 to -0.0400), 7 days; Bet 1 -1.61 (-3.33 to +0.11), 5 days
* venue_only (games with V51 evidence only): log loss -0.0959 (-0.1348 to -0.0565), 7 days; Bet 1 -0.94 (-3.75 to +2.25), 5 days
* form_only (games with V51 evidence only): log loss -0.0922 (-0.1254 to -0.0541), 7 days; Bet 1 -0.92 (-2.74 to +1.13), 5 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 4022 | 3.02256 | 0.20117 | 0.4908 / 0.5037 | 0.06717 / 0.07047 | 305113 |
| v47_calibrated | 4022 | 3.02256 | 0.20117 | 0.4908 / 0.5037 | 0.06717 / 0.07047 | 305113 |
| v49_smoothed_v51_base | 4022 | 2.93316 | 0.20121 | 0.4891 / 0.4953 | 0.06704 / 0.06701 | 305113 |
| dixon_coles | 4022 | 2.93064 | 0.20128 | 0.4883 / 0.4875 | 0.06647 / 0.0638 | 305113 |
| bivariate_poisson | 4022 | 2.93355 | 0.20108 | 0.4866 / 0.4949 | 0.06464 / 0.06518 | 305113 |
| neg_binomial_dc | 4022 | 2.9309 | 0.20127 | 0.4863 / 0.4869 | 0.06679 / 0.06409 | 305113 |
| cell_recalibration | 4022 | 2.93554 | 0.20129 | 0.4863 / 0.4998 | 0.06391 / 0.06846 | 305113 |
| cell_recalibration_by_total_ml | 4022 | 2.93719 | 0.20137 | 0.4866 / 0.4993 | 0.06312 / 0.06975 | 305113 |
| league_total_hierarchical | 4022 | 2.94199 | 0.20128 | 0.4883 / 0.5043 | 0.06481 / 0.06964 | 305113 |
| subset_v51_base | 3046 | 2.9347 | 0.20229 | 0.4898 / 0.4943 | 0.06385 / 0.06603 | 192331 |
| v51_pooled_bugfix | 3046 | 2.9356 | 0.20242 | 0.4905 / 0.4947 | 0.06357 / 0.0661 | 192331 |
| history_poisson_only | 2973 | 2.98968 | 0.21178 | 0.4625 / 0.492 | 0.05665 / 0.06499 | 188043 |
| elo_only | 2973 | 2.98603 | 0.2147 | 0.4635 / 0.4856 | 0.05594 / 0.06377 | 188043 |
| venue_only | 2971 | 3.04295 | 0.2149 | 0.4588 / 0.5142 | 0.0512 / 0.07342 | 187721 |
| form_only | 2973 | 3.05956 | 0.21917 | 0.4376 / 0.509 | 0.04962 / 0.07132 | 188043 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0816 (-0.1190 to -0.0482), 34 days; Bet 1 +0.11 (-0.03 to +0.26), 34 days
* v47_calibrated: log loss -0.0816 (-0.1190 to -0.0482), 34 days; Bet 1 +0.11 (-0.03 to +0.26), 34 days
* dixon_coles: log loss +0.0020 (-0.0003 to +0.0042), 34 days; Bet 1 +0.00 (-0.10 to +0.10), 34 days
* bivariate_poisson: log loss -0.0012 (-0.0047 to +0.0021), 34 days; Bet 1 -0.23 (-0.37 to -0.09), 34 days
* neg_binomial_dc: log loss +0.0017 (-0.0007 to +0.0041), 34 days; Bet 1 +0.01 (-0.15 to +0.16), 34 days
* cell_recalibration: log loss -0.0013 (-0.0048 to +0.0020), 34 days; Bet 1 -0.03 (-0.29 to +0.24), 34 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0072 to -0.0015), 34 days; Bet 1 -0.28 (-0.57 to +0.01), 34 days
* league_total_hierarchical: log loss -0.0103 (-0.0176 to -0.0036), 34 days; Bet 1 -0.11 (-0.40 to +0.19), 34 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0040 to +0.0005), 34 days; Bet 1 +0.08 (-0.07 to +0.25), 34 days
* history_poisson_only (games with V51 evidence only): log loss -0.0679 (-0.0938 to -0.0435), 34 days; Bet 1 +0.33 (-0.56 to +1.32), 20 days
* elo_only (games with V51 evidence only): log loss -0.0627 (-0.0900 to -0.0386), 34 days; Bet 1 +0.08 (-0.90 to +1.09), 20 days
* venue_only (games with V51 evidence only): log loss -0.1183 (-0.1507 to -0.0890), 34 days; Bet 1 -0.29 (-1.46 to +0.86), 19 days
* form_only (games with V51 evidence only): log loss -0.1464 (-0.1827 to -0.1132), 34 days; Bet 1 -0.60 (-1.57 to +0.49), 20 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 63719 | 4274 | 0.06708 | 0.06595 | +0.00 (+0.00 to +0.00), 35 days |
| calibrated_ranking (V47 grid) | development | 63719 | 4328 | 0.06792 | 0.06587 | +0.06 (-0.10 to +0.23), 35 days |
| uncertainty_adjusted | development | 63719 | 4223 | 0.06628 | 0.06548 | -0.08 (-0.26 to +0.09), 35 days |
| diversified (cap 2) | development | 63719 | 4044 | 0.06347 | 0.06177 | -0.47 (-0.82 to -0.15), 35 days |
| diversified (cap 3) | development | 63719 | 4310 | 0.06764 | 0.06554 | -0.01 (-0.15 to +0.11), 35 days |
| winning_margin_first | development | 63719 | 4208 | 0.06604 | 0.06351 | -0.02 (-0.37 to +0.33), 35 days |
| model_consensus | development | 63719 | 4235 | 0.06646 | 0.06575 | -0.07 (-0.21 to +0.06), 35 days |
| robust_max_min | development | 63719 | 4141 | 0.06499 | 0.06495 | -0.16 (-0.41 to +0.07), 35 days |
| top5_joint (live) | final | 13375 | 1104 | 0.08254 | 0.07537 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13375 | 1068 | 0.07985 | 0.07529 | -0.28 (-0.52 to -0.06), 7 days |
| uncertainty_adjusted | final | 13375 | 1085 | 0.08112 | 0.0749 | -0.15 (-0.52 to +0.22), 7 days |
| diversified (cap 2) | final | 13375 | 1036 | 0.07746 | 0.07074 | -0.76 (-1.40 to -0.11), 7 days |
| diversified (cap 3) | final | 13375 | 1140 | 0.08523 | 0.07498 | +0.19 (-0.17 to +0.48), 7 days |
| winning_margin_first | final | 13375 | 1026 | 0.07671 | 0.07235 | -0.61 (-1.20 to +0.04), 7 days |
| model_consensus | final | 13375 | 1090 | 0.0815 | 0.07516 | -0.06 (-0.35 to +0.23), 7 days |
| robust_max_min | final | 13375 | 1089 | 0.08142 | 0.07436 | -0.11 (-0.42 to +0.24), 7 days |
| top5_joint (live) | all | 77094 | 5378 | 0.06976 | 0.06758 | +0.00 (+0.00 to +0.00), 42 days |
| calibrated_ranking (V47 grid) | all | 77094 | 5396 | 0.06999 | 0.0675 | +0.01 (-0.13 to +0.16), 42 days |
| uncertainty_adjusted | all | 77094 | 5308 | 0.06885 | 0.06712 | -0.09 (-0.26 to +0.07), 42 days |
| diversified (cap 2) | all | 77094 | 5080 | 0.06589 | 0.06333 | -0.52 (-0.82 to -0.23), 42 days |
| diversified (cap 3) | all | 77094 | 5450 | 0.07069 | 0.06718 | +0.02 (-0.10 to +0.14), 42 days |
| winning_margin_first | all | 77094 | 5234 | 0.06789 | 0.06504 | -0.12 (-0.43 to +0.20), 42 days |
| model_consensus | all | 77094 | 5325 | 0.06907 | 0.06738 | -0.07 (-0.19 to +0.05), 42 days |
| robust_max_min | all | 77094 | 5230 | 0.06784 | 0.06658 | -0.15 (-0.36 to +0.05), 42 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 30 | 12 | 1 / 2.17 | 4 / 3.884 | 0.0723 | +0.000 (+0.000 to +0.000), 30 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.211 | 0 / 0.379 | 0.0702 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 30 | 12 | 0 / 2.243 | 4 / 4.013 | 0.0748 | -0.033 (-0.100 to +0.000), 30 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.212 | 0 / 0.382 | 0.0706 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 42 | 0 | 4 / 5.419 | 7 / 9.586 | 0.129 | +0.067 (-0.067 to +0.200), 30 days |
| world_v49_rule | final | 7 | 0 | 0 / 1.059 | 0 / 1.833 | 0.1513 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 42 | 0 | 4 / 5.465 | 8 / 9.638 | 0.1301 | +0.067 (-0.067 to +0.200), 30 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.059 | 0 / 1.833 | 0.1513 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 36 | 6 | 4 / 3.687 | 10 / 6.558 | 0.1024 | +0.040 (-0.080 to +0.160), 25 days |
| world_8_books | final | 7 | 0 | 1 / 0.856 | 2 / 1.528 | 0.1223 | +0.000 (+0.000 to +0.000), 3 days |
| world_reliability | all | 42 | 0 | 3 / 5.277 | 8 / 9.375 | 0.1256 | +0.033 (-0.067 to +0.133), 30 days |
| world_reliability | final | 7 | 0 | 0 / 1.019 | 1 / 1.804 | 0.1456 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 42 | 0.09524 | 0.12902 | -3.38 (-10.83 to +6.39), 42 days |
| ranks 2-10 | 378 | 0.11376 | 0.1184 | -0.46 (-4.47 to +3.89), 42 days |
| ranks 11-100 | 3746 | 0.09664 | 0.10041 | -0.39 (-2.21 to +1.50), 42 days |
| rank 101+ | 262819 | 0.06815 | 0.06598 | +0.77 (-0.09 to +1.72), 41 days |

