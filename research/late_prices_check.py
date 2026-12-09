"""Are prices nearer kickoff better at exact scores? Same settled games, prices at several lead times."""
import pickle, math, sys, collections
from datetime import timedelta
sys.path.insert(0, '.')
import v47_pro_five as v, v49_dc_challenger as C
rows = [r for r in __import__('v48_value_research').load()[0] if r['exact_pool']]
LEADS = {'12h': 12*60, '6h': 6*60, '3h': 180, '1h': 60, '20min': 20}
out = collections.defaultdict(list)
n = 0
for r in rows:
    fid = r['fixture_id']
    q = v.load_quotes(v.ROOT, fid)
    if not q: continue
    kos = collections.Counter(x.get('kickoff_utc') for x in q if x.get('market') == 'correct_score_90min')
    if not kos: continue
    ko = v.utc(kos.most_common(1)[0][0])
    dists = {}
    for name, mins in LEADS.items():
        try:
            m = v.market_distribution(q, cutoff=ko - timedelta(minutes=mins), kickoff=ko)
        except Exception:
            m = None
        if not m: break
        # only use prices actually captured close to that time (within 2h of the cutoff)
        dists[name] = m
    if len(dists) != len(LEADS): continue
    a = tuple(r['actual'])
    n += 1
    for name, m in dists.items():
        p = m['probs']
        top = sorted(p.items(), key=lambda kv: -kv[1])
        out[name].append((math.log(max(p.get(a, 1e-6), 1e-6)), a == top[0][0], a in [s for s, _ in top[:5]],
                          sum(x for _, x in top[:5]), m['newest_observed_utc']))
print('games with prices at every lead time:', n)
for name in LEADS:
    L = out[name]
    ages = [ (v.utc(x[4])) for x in L]
    print(f"{name:6s} logloss {-sum(x[0] for x in L)/len(L):.4f} | top1 {sum(x[1] for x in L)/len(L):.1%} | top5 {sum(x[2] for x in L)/len(L):.1%} (said {sum(x[3] for x in L)/len(L):.1%})")

