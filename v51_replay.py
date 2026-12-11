"""Replay of the V51 live selection policy on as-of slates (research only; writes no pick).

For every settled Sydney day the replay runs the live code path
(``v51_full_evidence.walk_day`` / ``evaluate_instant``): the same shared
decision cutoff (first kickoff - 60 minutes), the same bookmaker eligibility
(V49 leg rules), the same core-evidence gate and the same deterministic
ranking. Each instant sees forecasts and bookmaker quotes received by then.

Evidence before V51's live collection began is a reconstruction: team, league
and head-to-head lists fetched later, a result counted as public 2h15m after
its kickoff, back-filled line-ups left out. Every replayed slate says whether
it was reconstructed.

Methods (all with the same policy, only the score grids differ):

* ``market``   - every V51 weight 0 (the bookmaker market alone).
* ``deployed`` - the weights file live on main (v3); fitted through 10 Dec, so
                 in-sample for most replayed days: shown, never used to choose.
* ``bugfix``   - the v51 weights procedure (validated sources, ridge fit) run
                 for each day on earlier days only (nested: sources chosen on an
                 inner earlier/later split of those days). The bug-fix build.
* ``venue``    - only the home/away form weight, fitted on earlier days only.
* ``rest``     - only the rest and congestion effects, fitted on earlier days only.

Two tests:

* end-to-end: each method walks the day itself (its own pair and instant);
* fixed pair: every method's five lines on the pair the market method chose,
  at the same instant, separating score ranking from fixture selection.

Primary metric: Bet 1 (five lines) hits per verified eligible slate. The final
segment (FINAL_DAYS most recent settled days) is reported separately and
nothing in this module is chosen on it.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v49_dc_challenger as C
import v50_big_games as v50
import v51_full_evidence as F
import v51_model as M
import v51_research as R
import v51_settle
import v51_sources as S

METHODS = ("market", "deployed", "bugfix", "venue", "rest")
CHALLENGERS = ("venue", "rest")
FINAL_DAYS = 7
INNER_SHARE = 0.7           # inner split of the earlier days for choosing sources
FIRST_DAY = "2026-11-20"    # first Sydney day with forecasts and prices on both sides of it
OUT = "replay.json"


class Shared:
    """As-of slates and per-leg evidence, shared by every method."""

    def __init__(self, root, half_life, worldwide=None):
        self.root, self.half_life, self.worldwide = Path(root), half_life, worldwide
        self._rows, self._base = {}, {}

    def rows_at(self, at):
        if at not in self._rows:
            self._rows[at] = F._candidates(self.root, at, self.worldwide)
        return self._rows[at]

    def base(self, row, at):
        key = (str(row["forecast"]["fixture_id"]), at)
        if key not in self._base:
            f = row["forecast"]
            market = M.to_matrix(v50.smoothed(row))
            try:
                ev = S.evidence(self.root, f, at, league_id=v50.league_id(f), backfilled=True)
                comps, _ = F.components(self.root, market, ev, f, at, self.half_life)
                feats = F.feats_of(ev, f)
            except Exception:  # noqa: BLE001  as live: bad evidence means market only
                comps, feats = {c: None for c in M.COMPONENTS}, F.feats_of(F._empty_evidence())
            self._base[key] = {"market": market, "comps": comps, "feats": feats,
                               "core": comps.get("history") is not None and comps.get("venue") is not None}
        return self._base[key]


class MethodSlates:
    """The ``Slates`` interface the live walker uses, for one method's weights."""

    def __init__(self, shared, params_for_day):
        self.shared, self.params_for_day = shared, params_for_day
        self._models = {}

    def rows_at(self, at):
        return self.shared.rows_at(at)

    def model(self, row, at):
        key = (str(row["forecast"]["fixture_id"]), at)
        if key not in self._models:
            b = self.shared.base(row, at)
            params = self.params_for_day(V.sydney_day(row["forecast"]["kickoff_utc"]))
            q = M.combine(b["market"], b["comps"], params, b["feats"], params)
            self._models[key] = {"row": row, "matrix": q, "probs": M.to_probs(q), "market": b["market"],
                                 "core_evidence": b["core"]}
        return self._models[key]


# --------------------------------------------------------------- weights per day (earlier days only)

