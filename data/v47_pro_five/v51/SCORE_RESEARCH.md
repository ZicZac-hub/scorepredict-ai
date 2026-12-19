# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3210 (2026-11-19 to 2026-12-19). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3210 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 207.38 | 230 | 1.109 | 1.63 |
| 0-1 | 235.3 | 230 | 0.977 | -0.36 |
| 0-2 | 160.39 | 148 | 0.923 | -1.01 |
| 0-3 | 78.21 | 81 | 1.036 | 0.32 |
| 0-4 | 31.74 | 32 | 1.008 | 0.05 |
| 1-0 | 283.88 | 318 | 1.12 | 2.13 |
| 1-1 | 361.71 | 372 | 1.028 | 0.58 |
| 1-2 | 221.61 | 194 | 0.875 | -1.93 |
| 1-3 | 100.97 | 94 | 0.931 | -0.71 |
| 1-4 | 38.09 | 34 | 0.893 | -0.67 |
| 2-0 | 227.62 | 203 | 0.892 | -1.71 |
| 2-1 | 264.2 | 260 | 0.984 | -0.27 |
| 2-2 | 164.72 | 177 | 1.075 | 0.98 |
| 2-3 | 70.48 | 63 | 0.894 | -0.9 |
| 2-4 | 25.06 | 28 | 1.117 | 0.59 |
| 3-0 | 129.54 | 135 | 1.042 | 0.49 |
| 3-1 | 141.39 | 129 | 0.912 | -1.07 |
| 3-2 | 83.45 | 104 | 1.246 | 2.28 |
| 3-3 | 35.76 | 41 | 1.146 | 0.88 |
| 3-4 | 12.35 | 7 | 0.567 | -1.53 |
| 4-0 | 60.24 | 71 | 1.179 | 1.41 |
| 4-1 | 61.87 | 56 | 0.905 | -0.76 |
| 4-2 | 34.44 | 39 | 1.132 | 0.78 |
| 4-3 | 14.31 | 10 | 0.699 | -1.14 |
| 4-4 | 5.68 | 4 | 0.704 | -0.71 |
| other | 159.6 | 150 | 0.94 | -0.79 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 207.38 | 230 | 1.62 |
| 1 | 519.18 | 548 | 1.38 |
| 2 | 749.72 | 723 | -1.11 |
| 3 | 693.56 | 670 | -1.01 |
| 4 | 499.06 | 503 | 0.19 |
| 5 | 290.27 | 287 | -0.2 |
| 6+ | 250.83 | 249 | -0.12 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 569.09 | 602 | 1.52 |
| draw 2-2+ | 206.51 | 222 | 1.11 |
| home by 1 | 647.11 | 693 | 2.02 |
| home by 2 | 407.96 | 372 | -1.91 |
| home by 3 | 205.42 | 199 | -0.46 |
| home by 4+ | 144.33 | 146 | 0.14 |
| away by 1 | 540.83 | 497 | -2.07 |
| away by 2 | 289.73 | 274 | -0.97 |
| away by 3 | 125.39 | 121 | -0.4 |
| away by 4+ | 73.63 | 84 | 1.22 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 202 | 0.2785 | 0.203 | -2.4 |
| 0.3–0.4 | 2022 | 0.3491 | 0.3383 | -1.02 |
| 0.4–0.5 | 652 | 0.4389 | 0.4264 | -0.65 |
| 0.5–1.0 | 334 | 0.5935 | 0.5778 | -0.59 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1255 observed
* top 3: 0.3212 expected, 0.3265 observed
* top 5: 0.4822 expected, 0.4847 observed
* top 7: 0.6105 expected, 0.6078 observed
* top 10: 0.751 expected, 0.7623 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1939 | 2.99838 | 0.19841 | 0.4946 / 0.4999 | 0.0738 / 0.07153 | 152891 |
| v47_calibrated | 1939 | 2.99942 | 0.19848 | 0.4946 / 0.4928 | 0.07406 / 0.06879 | 152891 |
| v49_smoothed_v51_base | 1939 | 2.94237 | 0.19858 | 0.4894 / 0.4838 | 0.07303 / 0.06532 | 152891 |
| dixon_coles | 1939 | 2.94006 | 0.19872 | 0.4889 / 0.4756 | 0.07203 / 0.06222 | 152891 |
| bivariate_poisson | 1939 | 2.94386 | 0.19844 | 0.4889 / 0.483 | 0.07018 / 0.0635 | 152891 |
| neg_binomial_dc | 1939 | 2.93978 | 0.19869 | 0.4858 / 0.475 | 0.07294 / 0.06275 | 152891 |
| cell_recalibration | 1939 | 2.94599 | 0.19862 | 0.4843 / 0.4938 | 0.068 / 0.06686 | 152891 |
| cell_recalibration_by_total_ml | 1939 | 2.94691 | 0.1987 | 0.4874 / 0.4929 | 0.06859 / 0.06852 | 152891 |
| league_total_hierarchical | 1939 | 2.94644 | 0.19853 | 0.4884 / 0.5017 | 0.07106 / 0.0703 | 152891 |
| subset_v51_base | 1924 | 2.94486 | 0.19839 | 0.488 / 0.4837 | 0.07284 / 0.06533 | 151418 |
| v51_pooled_bugfix | 1924 | 2.94474 | 0.19828 | 0.4927 / 0.4852 | 0.07246 / 0.06548 | 151418 |
| history_poisson_only | 968 | 3.00504 | 0.20991 | 0.4607 / 0.4916 | 0.06816 / 0.06707 | 39188 |
| elo_only | 968 | 3.00938 | 0.21436 | 0.4638 / 0.4663 | 0.06525 / 0.06002 | 39188 |
| venue_only | 968 | 3.0171 | 0.20978 | 0.4659 / 0.5001 | 0.06522 / 0.0701 | 39188 |
| form_only | 968 | 3.07811 | 0.21787 | 0.436 / 0.5045 | 0.05925 / 0.07246 | 39188 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0599 (-0.1137 to -0.0153), 16 days; Bet 1 +0.15 (-0.01 to +0.31), 16 days
* v47_calibrated: log loss -0.0610 (-0.1146 to -0.0163), 16 days; Bet 1 +0.17 (-0.01 to +0.35), 16 days
* dixon_coles: log loss +0.0022 (-0.0017 to +0.0056), 16 days; Bet 1 -0.12 (-0.33 to +0.04), 16 days
* bivariate_poisson: log loss -0.0022 (-0.0072 to +0.0024), 16 days; Bet 1 -0.22 (-0.52 to +0.03), 16 days
* neg_binomial_dc: log loss +0.0025 (-0.0012 to +0.0060), 16 days; Bet 1 -0.16 (-0.45 to +0.12), 16 days
* cell_recalibration: log loss -0.0024 (-0.0093 to +0.0041), 16 days; Bet 1 -0.17 (-0.53 to +0.24), 16 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0103 to +0.0010), 16 days; Bet 1 -0.04 (-0.39 to +0.27), 16 days
* league_total_hierarchical: log loss -0.0055 (-0.0146 to +0.0032), 16 days; Bet 1 -0.06 (-0.53 to +0.39), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0002 (-0.0031 to +0.0022), 16 days; Bet 1 +0.15 (-0.09 to +0.42), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0801 (-0.1203 to -0.0416), 16 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0850 (-0.1290 to -0.0477), 16 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.0960 (-0.1457 to -0.0548), 16 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1705 (-0.2246 to -0.1210), 16 days; Bet 1 –

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 737 | 3.08482 | 0.20193 | 0.46 / 0.4968 | 0.06669 / 0.06729 | 49437 |
| v47_calibrated | 737 | 3.08541 | 0.20185 | 0.46 / 0.4901 | 0.06671 / 0.0653 | 49437 |
| v49_smoothed_v51_base | 737 | 2.95739 | 0.20186 | 0.4573 / 0.4837 | 0.06538 / 0.0628 | 49437 |
| dixon_coles | 737 | 2.95718 | 0.20189 | 0.4545 / 0.4776 | 0.06489 / 0.06045 | 49437 |
| bivariate_poisson | 737 | 2.96202 | 0.20176 | 0.4627 / 0.4844 | 0.06352 / 0.06145 | 49437 |
| neg_binomial_dc | 737 | 2.95842 | 0.20194 | 0.4559 / 0.4759 | 0.06534 / 0.05953 | 49437 |
| cell_recalibration | 737 | 2.95972 | 0.2017 | 0.46 / 0.4896 | 0.0659 / 0.06638 | 49437 |
| cell_recalibration_by_total_ml | 737 | 2.96375 | 0.20174 | 0.4668 / 0.4901 | 0.06303 / 0.06832 | 49437 |
| league_total_hierarchical | 737 | 2.97761 | 0.20234 | 0.464 / 0.4949 | 0.0582 / 0.06621 | 49437 |
| subset_v51_base | 734 | 2.94899 | 0.20212 | 0.4578 / 0.4838 | 0.0655 / 0.0628 | 49340 |
| v51_pooled_bugfix | 734 | 2.95079 | 0.20217 | 0.4591 / 0.4882 | 0.06658 / 0.06407 | 49340 |
| history_poisson_only | 720 | 3.00988 | 0.2084 | 0.4528 / 0.4943 | 0.05819 / 0.06465 | 48894 |
| elo_only | 720 | 3.00816 | 0.21091 | 0.4472 / 0.4775 | 0.05477 / 0.06116 | 48894 |
| venue_only | 719 | 3.03659 | 0.20935 | 0.4562 / 0.5031 | 0.05103 / 0.06838 | 48894 |
| form_only | 720 | 3.06809 | 0.21705 | 0.4417 / 0.4951 | 0.05794 / 0.06592 | 48894 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1122 (-0.2009 to -0.0354), 7 days; Bet 1 +0.04 (-0.05 to +0.17), 7 days
* v47_calibrated: log loss -0.1128 (-0.2002 to -0.0363), 7 days; Bet 1 +0.03 (-0.12 to +0.17), 7 days
* dixon_coles: log loss -0.0002 (-0.0053 to +0.0047), 7 days; Bet 1 +0.09 (-0.05 to +0.23), 7 days
* bivariate_poisson: log loss -0.0048 (-0.0120 to +0.0029), 7 days; Bet 1 +0.11 (-0.15 to +0.37), 7 days
* neg_binomial_dc: log loss -0.0007 (-0.0060 to +0.0046), 7 days; Bet 1 +0.13 (-0.09 to +0.33), 7 days
* cell_recalibration: log loss -0.0016 (-0.0046 to +0.0010), 7 days; Bet 1 +0.36 (-0.02 to +0.76), 7 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0093 to -0.0001), 7 days; Bet 1 -0.35 (-1.23 to +0.30), 7 days
* league_total_hierarchical: log loss -0.0279 (-0.0483 to -0.0128), 7 days; Bet 1 -0.30 (-0.93 to +0.35), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0060 to +0.0016), 7 days; Bet 1 +0.26 (+0.02 to +0.50), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0521 (-0.0990 to -0.0094), 7 days; Bet 1 -0.79 (-1.25 to -0.23), 3 days
* elo_only (games with V51 evidence only): log loss -0.0496 (-0.0961 to -0.0093), 7 days; Bet 1 -1.18 (-1.80 to -0.26), 3 days
* venue_only (games with V51 evidence only): log loss -0.0822 (-0.1368 to -0.0344), 7 days; Bet 1 -1.94 (-3.92 to -0.09), 3 days
* form_only (games with V51 evidence only): log loss -0.1181 (-0.1708 to -0.0674), 7 days; Bet 1 -1.18 (-1.88 to -0.51), 3 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2676 | 3.02219 | 0.19938 | 0.4851 / 0.4991 | 0.07206 / 0.0705 | 202328 |
| v47_calibrated | 2676 | 3.0231 | 0.19941 | 0.4851 / 0.492 | 0.07226 / 0.06794 | 202328 |
| v49_smoothed_v51_base | 2676 | 2.94651 | 0.19949 | 0.4806 / 0.4838 | 0.07116 / 0.06471 | 202328 |
| dixon_coles | 2676 | 2.94478 | 0.1996 | 0.4794 / 0.4761 | 0.07028 / 0.06178 | 202328 |
| bivariate_poisson | 2676 | 2.94886 | 0.19935 | 0.4817 / 0.4834 | 0.06855 / 0.063 | 202328 |
| neg_binomial_dc | 2676 | 2.94492 | 0.19958 | 0.4776 / 0.4753 | 0.07108 / 0.06196 | 202328 |
| cell_recalibration | 2676 | 2.94977 | 0.19947 | 0.4776 / 0.4926 | 0.06748 / 0.06674 | 202328 |
| cell_recalibration_by_total_ml | 2676 | 2.95155 | 0.19954 | 0.4817 / 0.4921 | 0.06723 / 0.06847 | 202328 |
| league_total_hierarchical | 2676 | 2.95502 | 0.19958 | 0.4817 / 0.4998 | 0.06791 / 0.0693 | 202328 |
| subset_v51_base | 2658 | 2.946 | 0.19942 | 0.4797 / 0.4838 | 0.07104 / 0.06471 | 200758 |
| v51_pooled_bugfix | 2658 | 2.94641 | 0.19935 | 0.4834 / 0.486 | 0.07102 / 0.06513 | 200758 |
| history_poisson_only | 1688 | 3.0071 | 0.20927 | 0.4573 / 0.4928 | 0.06262 / 0.06573 | 88082 |
| elo_only | 1688 | 3.00886 | 0.21289 | 0.4568 / 0.4711 | 0.05943 / 0.06065 | 88082 |
| venue_only | 1687 | 3.02541 | 0.2096 | 0.4618 / 0.5014 | 0.05734 / 0.06915 | 88082 |
| form_only | 1688 | 3.07383 | 0.21752 | 0.4384 / 0.5005 | 0.05853 / 0.06883 | 88082 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0759 (-0.1214 to -0.0341), 23 days; Bet 1 +0.12 (-0.00 to +0.24), 23 days
* v47_calibrated: log loss -0.0768 (-0.1221 to -0.0348), 23 days; Bet 1 +0.13 (-0.00 to +0.26), 23 days
* dixon_coles: log loss +0.0014 (-0.0018 to +0.0043), 23 days; Bet 1 -0.05 (-0.21 to +0.07), 23 days
* bivariate_poisson: log loss -0.0030 (-0.0071 to +0.0010), 23 days; Bet 1 -0.12 (-0.36 to +0.07), 23 days
* neg_binomial_dc: log loss +0.0015 (-0.0017 to +0.0045), 23 days; Bet 1 -0.07 (-0.30 to +0.13), 23 days
* cell_recalibration: log loss -0.0022 (-0.0072 to +0.0026), 23 days; Bet 1 -0.01 (-0.31 to +0.31), 23 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0089 to -0.0003), 23 days; Bet 1 -0.14 (-0.48 to +0.18), 23 days
* league_total_hierarchical: log loss -0.0123 (-0.0226 to -0.0037), 23 days; Bet 1 -0.13 (-0.51 to +0.23), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0008 (-0.0031 to +0.0014), 23 days; Bet 1 +0.19 (+0.00 to +0.38), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0716 (-0.1037 to -0.0419), 23 days; Bet 1 -0.79 (-1.25 to -0.23), 3 days
* elo_only (games with V51 evidence only): log loss -0.0743 (-0.1093 to -0.0448), 23 days; Bet 1 -1.18 (-1.80 to -0.26), 3 days
* venue_only (games with V51 evidence only): log loss -0.0918 (-0.1284 to -0.0593), 23 days; Bet 1 -1.94 (-3.92 to -0.09), 3 days
* form_only (games with V51 evidence only): log loss -0.1546 (-0.1968 to -0.1160), 23 days; Bet 1 -1.18 (-1.88 to -0.51), 3 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 45699 | 3095 | 0.06773 | 0.06363 | +0.00 (+0.00 to +0.00), 24 days |
| calibrated_ranking (V47 grid) | development | 45699 | 3123 | 0.06834 | 0.06354 | +0.02 (-0.16 to +0.19), 24 days |
| uncertainty_adjusted | development | 45699 | 3083 | 0.06746 | 0.06319 | -0.04 (-0.29 to +0.21), 24 days |
| diversified (cap 2) | development | 45699 | 2926 | 0.06403 | 0.05959 | -0.50 (-0.96 to -0.08), 24 days |
| diversified (cap 3) | development | 45699 | 3109 | 0.06803 | 0.06321 | -0.07 (-0.25 to +0.10), 24 days |
| winning_margin_first | development | 45699 | 2952 | 0.0646 | 0.06127 | -0.31 (-0.70 to +0.08), 24 days |
| model_consensus | development | 45699 | 3064 | 0.06705 | 0.06345 | -0.12 (-0.32 to +0.05), 24 days |
| robust_max_min | development | 45699 | 3017 | 0.06602 | 0.06266 | -0.16 (-0.50 to +0.16), 24 days |
| top5_joint (live) | final | 11710 | 706 | 0.06029 | 0.06457 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 714 | 0.06097 | 0.06452 | +0.02 (-0.13 to +0.20), 7 days |
| uncertainty_adjusted | final | 11710 | 697 | 0.05952 | 0.06422 | -0.03 (-0.45 to +0.43), 7 days |
| diversified (cap 2) | final | 11710 | 658 | 0.05619 | 0.06059 | -0.20 (-0.68 to +0.34), 7 days |
| diversified (cap 3) | final | 11710 | 707 | 0.06038 | 0.06423 | +0.03 (-0.17 to +0.25), 7 days |
| winning_margin_first | final | 11710 | 707 | 0.06038 | 0.06211 | +0.25 (-0.20 to +0.70), 7 days |
| model_consensus | final | 11710 | 714 | 0.06097 | 0.06441 | +0.11 (-0.10 to +0.31), 7 days |
| robust_max_min | final | 11710 | 691 | 0.05901 | 0.06369 | -0.03 (-0.57 to +0.55), 7 days |
| top5_joint (live) | all | 57409 | 3801 | 0.06621 | 0.06382 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | all | 57409 | 3837 | 0.06684 | 0.06374 | +0.02 (-0.12 to +0.16), 31 days |
| uncertainty_adjusted | all | 57409 | 3780 | 0.06584 | 0.0634 | -0.04 (-0.25 to +0.18), 31 days |
| diversified (cap 2) | all | 57409 | 3584 | 0.06243 | 0.05979 | -0.43 (-0.83 to -0.10), 31 days |
| diversified (cap 3) | all | 57409 | 3816 | 0.06647 | 0.06341 | -0.04 (-0.20 to +0.09), 31 days |
| winning_margin_first | all | 57409 | 3659 | 0.06374 | 0.06144 | -0.18 (-0.51 to +0.14), 31 days |
| model_consensus | all | 57409 | 3778 | 0.06581 | 0.06365 | -0.07 (-0.22 to +0.07), 31 days |
| robust_max_min | all | 57409 | 3708 | 0.06459 | 0.06287 | -0.13 (-0.41 to +0.15), 31 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 24 | 7 | 1 / 1.678 | 4 / 3.022 | 0.0699 | +0.000 (+0.000 to +0.000), 24 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.34 | 0 / 0.616 | 0.0681 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 24 | 7 | 0 / 1.742 | 4 / 3.135 | 0.0726 | -0.042 (-0.125 to +0.000), 24 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.373 | 0 / 0.667 | 0.0745 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 31 | 0 | 4 / 3.446 | 9 / 6.182 | 0.1112 | +0.083 (-0.083 to +0.250), 24 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.816 | 2 / 1.452 | 0.1166 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 31 | 0 | 4 / 3.474 | 8 / 6.22 | 0.1121 | +0.083 (-0.083 to +0.250), 24 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.829 | 2 / 1.462 | 0.1184 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 3 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 5 | 2 | 0 / 0.47 | 1 / 0.832 | 0.0941 | +0.000 (+0.000 to +0.000), 3 days |
| world_reliability | all | 31 | 0 | 3 / 3.365 | 7 / 6.029 | 0.1086 | +0.042 (-0.083 to +0.208), 24 days |
| world_reliability | final | 7 | 0 | 0 / 0.787 | 0 / 1.403 | 0.1124 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 31 | 0.12903 | 0.11117 | +1.79 (-8.21 to +14.62), 31 days |
| ranks 2-10 | 279 | 0.12186 | 0.10204 | +1.98 (-3.07 to +7.26), 31 days |
| ranks 11-100 | 2756 | 0.09507 | 0.08803 | +0.66 (-1.65 to +2.88), 31 days |
| rank 101+ | 177715 | 0.07253 | 0.06365 | +0.67 (-0.41 to +1.85), 30 days |

