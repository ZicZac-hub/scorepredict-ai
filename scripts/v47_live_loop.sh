#!/usr/bin/env bash
# V47 live loop: GitHub throttles this repository's cron schedules (often only
# a few runs a day), which would miss the 35-minute freeze window. One job
# therefore stays alive for LOOP_MINUTES, running every LOOP_SLEEP seconds,
# and the workflow re-dispatches itself when it ends.
set -u
# The loop runs `git pull`, which can rewrite this file while bash is still
# reading it. Everything lives in main(), parsed in full before it runs.
main() {
end=$(( $(date +%s) + ${LOOP_MINUTES:-290} * 60 ))
sleep_for=${LOOP_SLEEP:-240}
last_status_push=0
last_backtest=0
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'

publish() {
  git add data/v47_pro_five/
  if [ -d data/zz_agents ]; then git add data/zz_agents/; fi
  if git diff --cached --quiet; then return 0; fi
  local now important
  now=$(date +%s)
  important=$(git diff --cached --name-only | grep -v -e '^data/v47_pro_five/status.json$' \
    -e '^data/v47_pro_five/v51/status.json$' -e '^data/v47_pro_five/v51/requests_live/' -e '^data/v47_pro_five/v51/decisions/' \
    -e '^data/v47_pro_five/v51/requests_shadow/' -e '^data/v47_pro_five/v52/status.json$' \
    -e '^data/v47_pro_five/v51/requests_v53/' -e '^data/v47_pro_five/v51/requests_prices/' \
    -e '^data/v47_pro_five/v52/decisions/' -e '^data/v47_pro_five/result_waits/' \
    -e '^data/v47_pro_five/v51/collection_log/' -e '^data/v47_pro_five/v51/account_usage/' \
    -e '^data/zz_agents/' \
    -e '^data/v47_pro_five/v51/stats_absent/' -e '^data/v47_pro_five/v51/league_coverage/checked.json$' || true)
  # Status-only changes are published at most every 30 minutes.
  if [ -z "$important" ] && [ $(( now - last_status_push )) -lt 1800 ]; then
    git reset -q
    return 0
  fi
  git commit -q -m 'data: V47 pro five doubles [skip ci]'
  for attempt in 1 2 3 4 5; do
    git fetch -q origin main
    if git rebase -q origin/main; then
      if git push -q origin HEAD:main; then
        last_status_push=$now
        return 0
      fi
    else
      git rebase --abort
      echo '::warning::V47 publication conflicted; recomputing next round'
      git reset -q --hard origin/main
      return 0
    fi
    sleep $(( attempt * 3 ))
  done
  echo '::warning::V47 push failed after retries'
}

while :; do
  git pull -q --rebase --autostash origin main || { git rebase --abort 2>/dev/null; git reset -q --hard origin/main; }
  # The agents' backup job may have written their records meanwhile: keep the published copy.
  if [ -n "$(git diff --name-only --diff-filter=U -- data/zz_agents)" ]; then
    git reset -q -- data/zz_agents; git checkout -q -- data/zz_agents
  fi
  if ! python v47_pro_five.py --capture --freeze > /tmp/v47.log 2>&1; then
    echo '::warning::V47 cycle failed'; tail -30 /tmp/v47.log
  fi
  # Publish verified finals immediately, before longer prediction/research cycles.
  publish
  # V51 full evidence (tracked, never official): own request budget, locks 1 hour before kickoff.
  if [ "${V51_ENABLED:-true}" != "false" ]; then
    if ! V52_IN_LOOP=true timeout 300 python v51_full_evidence.py > /tmp/v51.log 2>&1; then
      echo '::warning::V51 cycle failed'; tail -20 /tmp/v51.log
    fi
  fi
  # V52 (owner, 13 Dec 2026: live from now): V51's evidence and grid plus the V52 layer; every
  # game locking from V52's start, the double and one-game pick from 14 Dec. Runs after V51 so
  # it uses the evidence V51 just collected; makes no API requests. V52_ENABLED=false stops it.
  if [ "${V52_ENABLED:-true}" != "false" ]; then
    if ! timeout 300 python v52_live.py > /tmp/v52.log 2>&1; then
      echo '::warning::V52 cycle failed'; tail -20 /tmp/v52.log
    else
      tail -1 /tmp/v52.log
    fi
    # A completed lock should not wait for optional research or backtests.
    publish
  fi
  # V53 (never official): freezes every match that could have been picked at the official lock,
  # the registered challengers' pairs and the same pair 40 and 20 minutes before kickoff.
  # Its own process after the lock is published; V53_SHADOWS_ENABLED=false switches it off.
  if [ "${V53_SHADOWS_ENABLED:-true}" != "false" ]; then
    if ! timeout 240 python v53_slate.py --cycle > /tmp/v53.log 2>&1; then
      echo '::warning::V53 shadow step failed'; tail -20 /tmp/v53.log
    fi
  fi
  # V51 shadow arms (pre-registered, never official): line-ups after V51's locks, missing
  # injuries / predictions for big games, and the 40-minute lock on the same pair.
  # Own small request ledger; V51_SHADOWS_ENABLED=false switches it off.
  if [ "${V51_SHADOWS_ENABLED:-true}" != "false" ]; then
    if ! timeout 240 python v51_shadow_arms.py --cycle > /tmp/v51shadow.log 2>&1; then
      echo '::warning::V51 shadow arms failed'; tail -20 /tmp/v51shadow.log
    fi
  fi
  # Adaptive-strength shadow (pre-registered, never official): off unless the repository
  # variable ADAPTIVE_SHADOW_ENABLED is set to true. Reads saved files only; no API calls.
  if [ "${ADAPTIVE_SHADOW_ENABLED:-false}" = "true" ]; then
    if ! timeout 300 python adaptive_shadow.py --freeze > /tmp/adaptive.log 2>&1; then
      echo '::warning::Adaptive shadow failed'; tail -20 /tmp/adaptive.log
    fi
  fi
  if [ $(( $(date +%s) - last_backtest )) -ge 21600 ]; then
    python v47_backtest.py > /dev/null 2>&1 || echo '::warning::V47 backtest failed'
    python v47_sportmonks_shadow.py > /dev/null 2>&1 || echo '::warning::Sportmonks side-by-side report failed'
    python v48_value_research.py > /dev/null 2>&1 || echo '::warning::V48 money-check research failed'
    last_backtest=$(date +%s)
  fi
  # Six agents (zz_agents.py): check data, picks, results, the website and the jobs. They never make
  # or change a prediction. Their time comes out of the pause, so the next lock is never later.
  agents_from=$(date +%s)
  if [ "${ZZ_AGENTS_ENABLED:-true}" != "false" ]; then
    if ! timeout 120 python zz_agents.py --tick --budget 45 --executor live-loop > /tmp/zz.log 2>&1; then
      echo '::warning::The agents did not finish this cycle'; tail -20 /tmp/zz.log
    fi
  fi
  publish
  [ "$(date +%s)" -ge "$end" ] && break
  rest=$(( sleep_for - ( $(date +%s) - agents_from ) ))
  [ "$rest" -lt 30 ] && rest=30
  sleep "$rest"
done
last_status_push=0
publish
}
main "$@"
exit $?
