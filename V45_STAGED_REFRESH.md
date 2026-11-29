# V45 staged forecast refresh

Separate, append-only V8-near research refresh for the existing daily selector.
Three non-overlapping pre-match windows: 24–6 hours, 6–2 hours and 2 hours–45
minutes. At most one forecast per fixture per window, only after the original
V8 and legacy V8-near already exist. A prior near forecast in the same window
counts as that stage. Earliest archives remain untouched.

The collector may allocate one additional fixture per scheduled pass within its
existing provider-call and runtime limits, reusing its in-run league history
cache. Both seasons require known non-stale source observations and the current
season must have been fetched within six hours. The underlying history digest is
reproduced and a matching write-once history receipt is saved before the
recalculated probability grid. No forecast after kickoff or after its phase
closes. V45's existing daily policy and 24-hour age gate remain unchanged.
The staged records use the existing V8-near family; existing earliest-record
consumers retain their original selection. No claim of accuracy improvement.
Rollback variable V45_STAGED_REFRESH_ENABLED=false. Scheduler delays and
limited provider coverage may still prevent a phase from being captured.
