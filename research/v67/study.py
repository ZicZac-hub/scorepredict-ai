"""Which tables ``replay.py`` makes, and how they are written down. See ``protocol.json``."""
from collections import defaultdict
from datetime import datetime, timezone
import json


import numpy as np

import replay as Y
import v64_model as M
import v67_config as C
import v67_football as F
import v67_math as X
import v67_players as P

IDEAS = 6                                                    # single feature groups tried beside the ratings


def prepared(args):
    work = args.work
    foot = Y.Football(args.root, work)
    rates = Y.kept(work / "forecast.pkl", foot.forecast, data=foot.mark)
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}
    test = [r for r in foot.all if r[1] >= Y.MONTHS[0]]
    found = Y.kept(work / "prices.pkl", lambda: Y.with_prices(args.root, test, settings), Y.MARKET, data=[foot.mark, Y.data_mark(args.root, "prices")], policy="receipts")
    return foot, rates, found


def reconstructed(args, **how):
    """The same walk when every statistic and every real eleven is known with its result, in today's version. It is no evidence:
    before December 2026 nobody had received them. It answers only what such facts could be worth."""
    foot = Y.Football(args.root, args.work, lambda at: P.Squads(args.root, datetime.now(timezone.utc)), name="features_reconstructed", receipts=False, **how)
    return foot, Y.kept(args.work / "forecast_reconstructed.pkl", foot.forecast, data=foot.mark)


# ------------------------------------------------------------------ players

def player_effect(foot, rates, ridge=30.):
    """Coefficients of the line-up arm walked forward month by month, the gain on later matches, and what absences went with."""
    at = np.array([i for i, w in enumerate(foot.watch) if w is not None and foot.ok[i] and np.isfinite(rates[i, 0])])
    Z = np.array([[[foot.watch[i][s][k] for k in P.ARM] for s in (0, 1)] for i in at], dtype=float)
    D = np.concatenate([Z, Z[:, ::-1]], 2)                    # own values, then the opponent's
    off, goals, t = np.log(rates[at]), foot.goals[at], foot.t[at]

    def fit(part):
        A, o, z = D[part].reshape(-1, D.shape[2]), off[part].ravel(), np.minimum(goals[part], 6).ravel()
        size = np.sqrt((A**2).mean(0))
        A, b = A/size, np.zeros(D.shape[2])
        for _ in range(20):
            mu = np.exp(o + A@b)
            b = b + np.linalg.solve((A*mu[:, None]).T@A + ridge*np.eye(len(b)), A.T@(z - mu) - ridge*b)
        return b/size
    out, tested = rates[at].copy(), np.zeros(len(at), dtype=bool)
    for low, high in zip(Y.MONTHS, [*Y.MONTHS[1:], 1e12]):
        past, held = foot.known[at] < low, (t >= low) & (t < high)
        if past.sum() < 1000 or not held.any():
            continue
        out[held] = np.exp(off[held] + D[held]@fit(past))
        tested |= held
    gain = Y.loss(Y.grids(rates[at][tested]), goals[tested]) - Y.loss(Y.grids(out[tested]), goals[tested])
    b = fit(np.ones(len(at), dtype=bool))
    events = {}
    for name, words in P.EVENTS.items():
        rows = [(rates[i][s], foot.goals[i][s], rates[i][1 - s], foot.goals[i][1 - s]) for i in at for s in (0, 1) if foot.watch[i][s][name]]
        if len(rows) < 100:
            continue
        x = np.array(rows)
        events[name] = {"what": words, "sides": len(rows), **{k: [round(float(x[:, j].sum()/x[:, j - 1].sum()), 3), round(float(np.sqrt(x[:, j].sum())/x[:, j - 1].sum()), 3)] for k, j in (("goals_for", 1), ("goals_against", 3))}}
    every = np.array([(rates[i][s], foot.goals[i][s]) for i in at for s in (0, 1)])
    return {"matches_with_elevens": len(at), "gain_with_the_real_elevens": Y.spread(gain, foot.day[at][tested]), "events": events, "all_sides": round(float(every[:, 1].sum()/every[:, 0].sum()), 3),
            "effect": {"own": dict(zip(P.ARM, map(float, b[:len(P.ARM)]))), "opponent": dict(zip(P.ARM, map(float, b[len(P.ARM):])))}}


