"""Shadow challenger: adaptive team attack and defence with league shrinkage.

Pre-registered in ``research/adaptive_shadow_protocol.json``. It runs beside the
V51 Big daily pair, never replaces it, and is never promoted automatically.

Model (fit fresh at every decision, on results already RECEIVED before it)
    log home goals = mu[comp] + h[comp] + att[home] - def[away]
    log away goals = mu[comp]           + att[away] - def[home]
    * each team's attack and defence move after every match by a step that
      grows when recent results surprise the model (a shift) and shrinks when
      they do not (stable form borrows more from earlier matches);
    * ratings decay toward the league average with time, and a team with few
      matches is pulled further toward it (n / (n + K));
    * Dixon-Coles low-score correction with a fixed rho.
    Training rows: the V51 cached team and league fixture lists (regulation
    scores), each used only if its receipt time is at or before the cutoff.

Shadow record (write-once ``data/v47_pro_five/adaptive_shadow/<day>.json``)
    fixed pair    the V51 Big pair: five / ten largest joint probabilities of
                  the challenger grid = (1 - w) * V51 grid + w * adaptive grid,
                  plus the unchanged V51 lines and the market-only lines;
    pair choice   the same challenger run over the eligible slate available at
                  the same shared cutoff (four distinct teams, big games only);
    diagnostics   five- vs ten-line pair ranking, 58 / 60 / 62% favourite
                  thresholds, membership changes. One-book-at-a-time removal
                  needs per-book prices, which the frozen V51 record does not
                  store, so it is logged as unavailable.
    A day it cannot freeze before kickoff is written as a skip, never later.

Run ``python adaptive_shadow.py --freeze`` (writes only new shadow files) or
``python adaptive_shadow.py --report`` (read-only; sealed until the review day).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("data")
OUT_DIR = "adaptive_shadow"
SKIP_DIR = "adaptive_shadow/skips"
PROTOCOL = Path(__file__).with_name("research") / "adaptive_shadow_protocol.json"
VERSION = "adaptive-shadow-v1"
MAX_GOALS = 10

# Pre-registered settings (must match the protocol file; the report checks).
PARAMS = {"kappa_min": 0.02, "kappa_max": 0.12, "surprise_decay": 0.85, "half_life_days": 240.0,
          "shrink_k": 6.0, "league_rate": 0.01, "rho": -0.06, "base_goals": 1.35, "home_edge": 0.22,
          "blend_weights": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5], "prior_weight": 0.2, "min_fold_games": 150}
THRESHOLDS = (0.58, 0.60, 0.62)


# ------------------------------------------------------------------ helpers

def _utc(value):
    import v47_pro_five as V
    return V.utc(value)


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
                          .encode()).hexdigest()


def file_sha256(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def protocol():
    return _read(PROTOCOL) or {}


# ------------------------------------------------------------------ training rows

def history(root, cutoff):
    """Finished games received at or before ``cutoff``: [(kickoff, comp, home, away, hg, ag)].

    Uses the V51 cached team / league lists; a game counts only if its receipt
    time (per-game, else the list's fetch time) is not after the cutoff."""
    import v51_sources as S
    cutoff = _utc(cutoff)
    games = {}
    for folder in S._cache_dirs(Path(root)):
        for path in sorted(folder.glob("*.json")):
            if not (path.name.startswith("team_") or path.name.startswith("league_")):
                continue
            rec = _read(path)
            for g in (rec or {}).get("games") or ():
                try:
                    kickoff = _utc(g[1])
                    seen, _ = S.received_at(rec, g)
                except (TypeError, ValueError, IndexError):
                    continue
                if seen is None or seen > cutoff or kickoff >= cutoff:
                    continue
                if type(g[4]) is not int or type(g[5]) is not int:
                    continue
                games[str(g[0])] = (kickoff, str(g[6]), str(g[2]), str(g[3]), g[4], g[5])
    return sorted(games.values())


# ------------------------------------------------------------------ the model

class Ratings:
    def __init__(self, params=PARAMS):
        self.p = params
        self.att, self.dfn, self.n, self.last = {}, {}, {}, {}
        self.s_att, self.s_def = {}, {}
        self.mu, self.h = {}, {}

    def _decay(self, team, when):
        last = self.last.get(team)
        if last is not None:
            f = 0.5 ** (max(0.0, (when - last).total_seconds() / 86400.0) / self.p["half_life_days"])
            self.att[team] = self.att.get(team, 0.0) * f
            self.dfn[team] = self.dfn.get(team, 0.0) * f
            self.n[team] = self.n.get(team, 0.0) * f
        self.last[team] = when

    def _eff(self, team, table):
        n = self.n.get(team, 0.0)
        return table.get(team, 0.0) * n / (n + self.p["shrink_k"])

    def rates(self, comp, home, away):
        mu = self.mu.get(comp, math.log(self.p["base_goals"]))
        h = self.h.get(comp, self.p["home_edge"])
        lh = math.exp(mu + h + self._eff(home, self.att) - self._eff(away, self.dfn))
        la = math.exp(mu + self._eff(away, self.att) - self._eff(home, self.dfn))
        return min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)

    def _kappa(self, table, team):
        s = table.get(team, 0.0)
        return self.p["kappa_min"] + (self.p["kappa_max"] - self.p["kappa_min"]) * min(1.0, max(0.0, s / 0.8))

    def update(self, when, comp, home, away, hg, ag):
        for team in (home, away):
            self._decay(team, when)
        lh, la = self.rates(comp, home, away)
        rh, ra = (hg - lh) / math.sqrt(lh), (ag - la) / math.sqrt(la)
        d = self.p["surprise_decay"]
        for table, team, r in ((self.s_att, home, rh), (self.s_def, away, rh),
                               (self.s_att, away, ra), (self.s_def, home, ra)):
            table[team] = d * table.get(team, 0.0) + (1 - d) * max(0.0, abs(r) - 0.8)
        ka_h, ka_a = self._kappa(self.s_att, home), self._kappa(self.s_att, away)
        kd_h, kd_a = self._kappa(self.s_def, home), self._kappa(self.s_def, away)
        self.att[home] = self.att.get(home, 0.0) + ka_h * (hg - lh) / (1 + lh)
        self.att[away] = self.att.get(away, 0.0) + ka_a * (ag - la) / (1 + la)
        self.dfn[away] = self.dfn.get(away, 0.0) - kd_a * (hg - lh) / (1 + lh)
        self.dfn[home] = self.dfn.get(home, 0.0) - kd_h * (ag - la) / (1 + la)
        rate = self.p["league_rate"]
        self.mu[comp] = self.mu.get(comp, math.log(self.p["base_goals"])) + rate * ((hg - lh) + (ag - la)) / 2
        self.h[comp] = self.h.get(comp, self.p["home_edge"]) + rate * ((hg - lh) - (ag - la)) / 2
        for team in (home, away):
            self.n[team] = self.n.get(team, 0.0) + 1.0


