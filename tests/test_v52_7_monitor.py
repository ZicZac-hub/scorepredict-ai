from datetime import datetime, timezone
import numpy as np
import v52_7_monitor as m
import v52_failures as diagnostics

T = datetime(2026,12,15,0,tzinfo=timezone.utc)
Q = np.zeros((11,11))
Q[:3,:3]=1/9


def test_readiness_distinguishes_today_receipts_and_corrections():
    def entry(i):
        return dict(record=dict(fixture=dict(fixture_id=i,kickoff_utc="2026-12-14T20:00:00Z"),
            status="frozen",prospective=True,sydney_date="2026-12-15",
            predicted_at_utc="2026-12-14T19:00:00Z",v52_grid=Q),final="1-1",leg_state=dict(state="verified"))
    rows=[entry(i) for i in (1,2,3,4,4)]
    f={("API-Football",str(i)):dict(verified_at_utc="2026-12-14T22:00:00Z") for i in (1,3,4)}
    f["API-Football","3"]["corrected_at_utc"]="2026-12-15T01:00:00Z"
    assert m.readiness(rows,f,"2026-12-15",T)["training_games"]==0
    r=m.readiness(rows,f,"2026-12-16",T)
    assert r["training_games"]==1 and not r["qualified"]
    assert r["rejected"]==dict(missing_receipt=1,later_correction=1,duplicate_fixture=2)


def test_market_pair_can_differ_without_changing_official():
    def leg(i,q,r):
        return dict(row=dict(forecast=dict(fixture_id=i)),matrix=q,market=r)
    p=Q.copy()
    p[0,0]+=.1
    p[0,1]-=.1
    a,b,c=leg(1,p,p),leg(2,p,Q),leg(3,Q,p)
    r=m.comparison([(0,a,b,[]),(0,a,c,[])],T)
    assert r["policies"]["matrix"]["best"]["ids"]==["1","2"]
    assert r["policies"]["market"]["best"]["ids"]==["1","3"]
    for policy in r["policies"].values():
        pick=policy["best"]
        assert len(pick["lines"])==5
        assert np.isclose(sum(x["joint"] for x in pick["lines"]),pick["coverage"])


def test_diagnostics_use_actual_primary_or_report_missing():
    leg=dict(v52_grid=Q.tolist(),v525_grid=Q.tolist())
    record=dict(fixtures=[leg,leg],v525_primary=dict(status="v525_primary"))
    def key():
        return diagnostics.analyse(record,["1-1","1-1"])["legs"][0]["grid"]
    assert key()=="v525_grid"
    del leg["v525_grid"]
    assert key() is None
    record["v525_primary"]["status"]="fallback_v52"
    assert key()=="v52_grid"


def test_public_five_rejects_duplicates_grid_mismatch_and_wrong_digest():
    lines=[dict(score1=f"{i}-0",score2="1-1",first_probability=.1,
                second_probability=.1,joint_probability=.01) for i in range(5)]
    rec=dict(official=True,official_frozen=True,prospective=True,status="frozen",
             sydney_date="2026-12-15",record_sha256="a",five=dict(lines=lines),
             v525_primary=dict(status="fallback_v52",reason="insufficient_history"),
             v52={},predicted_at_utc=T.isoformat())
    row=dict(day=rec["sydney_date"],record_sha256="a",decision_cutoff_utc=T.isoformat(),
             status="pending",actual_scores=[None,None],five=dict(hit=None,estimated_coverage=.05),
             fixtures=[dict(fixture_id=i,home_team=str(i),away_team=str(i+1)) for i in (1,3)])
    assert m.public_record(rec,row)["engine"]=="V52"
    assert m.public_record(rec,dict(row,record_sha256="b")) is None
    lines[0]["joint_probability"]=.015
    assert m.public_record(rec,row) is None
    lines[0]=lines[1]
    assert m.public_record(rec,row) is None
