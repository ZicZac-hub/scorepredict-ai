# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4312 (2026-11-19 to 2026-12-27). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4312 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 294.94 | 310 | 1.051 | 0.91 |
| 0-1 | 325.67 | 326 | 1.001 | 0.02 |
| 0-2 | 216.9 | 200 | 0.922 | -1.19 |
| 0-3 | 103.79 | 106 | 1.021 | 0.22 |
| 0-4 | 41.69 | 42 | 1.008 | 0.05 |
| 1-0 | 394.14 | 419 | 1.063 | 1.32 |
| 1-1 | 493.4 | 495 | 1.003 | 0.08 |
| 1-2 | 294.97 | 264 | 0.895 | -1.88 |
| 1-3 | 132.0 | 125 | 0.947 | -0.62 |
| 1-4 | 49.28 | 47 | 0.954 | -0.33 |
| 2-0 | 309.21 | 282 | 0.912 | -1.62 |
| 2-1 | 352.74 | 350 | 0.992 | -0.15 |
| 2-2 | 216.09 | 246 | 1.138 | 2.09 |
| 2-3 | 91.11 | 91 | 0.999 | -0.01 |
| 2-4 | 32.09 | 32 | 0.997 | -0.02 |
| 3-0 | 172.67 | 177 | 1.025 | 0.34 |
| 3-1 | 185.65 | 165 | 0.889 | -1.56 |
| 3-2 | 108.17 | 138 | 1.276 | 2.91 |
| 3-3 | 45.93 | 54 | 1.176 | 1.2 |
| 3-4 | 15.73 | 13 | 0.826 | -0.69 |
| 4-0 | 79.18 | 84 | 1.061 | 0.55 |
| 4-1 | 80.39 | 75 | 0.933 | -0.61 |
| 4-2 | 44.34 | 50 | 1.128 | 0.86 |
| 4-3 | 18.29 | 13 | 0.711 | -1.24 |
| 4-4 | 7.19 | 7 | 0.973 | -0.07 |
| other | 206.42 | 201 | 0.974 | -0.39 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 294.94 | 310 | 0.91 |
| 1 | 719.81 | 745 | 1.03 |
| 2 | 1019.52 | 977 | -1.52 |
| 3 | 924.17 | 897 | -1.01 |
| 4 | 654.61 | 662 | 0.31 |
| 5 | 376.61 | 399 | 1.21 |
| 6+ | 322.33 | 322 | -0.02 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 788.35 | 805 | 0.66 |
| draw 2-2+ | 269.62 | 307 | 2.35 |
| home by 1 | 874.9 | 922 | 1.78 |
| home by 2 | 544.99 | 498 | -2.15 |
| home by 3 | 271.03 | 264 | -0.44 |
| home by 4+ | 188.05 | 186 | -0.15 |
| away by 1 | 728.82 | 697 | -1.29 |
| away by 2 | 385.22 | 363 | -1.19 |
| away by 3 | 164.7 | 163 | -0.13 |
| away by 4+ | 96.33 | 107 | 1.1 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 516 | 0.2737 | 0.219 | -2.79 |
| 0.3–0.4 | 2516 | 0.3496 | 0.3426 | -0.74 |
| 0.4–0.5 | 853 | 0.4388 | 0.4174 | -1.27 |
| 0.5–1.0 | 427 | 0.5974 | 0.5855 | -0.51 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1234 observed
* top 3: 0.3288 expected, 0.3307 observed
* top 5: 0.4919 expected, 0.4891 observed
* top 7: 0.6204 expected, 0.6129 observed
* top 10: 0.7591 expected, 0.7651 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3074 | 3.03742 | 0.20097 | 0.4795 / 0.4978 | 0.06717 / 0.06961 | 256571 |
| v47_calibrated | 3074 | 3.03742 | 0.20097 | 0.4795 / 0.4978 | 0.06717 / 0.06961 | 256571 |
| v49_smoothed_v51_base | 3074 | 2.95193 | 0.20101 | 0.4763 / 0.4891 | 0.06672 / 0.06608 | 256571 |
| dixon_coles | 3074 | 2.94969 | 0.2011 | 0.4756 / 0.481 | 0.06598 / 0.06283 | 256571 |
| bivariate_poisson | 3074 | 2.95323 | 0.2009 | 0.4743 / 0.4886 | 0.06419 / 0.06413 | 256571 |
| neg_binomial_dc | 3074 | 2.94987 | 0.20109 | 0.4733 / 0.4803 | 0.06643 / 0.06309 | 256571 |
| cell_recalibration | 3074 | 2.95469 | 0.20112 | 0.4746 / 0.4942 | 0.06356 / 0.06727 | 256571 |
| cell_recalibration_by_total_ml | 3074 | 2.95546 | 0.20121 | 0.4779 / 0.4938 | 0.06293 / 0.06858 | 256571 |
| league_total_hierarchical | 3074 | 2.96168 | 0.20111 | 0.4779 / 0.5002 | 0.0643 / 0.06896 | 256571 |
| subset_v51_base | 2119 | 2.96012 | 0.20239 | 0.4724 / 0.4857 | 0.06253 / 0.06408 | 144021 |
| v51_pooled_bugfix | 2119 | 2.96118 | 0.20238 | 0.4762 / 0.4858 | 0.06234 / 0.0647 | 144021 |
| history_poisson_only | 2048 | 3.01205 | 0.21089 | 0.4482 / 0.4937 | 0.05523 / 0.06592 | 139902 |
| elo_only | 2048 | 3.01535 | 0.21469 | 0.4478 / 0.4764 | 0.0531 / 0.06171 | 139902 |
| venue_only | 2046 | 3.03452 | 0.21181 | 0.455 / 0.5025 | 0.05254 / 0.06936 | 139580 |
| form_only | 2048 | 3.07472 | 0.21827 | 0.4331 / 0.5007 | 0.05041 / 0.06846 | 139902 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0793 (-0.1229 to -0.0391), 24 days; Bet 1 +0.13 (-0.00 to +0.26), 24 days
* v47_calibrated: log loss -0.0793 (-0.1229 to -0.0391), 24 days; Bet 1 +0.13 (-0.00 to +0.26), 24 days
* dixon_coles: log loss +0.0020 (-0.0008 to +0.0046), 24 days; Bet 1 -0.00 (-0.14 to +0.13), 24 days
* bivariate_poisson: log loss -0.0025 (-0.0066 to +0.0015), 24 days; Bet 1 -0.18 (-0.35 to -0.02), 24 days
* neg_binomial_dc: log loss +0.0021 (-0.0007 to +0.0047), 24 days; Bet 1 -0.03 (-0.23 to +0.14), 24 days
* cell_recalibration: log loss -0.0020 (-0.0063 to +0.0022), 24 days; Bet 1 -0.04 (-0.30 to +0.24), 24 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0074 to -0.0007), 24 days; Bet 1 -0.17 (-0.47 to +0.10), 24 days
* league_total_hierarchical: log loss -0.0127 (-0.0219 to -0.0047), 24 days; Bet 1 -0.06 (-0.38 to +0.28), 24 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0022 (-0.0057 to +0.0007), 24 days; Bet 1 +0.10 (-0.12 to +0.34), 24 days
* history_poisson_only (games with V51 evidence only): log loss -0.0687 (-0.0997 to -0.0408), 24 days; Bet 1 +0.90 (-0.16 to +2.25), 12 days
* elo_only (games with V51 evidence only): log loss -0.0733 (-0.1081 to -0.0428), 24 days; Bet 1 +0.53 (-0.71 to +1.96), 12 days
* venue_only (games with V51 evidence only): log loss -0.0895 (-0.1243 to -0.0599), 24 days; Bet 1 +0.42 (-0.84 to +1.70), 11 days
* form_only (games with V51 evidence only): log loss -0.1506 (-0.1939 to -0.1119), 24 days; Bet 1 -0.28 (-1.45 to +1.13), 12 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 704 | 2.9449 | 0.19562 | 0.5341 / 0.5219 | 0.06589 / 0.07433 | 39503 |
| v47_calibrated | 704 | 2.9449 | 0.19562 | 0.5341 / 0.5219 | 0.06589 / 0.07433 | 39503 |
| v49_smoothed_v51_base | 704 | 2.85928 | 0.19567 | 0.5327 / 0.5146 | 0.06772 / 0.0712 | 39503 |
| dixon_coles | 704 | 2.85703 | 0.19574 | 0.5327 / 0.5076 | 0.06837 / 0.06825 | 39503 |
| bivariate_poisson | 704 | 2.85634 | 0.19537 | 0.5298 / 0.5147 | 0.06605 / 0.06996 | 39503 |
| neg_binomial_dc | 704 | 2.85758 | 0.19575 | 0.5327 / 0.5078 | 0.06799 / 0.06868 | 39503 |
| cell_recalibration | 704 | 2.86144 | 0.19577 | 0.5241 / 0.516 | 0.0622 / 0.07304 | 39503 |
| cell_recalibration_by_total_ml | 704 | 2.86757 | 0.19587 | 0.5185 / 0.5153 | 0.06068 / 0.0741 | 39503 |
| league_total_hierarchical | 704 | 2.86285 | 0.19559 | 0.5284 / 0.5167 | 0.06736 / 0.07218 | 39503 |
| subset_v51_base | 687 | 2.86835 | 0.19624 | 0.5298 / 0.5128 | 0.06656 / 0.07112 | 39271 |
| v51_pooled_bugfix | 687 | 2.86891 | 0.19673 | 0.5197 / 0.511 | 0.06636 / 0.07041 | 39271 |
| history_poisson_only | 687 | 2.90762 | 0.20662 | 0.5022 / 0.5172 | 0.06241 / 0.07148 | 39271 |
| elo_only | 687 | 2.91618 | 0.21001 | 0.4993 / 0.5042 | 0.06325 / 0.06883 | 39271 |
| venue_only | 687 | 2.93504 | 0.20857 | 0.4833 / 0.528 | 0.06259 / 0.0758 | 39271 |
| form_only | 687 | 2.94858 | 0.20774 | 0.4847 / 0.5199 | 0.05403 / 0.07418 | 39271 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0650 (-0.1462 to -0.0083), 7 days; Bet 1 +0.13 (-0.32 to +0.67), 7 days
* v47_calibrated: log loss -0.0650 (-0.1462 to -0.0083), 7 days; Bet 1 +0.13 (-0.32 to +0.67), 7 days
* dixon_coles: log loss +0.0001 (-0.0038 to +0.0040), 7 days; Bet 1 +0.05 (-0.04 to +0.15), 7 days
* bivariate_poisson: log loss +0.0024 (-0.0043 to +0.0084), 7 days; Bet 1 -0.35 (-0.66 to -0.00), 7 days
* neg_binomial_dc: log loss -0.0010 (-0.0063 to +0.0037), 7 days; Bet 1 +0.18 (-0.18 to +0.55), 7 days
* cell_recalibration: log loss +0.0003 (-0.0056 to +0.0068), 7 days; Bet 1 -0.22 (-1.01 to +0.73), 7 days
* cell_recalibration_by_total_ml: log loss -0.0071 (-0.0114 to -0.0004), 7 days; Bet 1 -0.81 (-1.57 to +0.10), 7 days
* league_total_hierarchical: log loss -0.0010 (-0.0125 to +0.0128), 7 days; Bet 1 -0.03 (-0.54 to +0.56), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0043 to +0.0034), 7 days; Bet 1 +0.17 (-0.02 to +0.35), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0308 (-0.0736 to +0.0244), 7 days; Bet 1 -0.74 (-2.50 to +1.36), 7 days
* elo_only (games with V51 evidence only): log loss -0.0362 (-0.0715 to +0.0089), 7 days; Bet 1 -0.76 (-2.39 to +0.83), 7 days
* venue_only (games with V51 evidence only): log loss -0.0704 (-0.1256 to -0.0049), 7 days; Bet 1 -1.10 (-3.14 to +1.26), 7 days
* form_only (games with V51 evidence only): log loss -0.0565 (-0.0872 to -0.0220), 7 days; Bet 1 -0.62 (-2.17 to +0.87), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3778 | 3.02018 | 0.19997 | 0.4897 / 0.5023 | 0.067 / 0.07024 | 296074 |
| v47_calibrated | 3778 | 3.02018 | 0.19997 | 0.4897 / 0.5023 | 0.067 / 0.07024 | 296074 |
| v49_smoothed_v51_base | 3778 | 2.93467 | 0.20002 | 0.4868 / 0.4939 | 0.06685 / 0.06677 | 296074 |
| dixon_coles | 3778 | 2.93242 | 0.2001 | 0.4862 / 0.486 | 0.0663 / 0.06355 | 296074 |
| bivariate_poisson | 3778 | 2.93518 | 0.19987 | 0.4846 / 0.4935 | 0.06444 / 0.06491 | 296074 |
| neg_binomial_dc | 3778 | 2.93267 | 0.20009 | 0.4844 / 0.4854 | 0.06664 / 0.06384 | 296074 |
| cell_recalibration | 3778 | 2.93731 | 0.20012 | 0.4839 / 0.4983 | 0.06338 / 0.06804 | 296074 |
| cell_recalibration_by_total_ml | 3778 | 2.93908 | 0.20021 | 0.4854 / 0.4978 | 0.06263 / 0.06931 | 296074 |
| league_total_hierarchical | 3778 | 2.94326 | 0.20008 | 0.4873 / 0.5032 | 0.06471 / 0.06939 | 296074 |
| subset_v51_base | 2806 | 2.93765 | 0.20088 | 0.4865 / 0.4923 | 0.0634 / 0.06559 | 183292 |
| v51_pooled_bugfix | 2806 | 2.93859 | 0.201 | 0.4868 / 0.492 | 0.0632 / 0.06592 | 183292 |
| history_poisson_only | 2735 | 2.98582 | 0.20982 | 0.4618 / 0.4996 | 0.05681 / 0.06713 | 179173 |
| elo_only | 2735 | 2.99044 | 0.21351 | 0.4607 / 0.4834 | 0.05533 / 0.06327 | 179173 |
| venue_only | 2733 | 3.00951 | 0.21099 | 0.4621 / 0.5089 | 0.05475 / 0.07078 | 178851 |
| form_only | 2735 | 3.04304 | 0.21562 | 0.4461 / 0.5055 | 0.0512 / 0.06971 | 179173 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0761 (-0.1155 to -0.0407), 31 days; Bet 1 +0.13 (-0.02 to +0.29), 31 days
* v47_calibrated: log loss -0.0761 (-0.1155 to -0.0407), 31 days; Bet 1 +0.13 (-0.02 to +0.29), 31 days
* dixon_coles: log loss +0.0016 (-0.0008 to +0.0038), 31 days; Bet 1 +0.01 (-0.11 to +0.11), 31 days
* bivariate_poisson: log loss -0.0014 (-0.0050 to +0.0021), 31 days; Bet 1 -0.22 (-0.37 to -0.08), 31 days
* neg_binomial_dc: log loss +0.0014 (-0.0011 to +0.0037), 31 days; Bet 1 +0.02 (-0.16 to +0.18), 31 days
* cell_recalibration: log loss -0.0015 (-0.0052 to +0.0021), 31 days; Bet 1 -0.08 (-0.35 to +0.22), 31 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0077 to -0.0017), 31 days; Bet 1 -0.32 (-0.63 to -0.02), 31 days
* league_total_hierarchical: log loss -0.0101 (-0.0178 to -0.0028), 31 days; Bet 1 -0.06 (-0.34 to +0.24), 31 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0045 to +0.0007), 31 days; Bet 1 +0.11 (-0.05 to +0.30), 31 days
* history_poisson_only (games with V51 evidence only): log loss -0.0602 (-0.0869 to -0.0341), 31 days; Bet 1 +0.30 (-0.77 to +1.48), 19 days
* elo_only (games with V51 evidence only): log loss -0.0650 (-0.0937 to -0.0382), 31 days; Bet 1 +0.05 (-1.00 to +1.13), 19 days
* venue_only (games with V51 evidence only): log loss -0.0852 (-0.1160 to -0.0571), 31 days; Bet 1 -0.17 (-1.36 to +1.10), 18 days
* form_only (games with V51 evidence only): log loss -0.1294 (-0.1656 to -0.0949), 31 days; Bet 1 -0.41 (-1.35 to +0.61), 19 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 59909 | 3943 | 0.06582 | 0.06546 | +0.00 (+0.00 to +0.00), 32 days |
| calibrated_ranking (V47 grid) | development | 59909 | 3975 | 0.06635 | 0.06538 | -0.01 (-0.16 to +0.14), 32 days |
| uncertainty_adjusted | development | 59909 | 3908 | 0.06523 | 0.06499 | -0.07 (-0.28 to +0.14), 32 days |
| diversified (cap 2) | development | 59909 | 3746 | 0.06253 | 0.06129 | -0.43 (-0.78 to -0.11), 32 days |
| diversified (cap 3) | development | 59909 | 3976 | 0.06637 | 0.06505 | -0.01 (-0.15 to +0.12), 32 days |
| winning_margin_first | development | 59909 | 3816 | 0.0637 | 0.06304 | -0.17 (-0.52 to +0.17), 32 days |
| model_consensus | development | 59909 | 3919 | 0.06542 | 0.06527 | -0.05 (-0.21 to +0.09), 32 days |
| robust_max_min | development | 59909 | 3831 | 0.06395 | 0.06444 | -0.14 (-0.42 to +0.13), 32 days |
| top5_joint (live) | final | 10708 | 898 | 0.08386 | 0.07535 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10708 | 889 | 0.08302 | 0.07527 | +0.13 (-0.35 to +0.67), 7 days |
| uncertainty_adjusted | final | 10708 | 879 | 0.08209 | 0.07492 | -0.14 (-0.51 to +0.24), 7 days |
| diversified (cap 2) | final | 10708 | 870 | 0.08125 | 0.07082 | -0.59 (-1.26 to +0.02), 7 days |
| diversified (cap 3) | final | 10708 | 911 | 0.08508 | 0.07498 | +0.01 (-0.30 to +0.28), 7 days |
| winning_margin_first | final | 10708 | 868 | 0.08106 | 0.0725 | -0.03 (-0.94 to +0.97), 7 days |
| model_consensus | final | 10708 | 891 | 0.08321 | 0.07516 | -0.06 (-0.32 to +0.23), 7 days |
| robust_max_min | final | 10708 | 864 | 0.08069 | 0.07446 | -0.31 (-0.52 to -0.10), 7 days |
| top5_joint (live) | all | 70617 | 4841 | 0.06855 | 0.06696 | +0.00 (+0.00 to +0.00), 39 days |
| calibrated_ranking (V47 grid) | all | 70617 | 4864 | 0.06888 | 0.06688 | +0.01 (-0.14 to +0.17), 39 days |
| uncertainty_adjusted | all | 70617 | 4787 | 0.06779 | 0.0665 | -0.08 (-0.26 to +0.11), 39 days |
| diversified (cap 2) | all | 70617 | 4616 | 0.06537 | 0.06274 | -0.46 (-0.78 to -0.18), 39 days |
| diversified (cap 3) | all | 70617 | 4887 | 0.0692 | 0.06655 | -0.00 (-0.13 to +0.11), 39 days |
| winning_margin_first | all | 70617 | 4684 | 0.06633 | 0.06448 | -0.15 (-0.49 to +0.18), 39 days |
| model_consensus | all | 70617 | 4810 | 0.06811 | 0.06677 | -0.06 (-0.18 to +0.07), 39 days |
| robust_max_min | all | 70617 | 4695 | 0.06649 | 0.06596 | -0.17 (-0.40 to +0.06), 39 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 28 | 11 | 1 / 2.037 | 4 / 3.645 | 0.0727 | +0.000 (+0.000 to +0.000), 28 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.374 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 28 | 11 | 0 / 2.109 | 4 / 3.771 | 0.0753 | -0.036 (-0.107 to +0.000), 28 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.374 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 39 | 0 | 4 / 4.969 | 7 / 8.819 | 0.1274 | +0.071 (-0.071 to +0.214), 28 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.995 | 0 / 1.756 | 0.1421 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 39 | 0 | 4 / 5.015 | 8 / 8.871 | 0.1286 | +0.071 (-0.071 to +0.214), 28 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.005 | 0 / 1.764 | 0.1436 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 33 | 6 | 4 / 3.32 | 9 / 5.903 | 0.1006 | +0.043 (-0.087 to +0.174), 23 days |
| world_8_books | final | 5 | 2 | 1 / 0.554 | 2 / 0.989 | 0.1108 | +0.000 (+0.000 to +0.000), 1 days |
| world_reliability | all | 39 | 0 | 3 / 4.838 | 7 / 8.6 | 0.1241 | +0.036 (-0.071 to +0.179), 28 days |
| world_reliability | final | 7 | 0 | 0 / 0.96 | 0 / 1.702 | 0.1372 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 39 | 0.10256 | 0.1274 | -2.48 (-10.57 to +7.94), 39 days |
| ranks 2-10 | 351 | 0.12251 | 0.11675 | +0.58 (-3.62 to +5.20), 39 days |
| ranks 11-100 | 3476 | 0.09753 | 0.09886 | -0.15 (-2.10 to +1.86), 39 days |
| rank 101+ | 255775 | 0.0679 | 0.06576 | +0.80 (-0.16 to +1.77), 38 days |

