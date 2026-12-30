#!/usr/bin/env bash
# Rebase one finished commit onto origin/main when another job published first.
#
# Several jobs rebuild the same summary reports within minutes of each other. Those reports are
# recomputed from saved evidence on every run, so when only they clash, the copy already on main is
# kept and everything else in the commit (verified results, frozen records) is still published.
# A clash in any other file stops here, as before: evidence is never chosen automatically.
set -uo pipefail
checkout="${1:-.}"
reports='^data/(autobot/status|prospective_ledger/comparison|benchmark/summary|diagnostics/result_backfill|accuracy_diagnosis/(scoreline_calibration|v8_v25_matched|v25_freeze_monitor|v25_five_double_frontier)|(v26_temporal_calibration|v27_pair_selection|v28_independent_pair_trial|v25_anchored_challenger|v29_pair_sensitivity|v30_full_slate_ranking|v32_rank_discrimination|v33_early_rank_checkpoints)/status)\.json$'
git -C "$checkout" rebase origin/main && exit 0
while [ -d "$(git -C "$checkout" rev-parse --absolute-git-dir)/rebase-merge" ]; do
  clashes="$(git -C "$checkout" diff --name-only --diff-filter=U)"
  other="$(printf '%s\n' "$clashes" | grep -v -E "$reports" || true)"
  if [ -z "$clashes" ] || [ -n "$other" ]; then
    git -C "$checkout" rebase --abort || true
    echo "::error::Conflicting evidence needs review: ${other:-no readable conflict}"
    exit 1
  fi
  while IFS= read -r file; do   # in a rebase "ours" is the commit already on main
    git -C "$checkout" checkout --ours -- "$file" && git -C "$checkout" add -- "$file" || { git -C "$checkout" rebase --abort; exit 1; }
  done <<< "$clashes"
  if git -C "$checkout" diff --cached --quiet; then
    git -C "$checkout" rebase --skip || true
  else
    GIT_EDITOR=true git -C "$checkout" rebase --continue || true
  fi
done
# A rebase that could not even start leaves no state behind: never report that as done.
if ! git -C "$checkout" merge-base --is-ancestor origin/main HEAD; then
  echo "::error::The rebase onto main did not complete"
  exit 1
fi
echo "Kept the summary reports already on main"
