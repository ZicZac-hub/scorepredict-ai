"""Engine M: every score's chance from genuine bookmaker prices alone. No team, result, player or model of another engine.

It opens stored price answers and nothing else. For one match at one instant:

1. **What counts.** ``v62_prices`` judges every exact-score list: updated by the bookmaker at most six hours and received at
   most 90 minutes before the cutoff, never after it, right match, not suspended, complete, with a margin. The win/draw/win,
   goal-line and both-teams-to-score lists pass the same limits here. Two names with one identical list count once.
   Fewer than three different accepted lists: no answer.
2. **Margin.** Shin's method on every list. The power method is worked out beside it and compared.
3. **Two readings.** The exact-score lists give the middle value of each quoted score. The other markets give the two goal
   rates that explain them best. Each becomes a complete grid. A score nobody quotes takes its share from the goal rates the
   same prices imply. It is never called impossible and never filled from football data.
4. **One grid.** The geometric mean of both readings with the fitted share.

What the provider's price answers do not hold (team totals, winning margins, traded volume) is named in ``NOT_OFFERED``.
Asian handicap prices are kept since the end of December 2026. ``handicaps`` compares them with the grid and has no weight.
"""
from collections import Counter, defaultdict
import json
from statistics import median

import numpy as np

import v53_market as names
import v62_prices as prices
import v63_inputs as gate
import v64_data as offers
import v64_model as M
import v67_config as C
import v67_math as X

VERSION = "v67-market-1"
NOT_OFFERED = ("team total goals", "winning margins", "traded volume")
MOMENTS = (("48 h", 2880), ("24 h", 1440), ("12 h", 720), ("6 h", 360), ("3 h", 180), ("120 min", 120), ("60 min", 60), ("30 min", 30), ("25 min", 25))
KINDS = gate.KINDS
FAR = .12                                    # total variation from the middle that marks a bookmaker as an outlier
ALIKE = .004                                 # mean price difference below which two lists are one feed. None of 498 matches had such a pair on 29 December 2026


# ------------------------------------------------------------------ stored answers

def own_answers(root, fid):
    """The price answers V67 asked for itself. The shared archive never sees them."""
    found = (C.read(p) for p in sorted((C.folder(root) / "bookmakers" / "odds" / str(fid)).glob("*.json")))
    return [r for r in found if isinstance(r, dict)]


def answers(root, fid):
    """Every stored price answer of one match: the shared archive and V67's own requests."""
    return [r for r in gate._files(root, fid) if isinstance(r, dict)] + own_answers(root, fid)


def quotes(root, fid):
    import v47_pro_five as V
    return V.load_quotes(root, fid) + [q for r in own_answers(root, fid) for q in r.get("correct_score_market_quotes") or () if isinstance(q, dict)]


TOO_SOON = "expires before the forecast is written"


def ends(update, receipt):
    """The last moment at which one price list counts: six hours after the bookmaker's update, 90 minutes after the receipt."""
    return min(update + prices.PROVIDER_LIMIT, receipt + prices.RECEIPT_LIMIT)