def fold_params(train_rows, days):
    """{method: {day: params}} with every fit on games before that day only."""
    zero = {p: 0.0 for p in M.PARAMS}
    out = {m: {} for m in ("bugfix", "venue", "rest")}
    notes = {m: {} for m in out}
    for day in days:
        train = [r for r in train_rows if r["day"] < day]
        if len(train) < M.MIN_ROWS:
            for m in out:
                out[m][day], notes[m][day] = dict(zero), "market_only_too_few_earlier_games"
            continue
        trainable = set(M.active_params(train))
        tdays = sorted({r["day"] for r in train})
        split = tdays[max(1, int(len(tdays) * INNER_SHARE)) - 1]
        inner, val = [r for r in train if r["day"] <= split], [r for r in train if r["day"] > split]
        groups, _ = M.validated_groups(inner, val)
        names = [n for g in groups for n in M.GROUPS[g] if n in trainable]
        out["bugfix"][day] = M.fit(train, active=names)["params"] if names else dict(zero)
        notes["bugfix"][day] = groups
        for m, want in (("venue", ["w_venue"]), ("rest", ["c_rest", "c_cong"])):
            names = [n for n in want if n in trainable]
            out[m][day] = M.fit(train, active=names)["params"] if names else dict(zero)
            notes[m][day] = names
    return out, notes


# --------------------------------------------------------------- grading

def _leg(row):
    f = row["forecast"]
    return {"fixture_id": str(f["fixture_id"]), "home_team_id": str(f["home_team_id"]),
            "away_team_id": str(f["away_team_id"]), "kickoff_utc": V.utc(f["kickoff_utc"]).isoformat(),
            "home_team": f.get("home_team"), "away_team": f.get("away_team")}


def grade(root, legs, lines, at, finals, now):
    states = [v51_settle.leg_state(root, l, at, finals, now) for l in legs]
    status = v51_settle.pair_state(states)
    scores = tuple(s["score"] for s in states)
    joint = [(x["score1"], x["score2"]) for x in lines]
    return {"status": status, "actual": list(scores),
            "five_hit": scores in joint[:5] if status == "verified" else None,
            "ten_hit": scores in joint[:10] if status == "verified" else None,
            "five_chance": round(sum(x["joint_probability"] for x in lines[:5]), 6),
            "ten_chance": round(sum(x["joint_probability"] for x in lines[:10]), 6),
            "five": [f"{a} & {b}" for a, b in joint[:5]]}


def _joint_logp(models, scores):
    total = 0.0
    for m, s in zip(models, scores):
        h, a = map(int, s.split("-"))
        p = float(m["matrix"][min(h, M.G - 1), min(a, M.G - 1)])
        total += math.log(max(p, 1e-9))
    return total


def day_instants(shared, raw_kickoffs, day, minutes):
    """Candidate lock instants: every big game of the day known afterwards, plus the slate
    as of the day's first possible lock. A superset of the live instants (see walk_day)."""
    first, last = F.day_window(day, minutes)
    lead = timedelta(minutes=minutes)
    kick = set(raw_kickoffs.get(day, ()))
    kick |= {V.utc(r["forecast"]["kickoff_utc"]) for r in shared.rows_at(first)["big"].get(day, [])}
    return sorted(k - lead for k in kick if first <= k - lead <= last)