# ------------------------------------------------------------------ the football engine alone

def football_tables(foot, rates):
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    goals, day, q = foot.goals[use], foot.day[use], Y.grids(rates[use])
    own = Y.loss(q, goals)
    old = {"V66 today (A)": Y.grids(foot.old[use][:, :2], poisson=True), "V66, 365-day half-life": Y.grids(foot.old[use][:, 2:4], poisson=True)}
    post = np.stack([[M.negative_binomial(r, s) for r, s in zip(x[:, side], x[:, 2 + side])] for x in [foot.old[use][:, 2:6]] for side in (0, 1)])
    q365 = post[0][:, :, None]*post[1][:, None, :]
    old["V66, 365-day half-life, posterior"] = q365/q365.sum((1, 2), keepdims=True)
    out = {"from": str(min(day)), "to": str(max(day)), "V67 football engine": Y.measure(q, goals), "engines": {k: {**Y.measure(g, goals), "gain_of_v67": Y.spread(Y.loss(g, goals) - own, day)} for k, g in old.items()}}
    names, base = list(F.NAMES), len(F.BASE)
    parts = {"ratings only": range(base)}
    for block, keys in F.BLOCKS.items():
        parts["without " + {"A": "form", "E": "rest and congestion", "F": "what is at stake"}[block]] = [i for i, n in enumerate(names) if i < base or n.split(" ", 1)[1] not in keys]
    parts["without the team filter"] = [i for i, n in enumerate(names) if n not in ("rate", "rate variance")]
    parts["without the half-life tables"] = [i for i, n in enumerate(names) if not n.startswith(("rate 90", "rate 365", "365-day", "rate all"))]
    out["groups"] = {k: Y.spread(Y.loss(Y.grids(foot.forecast(list(c))[use]), goals) - own, day) for k, c in parts.items()}
    lh, la = rates[use].T
    strong = rates[use].max(1)/rates[use].min(1)
    groups = {"all matches": slice(None), "home side clearly stronger": (lh > la) & (strong > 2), "away side clearly stronger": (la > lh) & (strong > 1.5), "even": strong < 1.25,
              "many goals expected": lh + la > 3.2, "few goals expected": lh + la < 2.2, "a team with fewer than 20 known matches": foot.seen[use] < 20}
    out["bias"] = {k: Y.bias(q, goals, None if isinstance(w, slice) else w) for k, w in groups.items()}
    leagues = defaultdict(list)
    for i, r in enumerate(np.array([r[7] for r in foot.rows])[use]):
        leagues[int(r)].append(i)
    rows = []
    for lg, at in leagues.items():
        if len(at) >= 250:
            b = Y.bias(q[at], goals[at])["table"]
            rows.append({"league": lg, "matches": len(at), "log_loss": round(float(own[at].mean()), 4), **{k: [b[k]["said"], b[k]["seen"], b[k]["z"]] for k in ("0-0", "1-0", "1-1", "draw", "away win", "four or more goals")}})
    out["leagues"] = sorted(rows, key=lambda r: -r["matches"])
    out["bias_v66"] = Y.bias(old["V66 today (A)"], goals)["table"]
    return out