def goal_lists(saved, fixture, cutoff, until=None):
    """({bookmaker: {market: prices}}, reasons, newest update, newest receipt, when the first of them runs out). The newest
    list of each bookmaker and market decides: a suspended, faulty, withdrawn or old one is never replaced by an earlier one.
    ``v63_inputs`` rules. ``until``: a list that will have run out by then is left out as well."""
    fid, kickoff = str(fixture["fixture_id"]), C.utc(fixture["kickoff_utc"])
    seen, reasons, visible = {}, Counter(), {}
    for rec in saved:
        got = gate._capture(rec, fid, cutoff, kickoff)
        if isinstance(got, str):
            reasons["answer: " + got] += 1
        elif got:
            visible[got[1]] = got
    order = sorted(visible.values(), key=lambda c: (c[0], c[1]), reverse=True)
    full = next((c[0] for c in order if len({names.book_key(b) for b in c[2]} - {None}) >= gate.FULL_CAPTURE_BOOKS), None)
    for received, _, books in order:
        for name, kinds in books.items() if isinstance(books, dict) else ():
            key = names.book_key(name)
            for kind, entry in kinds.items() if key and isinstance(kinds, dict) else ():
                if kind in KINDS:
                    at = seen.setdefault((key, kind), (received, []))
                    if at[0] == received:
                        at[1].append(entry)
    out, updates, receipts, last = defaultdict(dict), [], [], []
    for (key, kind), (received, entries) in sorted(seen.items()):
        if len({json.dumps(e, sort_keys=True, default=str) for e in entries}) > 1:
            reasons["contradictory"] += 1
        elif full and received < full:
            reasons["withdrawn"] += 1
        else:
            why, updated = gate._fault(entries[0], received, cutoff)
            if not why and until is not None and ends(updated, received) < until:
                why = TOO_SOON
            if why:
                reasons[why] += 1
                continue
            out[key][kind] = entries[0]["prices"]
            updates.append(updated)
            receipts.append(received)
            last.append(ends(updated, received))
    return dict(out), dict(sorted(reasons.items())), max(updates, default=None), max(receipts, default=None), min(last, default=None)


def one_feed(a, b):
    """Do two lists come from one feed? Identical, or at least ten common scores whose prices differ by less than ``ALIKE``."""
    both = a.keys() & b.keys()
    return a == b or len(both) >= 10 and sum(abs(np.log(a[s]/b[s])) for s in both)/len(both) < ALIKE


def distinct(lists, last=None):
    """({bookmaker: list}, [names that only repeat another list]). A shared feed is one opinion, also when it was rounded
    differently. ``last``: {bookmaker: when its list runs out}. The copy that lasts longest speaks for its feed."""
    kept, copies = {}, []
    for key in sorted(lists, key=lambda k: (-last[k].timestamp() if last else 0, k)):
        same = next((k for k, x in kept.items() if one_feed(x, lists[key])), None)
        if same is None:
            kept[key] = lists[key]
        else:
            copies.append([key, same])
    return {k: kept[k] for k in sorted(kept)}, sorted(copies)


# ------------------------------------------------------------------ the grid

def readings(lists, books, shape, method):
    """The two complete grids of one method and the goal rates behind them: ({"scores", "goals"}, rates, fair goal markets)."""
    fair = offers.offers(books, method)
    rates = M.market_rates(fair, shape) if fair else None
    scores = M.score_grid(lists, method, shape, rates)
    if scores is None:
        return None
    source = "goal markets" if rates else "exact scores"
    rates = rates or M.market_rates(M._marginals(scores), shape)
    return {"scores": X.grid(scores), "goals": X.grid(M.goal_grid(*rates, shape))}, rates, fair, source


def pooled(parts, share):
    z = share*np.log(np.maximum(parts["scores"], 1e-15)) + (1 - share)*np.log(np.maximum(parts["goals"], 1e-15))
    q = np.exp(z - z.max())
    return X.grid(q/q.sum())


def quoted_mask(lists):
    """The exact scores that at least three accepted lists quote."""
    count = Counter(s for x in lists.values() for s in x if max(s) < X.G - 1)
    out = np.zeros((X.G, X.G), dtype=bool)
    for s, n in count.items():
        out[s] = n >= C.MIN_BOOKS
    return out


def rebuilt(lists, books, s):
    """(grid, quoted scores) of accepted lists. ``lists``: {bookmaker: {(home, away): decimal price}}."""
    got = readings(list(lists.values()), list(books.values()), s["shape"], s["margin_method"])
    if got is None:
        return None
    return pooled(got[0], s["scores_share"]), quoted_mask(lists)