def fit(rows, params=PARAMS):
    model = Ratings(params)
    for kickoff, comp, home, away, hg, ag in rows:
        model.update(kickoff, comp, home, away, hg, ag)
    return model


def grid(lh, la, rho=PARAMS["rho"], size=MAX_GOALS + 1):
    """Poisson score grid with a Dixon-Coles low-score correction, normalised."""
    ph = [math.exp(-lh) * lh ** k / math.factorial(k) for k in range(size)]
    pa = [math.exp(-la) * la ** k / math.factorial(k) for k in range(size)]
    out = [[ph[i] * pa[j] for j in range(size)] for i in range(size)]
    tau = {(0, 0): 1 - lh * la * rho, (0, 1): 1 + lh * rho, (1, 0): 1 + la * rho, (1, 1): 1 - rho}
    for (i, j), t in tau.items():
        out[i][j] *= max(t, 0.0)
    total = sum(map(sum, out))
    return [[x / total for x in row] for row in out]


def blend(base, other, w):
    size = min(len(base), len(other))
    out = [[(1 - w) * base[i][j] + w * other[i][j] for j in range(size)] for i in range(size)]
    total = sum(map(sum, out))
    return [[x / total for x in row] for row in out]


def joint_lines(g1, g2, n=10):
    cells = []
    for i, row1 in enumerate(g1):
        for j, p1 in enumerate(row1):
            for k, row2 in enumerate(g2):
                for m, p2 in enumerate(row2):
                    cells.append((p1 * p2, f"{i}-{j}", f"{k}-{m}"))
    cells.sort(key=lambda c: (-c[0], c[1], c[2]))
    return [{"score1": a, "score2": b, "joint_probability": p} for p, a, b in cells[:n]]


def cell(g, score):
    i, j = (int(x) for x in score.split("-"))
    return g[i][j] if i < len(g) and j < len(g[i]) else 0.0


def outcome_probs(g):
    home = sum(g[i][j] for i in range(len(g)) for j in range(len(g)) if i > j)
    away = sum(g[i][j] for i in range(len(g)) for j in range(len(g)) if i < j)
    return home, 1 - home - away, away


# ------------------------------------------------------------------ blend weight on earlier date folds

