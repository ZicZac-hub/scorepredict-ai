# V45 daily evidence-first five-double research

A separate experimental policy, not a replacement for the immutable V45 market
trial or live production model. Scans the available archived V8-family forecasts
for the next 24 hours every ten minutes, with existing collectors providing the
source evidence. It does not add API requests or claim worldwide coverage.

Both matches must have authenticated original history and at least 55/100 V45
evidence points, with forecasts no more than 24 hours old. Every eligible
four-team same-provider pair is compared using the V43 integrated model.
Five exclusive joint outcomes must cover at least 4% of model mass. The
experimental ranking criterion multiplies modeled coverage by the weaker
fixture's evidence score divided by 100; it is not a calibrated probability.
Freeze at most one set per Sydney date, when the earliest eligible pair is
within two hours of kickoff, with at least 15 minutes remaining on both legs.
The slate is the currently available future archive, not all global matches.
If evidence is missing, wait; never force a selection or backfill past forecasts.

See V45 Data in Matchday Studio for counts, five choices, source evidence quality,
and verified regulation scores. Existing archives and the old market-only
protocol are untouched. Pending outcomes do not count as misses. Results are
reproduced from original records and separately captured finals; failed integrity
checks are excluded. No automatic promotion and no 70% claim.

The new workflow can be paused with V45_DAILY_SELECTION_ENABLED=false.
GitHub schedules can still be delayed; the wider decision window reduces but
does not eliminate skipped days. No new provider requests or subscription cost
are introduced by this selector.

## V45 v2 Sportmonks repair

Collect up to twelve completed xG matches per team across a 90-day window,
record venue counts, and exclude conflicting duplicate history. Use exact
whole-name aliases while preserving kickoff, home/away and identity checks.
Use verified independent Sportmonks historical xG when the existing xG source
is unavailable, only with six overall and three venue-specific observations
per team and an exact original forecast match. No duplicate xG adjustment.
Choose the best evidence among eligible archived versions of a fixture rather
than letting a newer receipt hide qualified V8 evidence. The v1 daily records
remain readable and unchanged. Existing Sportmonks packets are not overwritten;
new collection uses the wider history window. No subscription or quota increase.
