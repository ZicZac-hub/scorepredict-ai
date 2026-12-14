from itertools import product
import numpy as np
import v52_live as live

def leg(i, q):
    return dict(core_evidence=True, matrix=q, row=dict(forecast=dict(
        fixture_id=i, home_team_id=i*2, away_team_id=i*2+1,
        home_team=f"North {i}", away_team=f"West {i}",
        kickoff_utc="2026-12-16T05:00:00Z")))

def test_exhaustive_five_on_every_pair():
    rng = np.random.default_rng(526)
    grids = rng.random((6,11,11))
    grids[:,10,:] *= .01
    grids[:,:,10] *= .01
    grids /= grids.sum(axis=(1,2),keepdims=True)
    models = [leg(i,q) for i,q in enumerate(grids)]
    pairs = live.E.rank_pairs(models+[models[0]])
    assert len(pairs)==15
    for coverage,a,b,lines in pairs:
        full = sorted(((-a["matrix"][i,j]*b["matrix"][h,k],i,j,h,k)
                       for i,j,h,k in product(range(10), repeat=4)))[:5]
        assert np.isclose(coverage,-sum(x[0] for x in full))
        assert [(x["score1"],x["score2"]) for x in lines[:5]] == [
            (f"{i}-{j}",f"{h}-{k}") for _,i,j,h,k in full]

def test_reject_unresolved_tail_invalid_or_conflicting_distributions():
    q = np.zeros((11,11))
    q[:2,:2] = .25
    for bad in (q*2,q*np.nan,np.roll(q,9,axis=0)):
        assert not live.certified_pairs([leg(1,q),leg(2,bad)])
    assert not live.certified_pairs([leg(1,q),leg(2,q),leg(2,np.roll(q,1,axis=0))])
