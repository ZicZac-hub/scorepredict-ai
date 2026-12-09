"""Which bookmakers predict exact scores best, and do price moves before kick-off help?

Run: ``python research/bookmakers_and_moves.py`` (a few minutes). Uses every settled
senior league game the app priced, with each bookmaker's own prices 20 minutes
and 12 hours before kick-off. Findings: V49_NEW_METHOD_TEST.md section 15.
"""
"""Per-bookmaker snapshots for every settled pool game at two times (12h and 20min before kickoff)."""
import sys, pickle, collections, math, random, statistics
from datetime import timedelta
sys.path.insert(0, '.')
import v47_pro_five as v, v48_value_research as R

def per_book(quotes, cutoff, ko):
    latest = collections.defaultdict(dict)
    for q in quotes:
        try:
            if q.get("market") != "correct_score_90min":
                continue
            observed = v.utc(q["observed_at_utc"]); updated = v.utc(q.get("updated_at_utc") or q["observed_at_utc"])
            k = v.utc(q["kickoff_utc"])
            if abs((k - ko).total_seconds()) > 300: continue
            if not (updated <= cutoff and observed <= cutoff < k and cutoff - observed <= v.MAX_QUOTE_AGE): continue
            price = float(q["decimal_odds"])
            if not math.isfinite(price) or price <= 1: continue
            key = v._score_key(q["score"]); book = str(q["bookmaker"]).strip()
            prev = latest[book].get(key)
            if prev is None or observed > prev[0]: latest[book][key] = (observed, price)
        except v.BAD:
            continue
    out = {}
    for book, prices in latest.items():
        newest = max(o for o, _ in prices.values())
        snap = {k: x for k, x in prices.items() if x[0] == newest}
        if len(snap) >= v.MIN_SCORE_PRICES: prices = snap
        if len(prices) < v.MIN_SCORE_PRICES: continue
        fair = v.devig_power({k: 1 / p for k, (_, p) in prices.items()})
        if fair is None: continue
        out[book] = {"fair": fair, "margin": sum(1 / p for _, p in prices.values()) - 1, "at": newest.isoformat(),
                     "prices": {k: p for k, (_, p) in prices.items()}}
    return out

rows, _ = R.load()
rows = [r for r in rows if r["exact_pool"]]
data = []
for r in rows:
    q = v.load_quotes(v.ROOT, r["fixture_id"])
    kos = collections.Counter(x.get("kickoff_utc") for x in q if x.get("market") == "correct_score_90min")
    if not kos: continue
    ko = v.utc(kos.most_common(1)[0][0])
    late = per_book(q, ko - timedelta(minutes=20), ko)
    if not late: continue
    early = per_book(q, ko - timedelta(hours=12), ko)
    data.append({"fixture_id": r["fixture_id"], "day": r["day"], "actual": tuple(r["actual"]), "teams": r["teams"],
                 "late": late, "early": early, "v48": r["probs"]})
print(len(rows), "pool games;", len(data), "with per-book prices;", "days", min(d["day"] for d in data), "-", max(d["day"] for d in data))

random.seed(7)
def ll(p, a): return -math.log(max(p.get(a, 0.0), 1e-6))
def norm(d):
    t = sum(d.values()); return {k: x / t for k, x in d.items() if x > 0}
def median(books):
    keys = set().union(*[b["fair"] for b in books.values()])
    return norm({k: statistics.median([b["fair"].get(k, 0.0) for b in books.values()]) for k in keys})
def mean(books, w=None):
    keys = set().union(*[b["fair"] for b in books.values()])
    w = w or {n: 1.0 for n in books}
    tot = sum(w[n] for n in books)
    return norm({k: sum(w[n] * b["fair"].get(k, 0.0) for n, b in books.items()) / tot for k in keys})
def boot(diffs):
    m = sum(diffs) / len(diffs); bs = []
    for _ in range(1000):
        s = [random.choice(diffs) for _ in diffs]; bs.append(sum(s) / len(s))
    bs.sort(); return m, bs[25], bs[975]
