"""V65's training and tests. Offline: reads stored files, asks no provider, changes no engine and no lock.

    python v65_train.py --study       every test of research/v65/protocol.json, results.json and REPORT.md
    python v65_train.py --fit         new exponents from all settled matches, as a candidate file only

Since 28 December 2026, evening, V63 is rebuilt from the accepted price lists, as every lock does it. The weights in force
were fitted on the frozen website forecasts, whose price grid is smoothed. See ``research/v65/INPUT_CHECK.md``.
V64's side then followed: its lists and its training results are judged by the live rules too (``v64_train.priced``).
``--as-published`` repeats the first study with the inputs it had: every stored list, the smoothed grid, and each result
taken as known 135 minutes after kickoff.

The rules were written down in ``research/v65/protocol.json`` before any combination was scored. V63's grids
are its own frozen forecasts. V64's are walk-forward: its mixture for a day was fitted on earlier days only.
A combination weight for a day is fitted on earlier days whose results were public before that day's first
cutoff. The protocol names two forms in order: the log-linear pool, and the linear one if the first fails. ``--fit`` writes ``data/v65/candidates/<day>.json``. The live engine reads ``data/v65/weights.json``,
which only a reviewed release changes.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v62_shadow as shadow
import v64_train as T
import v65_model as X
import zz_agent_v65 as agents

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "research" / "v65" / "protocol.json").read_text(encoding="utf-8"))
VERSION = "v65-weights-1"
ARMS = ("v63", "v64", "v65", "market")
SKIP = set(RULES["exclusions"])


def _logs(rows, name):
    return np.log(np.maximum([X.grid(r[name]) for r in rows], X.FLOOR))


class Matched:
    """Matches with V63's frozen grid, V64's walk-forward grid and the price consensus at one cutoff."""

    def __init__(self, rows, v64, market):
        self.rows = rows
        self.day = np.array([r["day"] for r in rows])
        self.score = np.array([r["score"] for r in rows])
        self.kickoff = [r["kickoff"] for r in rows]
        self.known = [r["known"] for r in rows]           # when the result was received, not a guess from the kickoff
        self.grids = {"v63": np.array([X.grid(r["v63"]) for r in rows]), "v64": np.array([X.grid(q) for q in v64]),
                      "market": np.array([X.grid(q) for q in market])}
        self.logs = np.log(np.maximum(np.stack([self.grids["v63"], self.grids["v64"]], 1), X.FLOOR))

    def known_before(self, day):
        opens = min(k for k, d in zip(self.kickoff, self.day) if d == day) - timedelta(hours=1)
        return np.array([d < day and k < opens for k, d in zip(self.known, self.day)], dtype=bool)


def components(root, log=print, policy=T.ACCEPTED):
    """Everything the combination is fitted on, rebuilt from the stored records. ``policy``: ``v64_train._books_at``."""
    settings = json.loads((HERE / "research" / "v64" / "results.json").read_text(encoding="utf-8"))["settings"]
    h = T.History(root)
    rows = T.priced(root, h, settings, policy=policy)
    table = T.Table(rows)
    first = RULES["periods"]["first_fit"][0]
    v64, used = T.walk(table, first)
    official = {r["id"]: r for r in shadow.games(Path(root), datetime.now(timezone.utc), V._results(Path(root)))}
    keep = [i for i, r in enumerate(table.rows) if r["v63"] is not None and r["day"] >= first and r["id"] not in SKIP]
    kept, places, market = [], [], []
    for i in keep:
        r = official[table.rows[i]["id"]]
        got = (table.rows[i]["v63"], r["market"]) if policy == T.PUBLISHED else as_locked(root, r)
        if got:                                      # the live price rule refuses the others, so no lock could use them
            kept.append({**table.rows[i], "v63": got[0]})
            places.append(i)
            market.append(got[1])
    log("matches with both engines", len(keep), "of", len(table.rows), "priced;", len(kept), "with prices a lock accepts")
    return Matched(kept, v64[places], market), used, (h, settings, table)


def as_locked(root, r):
    """(V63's grid, the price grid) of one frozen match as a lock makes them, or None when its prices would be refused."""
    rec = shadow.read(Path(root) / V.OUT_NAME / "v52_game_sets" / r["day"] / f"{r['id']}.json")
    return agents.live_v63(root, rec, r["fixture"], r["cutoff"])


def manifest(m):
    """What the fit saw: one row per match, hashed. The grids themselves are rebuilt from the records."""
    rows = [[r["id"], r["day"], r["kickoff"].isoformat(), list(map(int, r["score"])),
             hashlib.sha256(np.round(a, 9).tobytes() + np.round(b, 9).tobytes()).hexdigest()[:16]]
            for r, a, b in zip(m.rows, m.grids["v63"], m.grids["v64"])]
    return {"matches": len(rows), "from_day": str(min(m.day)), "through_day": str(max(m.day)), "days": len(set(m.day)),
            "last_kickoff": max(m.kickoff).isoformat(), "sha256": V.digest(rows)}, rows


def walk(m):
    """V65's grid of every match of the walk-forward days, each with exponents from earlier days only."""
    least, first = RULES["minimum_history"], RULES["periods"]["walk_forward"][0]
    out, mix, used, tested = np.zeros_like(m.grids["v63"]), np.zeros_like(m.grids["v63"]), {}, np.zeros(len(m.day), dtype=bool)
    for day in sorted(set(m.day)):
        past = m.known_before(day)
        if day < first or past.sum() < least["matches"] or len(set(m.day[past])) < least["days"]:
            continue
        held = m.day == day
        used[str(day)] = {**X.fit(m.logs[past], m.score[past]), "fitted_on": int(past.sum())}
        out[held] = X.pooled(m.logs[held], [used[str(day)][k] for k in X.PARTS])
        share = _share(m, past)
        used[str(day)]["linear_share_v63"] = share
        mix[held] = share*m.grids["v63"][held] + (1 - share)*m.grids["v64"][held]
        tested |= held
    return out, mix, used, tested


def _share(m, past):
    """The linear alternative's one weight, on a fixed ladder, by the same earlier matches."""
    n = np.flatnonzero(past)
    a, b = (m.grids[k][n, m.score[n, 0], m.score[n, 1]] for k in X.PARTS)
    value = [np.log(np.maximum(w*a + (1 - w)*b, 1e-12)).sum() - INCUMBENT*(w - 1)**2 for w in LADDER]
    return round(float(LADDER[int(np.argmax(value))]), 2)


LADDER = np.linspace(0, 1, 21)
INCUMBENT = 5.                                   # matches' worth of pull towards V63 alone, as in the protocol


def measure(q, score):
    own = q[np.arange(len(q)), score[:, 0], score[:, 1]]
    order = np.sort(np.where(X.EXACT, q, 0).reshape(len(q), -1), 1)[:, ::-1]
    return {"matches": len(q), "log_loss": round(-float(np.log(np.maximum(own, 1e-12)).mean()), 5),
            "brier": round(float(((q**2).sum((1, 2)) - 2*own + 1).mean()), 5),
            "in_five_likeliest": int((own >= order[:, 4] - 1e-15).sum()), "expected_in_five": round(float(order[:, :5].sum()), 1)}


def gain(better, worse, score, days, level=.05):
    at = np.arange(len(score)), score[:, 0], score[:, 1]
    return T.spread(np.log(np.maximum(better[at], 1e-12)) - np.log(np.maximum(worse[at], 1e-12)), days, level)


EVENTS = {**T.EVENTS, "0-1": (X.H == 0) & (X.A == 1), "either team scores 3 or more": np.maximum(X.H, X.A) >= 3,
          "either team scores 4 or more": np.maximum(X.H, X.A) >= 4, "5 or more goals": X.H + X.A >= 5}


def calibration(q, score):
    out = {}
    for name, mask in EVENTS.items():
        p = q[:, mask].sum(1)
        real, sd = int(mask[score[:, 0], score[:, 1]].sum()), float(np.sqrt((p*(1 - p)).sum()))
        out[name] = {"expected": round(float(p.sum()), 1), "real": real, "z": round((real - float(p.sum()))/sd, 2) if sd else 0.}
    return out


def subgroups(q, score):
    """Underdogs, favourites and away sides, with the binomial spread of what the grids themselves expect."""
    home, away = q[:, X.H > X.A].sum(1), q[:, X.H < X.A].sum(1)
    lam = np.stack([(q*X.H).sum((1, 2)), (q*X.A).sum((1, 2))], 1)
    dog = np.where(home >= away, 1, 0)                     # the side with the smaller chance to win
    fav = 1 - dog
    n = np.arange(len(q))
    zero = np.stack([q[:, 0].sum(1), q[:, :, 0].sum(1)], 1)
    out = {}
    for name, keep in (("clear favourites (60% or more)", np.maximum(home, away) >= .6), ("all matches", np.ones(len(q), dtype=bool))):
        if keep.sum() < 20:
            continue
        rows = {}
        for label, p, real in (("underdog scores", 1 - zero[n, dog], score[n, dog] > 0), ("favourite keeps a clean sheet", zero[n, dog], score[n, dog] == 0),
                               ("favourite wins", np.maximum(home, away), score[n, fav] > score[n, dog])):
            sd = float(np.sqrt((p[keep]*(1 - p[keep])).sum()))
            rows[label] = {"expected": round(float(p[keep].sum()), 1), "real": int(real[keep].sum()), "z": round((int(real[keep].sum()) - float(p[keep].sum()))/sd, 2)}
        rows["underdog goals"] = {"expected": round(float(lam[n, dog][keep].sum()), 1), "real": int(score[n, dog][keep].sum())}
        out[name] = {"matches": int(keep.sum()), **rows}
    return out


def doubles(m, tested, grids):
    """Same-kickoff pairs formed by fixture number alone, each match once: every arm on the same pairs."""
    from zz_agent_tools import wilson
    at = np.flatnonzero(tested)
    rows = [{"id": m.rows[i]["id"], "day": m.rows[i]["day"], "kickoff": m.rows[i]["kickoff"], "teams": m.rows[i]["teams"]} for i in at]
    out, days, loss, hits = {}, [], {k: [] for k in grids}, {k: [] for k in grids}
    expected, overlap = {k: 0. for k in grids}, []
    for i, j in T.doubles(rows, None):
        five = {k: X.lines(q[at[i]], q[at[j]]) for k, q in grids.items()}
        if not all(five.values()):
            continue
        real = tuple(int(x) for x in m.score[at[i]]), tuple(int(x) for x in m.score[at[j]])
        days.append(rows[i]["day"])
        for k, q in grids.items():
            hits[k].append((real[0], real[1]) in {(x, y) for _, x, y in five[k]})
            expected[k] += sum(p for p, _, _ in five[k])
            loss[k].append(-math.log(max(float(q[at[i]][real[0]]*q[at[j]][real[1]]), 1e-15)))
        overlap.append(len({(x, y) for _, x, y in five["v65"]} & {(x, y) for _, x, y in five["v63"]}))
    n = len(days)
    for k in grids:
        out[k] = {"hits": int(sum(hits[k])), "expected": round(expected[k], 2), "hit_rate_range": wilson(int(sum(hits[k])), n),
                  "mean_joint_log_loss": round(float(np.mean(loss[k])), 5)}
    v65, v63 = np.array(hits["v65"]), np.array(hits["v63"])
    return {"doubles": n, "arms": out, "gained_on_v63": int((v65 & ~v63).sum()), "lost_to_v63": int((v63 & ~v65).sum()),
            "mean_shared_lines_with_v63": round(float(np.mean(overlap)), 3),
            "joint_gain_on_v63": T.spread(np.array(loss["v63"]) - np.array(loss["v65"]), np.array(days))}


TIES = np.linspace(-.3, .3, 31)                     # strength of a shared goal climate; 0 is independence


def _tie_table(q, score, pairs):
    """Per pair and tie strength: the gain in joint log probability when exp(tie x z1 x z2) links the total goals of both matches."""
    total = (X.H + X.A).ravel().astype(float)
    out = np.zeros((len(pairs), len(TIES)))
    for row, (i, j) in enumerate(pairs):
        a, b = q[i].ravel(), q[j].ravel()
        za, zb = ((total - p@total)/math.sqrt(p@total**2 - (p@total)**2) for p in (a, b))
        real = za[11*score[i][0] + score[i][1]]*zb[11*score[j][0] + score[j][1]]
        for k, t in enumerate(TIES):
            out[row, k] = t*real - math.log(float(a@np.exp(t*np.outer(za, zb))@b))
    return out


def dependence(m, tested, q):
    """Do two matches of one kickoff share a goal climate? Fitted on earlier days only and judged on the next day, apart from the grids."""
    at = np.flatnonzero(tested)
    rows = [{"id": m.rows[i]["id"], "day": m.rows[i]["day"], "kickoff": m.rows[i]["kickoff"], "teams": m.rows[i]["teams"]} for i in at]
    pairs = [(at[i], at[j]) for i, j in T.doubles(rows, None)]
    table, days = _tie_table(q, m.score, pairs), np.array([m.day[i] for i, _ in pairs])
    pull = 5*TIES**2                               # a few pairs' worth of pull towards independence
    gains = np.zeros(len(pairs))
    for day in sorted(set(days))[1:]:
        gains[days == day] = table[days == day][:, int(np.argmax(table[days < day].sum(0) - pull))]
    later = days > min(days)
    return {"pairs": len(pairs), "judged_pairs": int(later.sum()), "tie_on_all_days": round(float(TIES[int(np.argmax(table.sum(0) - pull))]), 2),
            **T.spread(gains[later], days[later]), "live_weight": 0., "rule": "independence stays unless the range lies above zero on fresh days"}


def line_rules(m, tested, q):
    """The rejected ideas again on V65's own grids: a forced high score, forced away win and diversity caps."""
    rows = [r for r, t in zip(m.rows, tested) if t]
    return T.line_rules(rows, q[tested])


def uncertainty(m, draws=200):
    """How far the weights of both forms move when whole days are drawn again."""
    days, rng, got = np.array(sorted(set(m.day))), np.random.default_rng(T.SEED), []
    where = {d: np.flatnonzero(m.day == d) for d in days}
    for _ in range(draws):
        at = np.concatenate([where[d] for d in rng.choice(days, len(days))])
        w = X.fit(m.logs[at], m.score[at])
        got.append([w[k] for k in X.PARTS] + [1 - _drawn_share(m, at)])
    got = np.array(got)
    ends = lambda i: {"low": round(float(np.quantile(got[:, i], .025)), 3), "high": round(float(np.quantile(got[:, i], .975)), 3)}   # noqa: E731
    return {"log_linear": {k: ends(i) for i, k in enumerate(X.PARTS)}, "linear": {"v64": ends(2)}}


def _drawn_share(m, at):
    a, b = (m.grids[k][at, m.score[at, 0], m.score[at, 1]] for k in X.PARTS)
    return float(LADDER[int(np.argmax([np.log(np.maximum(w*a + (1 - w)*b, 1e-12)).sum() - INCUMBENT*(w - 1)**2 for w in LADDER]))])


def passes(against):
    """The protocol's activation rule on one form's walk-forward result against V63."""
    return bool(against and against["gain"] >= -.001 and against["low"] >= -.003)


def decide(gains):
    """The forms in the protocol's order. The first that passes is used; if none does, V63's grid stays."""
    tried = []
    for form in ("log_linear", "linear"):
        got = gains[form]["v63"]
        tried.append({"form": form, "gain_on_v63": got, "passes": passes(got)})
        if tried[-1]["passes"]:
            break
    used = tried[-1] if tried[-1]["passes"] else None
    return {"mode": "combined" if used else "baseline", "form": used and used["form"], "tried": tried,
            "rule": "at most 0.001 per match behind V63 and a 95% range (whole days resampled) that ends above -0.003",
            "superiority_proven": False}


def combination(root, log=print, policy=T.ACCEPTED):
    m, v64_used, more = components(root, log, policy)
    pool, mix, used, tested = walk(m)
    score, days = m.score[tested], m.day[tested]
    forms = {"log_linear": pool, "linear": mix}
    gains = {form: {k: gain(q[tested], m.grids[k][tested], score, days) for k in ("v63", "v64", "market")} for form, q in forms.items()}
    decision = decide(gains)
    form = decision["form"] or "linear"
    v65 = forms[form] if decision["mode"] == "combined" else m.grids["v63"]
    arms = {"v63": m.grids["v63"], "v64": m.grids["v64"], "v65": v65, "market": m.grids["market"]}
    result = {"decision": decision, "walk_forward": {"matches": int(tested.sum()), "days": len(set(days)), "from": str(min(days)), "through": str(max(days))},
              "forms": {k: measure(q[tested], score) for k, q in forms.items()}, "gains_by_form": gains,
              "arms": {k: measure(q[tested], score) for k, q in arms.items()},
              "holm": holm({k: (v65[tested], arms[k][tested]) for k in ("v63", "v64", "market")}, score, days),
              "calibration": {k: calibration(q[tested], score) for k, q in arms.items()},
              "subgroups": {k: subgroups(q[tested], score) for k, q in arms.items() if k in ("v63", "v65")},
              "doubles": doubles(m, tested, arms), "dependence": dependence(m, tested, v65), "line_rules": line_rules(m, tested, v65), "weights_by_day": used}
    everything = np.ones(len(m.day), dtype=bool)
    share = _share(m, everything)
    final = {"log_linear": X.fit(m.logs, m.score), "linear": {"v63": share, "v64": round(1 - share, 2)}}
    about, rows = manifest(m)
    chosen = final[form]
    result["final_fit"] = {"by_form": final, "form": form, "weights": chosen, "range_95_resampling_days": uncertainty(m), "manifest": about,
                           "mean_moved_from_v63": round(float(np.mean([X.moved(a, X.combine(a, b, form, chosen)) for a, b in zip(m.grids["v63"], m.grids["v64"])])), 4)}
    m.v65, m.tested = v65, tested
    return result, m, more, rows


def holm(pairs, score, days):
    """One-sided bootstrap p-values of V65's gain on each arm, corrected for looking at several arms."""
    at, _, p = (np.arange(len(score)), score[:, 0], score[:, 1]), None, {}
    _, group = np.unique(days, return_inverse=True)
    pick = np.random.default_rng(T.SEED).integers(0, group.max() + 1, (T.DRAWS, group.max() + 1))
    for k, (a, b) in pairs.items():
        g = np.log(np.maximum(a[at], 1e-12)) - np.log(np.maximum(b[at], 1e-12))
        total, size = np.bincount(group, g), np.bincount(group)
        p[k] = float((total[pick].sum(1)/size[pick].sum(1) <= 0).mean())
    out, high = {}, 0.
    for i, (k, x) in enumerate(sorted(p.items(), key=lambda r: r[1])):
        high = max(high, min(1., x*(len(p) - i)))
        out[k] = {"p": round(x, 4), "corrected": round(high, 4)}
    return out


def weights(result, now):
    """The sealed weight file one release can use. ``mode`` follows the protocol's rule, never a person's choice."""
    import v64_worker
    fit = result["final_fit"]
    v64 = v64_worker.weights(V.ROOT)
    body = {"version": VERSION, "protocol": RULES["version"], "mode": result["decision"]["mode"], "form": fit["form"], "weights": fit["weights"],
            "effective_shares": {k: round(x, 4) for k, x in X.shares(fit["form"], fit["weights"]).items()},
            "decision": result["decision"], "range_95": fit["range_95_resampling_days"], "training": fit["manifest"], "data_cutoff": now.isoformat(),
            "fitted_at": now.isoformat(), "v63_version": "v63-double-1", "v64_version": v64["version"], "v64_weights_sha256": v64["record_sha256"],
            "never_used": sorted(SKIP), "inputs": "accepted-prices-1", "superiority_proven": False}
    return {**body, "record_sha256": V.digest(body)}


def main(argv=None):
    from zz_agent_tools import write
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--study", action="store_true")
    p.add_argument("--fit", action="store_true")
    p.add_argument("--as-published", action="store_true", help="repeat the first study with the inputs it had (never for new weights)")
    p.add_argument("--out", help="where --study writes (default research/v65)")
    args = p.parse_args(argv)
    now, target = datetime.now(timezone.utc), Path(args.out or HERE / "research" / "v65")
    if args.as_published and (args.fit or not args.out):
        p.error("--as-published repeats a study: use it with --study and --out")
    result, m, more, rows = combination(args.root, policy=T.PUBLISHED if args.as_published else T.ACCEPTED)
    if args.study:
        import v65_research
        full = {"version": "v65-study-1", "protocol": RULES["version"], "made": now.isoformat(), "research_only": True,
                "combination": result, **v65_research.study(args.root, m, more)}
        full = json.loads(json.dumps(full, default=float))
        write(target / "results.json", full)
        state = full["game_states"]
        body = {"version": "v65-state-1", "made": now.isoformat(), **{k: state[k] for k in ("fitted", "minute_shape", "minutes", "test_matches", "live_weight",
                "correction_alone", "correction_beside_v65")}}
        if not args.as_published:
            write(Path(args.root) / "v65" / "candidates" / "state_model.json", {**body, "record_sha256": V.digest(body)})
        write(target / "manifest.json", {"about": result["final_fit"]["manifest"], "columns": ["fixture", "day", "kickoff", "score", "grids"], "rows": rows})
        (target / "REPORT.md").write_text(v65_research.report(full), encoding="utf-8")
    if (args.study or args.fit) and not args.as_published:
        got = weights(result, now)
        write(Path(args.root) / "v65" / "candidates" / (got["training"]["through_day"] + ".json"), got)
        print(json.dumps({k: got[k] for k in ("mode", "form", "weights", "effective_shares", "range_95")}, indent=1))


if __name__ == "__main__":
    main()