def replay_day(root, shared, slates_by_method, day, minutes, finals, now, raw_kickoffs):
    """One Sydney day: each method end-to-end, and every method on the market's pair."""
    first, last = F.day_window(day, minutes)
    out = {"day": day, "end_to_end": {}, "fixed_pair": {}}
    market_choice = None
    instants = day_instants(shared, raw_kickoffs, day, minutes)
    out["instants"] = len(instants)
    for method, slates in slates_by_method.items():
        walk = F.walk_day(slates, "big", day, last, minutes, {}, instants=instants)
        if walk["state"] != "decided":
            loose = False
            out["end_to_end"][method] = {"status": "no_pick", "reason": "no_eligible_pair"}
            continue
        at, ranked = walk["at"], walk["result"]["ranked"]
        _, a, b, lines = ranked[0]
        g = grade(root, [_leg(a["row"]), _leg(b["row"])], lines, at, finals, now)
        g.update({"decision_cutoff_utc": at.isoformat(),
                  "fixtures": [f"{a['row']['forecast'].get('home_team')} v {a['row']['forecast'].get('away_team')}",
                               f"{b['row']['forecast'].get('home_team')} v {b['row']['forecast'].get('away_team')}"],
                  "fixture_ids": [str(a["row"]["forecast"]["fixture_id"]), str(b["row"]["forecast"]["fixture_id"])],
                  "eligible_pairs": len(ranked)})
        if g["status"] == "verified":
            g["joint_log_prob"] = round(_joint_logp([a, b], g["actual"]), 5)
        out["end_to_end"][method] = g
        if method == "market":
            market_choice = (at, a["row"], b["row"])
    if market_choice:
        at, ra, rb = market_choice
        for method, slates in slates_by_method.items():
            ma, mb = slates.model(ra, at), slates.model(rb, at)
            lines, _ = V.optimal_five(ma["probs"], mb["probs"], k=10)
            g = grade(root, [_leg(ra), _leg(rb)], lines, at, finals, now)
            if g["status"] == "verified":
                g["joint_log_prob"] = round(_joint_logp([ma, mb], g["actual"]), 5)
            out["fixed_pair"][method] = g
    return out


# --------------------------------------------------------------- summaries

def _wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - h) / d, 4), round((c + h) / d, 4)]


def summarise(days, method, test, bet="five"):
    rows = [d[test].get(method) for d in days]
    rows = [r for r in rows if r is not None]
    verified = [r for r in rows if r.get("status") == "verified"]
    wins = sum(bool(r[f"{bet}_hit"]) for r in verified)
    return {"slates": len(days), "verified": len(verified), "wins": wins, "losses": len(verified) - wins,
            "pending": sum(r.get("status") == "pending" for r in rows),
            "void": sum(r.get("status") == "void" for r in rows),
            "no_pick": sum(r.get("status") == "no_pick" for r in rows) + (len(days) - len(rows)),
            "missed_lock": 0,
            "hit_rate": round(wins / len(verified), 4) if verified else None,
            "wilson_95": _wilson(wins, len(verified)),
            "mean_coverage": round(float(np.mean([r[f"{bet}_chance"] for r in verified])), 4) if verified else None,
            "expected_hits": round(sum(r[f"{bet}_chance"] for r in verified), 3),
            "mean_joint_log_prob": round(float(np.mean([r["joint_log_prob"] for r in verified
                                                        if "joint_log_prob" in r])), 4) if verified else None}


def paired(days, a, b, test, key, reps=4000, seed=51):
    """Day-level paired difference (b - a) with a bootstrap 95% range over Sydney days."""
    diffs = []
    for d in days:
        ra, rb = d[test].get(a), d[test].get(b)
        if not ra or not rb or ra.get("status") != "verified" or rb.get("status") != "verified":
            continue
        if key == "five_hit" or key == "ten_hit":
            diffs.append(float(bool(rb[key])) - float(bool(ra[key])))
        elif key in ra and key in rb:
            diffs.append(rb[key] - ra[key])
    if not diffs:
        return {"days": 0}
    arr = np.array(diffs)
    rng = np.random.default_rng(seed)
    means = np.sort([arr[rng.integers(0, len(arr), len(arr))].mean() for _ in range(reps)])
    return {"days": len(diffs), "mean": round(float(arr.mean()), 5),
            "low_95": round(float(means[int(0.025 * reps)]), 5), "high_95": round(float(means[int(0.975 * reps) - 1]), 5),
            "better_days": int((arr > 0).sum()), "worse_days": int((arr < 0).sum())}


def calibration(days, method, test="end_to_end", bins=(0.0, 0.05, 0.07, 0.09, 1.0)):
    out = []
    rows = [d[test].get(method) for d in days]
    rows = [r for r in rows if r and r.get("status") == "verified"]
    for lo, hi in zip(bins, bins[1:]):
        sel = [r for r in rows if lo <= r["five_chance"] < hi]
        if sel:
            out.append({"predicted_range": [lo, hi], "slates": len(sel),
                        "mean_predicted": round(float(np.mean([r["five_chance"] for r in sel])), 4),
                        "observed": round(sum(bool(r["five_hit"]) for r in sel) / len(sel), 4)})
    return out


