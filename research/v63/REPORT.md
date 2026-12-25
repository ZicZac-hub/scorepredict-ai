# V63: tests of its weak spots

26 December 2026. Rules, ideas, settings and the final period: `research/v63_repair_protocol.json`. Made with `python v63_research.py --archive --at 2026-12-26T00:00:00+00:00`. All numbers: `results.json`.

**Result: nothing beat V63 on its own frozen matches, so nothing changed.** The table of expected and real low scores was looked at before the ideas were listed. The ideas and the final period were fixed before any idea was scored.

A gain is the difference in log probability of the real score, per match. "Forced change" scores the best *other* setting, because every day was also allowed to keep V63. Ranges resample whole Sydney days.

## The same matches, three models

| | Matches | Log loss | Brier | Likeliest score right | Real score in the five likeliest | Expected |
| --- | --- | --- | --- | --- | --- | --- |
| V58, all 14 days | 1,119 | 2.9547 | 0.9301 | 130 | 539 | 541.7 |
| Bookmaker prices, all 14 days | 1,119 | 2.9567 | 0.9299 | 132 | 538 | 542.6 |
| V63, all 14 days | 1,119 | 2.9553 | 0.9300 | 132 | 536 | 542.1 |
| V58, 22 to 26 Dec | 214 | 2.8653 | 0.9152 | 34 | 123 | 110.9 |
| Bookmaker prices, 22 to 26 Dec | 214 | 2.8646 | 0.9144 | 38 | 123 | 112.0 |
| V63, 22 to 26 Dec | 214 | 2.8645 | 0.9148 | 35 | 122 | 111.4 |

| V63 in | Matches | Log loss | Five likeliest, real | Expected | 0-0, real | Expected |
| --- | --- | --- | --- | --- | --- | --- |
| 0-0 chance 9% or more | 207 | 2.6190 | 132 | 119.7 | 20 | 24.1 |
| cups | 56 | 2.6388 | 35 | 27.6 | 5 | 4.0 |
| evidence high | 236 | 3.0332 | 107 | 114.8 | 8 | 15.6 |
| evidence low | 673 | 2.9529 | 331 | 319.6 | 36 | 43.4 |
| evidence medium | 210 | 2.8757 | 98 | 107.6 | 20 | 16.5 |
| leagues | 1,063 | 2.9720 | 501 | 514.5 | 59 | 71.5 |
| line-ups confirmed | 9 | 3.1257 | 3 | 3.9 | 0 | 0.4 |
| no line-ups | 1,110 | 2.9539 | 533 | 538.1 | 64 | 75.1 |

"Evidence" is the completeness label stored with the forecast. Only nine matches had confirmed line-ups at their forecast, so nothing can be said about them. Cup matches are recognised by their name.

## Tables

1,119 matches frozen before kickoff, 2026-12-13 to 2026-12-26 (14 Sydney days). Days from 2026-12-22 are the final period. Replays only: none of these is a live result.

| Event | Expected | Real | Final period, expected | Real |
| --- | --- | --- | --- | --- |
| 0-0 | 75.5 | 64 | 17.6 | 16 |
| 1-0 | 98.4 | 116 | 21.0 | 29 |
| 0-1 | 81.1 | 79 | 17.7 | 19 |
| 1-1 | 126.8 | 121 | 24.9 | 28 |
| home team scores 0 | 256.6 | 238 | 55.9 | 47 |
| away team scores 0 | 335.6 | 324 | 69.2 | 69 |
| 0 or 1 goal | 255.0 | 259 | 56.3 | 64 |
| up to 2 goals | 517.9 | 506 | 108.6 | 113 |
| 5 or more goals | 188.1 | 198 | 30.7 | 37 |