def football_doubles(foot, rates):
    """The day's best pair from football alone, over every day of the test months. A senior-league filter needs names, which old results lack."""
    use = np.flatnonzero(np.isfinite(rates[:, 0]) & (foot.seen >= C.KNOWN_MATCHES) & (foot.t >= Y.MONTHS[0]))
    q = np.full((len(foot.rows), X.G, X.G), np.nan)
    q[use] = Y.grids(rates[use])
    old = np.full_like(q, np.nan)
    old[use] = Y.grids(foot.old[use][:, :2], poisson=True)
    a, b = Y.daily(q, foot, use), Y.daily(old, foot, use)
    return {"V67 football engine": {s: Y.tally(a, s) for s in "ABC"}, "V66 today (A)": {s: Y.tally(b, s) for s in "ABC"}}


def elo(foot, k=20., home=65.):
    """A plain Elo rating on results alone, turned into goal rates by the same walk-forward equation."""
    class Elo:
        def __init__(self, _):
            self.rating = defaultdict(lambda: 1500.)

        def gap(self, r):
            return self.rating[r[3]] + home - self.rating[r[4]]

        def learn(self, r, _):
            share = 1/(1 + 10**(-self.gap(r)/400))
            move = k*(1 + max(abs(r[5] - r[6]) - 1, 0)*.5)*((1. if r[5] > r[6] else .5 if r[5] == r[6] else 0.) - share)
            self.rating[r[3]] += move
            self.rating[r[4]] -= move
    out = {foot.at[r[2]]: state.gap(r) for r, state in Y.replayed(foot.all, foot.t[0], Elo, before=foot.before) if r[2] in foot.at}
    gap = np.array([out[i] for i in range(len(foot.rows))])/400
    level = foot.D[:, :, F.NAMES.index("rate all matches")].mean(1)          # how many goals the two sides' matches have
    D = np.array([[np.ones(len(gap)), np.full(len(gap), 1. - side), gap*(1 - 2*side), level] for side in (0, 1)]).transpose(2, 0, 1)
    keep, foot.D = foot.D, D
    try:
        return foot.forecast()
    finally:
        foot.D = keep


def forms(foot, rates):
    """The same goal rates through different score distributions, and Elo rates through the one in use."""
    use = np.isfinite(rates[:, 0]) & foot.ok & (foot.t >= Y.MONTHS[0])
    goals, day, (lh, la) = foot.goals[use], foot.day[use], rates[use].T
    ref = Y.loss(Y.grids(rates[use]), goals)
    made = {"independent Poisson": Y.grids(rates[use], poisson=True), "Poisson with Dixon-Coles": Y.grids(rates[use], {"size": 1e6, "rho": -.03}), "negative binomial": Y.grids(rates[use], {"size": 40., "rho": 0.}),
            "bivariate Poisson, 0.05 shared goals": M.bivariate_poisson(lh, la, .05), "bivariate Poisson, 0.10 shared goals": M.bivariate_poisson(lh, la, .1), "Elo ratings": Y.grids(elo(foot)[use])}
    return {"in use": round(float(ref.mean()), 5), "others": {k: {"log_loss": round(float(Y.loss(q, goals).mean()), 5), "gain_of_this": Y.spread(Y.loss(q, goals) - ref, day)} for k, q in made.items()}}


# ------------------------------------------------------------------ both engines

def side_by_side(both, names):
    ref = Y.loss(names["50% football, 50% bookmakers"], both.goals)
    return {k: {**Y.measure(q, both.goals), "gain_on_half": Y.spread(ref - Y.loss(q, both.goals), both.day)} for k, q in names.items()}


def weights_table(both):
    out = {"football only": both.mixed(0.)}
    for w in (.4, .5, .6, .7, .8, .9):
        out[f"{round(100*(1 - w))}% football, {round(100*w)}% bookmakers"] = both.mixed(w)
    out["bookmakers only"] = both.M
    return out