def fold_weight(root, cutoff, results=None, params=PARAMS):
    """Blend weight chosen on earlier settled V51 per-game locks (date folds before ``cutoff``).

    Each day is scored with ratings fit only on games received before that day's
    earliest per-game lock. Fewer than ``min_fold_games`` games -> the registered prior."""
    import exact_five_history as H
    cutoff = _utc(cutoff)
    results = results or H.Results(root)
    days = {}
    for path in sorted((Path(root) / "v47_pro_five" / "v51_game_sets").glob("*/*.json")):
        rec = _read(path)
        try:
            leg, lock = rec["fixture"], _utc(rec["cutoff_utc"])
            row = results.get((leg.get("provider", "API-Football"), str(leg["fixture_id"])))
            if not row or _utc(row["kickoff_utc"]) >= cutoff or _utc(row.get("verified_at_utc") or cutoff) > cutoff:
                continue
            if str(row.get("home_team_id")) != str(leg["home_team_id"]):
                continue
            days.setdefault(path.parent.name, []).append((lock, leg, rec["v51_grid"],
                                                          f"{row['home_goals']}-{row['away_goals']}"))
        except (TypeError, KeyError, ValueError):
            continue
    games = sum(len(v) for v in days.values())
    if games < params["min_fold_games"]:
        return params["prior_weight"], {"games": games, "rule": "prior (too few earlier settled games)"}
    loss = {w: 0.0 for w in params["blend_weights"]}
    for day, items in sorted(days.items()):
        model = fit(history(root, min(x[0] for x in items)), params)
        for _, leg, base, actual in items:
            g = grid(*model.rates(str(leg.get("league_id")), str(leg["home_team_id"]), str(leg["away_team_id"])),
                     params["rho"])
            for w in loss:
                loss[w] -= math.log(max(cell(blend(base, g, w), actual), 1e-12))
    best = min(sorted(loss), key=lambda w: loss[w])
    return best, {"games": games, "days": len(days), "rule": "lowest exact-score log loss on earlier date folds",
                  "log_loss": {str(w): round(v / games, 5) for w, v in loss.items()}}


# ------------------------------------------------------------------ freezing

def _out(root, day, skip=False):
    return Path(root) / "v47_pro_five" / (SKIP_DIR if skip else OUT_DIR) / f"{day}.json"


def _write_once(path, record):
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    record["record_sha256"] = digest(record)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
    return True


def _skip(root, day, reason, now, extra=None):
    return _write_once(_out(root, day, skip=True), {
        "version": VERSION, "sydney_date": day, "status": "skip", "reason": reason,
        "written_at_utc": _utc(now).isoformat(), "protocol_sha256": file_sha256(PROTOCOL), **(extra or {})})


def _five(lines):
    return [[x["score1"], x["score2"]] for x in lines[:5]]


def challenge(root, rec, now, results=None, params=PARAMS):
    """The shadow record for one frozen V51 Big pair (not written here)."""
    cutoff = _utc(rec.get("decision_cutoff_utc") or rec["cutoff_utc"])
    rows = history(root, cutoff)
    model = fit(rows, params)
    w, how = fold_weight(root, cutoff, results, params)
    legs, arms = rec["fixtures"], {}
    adaptive, blended, rates = [], [], []
    for leg in legs:
        lh, la = model.rates(str(leg.get("league_id")), str(leg["home_team_id"]), str(leg["away_team_id"]))
        rates.append([round(lh, 4), round(la, 4)])
        a = grid(lh, la, params["rho"])
        adaptive.append(a)
        blended.append(blend(leg["v51_grid"], a, w))
    for name, grids in (("challenger", blended), ("v51_unchanged", [l["v51_grid"] for l in legs]),
                        ("market_only", [l["market_grid"] for l in legs]), ("adaptive_alone", adaptive)):
        lines = joint_lines(*grids, n=10)
        arms[name] = {"lines": lines, "five_coverage": sum(x["joint_probability"] for x in lines[:5]),
                      "ten_coverage": sum(x["joint_probability"] for x in lines),
                      "grids": [[[round(x, 7) for x in row] for row in g] for g in grids]}
    stored = _five(rec["five"]["lines"])
    arms["v51_unchanged"]["matches_frozen_record"] = _five(arms["v51_unchanged"]["lines"]) == stored
    favourites = [max(outcome_probs(g)[0], outcome_probs(g)[2]) for g in blended]
    diag = {
        "membership": {"added_vs_v51": [x for x in _five(arms["challenger"]["lines"]) if x not in stored],
                       "dropped_vs_v51": [x for x in stored if x not in _five(arms["challenger"]["lines"])]},
        "favourite_thresholds": {f"{round(t * 100)}%": all(f >= t for f in favourites) for t in THRESHOLDS},
        "favourites": [round(f, 4) for f in favourites],
        "book_removal": "unavailable: the frozen V51 record stores pooled grids, not per-book prices",
    }
    return {"version": VERSION, "sydney_date": rec["sydney_date"], "status": "frozen", "official": False,
            "shadow_of": {"series": "v51_big", "record_sha256": rec.get("record_sha256"),
                          "version": rec.get("version")},
            "decision_cutoff_utc": cutoff.isoformat(), "frozen_at_utc": _utc(now).isoformat(),
            "fixtures": [{k: leg.get(k) for k in ("provider", "fixture_id", "home_team", "away_team",
                                                  "home_team_id", "away_team_id", "kickoff_utc", "league_id",
                                                  "competition")} for leg in legs],
            "training": {"games": len(rows), "last_kickoff_utc": rows[-1][0].isoformat() if rows else None,
                         "received_by_utc": cutoff.isoformat(), "rates": rates},
            "blend_weight": w, "blend_weight_choice": how, "params": params,
            "protocol_sha256": file_sha256(PROTOCOL), "code_sha256": file_sha256(__file__),
            "arms": arms, "pair_selection": select_pair(root, rec, model, cutoff, w, params),
            "diagnostics": diag}