def answer(root, fixture, cutoff, settings, saved=None, until=None):
    """(the complete answer of one match at ``cutoff``, None) or (None, why there is none). Reads stored prices only.

    ``until``: the moment the forecast is to be written. A list that will have run out by then has no part in the grid, even
    when three others remain. ``first_expiry`` is when the first list in the grid runs out: after it the grid must be made again."""
    cutoff, kickoff, fid = C.utc(cutoff), C.utc(fixture["kickoff_utc"]), str(fixture["fixture_id"])
    if not cutoff < kickoff:
        return None, "the match has started"
    saved = answers(root, fid) if saved is None else saved
    ev = prices.evaluate(quotes(root, fid), cutoff=cutoff, kickoff=kickoff, fixture_id=fid)
    if not ev["ok"]:
        return None, "prices: " + ev["state"].lower().replace("_", " ")
    last = {k: ends(b["provider_update"], b["receipt"]) for k, b in ev["books"].items()}
    early = {ev["books"][k]["bookmaker"]: TOO_SOON for k, at in last.items() if until is not None and at < C.utc(until)}
    usable = {k: b for k, b in ev["books"].items() if b["bookmaker"] not in early}
    if len(usable) < C.MIN_BOOKS:
        return None, "prices: fewer than three lists still count when the forecast is written"
    lists, copies = distinct({k: b["prices"] for k, b in usable.items()}, last)
    kept = [ev["books"][k] for k in lists]
    if len(lists) < C.MIN_BOOKS:
        return None, "prices: fewer than three different lists"
    books, refused, update, receipt, soonest = goal_lists(saved, fixture, cutoff, until and C.utc(until))
    for key, same in copies:                                     # a copied feed has one voice in the other markets too
        if books.get(key) == books.get(same):
            books.pop(key, None)
    got = readings(list(lists.values()), list(books.values()), settings["shape"], settings["margin_method"])
    if got is None:
        return None, "prices: no list with a margin"
    parts, rates, fair, source = got
    q, mask = pooled(parts, settings["scores_share"]), quoted_mask(lists)
    if not mask.any():
        return None, "prices: no score quoted by three lists"
    return {"grid": q, "quoted": mask, "rates": [float(x) for x in rates], "rates_from": source, "version": VERSION,
            "lists": lists, "goal_lists": books, "fair": {k: round(v, 6) for k, v in sorted(fair.items())}, "same_feed": copies,
            "bookmakers": sorted(ev["books"][k]["bookmaker"] for k in lists), "age_minutes": round(median((cutoff - b["provider_update"]).total_seconds()/60 for b in kept), 1), "ages": ages(kept, cutoff),
            "newest_update": max([ev["books"][k]["provider_update"] for k in lists] + ([update] if update else [])).isoformat(),
            "newest_receipt": max([ev["books"][k]["receipt"] for k in lists] + ([receipt] if receipt else [])).isoformat(), "expires": lasting(kept).isoformat(),
            "first_expiry": min([last[k] for k in lists] + ([soonest] if soonest else [])).isoformat(),
            "prices_sha256": C.digest(plain(lists, books)), "refused": {**{r["bookmaker"]: r["reason"] for r in ev["lists"] if r["reason"]}, **early, **({"other markets": refused} if refused else {})}}, None


def no_longer(root, fixture, at, saved_plain):
    """The bookmakers whose list in a finished grid does not count unchanged at ``at``: replaced, suspended, withdrawn or run out."""
    at, fid = C.utc(at), str(fixture["fixture_id"])
    lists, books = from_plain(saved_plain)
    now = prices.evaluate(quotes(root, fid), cutoff=at, kickoff=C.utc(fixture["kickoff_utc"]), fixture_id=fid)["books"]
    goals = goal_lists(answers(root, fid), fixture, at)[0]
    return sorted({k for k, x in lists.items() if k not in now or now[k]["prices"] != x} | {k for k, x in books.items() for kind, p in x.items() if goals.get(k, {}).get(kind) != p})