def quality_weights(both, least=200):
    """A weight that depends on what is known: the bookmakers get more with more lists, the football side more with fewer. Learned from earlier days."""
    ladder = np.linspace(.05, .95, 19)
    table = np.stack([Y.loss(both.mixed(w), both.goals) for w in ladder])
    group = (both.books >= 7).astype(int)
    out, tested = np.zeros_like(both.F), np.zeros(len(both.t), dtype=bool)
    for d in sorted(set(both.day)):
        past = both.known < C.midnight(d).timestamp()
        for g in (0, 1):
            some, held = past & (group == g), (both.day == d) & (group == g)
            if past.sum() < least or some.sum() < 50 or not held.any():
                continue
            out[held] = both.mixed(float(ladder[int(np.argmin(table[:, some].sum(1)))]))[held]
            tested |= held
    return out, tested


def book_tables(both):
    """Engine M's own choices against each other."""
    ref = Y.loss(both.M, both.goals)
    forms = {f"{m}, {k}": both.parts[m, k] for m in ("shin", "power") for k in ("scores", "goals")}
    forms["power, both readings"] = Y.pool(both.parts, Y.RULES["scores_share"], "power")
    forms["shin, 30% exact scores"], forms["shin, 70% exact scores"] = Y.pool(both.parts, .3), Y.pool(both.parts, .7)
    return {"this engine": Y.measure(both.M, both.goals), "others": {k: {**Y.measure(q, both.goals), "gain_of_this": Y.spread(Y.loss(q, both.goals) - ref, both.day)} for k, q in forms.items()}}


