# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3401 (2026-11-19 to 2026-12-16). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3401 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 223.58 | 249 | 1.114 | 1.77 |
| 0-1 | 251.21 | 253 | 1.007 | 0.12 |
| 0-2 | 169.48 | 151 | 0.891 | -1.47 |
| 0-3 | 81.92 | 79 | 0.964 | -0.33 |
| 0-4 | 33.08 | 26 | 0.786 | -1.25 |
| 1-0 | 304.67 | 337 | 1.106 | 1.95 |
| 1-1 | 384.7 | 404 | 1.05 | 1.05 |
| 1-2 | 233.65 | 212 | 0.907 | -1.47 |
| 1-3 | 105.59 | 103 | 0.975 | -0.26 |
| 1-4 | 39.58 | 34 | 0.859 | -0.9 |
| 2-0 | 242.77 | 208 | 0.857 | -2.33 |
| 2-1 | 279.74 | 276 | 0.987 | -0.23 |
| 2-2 | 173.38 | 184 | 1.061 | 0.83 |
| 2-3 | 73.7 | 65 | 0.882 | -1.03 |
| 2-4 | 26.07 | 27 | 1.036 | 0.18 |
| 3-0 | 137.24 | 144 | 1.049 | 0.59 |
| 3-1 | 149.13 | 142 | 0.952 | -0.6 |
| 3-2 | 87.69 | 109 | 1.243 | 2.31 |
| 3-3 | 37.37 | 44 | 1.177 | 1.09 |
| 3-4 | 12.91 | 7 | 0.542 | -1.65 |
| 4-0 | 63.35 | 72 | 1.137 | 1.11 |
| 4-1 | 64.95 | 62 | 0.955 | -0.37 |
| 4-2 | 36.06 | 42 | 1.165 | 1.0 |
| 4-3 | 14.99 | 10 | 0.667 | -1.29 |
| 4-4 | 5.99 | 4 | 0.668 | -0.81 |
| other | 168.2 | 157 | 0.933 | -0.9 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 223.58 | 249 | 1.76 |
| 1 | 555.88 | 590 | 1.58 |
| 2 | 796.95 | 763 | -1.37 |
| 3 | 732.55 | 711 | -0.9 |
| 4 | 524.53 | 527 | 0.12 |
| 5 | 303.88 | 303 | -0.05 |
| 6+ | 263.63 | 258 | -0.36 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 608.28 | 653 | 2.0 |
| draw 2-2+ | 217.14 | 232 | 1.04 |
| home by 1 | 688.49 | 733 | 1.9 |
| home by 2 | 432.75 | 395 | -1.94 |
| home by 3 | 216.95 | 214 | -0.21 |
| home by 4+ | 151.4 | 156 | 0.38 |
| away by 1 | 572.7 | 540 | -1.5 |
| away by 2 | 304.66 | 285 | -1.18 |
| away by 3 | 131.07 | 121 | -0.9 |
| away by 4+ | 77.55 | 72 | -0.64 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 248 | 0.2783 | 0.2097 | -2.41 |
| 0.3–0.4 | 2125 | 0.349 | 0.3299 | -1.85 |
| 0.4–0.5 | 687 | 0.4388 | 0.4221 | -0.88 |
| 0.5–1.0 | 341 | 0.5934 | 0.5865 | -0.26 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1227 expected, 0.1258 observed
* top 3: 0.3229 expected, 0.3331 observed
* top 5: 0.4843 expected, 0.4949 observed
* top 7: 0.6128 expected, 0.6131 observed
* top 10: 0.7529 expected, 0.7683 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1989 | 3.00113 | 0.19827 | 0.4992 / 0.5036 | 0.07421 / 0.07269 | 207980 |
| v47_calibrated | 1989 | 3.00238 | 0.19837 | 0.4992 / 0.4956 | 0.07446 / 0.06959 | 207980 |
| v49_smoothed_v51_base | 1989 | 2.93666 | 0.19846 | 0.4937 / 0.4859 | 0.07332 / 0.06596 | 207980 |
| dixon_coles | 1989 | 2.93393 | 0.1986 | 0.4887 / 0.4771 | 0.07169 / 0.06274 | 207980 |
| bivariate_poisson | 1989 | 2.93581 | 0.19835 | 0.4912 / 0.4846 | 0.07088 / 0.06408 | 207980 |
| neg_binomial_dc | 1989 | 2.93379 | 0.19852 | 0.4897 / 0.4767 | 0.07276 / 0.06342 | 207980 |
| cell_recalibration | 1989 | 2.94094 | 0.19859 | 0.4877 / 0.496 | 0.06877 / 0.06781 | 207980 |
| cell_recalibration_by_total_ml | 1989 | 2.9416 | 0.19869 | 0.4882 / 0.496 | 0.06872 / 0.0697 | 207980 |
| league_total_hierarchical | 1989 | 2.94129 | 0.19849 | 0.4897 / 0.5022 | 0.073 / 0.07043 | 207980 |
| subset_v51_base | 1743 | 2.93235 | 0.19815 | 0.5026 / 0.4859 | 0.07409 / 0.0661 | 194576 |
| v51_pooled_bugfix | 1743 | 2.9313 | 0.19789 | 0.502 / 0.486 | 0.07435 / 0.06614 | 194576 |
| history_poisson_only | 856 | 3.001 | 0.20757 | 0.4603 / 0.4933 | 0.06598 / 0.06783 | 37405 |
| elo_only | 856 | 3.01042 | 0.21346 | 0.4556 / 0.4659 | 0.05962 / 0.06003 | 37405 |
| venue_only | 854 | 3.01091 | 0.20755 | 0.4649 / 0.5013 | 0.06768 / 0.071 | 37117 |
| form_only | 856 | 3.05795 | 0.21663 | 0.4439 / 0.5019 | 0.059 / 0.07252 | 37405 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0578 (-0.1162 to -0.0129), 13 days; Bet 1 +0.16 (+0.05 to +0.28), 13 days
* v47_calibrated: log loss -0.0589 (-0.1180 to -0.0141), 13 days; Bet 1 +0.17 (+0.04 to +0.31), 13 days
* dixon_coles: log loss +0.0020 (-0.0017 to +0.0055), 13 days; Bet 1 -0.11 (-0.29 to +0.03), 13 days
* bivariate_poisson: log loss -0.0011 (-0.0062 to +0.0041), 13 days; Bet 1 -0.23 (-0.53 to +0.06), 13 days
* neg_binomial_dc: log loss +0.0020 (-0.0017 to +0.0059), 13 days; Bet 1 -0.09 (-0.36 to +0.17), 13 days
* cell_recalibration: log loss -0.0060 (-0.0124 to -0.0013), 13 days; Bet 1 -0.34 (-0.64 to -0.04), 13 days
* cell_recalibration_by_total_ml: log loss -0.0065 (-0.0120 to -0.0018), 13 days; Bet 1 -0.27 (-0.74 to +0.14), 13 days
* league_total_hierarchical: log loss -0.0075 (-0.0161 to +0.0007), 13 days; Bet 1 +0.01 (-0.45 to +0.49), 13 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0014 (-0.0059 to +0.0027), 13 days; Bet 1 +0.48 (-0.06 to +1.08), 13 days
* history_poisson_only (games with V51 evidence only): log loss -0.0617 (-0.0961 to -0.0267), 13 days; Bet 1 -1.63 (-4.25 to +0.95), 6 days
* elo_only (games with V51 evidence only): log loss -0.0759 (-0.1191 to -0.0374), 13 days; Bet 1 -2.28 (-5.19 to -0.24), 6 days
* venue_only (games with V51 evidence only): log loss -0.0714 (-0.1014 to -0.0398), 13 days; Bet 1 -2.01 (-4.99 to +0.40), 6 days
* form_only (games with V51 evidence only): log loss -0.1252 (-0.1634 to -0.0885), 13 days; Bet 1 -2.91 (-6.47 to -0.45), 6 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 876 | 2.99364 | 0.19724 | 0.4954 / 0.5009 | 0.07423 / 0.06867 | 68863 |
| v47_calibrated | 876 | 2.9945 | 0.19727 | 0.4954 / 0.4939 | 0.07413 / 0.0665 | 68863 |
| v49_smoothed_v51_base | 876 | 2.90915 | 0.19739 | 0.4909 / 0.487 | 0.07341 / 0.06381 | 68863 |
| dixon_coles | 876 | 2.90746 | 0.19755 | 0.4909 / 0.4804 | 0.0739 / 0.06131 | 68863 |
| bivariate_poisson | 876 | 2.91245 | 0.19718 | 0.4943 / 0.4875 | 0.07068 / 0.06241 | 68863 |
| neg_binomial_dc | 876 | 2.90837 | 0.19758 | 0.4954 / 0.4779 | 0.07391 / 0.06015 | 68863 |
| cell_recalibration | 876 | 2.90947 | 0.19703 | 0.4932 / 0.4951 | 0.07169 / 0.06804 | 68863 |
| cell_recalibration_by_total_ml | 876 | 2.91448 | 0.19721 | 0.4954 / 0.4959 | 0.07034 / 0.07011 | 68863 |
| league_total_hierarchical | 876 | 2.92434 | 0.19734 | 0.4909 / 0.4991 | 0.06552 / 0.06741 | 68863 |
| subset_v51_base | 875 | 2.90833 | 0.19748 | 0.4914 / 0.4871 | 0.07346 / 0.06382 | 68809 |
| v51_pooled_bugfix | 875 | 2.90835 | 0.19774 | 0.4926 / 0.4911 | 0.07255 / 0.06474 | 68809 |
| history_poisson_only | 796 | 2.97451 | 0.20796 | 0.4623 / 0.4958 | 0.06633 / 0.06628 | 63460 |
| elo_only | 796 | 2.97173 | 0.20917 | 0.4636 / 0.4782 | 0.06368 / 0.06174 | 63460 |
| venue_only | 794 | 3.00064 | 0.20881 | 0.4685 / 0.5058 | 0.05881 / 0.07062 | 63187 |
| form_only | 796 | 3.02953 | 0.21439 | 0.4472 / 0.503 | 0.06009 / 0.06923 | 63460 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0785 (-0.1546 to -0.0146), 7 days; Bet 1 -0.02 (-0.16 to +0.09), 7 days
* v47_calibrated: log loss -0.0785 (-0.1544 to -0.0153), 7 days; Bet 1 -0.04 (-0.17 to +0.10), 7 days
* dixon_coles: log loss +0.0026 (-0.0007 to +0.0060), 7 days; Bet 1 +0.02 (-0.08 to +0.11), 7 days
* bivariate_poisson: log loss -0.0023 (-0.0088 to +0.0035), 7 days; Bet 1 -0.05 (-0.26 to +0.17), 7 days
* neg_binomial_dc: log loss +0.0028 (-0.0006 to +0.0062), 7 days; Bet 1 +0.01 (-0.16 to +0.18), 7 days
* cell_recalibration: log loss +0.0006 (-0.0084 to +0.0098), 7 days; Bet 1 +0.10 (-0.28 to +0.57), 7 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0135 to +0.0035), 7 days; Bet 1 -0.45 (-1.07 to +0.15), 7 days
* league_total_hierarchical: log loss -0.0141 (-0.0251 to -0.0024), 7 days; Bet 1 -0.42 (-0.85 to +0.00), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0004 (-0.0074 to +0.0051), 7 days; Bet 1 +0.02 (-0.23 to +0.29), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0649 (-0.1282 to -0.0172), 7 days; Bet 1 -1.10 (-1.10 to -1.10), 1 days
* elo_only (games with V51 evidence only): log loss -0.0656 (-0.1360 to -0.0117), 7 days; Bet 1 +1.65 (+1.65 to +1.65), 1 days
* venue_only (games with V51 evidence only): log loss -0.0920 (-0.1611 to -0.0411), 7 days; Bet 1 +0.94 (+0.94 to +0.94), 1 days
* form_only (games with V51 evidence only): log loss -0.1482 (-0.2336 to -0.0742), 7 days; Bet 1 -2.04 (-2.04 to -2.04), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2865 | 2.99884 | 0.19796 | 0.4981 / 0.5028 | 0.07422 / 0.07169 | 276843 |
| v47_calibrated | 2865 | 2.99997 | 0.19803 | 0.4981 / 0.4951 | 0.07438 / 0.06882 | 276843 |
| v49_smoothed_v51_base | 2865 | 2.92825 | 0.19814 | 0.4928 / 0.4862 | 0.07334 / 0.06542 | 276843 |
| dixon_coles | 2865 | 2.92584 | 0.19828 | 0.4894 / 0.4781 | 0.07224 / 0.06238 | 276843 |
| bivariate_poisson | 2865 | 2.92867 | 0.19799 | 0.4921 / 0.4855 | 0.07083 / 0.06367 | 276843 |
| neg_binomial_dc | 2865 | 2.92602 | 0.19824 | 0.4914 / 0.4771 | 0.07305 / 0.06261 | 276843 |
| cell_recalibration | 2865 | 2.93132 | 0.19811 | 0.4894 / 0.4957 | 0.06949 / 0.06787 | 276843 |
| cell_recalibration_by_total_ml | 2865 | 2.93331 | 0.19824 | 0.4904 / 0.4959 | 0.06912 / 0.0698 | 276843 |
| league_total_hierarchical | 2865 | 2.93611 | 0.19814 | 0.4901 / 0.5012 | 0.07114 / 0.06968 | 276843 |
| subset_v51_base | 2618 | 2.92432 | 0.19793 | 0.4989 / 0.4863 | 0.07393 / 0.0655 | 263385 |
| v51_pooled_bugfix | 2618 | 2.92363 | 0.19784 | 0.4989 / 0.4877 | 0.07388 / 0.06577 | 263385 |
| history_poisson_only | 1652 | 2.98824 | 0.20776 | 0.4613 / 0.4945 | 0.0662 / 0.06686 | 100865 |
| elo_only | 1652 | 2.99178 | 0.21139 | 0.4594 / 0.4719 | 0.06217 / 0.06111 | 100865 |
| venue_only | 1648 | 3.00596 | 0.20815 | 0.4666 / 0.5035 | 0.06209 / 0.07076 | 100304 |
| form_only | 1652 | 3.04425 | 0.21555 | 0.4455 / 0.5024 | 0.05968 / 0.07045 | 100865 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0650 (-0.1093 to -0.0260), 20 days; Bet 1 +0.10 (+0.00 to +0.20), 20 days
* v47_calibrated: log loss -0.0657 (-0.1098 to -0.0267), 20 days; Bet 1 +0.10 (-0.01 to +0.21), 20 days
* dixon_coles: log loss +0.0022 (-0.0006 to +0.0047), 20 days; Bet 1 -0.07 (-0.20 to +0.04), 20 days
* bivariate_poisson: log loss -0.0016 (-0.0056 to +0.0024), 20 days; Bet 1 -0.17 (-0.39 to +0.03), 20 days
* neg_binomial_dc: log loss +0.0023 (-0.0005 to +0.0050), 20 days; Bet 1 -0.05 (-0.25 to +0.12), 20 days
* cell_recalibration: log loss -0.0037 (-0.0090 to +0.0011), 20 days; Bet 1 -0.19 (-0.44 to +0.08), 20 days
* cell_recalibration_by_total_ml: log loss -0.0060 (-0.0107 to -0.0016), 20 days; Bet 1 -0.33 (-0.71 to +0.02), 20 days
* league_total_hierarchical: log loss -0.0098 (-0.0167 to -0.0030), 20 days; Bet 1 -0.14 (-0.47 to +0.22), 20 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0010 (-0.0048 to +0.0023), 20 days; Bet 1 +0.32 (-0.03 to +0.75), 20 days
* history_poisson_only (games with V51 evidence only): log loss -0.0628 (-0.0940 to -0.0348), 20 days; Bet 1 -1.56 (-3.96 to +0.97), 7 days
* elo_only (games with V51 evidence only): log loss -0.0723 (-0.1073 to -0.0413), 20 days; Bet 1 -1.72 (-4.42 to +0.29), 7 days
* venue_only (games with V51 evidence only): log loss -0.0786 (-0.1095 to -0.0508), 20 days; Bet 1 -1.59 (-4.38 to +0.54), 7 days
* form_only (games with V51 evidence only): log loss -0.1332 (-0.1728 to -0.0979), 20 days; Bet 1 -2.79 (-5.91 to -0.65), 7 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 41951 | 2856 | 0.06808 | 0.06382 | +0.00 (+0.00 to +0.00), 21 days |
| calibrated_ranking (V47 grid) | development | 41951 | 2876 | 0.06856 | 0.06372 | -0.03 (-0.19 to +0.12), 21 days |
| uncertainty_adjusted | development | 41951 | 2847 | 0.06786 | 0.06337 | -0.03 (-0.29 to +0.23), 21 days |
| diversified (cap 2) | development | 41951 | 2714 | 0.06469 | 0.05979 | -0.50 (-1.07 to -0.01), 21 days |
| diversified (cap 3) | development | 41951 | 2852 | 0.06798 | 0.06341 | -0.11 (-0.36 to +0.10), 21 days |
| winning_margin_first | development | 41951 | 2778 | 0.06622 | 0.06146 | -0.22 (-0.58 to +0.15), 21 days |
| model_consensus | development | 41951 | 2844 | 0.06779 | 0.06365 | -0.09 (-0.30 to +0.08), 21 days |
| robust_max_min | development | 41951 | 2809 | 0.06696 | 0.06286 | -0.10 (-0.41 to +0.22), 21 days |
| top5_joint (live) | final | 14271 | 876 | 0.06138 | 0.066 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 14271 | 865 | 0.06061 | 0.06593 | -0.08 (-0.20 to +0.05), 7 days |
| uncertainty_adjusted | final | 14271 | 841 | 0.05893 | 0.06561 | -0.19 (-0.52 to +0.19), 7 days |
| diversified (cap 2) | final | 14271 | 791 | 0.05543 | 0.06191 | -0.56 (-0.86 to -0.26), 7 days |
| diversified (cap 3) | final | 14271 | 869 | 0.06089 | 0.06562 | +0.01 (-0.25 to +0.30), 7 days |
| winning_margin_first | final | 14271 | 867 | 0.06075 | 0.06364 | -0.02 (-0.62 to +0.52), 7 days |
| model_consensus | final | 14271 | 857 | 0.06005 | 0.06583 | -0.09 (-0.30 to +0.13), 7 days |
| robust_max_min | final | 14271 | 831 | 0.05823 | 0.06509 | -0.26 (-0.68 to +0.22), 7 days |
| top5_joint (live) | all | 56222 | 3732 | 0.06638 | 0.06438 | +0.00 (+0.00 to +0.00), 28 days |
| calibrated_ranking (V47 grid) | all | 56222 | 3741 | 0.06654 | 0.06428 | -0.04 (-0.18 to +0.08), 28 days |
| uncertainty_adjusted | all | 56222 | 3688 | 0.0656 | 0.06394 | -0.07 (-0.30 to +0.15), 28 days |
| diversified (cap 2) | all | 56222 | 3505 | 0.06234 | 0.06033 | -0.51 (-0.94 to -0.13), 28 days |
| diversified (cap 3) | all | 56222 | 3721 | 0.06618 | 0.06397 | -0.08 (-0.29 to +0.10), 28 days |
| winning_margin_first | all | 56222 | 3645 | 0.06483 | 0.06201 | -0.17 (-0.48 to +0.15), 28 days |
| model_consensus | all | 56222 | 3701 | 0.06583 | 0.0642 | -0.09 (-0.26 to +0.05), 28 days |
| robust_max_min | all | 56222 | 3640 | 0.06474 | 0.06342 | -0.14 (-0.41 to +0.14), 28 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 22 | 6 | 1 / 1.563 | 4 / 2.814 | 0.071 | +0.000 (+0.000 to +0.000), 22 days |
| big_v49_rule | final | 6 | 1 | 0 / 0.433 | 0 / 0.781 | 0.0722 | +0.000 (+0.000 to +0.000), 6 days |
| big_no_20_rule | all | 22 | 6 | 0 / 1.598 | 4 / 2.876 | 0.0726 | -0.045 (-0.136 to +0.000), 22 days |
| big_no_20_rule | final | 6 | 1 | 0 / 0.45 | 0 / 0.803 | 0.0749 | +0.000 (+0.000 to +0.000), 6 days |
| world_v49_rule | all | 28 | 0 | 4 / 3.209 | 9 / 5.749 | 0.1146 | +0.091 (-0.091 to +0.273), 22 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.89 | 2 / 1.56 | 0.1272 | +0.000 (+0.000 to +0.000), 6 days |
| world_no_20_rule | all | 28 | 0 | 1 / 3.232 | 6 / 5.781 | 0.1154 | +0.000 (-0.136 to +0.136), 22 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.89 | 2 / 1.56 | 0.1272 | +0.000 (+0.000 to +0.000), 6 days |
| world_8_books | all | 27 | 1 | 2 / 2.513 | 4 / 4.51 | 0.0931 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 7 | 0 | 1 / 0.701 | 2 / 1.24 | 0.1002 | +0.167 (+0.000 to +0.500), 6 days |
| world_reliability | all | 28 | 0 | 5 / 3.161 | 9 / 5.662 | 0.1129 | +0.136 (-0.045 to +0.318), 22 days |
| world_reliability | final | 7 | 0 | 0 / 0.876 | 2 / 1.549 | 0.1251 | +0.000 (+0.000 to +0.000), 6 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 28 | 0.14286 | 0.1146 | +2.83 (-8.24 to +17.10), 28 days |
| ranks 2-10 | 252 | 0.15079 | 0.10541 | +4.54 (-1.23 to +10.86), 28 days |
| ranks 11-100 | 2486 | 0.10418 | 0.09098 | +1.26 (-1.04 to +3.53), 28 days |
| rank 101+ | 239110 | 0.07491 | 0.06467 | +0.89 (-0.16 to +2.08), 27 days |