# --------------------------------------------------------------- run

def run(root=V.ROOT, now=None, days=None):
    root = Path(root)
    now = V.utc(now or datetime.now(timezone.utc))
    minutes = F.DEFAULT_LOCK_MINUTES
    deployed = F.load_weights(root)
    half_life = deployed["half_life"]
    raw = R.settled(root)
    train_rows = R.build(root, raw, half_life)
    finals = V._results(root)
    today = V.sydney_day(now)
    all_days = sorted({r["day"] for r in raw if r["big"] and r["day"] >= FIRST_DAY and r["day"] < today})
    if days:
        all_days = [d for d in all_days if d in set(days)]
    fits, notes = fold_params(train_rows, all_days)
    zero = {p: 0.0 for p in M.PARAMS}
    shared = Shared(root, half_life)
    slates = {"market": MethodSlates(shared, lambda d: zero),
              "deployed": MethodSlates(shared, lambda d: deployed["params"])}
    for m in ("bugfix", "venue", "rest"):
        slates[m] = MethodSlates(shared, lambda d, m=m: fits[m].get(d, zero))
    raw_kickoffs = defaultdict(set)
    for r in raw:
        if r["big"]:
            raw_kickoffs[r["day"]].add(V.utc(r["kickoff_utc"]))
    replayed = [replay_day(root, shared, slates, day, minutes, finals, now, raw_kickoffs) for day in all_days]
    final = set(all_days[-FINAL_DAYS:])
    segments = {"development": [d for d in replayed if d["day"] not in final],
                "final": [d for d in replayed if d["day"] in final], "all": replayed}
    report = {"generated_at_utc": now.isoformat(), "days": all_days, "final_days": sorted(final),
              "half_life_days": half_life, "training_games": len(train_rows),
              "reconstructed_evidence": True, "lock_minutes": minutes,
              "deployed_weights": {k: deployed[k] for k in ("fitted_at_utc", "fitted_through_day", "n")},
              "deployed_params": {k: v for k, v in deployed["params"].items() if v},
              "fold_choices": notes, "replayed": replayed, "summary": {}}
    for seg, items in segments.items():
        block = {}
        for test in ("end_to_end", "fixed_pair"):
            block[test] = {m: {"bet1_five": summarise(items, m, test, "five"),
                               "bet2_ten": summarise(items, m, test, "ten")} for m in METHODS}
            block[test]["paired_vs_market"] = {
                m: {k: paired(items, "market", m, test, k) for k in ("five_hit", "ten_hit", "joint_log_prob")}
                for m in METHODS if m != "market"}
        block["calibration_bet1"] = {m: calibration(items, m) for m in METHODS}
        report["summary"][seg] = block
    return report


def main():
    report = run()
    path = S.base(V.ROOT) / OUT
    S._write(path, json.loads(json.dumps(report, default=str)))
    print(json.dumps(report["summary"]["all"]["end_to_end"], default=str)[:3000])


if __name__ == "__main__":
    main()


# --------------------------------------------------------------- report

LABELS = {"market": "Market only", "deployed": "Current v51 weights (in-sample)",
          "bugfix": "Bug-fix build (weights from earlier days)", "venue": "Challenger: venue only",
          "rest": "Challenger: rest only"}


def _cell(s):
    rng = s["wilson_95"]
    rate = "–" if s["hit_rate"] is None else f"{100 * s['hit_rate']:.1f}%"
    rng = "" if not rng else f" ({100 * rng[0]:.0f}–{100 * rng[1]:.0f}%)"
    return (f"| {s['verified']} | {s['wins']} | {s['losses']} | {s['pending']} | {s['void']} | {s['no_pick']} "
            f"| {rate}{rng} | {s['expected_hits']} | {'' if s['mean_coverage'] is None else s['mean_coverage']} |")


