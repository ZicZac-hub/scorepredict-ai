# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4102 (2026-11-19 to 2026-12-26). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4102 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 280.73 | 291 | 1.037 | 0.64 |
| 0-1 | 309.83 | 316 | 1.02 | 0.37 |
| 0-2 | 206.38 | 183 | 0.887 | -1.68 |
| 0-3 | 98.78 | 100 | 1.012 | 0.13 |
| 0-4 | 39.72 | 40 | 1.007 | 0.04 |
| 1-0 | 375.05 | 408 | 1.088 | 1.8 |
| 1-1 | 469.63 | 472 | 1.005 | 0.12 |
| 1-2 | 280.56 | 249 | 0.888 | -1.96 |
| 1-3 | 125.54 | 118 | 0.94 | -0.69 |
| 1-4 | 46.88 | 45 | 0.96 | -0.28 |
| 2-0 | 294.16 | 269 | 0.914 | -1.53 |
| 2-1 | 335.43 | 332 | 0.99 | -0.2 |
| 2-2 | 205.44 | 234 | 1.139 | 2.05 |
| 2-3 | 86.59 | 85 | 0.982 | -0.17 |
| 2-4 | 30.5 | 31 | 1.016 | 0.09 |
| 3-0 | 164.23 | 164 | 0.999 | -0.02 |
| 3-1 | 176.39 | 156 | 0.884 | -1.58 |
| 3-2 | 102.72 | 133 | 1.295 | 3.03 |
| 3-3 | 43.62 | 54 | 1.238 | 1.58 |
| 3-4 | 14.94 | 12 | 0.803 | -0.76 |
| 4-0 | 75.34 | 83 | 1.102 | 0.9 |
| 4-1 | 76.34 | 72 | 0.943 | -0.5 |
| 4-2 | 42.08 | 48 | 1.141 | 0.92 |
| 4-3 | 17.35 | 12 | 0.692 | -1.29 |
| 4-4 | 6.84 | 6 | 0.877 | -0.32 |
| other | 196.93 | 189 | 0.96 | -0.59 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 280.73 | 291 | 0.64 |
| 1 | 684.88 | 724 | 1.64 |
| 2 | 970.17 | 924 | -1.7 |
| 3 | 879.01 | 845 | -1.29 |
| 4 | 622.43 | 631 | 0.37 |
| 5 | 357.98 | 379 | 1.16 |
| 6+ | 306.8 | 308 | 0.07 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 750.36 | 763 | 0.51 |
| draw 2-2+ | 256.29 | 294 | 2.43 |
| home by 1 | 832.05 | 887 | 2.13 |
| home by 2 | 518.14 | 474 | -2.07 |
| home by 3 | 257.63 | 248 | -0.62 |
| home by 4+ | 179.18 | 176 | -0.24 |
| away by 1 | 693.21 | 665 | -1.18 |
| away by 2 | 366.46 | 337 | -1.61 |
| away by 3 | 156.74 | 155 | -0.14 |
| away by 4+ | 91.95 | 103 | 1.17 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 493 | 0.2741 | 0.213 | -3.05 |
| 0.3–0.4 | 2391 | 0.3494 | 0.3396 | -1.0 |
| 0.4–0.5 | 812 | 0.4389 | 0.4175 | -1.23 |
| 0.5–1.0 | 406 | 0.5992 | 0.5837 | -0.64 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1238 observed
* top 3: 0.3289 expected, 0.3303 observed
* top 5: 0.492 expected, 0.4895 observed
* top 7: 0.6206 expected, 0.6141 observed
* top 10: 0.7593 expected, 0.7647 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2707 | 3.02507 | 0.19918 | 0.4825 / 0.4988 | 0.07127 / 0.07041 | 204245 |
| v47_calibrated | 2707 | 3.02507 | 0.19918 | 0.4825 / 0.4988 | 0.07127 / 0.07041 | 204245 |
| v49_smoothed_v51_base | 2707 | 2.94922 | 0.19926 | 0.4799 / 0.4899 | 0.07047 / 0.06672 | 204245 |
| dixon_coles | 2707 | 2.94744 | 0.19937 | 0.4784 / 0.4817 | 0.06955 / 0.06333 | 204245 |
| bivariate_poisson | 2707 | 2.95184 | 0.1991 | 0.4791 / 0.4892 | 0.06733 / 0.06473 | 204245 |
| neg_binomial_dc | 2707 | 2.94756 | 0.19936 | 0.4765 / 0.4808 | 0.07037 / 0.06353 | 204245 |
| cell_recalibration | 2707 | 2.95235 | 0.19925 | 0.4777 / 0.4956 | 0.06655 / 0.06783 | 204245 |
| cell_recalibration_by_total_ml | 2707 | 2.95349 | 0.19937 | 0.4795 / 0.4951 | 0.06565 / 0.06918 | 204245 |
| league_total_hierarchical | 2707 | 2.95774 | 0.19934 | 0.4813 / 0.5021 | 0.06747 / 0.0703 | 204245 |
| subset_v51_base | 1754 | 2.95665 | 0.19997 | 0.4778 / 0.4863 | 0.0683 / 0.06444 | 92018 |
| v51_pooled_bugfix | 1754 | 2.95779 | 0.19994 | 0.4818 / 0.487 | 0.06842 / 0.06473 | 92018 |
| history_poisson_only | 1683 | 3.01259 | 0.20872 | 0.4528 / 0.4936 | 0.06018 / 0.06585 | 87899 |
| elo_only | 1683 | 3.01704 | 0.21276 | 0.4516 / 0.4759 | 0.05819 / 0.06173 | 87899 |
| venue_only | 1682 | 3.03114 | 0.20902 | 0.4578 / 0.5023 | 0.05571 / 0.06942 | 87899 |
| form_only | 1683 | 3.07944 | 0.21644 | 0.4379 / 0.5018 | 0.05616 / 0.06907 | 87899 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0760 (-0.1209 to -0.0346), 23 days; Bet 1 +0.14 (+0.01 to +0.28), 23 days
* v47_calibrated: log loss -0.0760 (-0.1209 to -0.0346), 23 days; Bet 1 +0.14 (+0.01 to +0.28), 23 days
* dixon_coles: log loss +0.0018 (-0.0012 to +0.0045), 23 days; Bet 1 -0.00 (-0.15 to +0.13), 23 days
* bivariate_poisson: log loss -0.0030 (-0.0072 to +0.0012), 23 days; Bet 1 -0.18 (-0.36 to -0.03), 23 days
* neg_binomial_dc: log loss +0.0019 (-0.0010 to +0.0046), 23 days; Bet 1 -0.03 (-0.23 to +0.16), 23 days
* cell_recalibration: log loss -0.0021 (-0.0068 to +0.0022), 23 days; Bet 1 -0.04 (-0.31 to +0.24), 23 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0079 to -0.0009), 23 days; Bet 1 -0.18 (-0.47 to +0.10), 23 days
* league_total_hierarchical: log loss -0.0124 (-0.0223 to -0.0042), 23 days; Bet 1 -0.06 (-0.41 to +0.29), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0023 (-0.0060 to +0.0009), 23 days; Bet 1 +0.10 (-0.12 to +0.35), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0703 (-0.1034 to -0.0400), 23 days; Bet 1 +1.04 (-0.10 to +2.45), 11 days
* elo_only (games with V51 evidence only): log loss -0.0752 (-0.1111 to -0.0432), 23 days; Bet 1 +0.65 (-0.74 to +2.18), 11 days
* venue_only (games with V51 evidence only): log loss -0.0903 (-0.1272 to -0.0588), 23 days; Bet 1 +0.42 (-0.84 to +1.70), 11 days
* form_only (games with V51 evidence only): log loss -0.1539 (-0.1982 to -0.1126), 23 days; Bet 1 -0.20 (-1.51 to +1.32), 11 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 861 | 3.0002 | 0.20432 | 0.5157 / 0.5147 | 0.05837 / 0.0697 | 71729 |
| v47_calibrated | 861 | 3.0002 | 0.20432 | 0.5157 / 0.5147 | 0.05837 / 0.0697 | 71729 |
| v49_smoothed_v51_base | 861 | 2.88868 | 0.20425 | 0.5099 / 0.5074 | 0.05929 / 0.06667 | 71729 |
| dixon_coles | 861 | 2.88571 | 0.20422 | 0.5134 / 0.5003 | 0.05926 / 0.06381 | 71729 |
| bivariate_poisson | 861 | 2.88097 | 0.20411 | 0.5064 / 0.5079 | 0.05947 / 0.06507 | 71729 |
| neg_binomial_dc | 861 | 2.88651 | 0.2042 | 0.5122 / 0.5004 | 0.05823 / 0.06433 | 71729 |
| cell_recalibration | 861 | 2.88801 | 0.20452 | 0.5087 / 0.5088 | 0.0578 / 0.06844 | 71729 |
| cell_recalibration_by_total_ml | 861 | 2.89139 | 0.2045 | 0.511 / 0.5083 | 0.05808 / 0.06957 | 71729 |
| league_total_hierarchical | 861 | 2.89871 | 0.20426 | 0.5122 / 0.5096 | 0.05906 / 0.06703 | 71729 |
| subset_v51_base | 843 | 2.8981 | 0.20468 | 0.5065 / 0.5054 | 0.05884 / 0.06651 | 71174 |
| v51_pooled_bugfix | 843 | 2.89762 | 0.20481 | 0.5018 / 0.5038 | 0.05853 / 0.06732 | 71174 |
| history_poisson_only | 843 | 2.92788 | 0.21241 | 0.484 / 0.5151 | 0.05193 / 0.06872 | 71174 |
| elo_only | 843 | 2.9318 | 0.2149 | 0.4828 / 0.4976 | 0.05179 / 0.06444 | 71174 |
| venue_only | 842 | 2.96738 | 0.2162 | 0.4846 / 0.5257 | 0.05129 / 0.07257 | 70852 |
| form_only | 843 | 2.97163 | 0.21502 | 0.4721 / 0.5167 | 0.04707 / 0.0705 | 71174 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0726 (-0.1533 to -0.0087), 7 days; Bet 1 +0.16 (-0.29 to +0.68), 7 days
* v47_calibrated: log loss -0.0726 (-0.1533 to -0.0087), 7 days; Bet 1 +0.16 (-0.29 to +0.68), 7 days
* dixon_coles: log loss +0.0002 (-0.0037 to +0.0041), 7 days; Bet 1 +0.03 (-0.05 to +0.13), 7 days
* bivariate_poisson: log loss +0.0046 (-0.0017 to +0.0097), 7 days; Bet 1 -0.29 (-0.63 to +0.06), 7 days
* neg_binomial_dc: log loss -0.0010 (-0.0062 to +0.0035), 7 days; Bet 1 +0.14 (-0.22 to +0.53), 7 days
* cell_recalibration: log loss +0.0017 (-0.0033 to +0.0072), 7 days; Bet 1 -0.14 (-0.94 to +0.76), 7 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0101 to +0.0016), 7 days; Bet 1 -0.68 (-1.48 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0032 (-0.0154 to +0.0105), 7 days; Bet 1 -0.03 (-0.53 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0001 (-0.0034 to +0.0037), 7 days; Bet 1 +0.18 (-0.00 to +0.34), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0261 (-0.0664 to +0.0247), 7 days; Bet 1 -0.85 (-2.61 to +1.26), 7 days
* elo_only (games with V51 evidence only): log loss -0.0299 (-0.0642 to +0.0112), 7 days; Bet 1 -0.85 (-2.49 to +0.75), 7 days
* venue_only (games with V51 evidence only): log loss -0.0711 (-0.1240 to -0.0068), 7 days; Bet 1 -1.38 (-3.71 to +1.41), 6 days
* form_only (games with V51 evidence only): log loss -0.0531 (-0.0822 to -0.0217), 7 days; Bet 1 -0.60 (-2.15 to +0.85), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3568 | 3.01906 | 0.20042 | 0.4905 / 0.5026 | 0.06792 / 0.07022 | 275974 |
| v47_calibrated | 3568 | 3.01906 | 0.20042 | 0.4905 / 0.5026 | 0.06792 / 0.07022 | 275974 |
| v49_smoothed_v51_base | 3568 | 2.93461 | 0.20046 | 0.4871 / 0.4941 | 0.06757 / 0.06671 | 275974 |
| dixon_coles | 3568 | 2.93254 | 0.20054 | 0.4868 / 0.4861 | 0.06688 / 0.06346 | 275974 |
| bivariate_poisson | 3568 | 2.93474 | 0.20031 | 0.4857 / 0.4937 | 0.06529 / 0.06482 | 275974 |
| neg_binomial_dc | 3568 | 2.93283 | 0.20053 | 0.4851 / 0.4855 | 0.06721 / 0.06374 | 275974 |
| cell_recalibration | 3568 | 2.93682 | 0.20052 | 0.4851 / 0.4988 | 0.06428 / 0.06799 | 275974 |
| cell_recalibration_by_total_ml | 3568 | 2.93851 | 0.20061 | 0.4871 / 0.4983 | 0.06368 / 0.06928 | 275974 |
| league_total_hierarchical | 3568 | 2.94349 | 0.20053 | 0.4888 / 0.5039 | 0.06529 / 0.06945 | 275974 |
| subset_v51_base | 2597 | 2.93764 | 0.2015 | 0.4871 / 0.4925 | 0.06418 / 0.06535 | 163192 |
| v51_pooled_bugfix | 2597 | 2.93826 | 0.20152 | 0.4883 / 0.4924 | 0.06411 / 0.06586 | 163192 |
| history_poisson_only | 2526 | 2.98432 | 0.20995 | 0.4632 / 0.5008 | 0.05649 / 0.06713 | 159073 |
| elo_only | 2526 | 2.98859 | 0.21347 | 0.462 / 0.4832 | 0.05533 / 0.06294 | 159073 |
| venue_only | 2524 | 3.00987 | 0.21141 | 0.4667 / 0.5101 | 0.05374 / 0.07083 | 158751 |
| form_only | 2526 | 3.04346 | 0.21596 | 0.4493 / 0.5068 | 0.05209 / 0.06971 | 159073 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0752 (-0.1154 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* v47_calibrated: log loss -0.0752 (-0.1154 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* dixon_coles: log loss +0.0014 (-0.0009 to +0.0038), 30 days; Bet 1 +0.00 (-0.11 to +0.11), 30 days
* bivariate_poisson: log loss -0.0012 (-0.0050 to +0.0024), 30 days; Bet 1 -0.21 (-0.37 to -0.06), 30 days
* neg_binomial_dc: log loss +0.0012 (-0.0013 to +0.0037), 30 days; Bet 1 +0.01 (-0.17 to +0.18), 30 days
* cell_recalibration: log loss -0.0012 (-0.0051 to +0.0024), 30 days; Bet 1 -0.06 (-0.35 to +0.25), 30 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0074 to -0.0014), 30 days; Bet 1 -0.30 (-0.61 to +0.02), 30 days
* league_total_hierarchical: log loss -0.0103 (-0.0180 to -0.0030), 30 days; Bet 1 -0.06 (-0.34 to +0.24), 30 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0046 to +0.0009), 30 days; Bet 1 +0.12 (-0.06 to +0.31), 30 days
* history_poisson_only (games with V51 evidence only): log loss -0.0600 (-0.0882 to -0.0325), 30 days; Bet 1 +0.30 (-0.81 to +1.51), 18 days
* elo_only (games with V51 evidence only): log loss -0.0646 (-0.0945 to -0.0368), 30 days; Bet 1 +0.07 (-1.04 to +1.27), 18 days
* venue_only (games with V51 evidence only): log loss -0.0858 (-0.1169 to -0.0559), 30 days; Bet 1 -0.21 (-1.50 to +1.08), 17 days
* form_only (games with V51 evidence only): log loss -0.1304 (-0.1693 to -0.0956), 30 days; Bet 1 -0.36 (-1.35 to +0.73), 18 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 57409 | 3820 | 0.06654 | 0.06554 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | development | 57409 | 3857 | 0.06718 | 0.06546 | -0.00 (-0.16 to +0.14), 31 days |
| uncertainty_adjusted | development | 57409 | 3785 | 0.06593 | 0.06506 | -0.07 (-0.28 to +0.15), 31 days |
| diversified (cap 2) | development | 57409 | 3611 | 0.0629 | 0.06137 | -0.46 (-0.82 to -0.13), 31 days |
| diversified (cap 3) | development | 57409 | 3847 | 0.06701 | 0.06512 | -0.02 (-0.16 to +0.11), 31 days |
| winning_margin_first | development | 57409 | 3677 | 0.06405 | 0.06309 | -0.20 (-0.56 to +0.16), 31 days |
| model_consensus | development | 57409 | 3800 | 0.06619 | 0.06534 | -0.05 (-0.20 to +0.10), 31 days |
| robust_max_min | development | 57409 | 3712 | 0.06466 | 0.06451 | -0.14 (-0.42 to +0.14), 31 days |
| top5_joint (live) | final | 10708 | 893 | 0.0834 | 0.07443 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10708 | 879 | 0.08209 | 0.07436 | +0.10 (-0.39 to +0.66), 7 days |
| uncertainty_adjusted | final | 10708 | 869 | 0.08115 | 0.07402 | -0.17 (-0.55 to +0.19), 7 days |
| diversified (cap 2) | final | 10708 | 858 | 0.08013 | 0.06993 | -0.63 (-1.26 to -0.06), 7 days |
| diversified (cap 3) | final | 10708 | 903 | 0.08433 | 0.07407 | -0.01 (-0.30 to +0.26), 7 days |
| winning_margin_first | final | 10708 | 892 | 0.0833 | 0.07174 | +0.13 (-0.84 to +1.08), 7 days |
| model_consensus | final | 10708 | 878 | 0.08199 | 0.07424 | -0.10 (-0.36 to +0.17), 7 days |
| robust_max_min | final | 10708 | 853 | 0.07966 | 0.07358 | -0.34 (-0.54 to -0.16), 7 days |
| top5_joint (live) | all | 68117 | 4713 | 0.06919 | 0.06694 | +0.00 (+0.00 to +0.00), 38 days |
| calibrated_ranking (V47 grid) | all | 68117 | 4736 | 0.06953 | 0.06686 | +0.02 (-0.14 to +0.17), 38 days |
| uncertainty_adjusted | all | 68117 | 4654 | 0.06832 | 0.06647 | -0.09 (-0.27 to +0.10), 38 days |
| diversified (cap 2) | all | 68117 | 4469 | 0.06561 | 0.06272 | -0.49 (-0.82 to -0.21), 38 days |
| diversified (cap 3) | all | 68117 | 4750 | 0.06973 | 0.06653 | -0.01 (-0.14 to +0.11), 38 days |
| winning_margin_first | all | 68117 | 4569 | 0.06708 | 0.06445 | -0.14 (-0.48 to +0.19), 38 days |
| model_consensus | all | 68117 | 4678 | 0.06868 | 0.06674 | -0.06 (-0.19 to +0.07), 38 days |
| robust_max_min | all | 68117 | 4565 | 0.06702 | 0.06594 | -0.17 (-0.41 to +0.06), 38 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 11 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.371 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 27 | 11 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.371 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 38 | 0 | 4 / 4.815 | 7 / 8.549 | 0.1267 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.973 | 0 / 1.72 | 0.139 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 38 | 0 | 4 / 4.861 | 8 / 8.601 | 0.1279 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.983 | 0 / 1.728 | 0.1405 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 32 | 6 | 4 / 3.208 | 9 / 5.696 | 0.1003 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 4 | 3 | 1 / 0.442 | 2 / 0.781 | 0.1104 | – |
| world_reliability | all | 38 | 0 | 3 / 4.693 | 7 / 8.333 | 0.1235 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.947 | 0 / 1.668 | 0.1352 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 38 | 0.10526 | 0.1267 | -2.14 (-10.30 to +8.56), 38 days |
| ranks 2-10 | 342 | 0.12573 | 0.11598 | +0.98 (-3.24 to +5.61), 38 days |
| ranks 11-100 | 3386 | 0.09864 | 0.098 | +0.05 (-1.89 to +2.13), 38 days |
| rank 101+ | 240475 | 0.06819 | 0.06567 | +0.83 (-0.13 to +1.85), 37 days |

