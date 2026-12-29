"""Prospective diagnostics only. No market inputs in the team-strength forecast."""
from collections import defaultdict
from datetime import datetime
import math

import numpy as np
import v64_model as M
from v65_1_model import arms


def football_grid(model, fixture):
    t = datetime.fromisoformat(fixture["kickoff_utc"].replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("missing timezone")
    h, vh, a, va, nh, na = model.rates(str(fixture["home_team_id"]), str(fixture["away_team_id"]),
                                      int(fixture["league_id"]), t.timestamp()/86400)
    if min(nh, na) < 5:
        return None
    # Integrate uncertainty in each log scoring rate, retaining the 10+ bins.
    return M.grid(np.outer(M.uncertain_poisson(h + vh/2, vh),
                           M.uncertain_poisson(a + va/2, va))).tolist()


def trials(row, arms):
    if row.get("team_grid") is not None:
        q = M.grid(row["team_grid"])
        arms["football_only"] = q
        arms["football_25"] = .75*arms["control"] + .25*q
    return arms


def diagnostics(rows):
    """Compare on the same verified observations within each track and stage."""
    totals = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if r["state"] != "verified":
            continue
        for m, score in zip(r["record"]["matches"], r["scores"]):
            qs = trials(m, arms(m["v63"], m["v64"], m["intel"]["moves"]))
            h, a = map(int, score.split("-"))
            for name in ("control", "football_only", "football_25"):
                if name not in qs:
                    continue
                q = qs[name]
                key = (r["track"], r["stage"], name)
                s = totals[key]
                s["entries"] += 1
                for k in (3, 4, 5):
                    s[f"expected {k}+"] += float(q[np.maximum(M.H, M.A) >= k].sum())
                    s[f"actual {k}+"] += int(max(h, a) >= k)
                dog = "home" if qs["control"][M.H > M.A].sum() < qs["control"][M.A > M.H].sum() else "away"
                s["expected upsets"] += float(q[M.SIDES[dog]].sum())
                s["actual upsets"] += int(h > a if dog == "home" else a > h)
    return [{"track": t, "stage": i, "model": name, **{k: round(v, 3) for k, v in s.items()}}
            for (t, i, name), s in sorted(totals.items())]


def agents(root, picks, shared):
    """First eligible vote per service per fixture, compared with its paired V65 result probabilities."""
    seen, totals = set(), defaultdict(list)
    for p in sorted(picks, key=lambda item: (item["day"], item.get("cutoff", ""))):
        if p["state"] != "verified" or p["engine"] != "V65":
            continue
        for leg, score in zip(p["legs"], p["scores"]):
            f = leg["fixture"]
            h, a = map(int, score.split("-"))
            side = "home" if h > a else "away" if h < a else "draw"
            base = float(M.grid(leg["grid"])[M.SIDES[side]].sum())
            try:
                votes = shared.panel(root, f, p["cutoff"])["votes"]
            except M.BAD:
                continue
            for name, v in votes.items():
                key = name, str(f["fixture_id"])
                try:
                    probs = [float(v[k]) for k in M.SIDES]
                    if key in seen or not all(0 <= x <= 1 for x in probs) or abs(sum(probs)-1) > .001:
                        continue
                    loss = -math.log(max(float(v[side]), 1e-12))
                except M.BAD:
                    continue
                seen.add(key)
                totals[name].append((loss, -math.log(max(base, 1e-12))))
    return [{"service": name, "matches": len(rows), "log loss": round(float(np.mean(rows, axis=0)[0]), 5),
             "V65 log loss": round(float(np.mean(rows, axis=0)[1]), 5)} for name, rows in sorted(totals.items())]