def against_engines(args, foot, rates, log):
    """Test A. V63, V64, V65 and V67 on the same matches at the same moment, an hour before kickoff, from accepted prices only."""
    def make():
        import v65_train
        m, _, _ = v65_train.components(args.root, log=log)
        return [(int(r["id"]), r["kickoff"], tuple(map(int, r["score"])), a, b, c) for r, a, b, c in zip(m.rows, m.grids["v63"], m.grids["v64"], m.grids["market"])]
    rows = Y.kept(args.work / "engines.pkl", make, ("v65_train.py", "v64_train.py", "v64_model.py", "v64_data.py", "v65_model.py", "v62_prices.py"), data=[foot.mark, Y.data_mark(args.root, "prices")])
    import v67_market as K
    settings = {"shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]}

    def ours():
        out = {}
        for fid, kickoff, *_ in rows:
            fixture = {"fixture_id": str(fid), "kickoff_utc": kickoff.isoformat()}
            got, _ = K.answer(args.root, fixture, kickoff - C.timedelta(hours=1), settings)
            if got:
                out[fid] = got["grid"], got["quoted"]
        return out
    priced = Y.kept(args.work / "engines_v67.pkl", ours, Y.MARKET, data=[foot.mark, Y.data_mark(args.root, "prices")])
    keep = [r for r in rows if r[0] in priced and r[0] in foot.at and np.isfinite(rates[foot.at[r[0]], 0])]
    goals = np.array([r[2] for r in keep], dtype=float)
    day = np.array([C.sydney_day(r[1]) for r in keep])
    f = Y.grids(np.array([rates[foot.at[r[0]]] for r in keep]))
    m, quoted = (np.array([priced[r[0]][k] for r in keep]) for k in (0, 1))
    v63, v64 = (np.array([X.grid(r[k]) for r in keep]) for k in (3, 4))
    names = {"V63": v63, "V64": v64, "V65": .65*v63 + .35*v64, "V63's exact-score prices": np.array([X.grid(r[5]) for r in keep]), "V67 football": f, "V67 bookmakers": m,
             "V67 combined 50/50": Y.combined(f, m, quoted, .5), "V67 combined 10/90": Y.combined(f, m, quoted, .9)}
    ref = Y.loss(names["V65"], goals)
    table = {k: {**Y.measure(q, goals), "gain_on_v65": Y.spread(ref - Y.loss(q, goals), day)} for k, q in names.items()}

    class Rows:
        pass
    b = Rows()
    b.day, b.goals, b.rows = day, goals, [foot.rows[foot.at[r[0]]] for r in keep]
    doubles = Y.disjoint(b, names)
    return {"matches": len(keep), "days": len(set(day)), "from": str(min(day)), "to": str(max(day)), "engines": table, "disjoint_doubles": {k: Y.tally(v) for k, v in doubles.items()}}


def lines_study(both, q):
    """Test C on doubles that do not overlap, plus where the real pair stood in the ranking."""
    rows = Y.disjoint(both, {"q": q})["q"]
    ranks = [r["rank"] for r in rows if r["rank"]]
    out = {s: Y.tally(rows, s) for s in ("A", "B", "C")}
    base = [r["strategies"]["A"][1] for r in rows if "A" in r["strategies"]]
    for s in ("B", "C"):
        other = [r["strategies"][s][1] for r in rows if "A" in r["strategies"]]
        out[s].update(gained=sum(b and not a for a, b in zip(base, other)), lost=sum(a and not b for a, b in zip(base, other)))
    expected = {}
    return {"strategies": out, "real_pair_ranked": {"1 to 5": sum(r <= 5 for r in ranks), "6 to 10": sum(5 < r <= 10 for r in ranks), "11 to 20": sum(10 < r <= 20 for r in ranks), "21 to 50": sum(20 < r <= 50 for r in ranks), "later": sum(r > 50 for r in ranks)}, **expected}


def selection(both, q):
    """Tests B, G and H: the daily pair from every match, from a shortlist of 14, and with a reliability discount."""
    every = np.arange(len(both.t))
    top = np.array([np.sort(g[:10, :10].ravel())[-5:].sum() for g in both.M])
    short = np.concatenate([sorted(np.flatnonzero(both.day == d), key=lambda i: -top[i])[:14] for d in sorted(set(both.day))]).astype(int)
    gap = np.array([X.disagreement(a, b) for a, b in zip(both.F, both.M)])
    fine = every[gap <= C.MAX_GAP]
    worth = 1 - gap
    runs = {"every match, coverage": Y.daily(q, both, every), "14 matches, coverage": Y.daily(q, both, np.sort(short)), "every match that both engines agree on": Y.daily(q, both, fine),
            "agreeing matches, coverage times agreement": Y.daily(q, both, fine, worth)}
    same = {k: sum(a["day"] == b["day"] and {a["i"], a["j"]} == {b["i"], b["j"]} for a in runs["every match, coverage"] for b in r) for k, r in runs.items()}
    return {k: {**Y.tally(r), "B": Y.tally(r, "B"), "same_pair_as_first": same[k]} for k, r in runs.items()}, {"refused_for_disagreement": int((gap > C.MAX_GAP).sum()), "of": len(gap)}


def calibration(q, goals, bins=(0, .08, .1, .12, .14, .17, .2, .3, 1)):
    from v66_scoreboard import wilson
    flat = np.where(X.EXACT, q, 0).reshape(len(q), -1)
    top, real = flat.max(1), np.minimum(goals, 10).astype(int)
    hit = flat.argmax(1) == real[:, 0]*X.G + real[:, 1]
    return [{"from": a, "to": b, "matches": int(w.sum()), "said": round(float(top[w].mean()), 4), "seen": round(float(hit[w].mean()), 4), "range": wilson(int(hit[w].sum()), int(w.sum()))}
            for a, b in zip(bins, bins[1:]) for w in [(top >= a) & (top < b)] if w.sum() >= 20]


# ------------------------------------------------------------------ everything

def main(args):
    foot, rates, found = prepared(args)
    say = lambda *x: print(*x, flush=True)                                                                 # noqa: E731
    say("matches", len(foot.rows), "with prices", len(found))
    players = Y.kept(args.work / "players.pkl", lambda: player_effect(*reconstructed(args)), (*Y.FOOTBALL, "research/v67/study.py"), data=foot.mark, policy="reconstructed")
    if args.fit:
        write_settings(args, foot, players)
        return
    out = {"made": datetime.now(timezone.utc).isoformat(timespec="seconds"), "protocol": Y.RULES, "history": {"results": len(foot.all), "last_kickoff": C.stamp(foot.all[-1][1]).isoformat(), "test_matches": int((np.isfinite(rates[:, 0]) & foot.ok).sum())}}
    out["football"] = football_tables(foot, rates)
    say("football", out["football"]["V67 football engine"])
    out["forms"] = forms(foot, rates)
    out["football_doubles"] = football_doubles(foot, rates)
    out["players"] = {"kind": "reconstruction: the real elevens and today's statistics count as known. Nobody had them an hour before kickoff", **{k: v for k, v in players.items() if k != "effect"}}
    out["both"] = {}
    for lead in Y.LEADS:
        b = Y.Both(foot, rates, found, lead)
        names = weights_table(b)
        learned, used, tested = Y.walk_weight(b)
        kind, tested2 = quality_weights(b)
        e = {"matches": len(b.ids), "days": len(set(b.day)), "median_hours_before": round(float(np.median(b.hours)), 1), "weights": side_by_side(b, names), "bookmaker_engine": book_tables(b)}
        for name, q, on in (("learned", learned, tested), ("by number of lists", kind, tested2)):
            if on.sum() > 100:
                half, own = b.mixed(.5)[on], q[on]
                e[name] = {"matches": int(on.sum()), "gain_on_half": Y.spread(Y.loss(half, b.goals[on]) - Y.loss(own, b.goals[on]), b.day[on]), "gain_on_bookmakers_only": Y.spread(Y.loss(b.M[on], b.goals[on]) - Y.loss(own, b.goals[on]), b.day[on]),
                           **({"weights": sorted(set(used.values())), "last": list(used.values())[-1]} if name == "learned" else {})}
        if lead == "last":
            half = b.mixed(.5)
            out["lines"], out["selection"], out["bias_combined"] = lines_study(b, half), selection(b, half), Y.bias(half, b.goals)
            out["selection_90"] = selection(b, b.mixed(.9))[0]
            out["calibration"] = {"50/50": calibration(half, b.goals), "10/90": calibration(b.mixed(.9), b.goals), "bookmakers only": calibration(b.M, b.goals)}
            out["daily_all_weights"] = {k: Y.tally(Y.daily(q, b, np.arange(len(b.t)))) for k, q in names.items()}
            out["disjoint_all_weights"] = {k: Y.tally(v) for k, v in Y.disjoint(b, names).items()}
        out["both"][lead] = e
        say(lead, {k: v["log_loss"] for k, v in e["weights"].items()}, e.get("learned"))
    out["engines"] = against_engines(args, foot, rates, say)
    say("engines", {k: v["log_loss"] for k, v in out["engines"]["engines"].items()})
    (Y.HERE / "results.json").write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def write_settings(args, foot, players):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [[r[2], r[1], r[3], r[4], r[5], r[6], r[7]] for r in foot.all]
    trained = {"results": len(foot.all), "last_kickoff": C.stamp(foot.all[-1][1]).isoformat(), "fitted_on": int(foot.ok.sum()), "sha256": C.digest(rows)}
    b = foot.final()
    made = {"football": {"version": F.VERSION, "made": now, "strength": Y.STRENGTH, "shape": Y.SHAPE, "ridge": Y.RIDGE, "coefficients": dict(zip(F.NAMES, map(float, b))), "trained": trained,
                         "players": {"version": P.VERSION, "used": False, "effect": players["effect"], "events": players["events"], "all_sides": players["all_sides"]}},
            "market": {"version": "v67-market-1", "made": now, "shape": Y.SHAPE, "scores_share": Y.RULES["scores_share"], "margin_method": Y.RULES["margin_method"]},
            "weights": C.settings(args.root)["weights"]}  # a decision, not a fit: the weight in use is carried over
    for name, body in made.items():
        path = args.work / DIRECTORY / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(C.seal(body), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("candidate", path)


DIRECTORY = C.DIR