def report_md(rep, live=None):
    L = ["# V51 lock-timing and accuracy audit (replay of the live policy)", "",
         f"Generated {rep['generated_at_utc']}. Replayed Sydney days: {len(rep['days'])} "
         f"({rep['days'][0] if rep['days'] else '–'} to {rep['days'][-1] if rep['days'] else '–'}); "
         f"final segment, chosen on nothing: {', '.join(rep['final_days'])}.", "",
         "Every slate is replayed with the live code path: one decision cutoff per pair (first kickoff - "
         f"{rep['lock_minutes']} minutes), V49 bookmaker eligibility, the core-evidence gate and the "
         "deterministic ranking, with forecasts and prices received by each instant. Evidence before "
         "V51's live collection is reconstructed (lists fetched later; a result counts 2h15m after its "
         "kickoff; back-filled line-ups unused).", "",
         f"Training games for the weights: {rep['training_games']} (each fit uses earlier days only). "
         f"Deployed weights: fitted {rep['deployed_weights']['fitted_at_utc']} through "
         f"{rep['deployed_weights']['fitted_through_day']} ({rep['deployed_weights']['n']} games), non-zero "
         f"{rep['deployed_params']}; they are in-sample for most replayed days.", "",
         "No pick: no eligible pair with core evidence locked that day. Missed locks cannot happen in a "
         "replay (every instant is evaluated on time); live missed locks are counted from v51_outcomes. "
         "Market pre-processing settings (V47 temper and rules files) are today's, the same for every method.", ""]
    head = ("| Method | Verified slates | Wins | Losses | Pending | Void | No pick | Hit rate (95%) "
            "| Expected hits | Mean coverage |")
    sep = "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"
    for seg, title in (("all", "All replayed days"), ("development", "Development days"),
                       ("final", "Final segment (untouched)")):
        block = rep["summary"][seg]
        for test, what in (("end_to_end", "end-to-end (each method picks its own pair)"),
                           ("fixed_pair", "fixed pair (the market method's pair, same instant)")):
            for bet, name in (("bet1_five", "Bet 1, five lines (primary)"), ("bet2_ten", "Bet 2, ten lines")):
                L += [f"## {title}: {name}, {what}", "", head, sep]
                for m in METHODS:
                    L.append(f"| {LABELS[m]} " + _cell(block[test][m][bet]))
                L.append("")
            note = (" End-to-end log-probability differences mix pair choice with score ranking; the fixed-pair"
                    " table isolates score ranking." if test == "end_to_end" else "")
            L += [f"Paired against the market, {what}, per Sydney day (b - a; bootstrap 95% range).{note}", "",
                  "| Method | Days | Bet 1 hits diff | Bet 2 hits diff | Joint log-prob of real scores diff |",
                  "| --- | --- | --- | --- | --- |"]
            for m, p in block[test]["paired_vs_market"].items():
                def fmt(x):
                    return "–" if not x.get("days") else f"{x['mean']:+.4f} ({x['low_95']:+.4f} to {x['high_95']:+.4f})"
                L.append(f"| {LABELS[m]} | {p['five_hit'].get('days', 0)} | {fmt(p['five_hit'])} | "
                         f"{fmt(p['ten_hit'])} | {fmt(p['joint_log_prob'])} |")
            L.append("")
        L += [f"Bet 1 calibration ({title}, end-to-end): predicted coverage band, slates, mean predicted, observed.", ""]
        for m in METHODS:
            cal = block["calibration_bet1"][m]
            L.append(f"* {LABELS[m]}: " + ("; ".join(
                f"{c['predicted_range'][0]:.2f}–{c['predicted_range'][1]:.2f}: {c['slates']} slates, "
                f"{100 * c['mean_predicted']:.1f}% vs {100 * c['observed']:.0f}%" for c in cal) or "no verified slates"))
        L.append("")
    if live:
        L += ["## Live frozen records (genuine pre-kickoff)", "", "| Record | Settled | Wins | Pending | Void |",
              "| --- | --- | --- | --- | --- |"]
        for name, s in live.items():
            L.append(f"| {name} | {s.get('verified', 0)} | {s.get('wins', 0)} | {s.get('pending', 0)} | {s.get('void', 0)} |")
        L.append("")
    L += ["## Sources chosen per day (bug-fix build, nested on earlier days)", ""]
    last = None
    for day, groups in sorted((rep["fold_choices"].get("bugfix") or {}).items()):
        if groups != last:
            L.append(f"* from {day}: {groups}")
            last = groups
    L.append("")
    return "\n".join(L) + "\n"