def lasting(kept):
    """Until when three different lists still count. A copy of another list does not keep a match usable."""
    return sorted((ends(b["provider_update"], b["receipt"]) for b in kept), reverse=True)[C.MIN_BOOKS - 1]


def plain(lists, books):
    """The accepted prices in JSON form, as a record keeps them."""
    return {"scores": {k: {X.text(s): p for s, p in sorted(x.items())} for k, x in sorted(lists.items())}, "goals": {k: books[k] for k in sorted(books)}}


def from_plain(saved):
    return {k: {tuple(map(int, s.split("-"))): p for s, p in x.items()} for k, x in saved["scores"].items()}, saved["goals"]


def received(root, fid, now):
    """When the match's newest stored price answer arrived, or None."""
    stamps = []
    for rec in answers(root, fid):
        try:
            stamps.append(C.utc(rec["observed_at_utc"]))
        except C.BAD:
            continue
    return max((at for at in stamps if at <= now), default=None)


def _accepted(root, fixture, at):
    ev = prices.evaluate(quotes(root, fixture["fixture_id"]), cutoff=at, kickoff=C.utc(fixture["kickoff_utc"]), fixture_id=str(fixture["fixture_id"]))
    return ev["ok"] and len(distinct({k: b["prices"] for k, b in ev["books"].items()})[0]) >= C.MIN_BOOKS


def state(root, fixture, now):
    """``fresh``: its prices count now. ``expired``: they counted when they arrived in the last 16 hours and are too old now, so
    asking again is worth a request. ``none``: nothing that ever counted. Never an answer about a forecast."""
    now = C.utc(now)
    if _accepted(root, fixture, now):
        return "fresh"
    last = received(root, fixture["fixture_id"], now)
    return "expired" if last and last >= now - C.PRICE_AGE and _accepted(root, fixture, min(now, last + C.timedelta(minutes=1))) else "none"


def ages(lists, at):
    """How old the accepted lists are at ``at``, in minutes: since the bookmaker's own update and since the receipt."""
    at, out = C.utc(at), {}
    for name, key in (("update", "provider_update"), ("receipt", "receipt")):
        old = [(at - b[key]).total_seconds()/60 for b in lists]
        out[name] = {"middle": round(median(old), 1), "oldest": round(max(old), 1)}
    return out


# ------------------------------------------------------------------ how sure the prices are

def doubts(got, settings):
    """Disagreement between bookmakers, methods and markets, and the grid without each bookmaker."""
    lists, books, shape, share = got["lists"], got["goal_lists"], settings["shape"], settings["scores_share"]
    q = got["grid"]
    single = {}
    for key, x in lists.items():
        own = readings([x], [], shape, settings["margin_method"])
        if own:
            single[key] = round(X.X.moved(own[0]["scores"], q), 5)
    without = {}
    for key in lists:
        rest = {k: v for k, v in lists.items() if k != key}
        other = readings(list(rest.values()), [b for k, b in books.items() if k != key], shape, settings["margin_method"])
        if other:
            without[key] = pooled(other[0], share)
    power = readings(list(lists.values()), list(books.values()), shape, "power")
    parts = readings(list(lists.values()), list(books.values()), shape, settings["margin_method"])[0]
    direct = {k: round(float(parts["scores"][m].sum()) - got["fair"][k], 5) for k, m in X.SIDES.items() if k in got["fair"]}
    direct.update({f"over_{n}.5": round(float(parts["scores"][X.H + X.A > n].sum()) - got["fair"][f"over_{n}.5"], 5) for n in (1, 2, 3) if f"over_{n}.5" in got["fair"]})
    return {"bookmakers": len(lists), "distance_from_middle": single, "outliers": sorted(k for k, d in single.items() if d > FAR), "almost_the_same": alike(lists), "largest_move_without_one": round(max((X.X.moved(g, q) for g in without.values()), default=0.), 5),
            "power_method_moves": round(X.X.moved(pooled(power[0], share), q), 5), "exact_scores_against_other_markets": direct,
            "concentration": round(float((q[X.EXACT]**2).sum()), 6), "entropy": round(float(-(q*np.log(np.maximum(q, 1e-300))).sum()), 5), "not_offered": list(NOT_OFFERED)}, without