def select_pair(root, rec, model, cutoff, w, params=PARAMS):
    """The challenger's own pair choice over the slate available at the same shared cutoff."""
    slate = {str(l["fixture_id"]): l for l in rec["fixtures"]}
    for path in sorted((Path(root) / "v47_pro_five" / "v51_game_sets" / rec["sydney_date"]).glob("*.json")):
        g = _read(path)
        try:
            leg = dict(g["fixture"], v51_grid=g["v51_grid"], market_grid=g["market_grid"])
            if g["fixture"].get("big") and _utc(g["cutoff_utc"]) <= cutoff < _utc(leg["kickoff_utc"]):
                slate.setdefault(str(leg["fixture_id"]), leg)
        except (TypeError, KeyError, ValueError):
            continue
    legs = sorted(slate.values(), key=lambda l: (l["kickoff_utc"], str(l["fixture_id"])))
    grids = {}
    for leg in legs:
        g = grid(*model.rates(str(leg.get("league_id")), str(leg["home_team_id"]), str(leg["away_team_id"])),
                 params["rho"])
        grids[str(leg["fixture_id"])] = blend(leg["v51_grid"], g, w)
    ranked = []
    for i, a in enumerate(legs):
        for b in legs[i + 1:]:
            if len({a["home_team_id"], a["away_team_id"], b["home_team_id"], b["away_team_id"]}) != 4:
                continue
            lines = joint_lines(grids[str(a["fixture_id"])], grids[str(b["fixture_id"])], n=10)
            ranked.append((sum(x["joint_probability"] for x in lines[:5]),
                           sum(x["joint_probability"] for x in lines), a, b, lines))
    if not ranked:
        return {"status": "no_eligible_pair", "slate": len(legs)}
    by_five = max(ranked, key=lambda r: (r[0], r[1]))
    by_ten = max(ranked, key=lambda r: (r[1], r[0]))
    pick = lambda r: [str(r[2]["fixture_id"]), str(r[3]["fixture_id"])]
    return {"status": "selected", "slate": len(legs), "eligible_pairs": len(ranked),
            "fixtures": pick(by_five), "lines": by_five[4], "five_coverage": by_five[0],
            "ten_line_ranking_choice": pick(by_ten), "same_as_v51": sorted(pick(by_five)) == sorted(slate_keys(rec))}


def slate_keys(rec):
    return [str(l["fixture_id"]) for l in rec["fixtures"]]


def freeze(root=ROOT, now=None):
    """Write the shadow record (or a skip) for every V51 Big day that does not have one yet."""
    import exact_five_history as H
    import v51_settle
    root = Path(root)
    now = _utc(now or datetime.now(timezone.utc))
    done = []
    results = None
    folder = root / "v47_pro_five" / "v51_sets"
    for path in sorted(folder.glob("*.json")):
        day = path.stem
        if _out(root, day).exists() or _out(root, day, skip=True).exists():
            continue
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        first = min(_utc(l["kickoff_utc"]) for l in rec["fixtures"])
        registered = _utc(protocol().get("registered_at_utc") or "2999-01-01T00:00:00+00:00")
        if _utc(rec.get("decision_cutoff_utc") or rec["cutoff_utc"]) < registered:
            continue            # before registration: never create records for earlier days
        if now >= first:
            done.append((day, _skip(root, day, "missed_lock", now, {"first_kickoff_utc": first.isoformat()})))
            continue
        results = results or H.Results(root)
        done.append((day, _write_once(_out(root, day), challenge(root, rec, now, results))))
    for day, rec in v51_settle.outcomes(root, "big").items():
        registered = protocol().get("registered_at_utc") or "2999"
        if (rec.get("written_at_utc") or "") >= registered and not _out(root, day).exists():
            done.append((day, _skip(root, day, "v51_" + str(rec.get("status")), now)))
    return done