| Idea | Days that kept V63 | Forced change: gain per match, earlier days | Final days, 95% range | Verdict |
| --- | --- | --- | --- | --- |
| Share of bookmaker prices | 9 of 9 | -0.0009 (-0.0024 to +0.0020) | -0.0009 (-0.0042 to +0.0029) | V63 kept on every day |
| Zero-goal chance | 9 of 9 | -0.0006 (-0.0038 to +0.0010) | +0.0010 (-0.0063 to +0.0062) | V63 kept on every day |
| 0-0, 1-0 and 1-1 separately | 9 of 9 | -0.0010 (-0.0030 to -0.0001) | -0.0019 (-0.0101 to +0.0042) | V63 kept on every day |
| Attack and defence form | 9 of 9 | -0.0003 (-0.0016 to +0.0003) | +0.0011 (-0.0006 to +0.0028) | V63 kept on every day |
| Home and away form | 9 of 9 | -0.0001 (-0.0013 to +0.0007) | +0.0001 (-0.0030 to +0.0032) | V63 kept on every day |
| Slower or livelier match | 9 of 9 | -0.0001 (-0.0005 to +0.0003) | +0.0005 (-0.0001 to +0.0011) | V63 kept on every day |
| Sharper or flatter scores | 9 of 9 | -0.0032 (-0.0098 to +0.0011) | -0.0011 (-0.0068 to +0.0041) | V63 kept on every day |
| Thin evidence | 9 of 9 | -0.0066 (-0.0115 to -0.0047) | +0.0000 (-0.0091 to +0.0098) | V63 kept on every day |

| Five lines | Doubles | Expected hits | Hits |
| --- | --- | --- | --- |
| all | 457 | 30.02 | 29 |
| one score on 4 or 5 lines | 166 | 10.54 | 15 |
| capped at 2 | 457 | 28.11 | 32 |
| capped at 3 | 457 | 29.85 | 32 |
| one score on at most 3 lines | 291 | 19.48 | 14 |

Archive: 4,029 matches, 2026-11-19 to 2026-12-25 (37 days). The grid here is close to V63, not V63: its first half is the grid before V52's layer.

| Event | Expected | Real |
| --- | --- | --- |
| 0-0 | 266.3 | 284 |
| 1-0 | 354.3 | 399 |
| 0-1 | 294.2 | 309 |
| 1-1 | 451.5 | 465 |
| home team scores 0 | 923.8 | 935 |
| away team scores 0 | 1190.5 | 1230 |
| 0 or 1 goal | 914.9 | 992 |
| up to 2 goals | 1847.6 | 1900 |
| 5 or more goals | 701.7 | 678 |

| Idea | Days that kept V63 | Forced change: gain per match, earlier days | Final days, 95% range | Verdict |
| --- | --- | --- | --- | --- |
| Share of bookmaker prices | 3 of 31 | +0.0030 (+0.0014 to +0.0045) | +0.0015 (-0.0028 to +0.0065) | better, needs forward days |
| Zero-goal chance | 23 of 31 | -0.0003 (-0.0015 to +0.0012) | -0.0017 (-0.0044 to +0.0014) | not proven |
| 0-0, 1-0 and 1-1 separately | 0 of 31 | -0.0004 (-0.0022 to +0.0017) | +0.0018 (-0.0056 to +0.0075) | not proven |
| Slower or livelier match | 31 of 31 | -0.0006 (-0.0015 to -0.0001) | +0.0001 (-0.0007 to +0.0008) | V63 kept on every day |
| Sharper or flatter scores | 11 of 31 | +0.0005 (-0.0018 to +0.0024) | -0.0029 (-0.0094 to +0.0048) | not proven |

| Five lines | Doubles | Expected hits | Hits |
| --- | --- | --- | --- |
| all | 1691 | 108.15 | 107 |
| one score on at most 3 lines | 1017 | 65.93 | 55 |
| capped at 2 | 1691 | 101.28 | 102 |
| capped at 3 | 1691 | 107.48 | 106 |
| one score on 4 or 5 lines | 674 | 42.22 | 52 |
