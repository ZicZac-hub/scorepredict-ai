# V65: the replay repeated, and repeated again on corrected inputs

28 December 2026. Everything here is a replay of days that had been looked at before. None of it is an official V65 result.

## 1. The published study can be repeated exactly

`python v65_train.py --study` on the release commit (`aee8630`) and its data gave every published hit count, log loss and line rule again: V63 25 of 440, V64 28, V65 27, prices alone 28, and 31 with no score on more than three lines. 232 other stored numbers differ slightly: the release holds 357 older matches that were stored after the study had run. On later code the same inputs are read with `--as-published --out <folder>`.

## 2. What the audit said about its inputs

| Finding | Checked again with separate code |
| --- | --- |
| Matches in the study | 1,275, all found |
| Their prices would be refused by a lock | 332 (282 not updated for six hours, 50 not downloaded for 90 minutes) |
| The same among the 1,039 judged matches | 215 |
| Confirmed line-ups among them | 9 |
| V63's misses without at least one right single score | 397 of 415. 210 had neither, 187 had one, 18 had both but not on one line |
| Results used before they had been received | 1 |
| Results left out although they had been received | 11 |
| Matches worked out for the pair of 30 December | 14 of 38 priced, 91 of 703 pairs. All 38 give the same pair |

## 3. On corrected inputs

`python v65_train.py --study` after the repair: only price lists that a lock accepts, for V63 and V64 alike, and every result from the moment it was received. 943 of the 1,275 matches remain, 528 on 7 days could be judged, with weights fitted on earlier days.

| Engine | Log loss | Hits of 210 doubles | Expected |
| --- | --- | --- | --- |
| V63 | 2.86263 | 10 | 14.75 |
| V64 | 2.85291 | 11 | 15.03 |
| V65 | 2.85929 | 10 | 14.95 |
| Prices alone | 2.94659 | 9 | 14.49 |

* V65 against V63: +0.0033 per match, range +0.0001 to +0.0062. No double was won or lost.
* V64 alone stays ahead of V65: +0.0064, range +0.0031 to +0.0113. The gain comes from rare scores that never stand on a line, so it brought one hit more in 210.
* All engines hit less often than expected (about 15). With 210 doubles chance alone does that in about one sample of nine.
* A new fit would give V64 55% in the linear form (range 15% to 90%), or exponents of 0.69 and 0.34 in the log-linear one, which now passes its rule too. **The weights in force were not changed.** New weights need 28 fresh days with a range above zero and a reviewed release.
* Of the 18 football ideas none helped both alone and beside V65.

Full numbers: `corrected_results.json`.
