# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 2743 (2026-11-19 to 2026-12-12). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

2743 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 179.74 | 204 | 1.135 | 1.88 |
| 0-1 | 201.91 | 212 | 1.05 | 0.74 |
| 0-2 | 136.07 | 124 | 0.911 | -1.07 |
| 0-3 | 65.54 | 63 | 0.961 | -0.32 |
| 0-4 | 26.29 | 19 | 0.723 | -1.44 |
| 1-0 | 245.5 | 272 | 1.108 | 1.78 |
| 1-1 | 310.38 | 327 | 1.054 | 1.0 |
| 1-2 | 188.37 | 164 | 0.871 | -1.85 |
| 1-3 | 85.01 | 82 | 0.965 | -0.33 |
| 1-4 | 31.77 | 26 | 0.818 | -1.03 |
| 2-0 | 196.02 | 166 | 0.847 | -2.24 |
| 2-1 | 226.13 | 222 | 0.982 | -0.29 |
| 2-2 | 140.07 | 147 | 1.049 | 0.6 |
| 2-3 | 59.47 | 51 | 0.858 | -1.11 |
| 2-4 | 20.99 | 24 | 1.143 | 0.66 |
| 3-0 | 111.05 | 113 | 1.018 | 0.19 |
| 3-1 | 120.69 | 115 | 0.953 | -0.53 |
| 3-2 | 70.89 | 95 | 1.34 | 2.91 |
| 3-3 | 30.15 | 33 | 1.094 | 0.52 |
| 3-4 | 10.39 | 6 | 0.578 | -1.36 |
| 4-0 | 51.41 | 58 | 1.128 | 0.94 |
| 4-1 | 52.63 | 46 | 0.874 | -0.93 |
| 4-2 | 29.15 | 31 | 1.064 | 0.35 |
| 4-3 | 12.09 | 7 | 0.579 | -1.47 |
| 4-4 | 4.83 | 4 | 0.829 | -0.38 |
| other | 136.46 | 132 | 0.967 | -0.4 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 179.74 | 204 | 1.87 |
| 1 | 447.41 | 484 | 1.89 |
| 2 | 642.47 | 617 | -1.15 |
| 3 | 591.1 | 562 | -1.35 |
| 4 | 423.48 | 421 | -0.13 |
| 5 | 245.35 | 246 | 0.04 |
| 6+ | 213.46 | 209 | -0.32 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 490.12 | 531 | 2.04 |
| draw 2-2+ | 175.4 | 184 | 0.67 |
| home by 1 | 555.78 | 596 | 1.91 |
| home by 2 | 349.75 | 313 | -2.1 |
| home by 3 | 175.64 | 166 | -0.75 |
| home by 4+ | 123.51 | 128 | 0.41 |
| away by 1 | 461.16 | 436 | -1.28 |
| away by 2 | 244.93 | 234 | -0.73 |
| away by 3 | 105.03 | 96 | -0.9 |
| away by 4+ | 61.69 | 59 | -0.35 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 196 | 0.2775 | 0.2143 | -1.98 |
| 0.3–0.4 | 1719 | 0.3493 | 0.3264 | -2.0 |
| 0.4–0.5 | 550 | 0.4381 | 0.4164 | -1.03 |
| 0.5–1.0 | 278 | 0.5923 | 0.5899 | -0.08 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1225 expected, 0.1261 observed
* top 3: 0.3226 expected, 0.3332 observed
* top 5: 0.4839 expected, 0.4976 observed
* top 7: 0.6122 expected, 0.6132 observed
* top 10: 0.7524 expected, 0.7674 observed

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
| subset_v51_base | 531 | 2.9545 | 0.19771 | 0.5066 / 0.4794 | 0.05476 / 0.06377 | 17001 |
| v51_pooled_bugfix | 531 | 2.9515 | 0.19834 | 0.4991 / 0.4814 | 0.05494 / 0.06252 | 17001 |
| history_poisson_only | 531 | 2.99989 | 0.21078 | 0.4708 / 0.4853 | 0.0457 / 0.06462 | 17001 |
| elo_only | 531 | 3.00271 | 0.21258 | 0.4633 / 0.4681 | 0.04506 / 0.06073 | 17001 |
| venue_only | 530 | 3.04221 | 0.21559 | 0.4604 / 0.5059 | 0.05161 / 0.07255 | 16896 |
| form_only | 531 | 3.05837 | 0.21906 | 0.4576 / 0.5021 | 0.04159 / 0.07211 | 17001 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0528 (-0.1210 to -0.0021), 9 days; Bet 1 +0.16 (+0.00 to +0.34), 9 days
* v47_calibrated: log loss -0.0538 (-0.1215 to -0.0036), 9 days; Bet 1 +0.16 (-0.03 to +0.36), 9 days
* dixon_coles: log loss +0.0032 (-0.0014 to +0.0073), 9 days; Bet 1 -0.14 (-0.38 to +0.05), 9 days
* bivariate_poisson: log loss -0.0020 (-0.0087 to +0.0051), 9 days; Bet 1 -0.28 (-0.65 to +0.09), 9 days
* neg_binomial_dc: log loss +0.0038 (-0.0008 to +0.0082), 9 days; Bet 1 -0.20 (-0.54 to +0.12), 9 days
* cell_recalibration: log loss -0.0068 (-0.0154 to -0.0002), 9 days; Bet 1 -0.34 (-0.71 to +0.03), 9 days
* cell_recalibration_by_total_ml: log loss -0.0078 (-0.0148 to -0.0012), 9 days; Bet 1 -0.24 (-0.87 to +0.30), 9 days
* league_total_hierarchical: log loss -0.0038 (-0.0125 to +0.0047), 9 days; Bet 1 -0.10 (-0.70 to +0.51), 9 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0003 (-0.0065 to +0.0067), 9 days; Bet 1 +0.40 (-0.12 to +0.96), 9 days
* history_poisson_only (games with V51 evidence only): log loss -0.0553 (-0.0888 to -0.0211), 9 days; Bet 1 -1.31 (-2.96 to +0.07), 9 days
* elo_only (games with V51 evidence only): log loss -0.0625 (-0.0927 to -0.0319), 9 days; Bet 1 -1.30 (-2.45 to -0.46), 9 days
* venue_only (games with V51 evidence only): log loss -0.1000 (-0.1397 to -0.0569), 9 days; Bet 1 -1.14 (-3.28 to +0.82), 8 days
* form_only (games with V51 evidence only): log loss -0.1078 (-0.1474 to -0.0641), 9 days; Bet 1 -2.07 (-4.00 to -0.43), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1304 | 2.98557 | 0.19699 | 0.5061 / 0.5065 | 0.07858 / 0.07292 | 166026 |
| v47_calibrated | 1304 | 2.98709 | 0.1971 | 0.5061 / 0.4982 | 0.07894 / 0.06979 | 166026 |
| v49_smoothed_v51_base | 1304 | 2.92843 | 0.19718 | 0.5046 / 0.489 | 0.07775 / 0.0663 | 166026 |
| dixon_coles | 1304 | 2.92802 | 0.1973 | 0.5046 / 0.4806 | 0.07585 / 0.06315 | 166026 |
| bivariate_poisson | 1304 | 2.93101 | 0.19703 | 0.5015 / 0.4884 | 0.07416 / 0.06451 | 166026 |
| neg_binomial_dc | 1304 | 2.92868 | 0.19729 | 0.4969 / 0.4799 | 0.07693 / 0.06376 | 166026 |
| cell_recalibration | 1304 | 2.93048 | 0.19714 | 0.4962 / 0.4984 | 0.07208 / 0.06818 | 166026 |
| cell_recalibration_by_total_ml | 1304 | 2.93133 | 0.19731 | 0.5031 / 0.498 | 0.07186 / 0.07009 | 166026 |
| league_total_hierarchical | 1304 | 2.93414 | 0.19729 | 0.5008 / 0.5047 | 0.07693 / 0.07068 | 166026 |
| subset_v51_base | 771 | 2.96382 | 0.19682 | 0.4877 / 0.4815 | 0.07869 / 0.06348 | 53231 |
| v51_pooled_bugfix | 771 | 2.96514 | 0.19686 | 0.4851 / 0.484 | 0.08121 / 0.06399 | 53231 |
| history_poisson_only | 705 | 3.03223 | 0.20696 | 0.4667 / 0.4825 | 0.0802 / 0.06351 | 50075 |
| elo_only | 705 | 3.0112 | 0.20606 | 0.4624 / 0.471 | 0.07501 / 0.0606 | 50075 |
| venue_only | 701 | 3.06432 | 0.20641 | 0.4622 / 0.5017 | 0.07296 / 0.07099 | 49492 |
| form_only | 705 | 3.09503 | 0.21289 | 0.4454 / 0.4968 | 0.07485 / 0.06938 | 50075 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1500 to -0.0107), 7 days; Bet 1 +0.08 (-0.08 to +0.20), 7 days
* v47_calibrated: log loss -0.0765 (-0.1503 to -0.0103), 7 days; Bet 1 +0.13 (-0.02 to +0.24), 7 days
* dixon_coles: log loss -0.0004 (-0.0052 to +0.0039), 7 days; Bet 1 -0.05 (-0.14 to +0.04), 7 days
* bivariate_poisson: log loss -0.0044 (-0.0107 to +0.0013), 7 days; Bet 1 -0.04 (-0.27 to +0.19), 7 days
* neg_binomial_dc: log loss -0.0015 (-0.0067 to +0.0033), 7 days; Bet 1 -0.01 (-0.24 to +0.22), 7 days
* cell_recalibration: log loss +0.0003 (-0.0093 to +0.0107), 7 days; Bet 1 -0.11 (-0.55 to +0.39), 7 days
* cell_recalibration_by_total_ml: log loss -0.0007 (-0.0100 to +0.0101), 7 days; Bet 1 -0.28 (-0.86 to +0.33), 7 days
* league_total_hierarchical: log loss -0.0117 (-0.0237 to -0.0008), 7 days; Bet 1 -0.14 (-0.62 to +0.42), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0047 (-0.0171 to +0.0055), 7 days; Bet 1 -0.09 (-0.46 to +0.29), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0834 (-0.1617 to -0.0268), 7 days; Bet 1 -0.78 (-1.65 to +0.92), 3 days
* elo_only (games with V51 evidence only): log loss -0.0647 (-0.1342 to -0.0191), 7 days; Bet 1 -0.16 (-1.35 to +1.06), 3 days
* venue_only (games with V51 evidence only): log loss -0.1243 (-0.2182 to -0.0607), 7 days; Bet 1 -3.08 (-3.08 to -3.08), 1 days
* form_only (games with V51 evidence only): log loss -0.1535 (-0.2526 to -0.0832), 7 days; Bet 1 -1.38 (-3.22 to +0.77), 3 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2207 | 3.00174 | 0.19815 | 0.5002 / 0.5035 | 0.07409 / 0.07264 | 215477 |
| v47_calibrated | 2207 | 3.00274 | 0.19824 | 0.5002 / 0.4957 | 0.07436 / 0.06957 | 215477 |
| v49_smoothed_v51_base | 2207 | 2.93496 | 0.19834 | 0.4957 / 0.4863 | 0.07323 / 0.06597 | 215477 |
| dixon_coles | 2207 | 2.93257 | 0.19848 | 0.493 / 0.4778 | 0.07164 / 0.06278 | 215477 |
| bivariate_poisson | 2207 | 2.9354 | 0.19821 | 0.4934 / 0.4852 | 0.07089 / 0.06412 | 215477 |
| neg_binomial_dc | 2207 | 2.93257 | 0.19841 | 0.4925 / 0.4771 | 0.07261 / 0.0634 | 215477 |
| cell_recalibration | 2207 | 2.93816 | 0.19839 | 0.4894 / 0.4962 | 0.06885 / 0.06788 | 215477 |
| cell_recalibration_by_total_ml | 2207 | 2.93882 | 0.19847 | 0.4916 / 0.4962 | 0.06883 / 0.0698 | 215477 |
| league_total_hierarchical | 2207 | 2.93984 | 0.19833 | 0.4912 / 0.5025 | 0.07265 / 0.07047 | 215477 |
| subset_v51_base | 1302 | 2.96002 | 0.19718 | 0.4954 / 0.4807 | 0.0729 / 0.06355 | 70232 |
| v51_pooled_bugfix | 1302 | 2.95958 | 0.19747 | 0.4908 / 0.483 | 0.07485 / 0.06364 | 70232 |
| history_poisson_only | 1236 | 3.01834 | 0.2086 | 0.4684 / 0.4837 | 0.07146 / 0.06379 | 67076 |
| elo_only | 1236 | 3.00755 | 0.20886 | 0.4628 / 0.4698 | 0.06742 / 0.06063 | 67076 |
| venue_only | 1231 | 3.0548 | 0.21036 | 0.4614 / 0.5035 | 0.06753 / 0.07139 | 66388 |
| form_only | 1236 | 3.07928 | 0.21554 | 0.4506 / 0.4991 | 0.06642 / 0.07007 | 67076 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0630 (-0.1153 to -0.0186), 16 days; Bet 1 +0.13 (+0.01 to +0.25), 16 days
* v47_calibrated: log loss -0.0637 (-0.1158 to -0.0191), 16 days; Bet 1 +0.15 (+0.02 to +0.28), 16 days
* dixon_coles: log loss +0.0016 (-0.0018 to +0.0050), 16 days; Bet 1 -0.10 (-0.24 to +0.02), 16 days
* bivariate_poisson: log loss -0.0031 (-0.0078 to +0.0019), 16 days; Bet 1 -0.18 (-0.43 to +0.06), 16 days
* neg_binomial_dc: log loss +0.0015 (-0.0021 to +0.0052), 16 days; Bet 1 -0.12 (-0.34 to +0.09), 16 days
* cell_recalibration: log loss -0.0037 (-0.0102 to +0.0024), 16 days; Bet 1 -0.24 (-0.55 to +0.07), 16 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0107 to +0.0014), 16 days; Bet 1 -0.26 (-0.71 to +0.16), 16 days
* league_total_hierarchical: log loss -0.0073 (-0.0148 to -0.0000), 16 days; Bet 1 -0.12 (-0.53 to +0.30), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0087 to +0.0040), 16 days; Bet 1 +0.19 (-0.18 to +0.57), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0676 (-0.1079 to -0.0342), 16 days; Bet 1 -1.18 (-2.51 to -0.08), 12 days
* elo_only (games with V51 evidence only): log loss -0.0635 (-0.0993 to -0.0357), 16 days; Bet 1 -1.01 (-1.97 to -0.26), 12 days
* venue_only (games with V51 evidence only): log loss -0.1107 (-0.1596 to -0.0710), 16 days; Bet 1 -1.36 (-3.33 to +0.43), 9 days
* form_only (games with V51 evidence only): log loss -0.1278 (-0.1798 to -0.0857), 16 days; Bet 1 -1.90 (-3.44 to -0.56), 12 days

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
| top5_joint (live) | final | 16426 | 1228 | 0.07476 | 0.06617 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1239 | 0.07543 | 0.06609 | +0.07 (-0.08 to +0.21), 7 days |
| uncertainty_adjusted | final | 16426 | 1241 | 0.07555 | 0.06577 | +0.09 (-0.13 to +0.28), 7 days |
| diversified (cap 2) | final | 16426 | 1047 | 0.06374 | 0.06199 | -1.11 (-1.59 to -0.69), 7 days |
| diversified (cap 3) | final | 16426 | 1204 | 0.0733 | 0.06575 | -0.10 (-0.34 to +0.19), 7 days |
| winning_margin_first | final | 16426 | 1148 | 0.06989 | 0.06375 | -0.47 (-0.97 to -0.00), 7 days |
| model_consensus | final | 16426 | 1239 | 0.07543 | 0.066 | +0.08 (-0.07 to +0.24), 7 days |
| robust_max_min | final | 16426 | 1233 | 0.07506 | 0.06527 | +0.04 (-0.25 to +0.33), 7 days |
| top5_joint (live) | all | 48462 | 3326 | 0.06863 | 0.06423 | +0.00 (+0.00 to +0.00), 24 days |
| calibrated_ranking (V47 grid) | all | 48462 | 3343 | 0.06898 | 0.06414 | -0.03 (-0.19 to +0.11), 24 days |
| uncertainty_adjusted | all | 48462 | 3318 | 0.06847 | 0.06379 | -0.02 (-0.26 to +0.21), 24 days |
| diversified (cap 2) | all | 48462 | 3114 | 0.06426 | 0.06017 | -0.57 (-1.07 to -0.11), 24 days |
| diversified (cap 3) | all | 48462 | 3304 | 0.06818 | 0.06381 | -0.12 (-0.36 to +0.09), 24 days |
| winning_margin_first | all | 48462 | 3188 | 0.06578 | 0.06188 | -0.29 (-0.63 to +0.05), 24 days |
| model_consensus | all | 48462 | 3307 | 0.06824 | 0.06406 | -0.09 (-0.27 to +0.07), 24 days |
| robust_max_min | all | 48462 | 3282 | 0.06772 | 0.06327 | -0.08 (-0.37 to +0.21), 24 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 19 | 5 | 1 / 1.333 | 4 / 2.4 | 0.0702 | +0.000 (+0.000 to +0.000), 19 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.501 | 0 / 0.908 | 0.0715 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 19 | 5 | 0 / 1.365 | 4 / 2.461 | 0.0719 | -0.053 (-0.158 to +0.000), 19 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.514 | 0 / 0.932 | 0.0734 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 24 | 0 | 4 / 2.705 | 7 / 4.868 | 0.1127 | +0.105 (-0.105 to +0.316), 19 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.872 | 2 / 1.55 | 0.1246 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 24 | 0 | 1 / 2.728 | 4 / 4.901 | 0.1137 | +0.000 (-0.158 to +0.158), 19 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.883 | 1 / 1.556 | 0.1261 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 23 | 1 | 2 / 2.089 | 3 / 3.77 | 0.0908 | +0.053 (-0.105 to +0.263), 19 days |
| world_8_books | final | 7 | 0 | 1 / 0.705 | 1 / 1.277 | 0.1007 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 24 | 0 | 5 / 2.671 | 7 / 4.793 | 0.1113 | +0.158 (-0.053 to +0.368), 19 days |
| world_reliability | final | 7 | 0 | 2 / 0.851 | 2 / 1.506 | 0.1216 | +0.286 (+0.000 to +0.571), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 24 | 0.16667 | 0.1127 | +5.40 (-7.42 to +21.87), 24 days |
| ranks 2-10 | 216 | 0.16667 | 0.10389 | +6.28 (-0.22 to +13.30), 24 days |
| ranks 11-100 | 2126 | 0.10019 | 0.08972 | +0.98 (-1.31 to +3.21), 24 days |
| rank 101+ | 189169 | 0.07441 | 0.06515 | +1.19 (+0.00 to +2.51), 23 days |

