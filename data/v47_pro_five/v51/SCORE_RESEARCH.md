# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3853 (2026-11-19 to 2026-12-21). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3853 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 260.18 | 274 | 1.053 | 0.89 |
| 0-1 | 288.35 | 291 | 1.009 | 0.16 |
| 0-2 | 192.29 | 174 | 0.905 | -1.36 |
| 0-3 | 91.82 | 93 | 1.013 | 0.13 |
| 0-4 | 36.68 | 37 | 1.009 | 0.05 |
| 1-0 | 350.28 | 376 | 1.073 | 1.45 |
| 1-1 | 440.9 | 442 | 1.002 | 0.06 |
| 1-2 | 264.04 | 232 | 0.879 | -2.05 |
| 1-3 | 118.06 | 116 | 0.983 | -0.19 |
| 1-4 | 43.9 | 41 | 0.934 | -0.44 |
| 2-0 | 276.21 | 250 | 0.905 | -1.65 |
| 2-1 | 316.91 | 317 | 1.0 | 0.01 |
| 2-2 | 194.71 | 222 | 1.14 | 2.01 |
| 2-3 | 82.09 | 79 | 0.962 | -0.35 |
| 2-4 | 28.85 | 30 | 1.04 | 0.21 |
| 3-0 | 154.73 | 157 | 1.015 | 0.19 |
| 3-1 | 167.34 | 148 | 0.884 | -1.54 |
| 3-2 | 97.79 | 128 | 1.309 | 3.1 |
| 3-3 | 41.57 | 51 | 1.227 | 1.47 |
| 3-4 | 14.21 | 10 | 0.704 | -1.12 |
| 4-0 | 71.11 | 79 | 1.111 | 0.95 |
| 4-1 | 72.59 | 68 | 0.937 | -0.55 |
| 4-2 | 40.16 | 45 | 1.121 | 0.77 |
| 4-3 | 16.57 | 12 | 0.724 | -1.13 |
| 4-4 | 6.53 | 5 | 0.766 | -0.6 |
| other | 185.17 | 176 | 0.95 | -0.7 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 260.18 | 274 | 0.89 |
| 1 | 638.62 | 667 | 1.23 |
| 2 | 909.4 | 866 | -1.65 |
| 3 | 827.5 | 799 | -1.12 |
| 4 | 587.89 | 602 | 0.63 |
| 5 | 338.8 | 355 | 0.92 |
| 6+ | 290.62 | 290 | -0.04 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 701.08 | 716 | 0.62 |
| draw 2-2+ | 243.18 | 278 | 2.31 |
| home by 1 | 782.99 | 835 | 2.08 |
| home by 2 | 488.98 | 444 | -2.18 |
| home by 3 | 243.6 | 234 | -0.64 |
| home by 4+ | 169.46 | 166 | -0.27 |
| away by 1 | 649.92 | 615 | -1.5 |
| away by 2 | 343.04 | 325 | -1.02 |
| away by 3 | 146.13 | 143 | -0.26 |
| away by 4+ | 84.63 | 97 | 1.36 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 434 | 0.2749 | 0.2258 | -2.29 |
| 0.3–0.4 | 2275 | 0.3495 | 0.3407 | -0.88 |
| 0.4–0.5 | 768 | 0.4386 | 0.4167 | -1.23 |
| 0.5–1.0 | 376 | 0.5973 | 0.5745 | -0.92 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1245 expected, 0.1212 observed
* top 3: 0.327 expected, 0.326 observed
* top 5: 0.4897 expected, 0.4851 observed
* top 7: 0.6182 expected, 0.6104 observed
* top 10: 0.7573 expected, 0.763 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2337 | 3.01255 | 0.19863 | 0.4925 / 0.4986 | 0.07273 / 0.07056 | 190737 |
| v47_calibrated | 2337 | 3.01255 | 0.19863 | 0.4925 / 0.4986 | 0.07273 / 0.07056 | 190737 |
| v49_smoothed_v51_base | 2337 | 2.94147 | 0.19873 | 0.4882 / 0.4894 | 0.07204 / 0.0668 | 190737 |
| dixon_coles | 2337 | 2.93888 | 0.19888 | 0.4857 / 0.4808 | 0.07099 / 0.06336 | 190737 |
| bivariate_poisson | 2337 | 2.94284 | 0.19859 | 0.4869 / 0.4886 | 0.06862 / 0.06479 | 190737 |
| neg_binomial_dc | 2337 | 2.939 | 0.19887 | 0.484 / 0.4798 | 0.07189 / 0.06354 | 190737 |
| cell_recalibration | 2337 | 2.94534 | 0.19876 | 0.4831 / 0.496 | 0.06733 / 0.06795 | 190737 |
| cell_recalibration_by_total_ml | 2337 | 2.94633 | 0.19891 | 0.4852 / 0.4953 | 0.0667 / 0.06935 | 190737 |
| league_total_hierarchical | 2337 | 2.94774 | 0.1987 | 0.4882 / 0.5025 | 0.06907 / 0.07048 | 190737 |
| subset_v51_base | 1403 | 2.94709 | 0.19868 | 0.4904 / 0.4843 | 0.0709 / 0.06425 | 78706 |
| v51_pooled_bugfix | 1403 | 2.94813 | 0.19865 | 0.4918 / 0.4847 | 0.07068 / 0.06417 | 78706 |
| history_poisson_only | 1332 | 3.00116 | 0.2088 | 0.4489 / 0.4913 | 0.06122 / 0.06568 | 74579 |
| elo_only | 1332 | 3.00705 | 0.21336 | 0.452 / 0.4733 | 0.05872 / 0.06154 | 74579 |
| venue_only | 1332 | 3.01802 | 0.20907 | 0.4602 / 0.5003 | 0.05589 / 0.06935 | 74579 |
| form_only | 1332 | 3.0666 | 0.21565 | 0.4392 / 0.5013 | 0.05762 / 0.06934 | 74579 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0724 (-0.1205 to -0.0284), 18 days; Bet 1 +0.17 (+0.01 to +0.34), 18 days
* v47_calibrated: log loss -0.0724 (-0.1205 to -0.0284), 18 days; Bet 1 +0.17 (+0.01 to +0.34), 18 days
* dixon_coles: log loss +0.0028 (-0.0009 to +0.0061), 18 days; Bet 1 -0.05 (-0.24 to +0.13), 18 days
* bivariate_poisson: log loss -0.0013 (-0.0064 to +0.0034), 18 days; Bet 1 -0.24 (-0.45 to -0.07), 18 days
* neg_binomial_dc: log loss +0.0030 (-0.0006 to +0.0062), 18 days; Bet 1 -0.10 (-0.35 to +0.13), 18 days
* cell_recalibration: log loss -0.0029 (-0.0086 to +0.0027), 18 days; Bet 1 -0.17 (-0.47 to +0.17), 18 days
* cell_recalibration_by_total_ml: log loss -0.0045 (-0.0087 to -0.0003), 18 days; Bet 1 -0.15 (-0.45 to +0.17), 18 days
* league_total_hierarchical: log loss -0.0074 (-0.0149 to +0.0000), 18 days; Bet 1 +0.01 (-0.37 to +0.41), 18 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0024 (-0.0064 to +0.0013), 18 days; Bet 1 +0.08 (-0.19 to +0.39), 18 days
* history_poisson_only (games with V51 evidence only): log loss -0.0744 (-0.1105 to -0.0395), 18 days; Bet 1 +1.49 (-0.26 to +3.77), 6 days
* elo_only (games with V51 evidence only): log loss -0.0815 (-0.1227 to -0.0422), 18 days; Bet 1 +0.06 (-1.46 to +2.13), 6 days
* venue_only (games with V51 evidence only): log loss -0.0909 (-0.1321 to -0.0539), 18 days; Bet 1 +0.54 (-0.99 to +2.28), 6 days
* form_only (games with V51 evidence only): log loss -0.1627 (-0.2128 to -0.1134), 18 days; Bet 1 -0.70 (-1.89 to +0.54), 6 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 982 | 3.05807 | 0.20563 | 0.4664 / 0.5038 | 0.05436 / 0.06858 | 80384 |
| v47_calibrated | 982 | 3.05807 | 0.20563 | 0.4664 / 0.5038 | 0.05436 / 0.06858 | 80384 |
| v49_smoothed_v51_base | 982 | 2.94027 | 0.20553 | 0.4664 / 0.4967 | 0.05479 / 0.06563 | 80384 |
| dixon_coles | 982 | 2.93873 | 0.20545 | 0.4725 / 0.4899 | 0.05484 / 0.06283 | 80384 |
| bivariate_poisson | 982 | 2.93835 | 0.20538 | 0.4613 / 0.4973 | 0.05538 / 0.06397 | 80384 |
| neg_binomial_dc | 982 | 2.93904 | 0.20542 | 0.4695 / 0.49 | 0.05382 / 0.06334 | 80384 |
| cell_recalibration | 982 | 2.93946 | 0.20574 | 0.4725 / 0.498 | 0.0539 / 0.06736 | 80384 |
| cell_recalibration_by_total_ml | 982 | 2.94113 | 0.20563 | 0.4776 / 0.4978 | 0.05441 / 0.06846 | 80384 |
| league_total_hierarchical | 982 | 2.95795 | 0.20577 | 0.4695 / 0.501 | 0.05418 / 0.06631 | 80384 |
| subset_v51_base | 950 | 2.9466 | 0.20674 | 0.4621 / 0.4955 | 0.05417 / 0.06547 | 79158 |
| v51_pooled_bugfix | 950 | 2.94659 | 0.20687 | 0.4674 / 0.4945 | 0.05406 / 0.06633 | 79158 |
| history_poisson_only | 950 | 2.98716 | 0.21236 | 0.4663 / 0.5057 | 0.04961 / 0.06754 | 79158 |
| elo_only | 950 | 2.98834 | 0.21467 | 0.46 / 0.4886 | 0.04961 / 0.06341 | 79158 |
| venue_only | 948 | 3.01712 | 0.21497 | 0.4631 / 0.5156 | 0.04969 / 0.07111 | 78836 |
| form_only | 950 | 3.04938 | 0.21976 | 0.4411 / 0.5061 | 0.04342 / 0.06884 | 79158 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0970 (-0.1827 to -0.0248), 7 days; Bet 1 -0.01 (-0.16 to +0.14), 7 days
* v47_calibrated: log loss -0.0970 (-0.1827 to -0.0248), 7 days; Bet 1 -0.01 (-0.16 to +0.14), 7 days
* dixon_coles: log loss -0.0000 (-0.0033 to +0.0029), 7 days; Bet 1 +0.10 (+0.02 to +0.19), 7 days
* bivariate_poisson: log loss -0.0035 (-0.0110 to +0.0041), 7 days; Bet 1 +0.07 (-0.22 to +0.29), 7 days
* neg_binomial_dc: log loss -0.0003 (-0.0038 to +0.0032), 7 days; Bet 1 +0.12 (-0.06 to +0.29), 7 days
* cell_recalibration: log loss +0.0007 (-0.0007 to +0.0018), 7 days; Bet 1 +0.12 (-0.24 to +0.47), 7 days
* cell_recalibration_by_total_ml: log loss -0.0028 (-0.0065 to +0.0007), 7 days; Bet 1 -0.24 (-0.92 to +0.21), 7 days
* league_total_hierarchical: log loss -0.0258 (-0.0466 to -0.0107), 7 days; Bet 1 -0.22 (-0.79 to +0.29), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0009 (-0.0036 to +0.0014), 7 days; Bet 1 +0.12 (+0.02 to +0.21), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0471 (-0.0958 to -0.0072), 7 days; Bet 1 +0.17 (-0.65 to +1.26), 7 days
* elo_only (games with V51 evidence only): log loss -0.0464 (-0.0960 to -0.0060), 7 days; Bet 1 +0.87 (-0.52 to +2.60), 7 days
* venue_only (games with V51 evidence only): log loss -0.0782 (-0.1351 to -0.0326), 7 days; Bet 1 +0.10 (-1.68 to +1.69), 6 days
* form_only (games with V51 evidence only): log loss -0.1110 (-0.1667 to -0.0649), 7 days; Bet 1 -0.07 (-1.74 to +2.13), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3319 | 3.02602 | 0.2007 | 0.4848 / 0.5001 | 0.06729 / 0.06997 | 271121 |
| v47_calibrated | 3319 | 3.02602 | 0.2007 | 0.4848 / 0.5001 | 0.06729 / 0.06997 | 271121 |
| v49_smoothed_v51_base | 3319 | 2.94111 | 0.20074 | 0.4818 / 0.4915 | 0.06693 / 0.06645 | 271121 |
| dixon_coles | 3319 | 2.93883 | 0.20082 | 0.4818 / 0.4835 | 0.0662 / 0.0632 | 271121 |
| bivariate_poisson | 3319 | 2.94151 | 0.2006 | 0.4794 / 0.4911 | 0.0647 / 0.06455 | 271121 |
| neg_binomial_dc | 3319 | 2.93901 | 0.20081 | 0.4797 / 0.4828 | 0.06653 / 0.06348 | 271121 |
| cell_recalibration | 3319 | 2.9436 | 0.20083 | 0.48 / 0.4966 | 0.06335 / 0.06778 | 271121 |
| cell_recalibration_by_total_ml | 3319 | 2.94479 | 0.2009 | 0.483 / 0.496 | 0.06306 / 0.06908 | 271121 |
| league_total_hierarchical | 3319 | 2.95076 | 0.20079 | 0.4827 / 0.502 | 0.06466 / 0.06924 | 271121 |
| subset_v51_base | 2353 | 2.94689 | 0.20193 | 0.479 / 0.4888 | 0.06251 / 0.06486 | 157864 |
| v51_pooled_bugfix | 2353 | 2.94751 | 0.20197 | 0.4819 / 0.4887 | 0.06234 / 0.06525 | 157864 |
| history_poisson_only | 2282 | 2.99533 | 0.21028 | 0.4562 / 0.4973 | 0.05524 / 0.06664 | 153737 |
| elo_only | 2282 | 2.99926 | 0.21391 | 0.4553 / 0.4796 | 0.05403 / 0.0625 | 153737 |
| venue_only | 2280 | 3.01765 | 0.21152 | 0.4614 / 0.5067 | 0.0527 / 0.07026 | 153415 |
| form_only | 2282 | 3.05943 | 0.21736 | 0.44 / 0.5033 | 0.05031 / 0.06908 | 153737 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0793 (-0.1221 to -0.0416), 25 days; Bet 1 +0.12 (-0.01 to +0.25), 25 days
* v47_calibrated: log loss -0.0793 (-0.1221 to -0.0416), 25 days; Bet 1 +0.12 (-0.01 to +0.25), 25 days
* dixon_coles: log loss +0.0020 (-0.0006 to +0.0046), 25 days; Bet 1 -0.00 (-0.14 to +0.12), 25 days
* bivariate_poisson: log loss -0.0019 (-0.0062 to +0.0022), 25 days; Bet 1 -0.15 (-0.32 to -0.00), 25 days
* neg_binomial_dc: log loss +0.0021 (-0.0006 to +0.0047), 25 days; Bet 1 -0.04 (-0.23 to +0.13), 25 days
* cell_recalibration: log loss -0.0019 (-0.0061 to +0.0020), 25 days; Bet 1 -0.09 (-0.34 to +0.19), 25 days
* cell_recalibration_by_total_ml: log loss -0.0041 (-0.0072 to -0.0008), 25 days; Bet 1 -0.17 (-0.45 to +0.08), 25 days
* league_total_hierarchical: log loss -0.0125 (-0.0212 to -0.0051), 25 days; Bet 1 -0.06 (-0.38 to +0.27), 25 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0050 to +0.0008), 25 days; Bet 1 +0.09 (-0.11 to +0.32), 25 days
* history_poisson_only (games with V51 evidence only): log loss -0.0667 (-0.0985 to -0.0387), 25 days; Bet 1 +0.78 (-0.22 to +2.04), 13 days
* elo_only (games with V51 evidence only): log loss -0.0717 (-0.1067 to -0.0414), 25 days; Bet 1 +0.49 (-0.69 to +1.79), 13 days
* venue_only (games with V51 evidence only): log loss -0.0873 (-0.1220 to -0.0572), 25 days; Bet 1 +0.32 (-0.84 to +1.56), 12 days
* form_only (games with V51 evidence only): log loss -0.1483 (-0.1917 to -0.1104), 25 days; Bet 1 -0.36 (-1.46 to +0.93), 13 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 50699 | 3379 | 0.06665 | 0.06517 | +0.00 (+0.00 to +0.00), 26 days |
| calibrated_ranking (V47 grid) | development | 50699 | 3415 | 0.06736 | 0.06508 | -0.00 (-0.19 to +0.18), 26 days |
| uncertainty_adjusted | development | 50699 | 3320 | 0.06548 | 0.06468 | -0.13 (-0.38 to +0.12), 26 days |
| diversified (cap 2) | development | 50699 | 3153 | 0.06219 | 0.06101 | -0.59 (-1.03 to -0.23), 26 days |
| diversified (cap 3) | development | 50699 | 3399 | 0.06704 | 0.06474 | -0.03 (-0.21 to +0.11), 26 days |
| winning_margin_first | development | 50699 | 3215 | 0.06341 | 0.06278 | -0.33 (-0.74 to +0.04), 26 days |
| model_consensus | development | 50699 | 3335 | 0.06578 | 0.06496 | -0.11 (-0.29 to +0.07), 26 days |
| robust_max_min | development | 50699 | 3250 | 0.0641 | 0.06411 | -0.21 (-0.54 to +0.12), 26 days |
| top5_joint (live) | final | 11710 | 699 | 0.05969 | 0.06858 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 697 | 0.05952 | 0.06853 | -0.03 (-0.18 to +0.10), 7 days |
| uncertainty_adjusted | final | 11710 | 702 | 0.05995 | 0.06822 | +0.07 (-0.18 to +0.33), 7 days |
| diversified (cap 2) | final | 11710 | 715 | 0.06106 | 0.06431 | +0.17 (-0.19 to +0.59), 7 days |
| diversified (cap 3) | final | 11710 | 715 | 0.06106 | 0.06823 | +0.11 (-0.08 to +0.28), 7 days |
| winning_margin_first | final | 11710 | 746 | 0.06371 | 0.066 | +0.51 (+0.05 to +0.88), 7 days |
| model_consensus | final | 11710 | 699 | 0.05969 | 0.06841 | +0.04 (-0.08 to +0.14), 7 days |
| robust_max_min | final | 11710 | 695 | 0.05935 | 0.06775 | +0.02 (-0.37 to +0.42), 7 days |
| top5_joint (live) | all | 62409 | 4078 | 0.06534 | 0.06581 | +0.00 (+0.00 to +0.00), 33 days |
| calibrated_ranking (V47 grid) | all | 62409 | 4112 | 0.06589 | 0.06573 | -0.01 (-0.15 to +0.13), 33 days |
| uncertainty_adjusted | all | 62409 | 4022 | 0.06445 | 0.06534 | -0.09 (-0.29 to +0.11), 33 days |
| diversified (cap 2) | all | 62409 | 3868 | 0.06198 | 0.06163 | -0.43 (-0.81 to -0.11), 33 days |
| diversified (cap 3) | all | 62409 | 4114 | 0.06592 | 0.06539 | -0.00 (-0.14 to +0.13), 33 days |
| winning_margin_first | all | 62409 | 3961 | 0.06347 | 0.06339 | -0.16 (-0.51 to +0.19), 33 days |
| model_consensus | all | 62409 | 4034 | 0.06464 | 0.06561 | -0.08 (-0.23 to +0.06), 33 days |
| robust_max_min | all | 62409 | 3945 | 0.06321 | 0.0648 | -0.16 (-0.44 to +0.10), 33 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 26 | 7 | 1 / 1.909 | 4 / 3.415 | 0.0734 | +0.000 (+0.000 to +0.000), 26 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.353 | 0 / 0.63 | 0.0706 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 26 | 7 | 0 / 1.98 | 4 / 3.541 | 0.0762 | -0.038 (-0.115 to +0.000), 26 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.388 | 0 / 0.692 | 0.0777 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 33 | 0 | 4 / 4.124 | 7 / 7.332 | 0.125 | +0.077 (-0.077 to +0.231), 26 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.966 | 0 / 1.703 | 0.138 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 33 | 0 | 4 / 4.16 | 8 / 7.375 | 0.1261 | +0.077 (-0.077 to +0.231), 26 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.98 | 2 / 1.718 | 0.14 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 5 | 3 / 2.767 | 7 / 4.915 | 0.0988 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 3 | 4 | 0 / 0.308 | 1 / 0.546 | 0.1028 | +0.000 (+0.000 to +0.000), 1 days |
| world_reliability | all | 33 | 0 | 3 / 4.028 | 7 / 7.167 | 0.1221 | +0.038 (-0.077 to +0.192), 26 days |
| world_reliability | final | 7 | 0 | 0 / 0.953 | 0 / 1.697 | 0.1361 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 33 | 0.12121 | 0.12498 | -0.38 (-9.76 to +11.68), 33 days |
| ranks 2-10 | 297 | 0.12458 | 0.11417 | +1.04 (-3.41 to +5.76), 33 days |
| ranks 11-100 | 2936 | 0.09298 | 0.09655 | -0.37 (-2.50 to +1.72), 33 days |
| rank 101+ | 236963 | 0.06782 | 0.06551 | +0.41 (-0.56 to +1.54), 32 days |