# ------------------------------------------------------------------ report (sealed until review)

def report(root=ROOT, now=None, *, unseal=False, boot=2000):
    """Paired comparison on forward-only frozen days. Before the review day only counts are shown."""
    import exact_five_history as H
    root, now = Path(root), _utc(now or datetime.now(timezone.utc))
    proto = protocol()
    records = [_read(p) for p in sorted((root / "v47_pro_five" / OUT_DIR).glob("*.json"))]
    records = [r for r in records if isinstance(r, dict)]
    skips = [_read(p) for p in sorted((root / "v47_pro_five" / SKIP_DIR).glob("*.json"))]
    out = {"protocol": proto.get("name"), "review_day": proto.get("review_day"), "frozen": len(records),
           "skips": {s.get("sydney_date"): s.get("reason") for s in skips if isinstance(s, dict)},
           "protocol_unchanged": all(r.get("protocol_sha256") == file_sha256(PROTOCOL) for r in records)}
    from five_double_accuracy import SYDNEY
    if not unseal and now.astimezone(SYDNEY).date().isoformat() < str(proto.get("review_day") or "9999"):
        out["status"] = "sealed until the review day; future results stay untouched"
        return out
    results = H.Results(root)
    days = []
    for r in records:
        finals = []
        for leg in r["fixtures"]:
            row = results.get((leg.get("provider", "API-Football"), str(leg["fixture_id"])))
            ok = row and str(row.get("home_team_id")) == str(leg["home_team_id"]) and \
                str(row.get("away_team_id")) == str(leg["away_team_id"])
            finals.append(f"{row['home_goals']}-{row['away_goals']}" if ok else None)
        if None in finals:
            continue
        day = {"day": r["sydney_date"]}
        for arm, a in r["arms"].items():
            joint = cell(a["grids"][0], finals[0]) * cell(a["grids"][1], finals[1])
            hit = finals in _five(a["lines"])
            day[arm] = {"hit": hit, "log_loss": -math.log(max(joint, 1e-12)),
                        "brier": (a["five_coverage"] - hit) ** 2, "coverage": a["five_coverage"]}
        days.append(day)
    out["settled_days"] = len(days)
    if not days:
        out["status"] = "no settled shadow days"
        return out
    diff = [d["challenger"]["log_loss"] - d["v51_unchanged"]["log_loss"] for d in days]
    rng = random.Random(20261212)
    means = sorted(sum(rng.choice(diff) for _ in diff) / len(diff) for _ in range(boot))
    lo, hi = means[int(0.025 * boot)], means[int(0.975 * boot) - 1]
    hits = {arm: sum(d[arm]["hit"] for d in days) for arm in days[0] if arm != "day"}
    out.update({
        "hits": hits,
        "paired_hit_difference": hits["challenger"] - hits["v51_unchanged"],
        "mean_joint_log_loss": {arm: round(sum(d[arm]["log_loss"] for d in days) / len(days), 4) for arm in hits},
        "mean_five_line_brier": {arm: round(sum(d[arm]["brier"] for d in days) / len(days), 5) for arm in hits},
        "mean_coverage": {arm: round(sum(d[arm]["coverage"] for d in days) / len(days), 4) for arm in hits},
        "log_loss_difference": {"mean": round(sum(diff) / len(diff), 4), "day_block_95": [round(lo, 4), round(hi, 4)]},
    })
    rule = proto.get("promotion_rule") or {}
    eligible = (len(days) >= int(rule.get("min_settled_days", 10 ** 9)) and hi < 0
                and hits["challenger"] >= hits["v51_unchanged"] and out["protocol_unchanged"])
    out["decision"] = ("eligible for the owner's review (never automatic)" if eligible
                       else "keep V51: the result is inconclusive or worse")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Adaptive-strength shadow challenger (never official).")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--freeze", action="store_true", help="write new shadow records / skips only")
    parser.add_argument("--report", action="store_true", help="read-only report (sealed until the review day)")
    args = parser.parse_args(argv)
    if args.freeze:
        print(json.dumps(freeze(args.root), default=str))
    if args.report or not args.freeze:
        print(json.dumps(report(args.root), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