def alike(lists):
    """[[bookmaker, bookmaker, mean difference]] of lists that are almost the same. An identical one is already counted once."""
    out, keys = [], sorted(lists)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            both = lists[a].keys() & lists[b].keys()
            if len(both) >= 10:
                far = sum(abs(np.log(lists[a][s]/lists[b][s])) for s in both)/len(both)
                if far < ALIKE:
                    out.append([a, b, round(float(far), 5)])
    return out


def handicaps(saved, fixture, cutoff, grid):
    """The half-goal Asian handicaps of at least three bookmakers against the grid's margins. Same limits of age as every price.
    The provider names both sides of one line with the home side's handicap. Research: nothing here moves a forecast."""
    fid, cutoff, kickoff, books = str(fixture["fixture_id"]), C.utc(cutoff), C.utc(fixture["kickoff_utc"]), {}
    for rec in saved:
        got = gate._capture(rec, fid, cutoff, kickoff)
        if not isinstance(got, tuple) or cutoff - got[0] > gate.RECEIPT_LIMIT:
            continue
        for name, entry in (rec.get("handicap_markets") or {}).items():
            key = names.book_key(name)
            why, _ = gate._fault(entry, got[0], cutoff)
            if key and not why and (key not in books or got[0] > books[key][0]):
                books[key] = got[0], entry["prices"]
    lines = defaultdict(list)
    for _, prices_ in books.values():
        for label, price in prices_.items():
            side, _, line = label.partition(" ")
            try:
                line = float(line)
            except ValueError:
                continue
            if side == "Home" and line % 1 == .5 and f"Away {label[5:]}" in prices_:
                fair = M.fair({"home": price, "away": prices_[f"Away {label[5:]}"]}, "shin")
                if fair:
                    lines[line].append(fair["home"])
    out = {}
    for line, some in sorted(lines.items()):
        if len(some) >= C.MIN_BOOKS:
            said = float(X.grid(grid)[(X.H - X.A) + line > 0].sum())
            out[f"home {line:+.1f}"] = {"bookmakers": len(some), "prices": round(median(some), 4), "grid": round(said, 4), "gap": round(said - median(some), 4)}
    return out


def movement(root, fixture, now, settings):
    """The bookmakers' reading at each named moment before kickoff, from what had been received by then. A moment without
    accepted prices stays empty. A later price never fills it."""
    kickoff, out, saved = C.utc(fixture["kickoff_utc"]), [], answers(root, str(fixture["fixture_id"]))
    for name, minutes in MOMENTS:
        at = kickoff - C.timedelta(minutes=minutes)
        if at > now:
            break
        got, why = answer(root, fixture, at, settings, saved)
        out.append({"moment": name, "at": at.isoformat(), "why": why} if got is None else
                   {"moment": name, "at": at.isoformat(), "bookmakers": len(got["lists"]), "rates": [round(x, 4) for x in got["rates"]], **{k: round(float(got["grid"][m].sum()), 5) for k, m in X.SIDES.items()}})
    known = [r for r in out if "rates" in r]
    move = [round(b - a, 4) for a, b in zip(known[0]["rates"], known[-1]["rates"])] if len(known) > 1 else None
    return {"moments": out, "goal_rates_moved": move, "abnormal": bool(move and max(map(abs, move)) > .35)}


__all__ = ["MOMENTS", "NOT_OFFERED", "answer", "answers", "distinct", "doubts", "from_plain", "goal_lists", "handicaps", "movement", "no_longer", "plain", "rebuilt", "received", "state"]