# 1) each bookmaker vs the median consensus on the same games (positive = book better)
print("Per-bookmaker exact-score accuracy against the median of all books (same games, 20 min before kickoff)")
per = collections.defaultdict(list); margins = collections.defaultdict(list)
for d in data:
    if len(d["late"]) < 3: continue
    med = median(d["late"])
    for n, b in d["late"].items():
        per[n].append(ll(med, d["actual"]) - ll(b["fair"], d["actual"])); margins[n].append(b["margin"])
for n, diffs in sorted(per.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
    m, lo, hi = boot(diffs)
    print(f"  {n:13s} games {len(diffs):5d}  margin {statistics.mean(margins[n]):5.1%}  log-score vs median {m:+.4f} ({lo:+.4f} to {hi:+.4f})")
# 2) consensus variants vs median
print("\nConsensus variants against the median (positive = better)")
V = {
 "mean of books": lambda bk: mean(bk),
 "weight by 1/margin": lambda bk: mean(bk, {n: 1 / max(b["margin"], 0.02) for n, b in bk.items()}),
 "drop highest-margin book": lambda bk: median({n: b for n, b in bk.items() if n != max(bk, key=lambda x: bk[x]["margin"])}) if len(bk) >= 4 else median(bk),
 "Betfair + Pinnacle + Bet365 only": lambda bk: median({n: b for n, b in bk.items() if n in ("Betfair", "Pinnacle", "Bet365")}) if any(n in bk for n in ("Betfair", "Pinnacle", "Bet365")) else median(bk),
 "Pinnacle when listed": lambda bk: bk["Pinnacle"]["fair"] if "Pinnacle" in bk else median(bk),
 "Betfair when listed": lambda bk: bk["Betfair"]["fair"] if "Betfair" in bk else median(bk),
}
res = {}
for name, f in V.items():
    diffs = []
    for d in data:
        if len(d["late"]) < 3: continue
        diffs.append(ll(median(d["late"]), d["actual"]) - ll(f(d["late"]), d["actual"]))
    m, lo, hi = boot(diffs); res[name] = (m, lo, hi, len(diffs))
    print(f"  {name:34s} games {len(diffs):5d}  {m:+.4f} ({lo:+.4f} to {hi:+.4f})")

# 3) price moves between 12h and 20min

pairs = []
for d in data:
    if len(d["late"]) < 3 or len(d["early"]) < 3: continue
    if max(b["at"] for b in d["late"].values()) == max(b["at"] for b in d["early"].values()): continue
    pairs.append((d, median(d["early"]), median(d["late"])))
print("games whose prices moved between 12h and 20min before kickoff:", len(pairs))
bins = [(-9, -0.15, "drifted >15%"), (-0.15, -0.05, "drifted 5-15%"), (-0.05, 0.05, "about the same"),
        (0.05, 0.15, "shortened 5-15%"), (0.15, 9, "shortened >15%")]
tab = {b[2]: [0, 0.0, 0] for b in bins}
for d, e, l in pairs:
    for s, p in sorted(l.items(), key=lambda kv: -kv[1])[:10]:
        r = math.log(p / max(e.get(s, 1e-9), 1e-9))
        for lo, hi, name in bins:
            if lo <= r < hi:
                tab[name][0] += 1; tab[name][1] += p; tab[name][2] += (s == d["actual"]); break
print("Top-10 scores grouped by how their chance moved (actual vs the late price's chance)")
for name, (n, said, came) in tab.items():
    if n: print(f"  {name:16s} scores {n:5d}  came in {came:4d}  late price said {said:7.1f}  ratio {came / said:.2f}")
days = sorted({d["day"] for d, _, _ in pairs}); mid = days[len(days) // 2]
for beta in (0.25, 0.5, 1.0, -0.5):
    for half, test in (("first", lambda d: d["day"] < mid), ("second", lambda d: d["day"] >= mid)):
        diffs = []
        for d, e, l in pairs:
            if not test(d): continue
            adj = norm({k: p * (p / max(e.get(k, p), 1e-9)) ** beta for k, p in l.items()})
            diffs.append(ll(l, d["actual"]) - ll(adj, d["actual"]))
        m, lo, hi = boot(diffs)
        print(f"  follow the move, strength {beta:+.2f} {half:6s} games {len(diffs):4d}: {m:+.4f} ({lo:+.4f} to {hi:+.4f})")
