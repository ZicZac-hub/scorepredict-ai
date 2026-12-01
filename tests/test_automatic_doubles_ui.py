"""Research-pool and automatic scheduled five-double display regression tests."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json

from zoneinfo import ZoneInfo
from smart_double_v8 import select_auto_research_pool
from automatic_doubles_ui import read_upcoming,result_status


SYD=ZoneInfo("Australia/Sydney")


def _row(fid,kickoff,form=8):
    return {
      "kickoff":kickoff.astimezone(timezone.utc).isoformat(),
      "fixture":{"id":fid,"provider":"API-Football",
                 "homeTeam":{"id":fid*2,"name":"Home "+str(fid)},
                 "awayTeam":{"id":fid*2+1,"name":"Away "+str(fid)}},
      "result":{"scores":[(1,0,.12),(1,1,.10)],
                "home_last10":[1]*form,"away_last10":[1]*form,
                "home_home10":[1]*5,"away_away10":[1]*5}
    }


def test_research_pool_reserves_same_day_pairs_and_quality():
    now=datetime(2027,1,11,8,tzinfo=SYD)
    first=now+timedelta(hours=4)
    rows=[]
    for day in range(4):
        for n in range(10):
            rows.append(_row(day*100+n,first+timedelta(days=day,minutes=30*n),
                             form=8 if n%2 else 4))
    chosen=select_auto_research_pool(rows,max_fixtures=18,max_days=3,as_of=now)
    assert len(chosen)==18
    ids={r["fixture"]["id"] for r in chosen}
    assert len(ids)==18
    days={}
    for row in chosen:
        day=datetime.fromisoformat(row["kickoff"]).astimezone(SYD).date().isoformat()
        days[day]=days.get(day,0)+1
    assert len(days)==3
    assert min(days.values())>=2
    assert (first+timedelta(days=3)).date().isoformat() not in days
    # When there is a poor and strong source on each day, research at least
    # two per date rather than accidentally using only earliest fixtures.
    for day in range(3):
        assert any(r["fixture"]["id"]//100==day and
                   len(r["result"]["home_last10"])==8 for r in chosen)


def test_read_only_auto_doubles_does_not_show_unfrozen_or_stale_day(tmp_path):
    now=datetime(2027,1,11,10,tzinfo=SYD).astimezone(timezone.utc)
    first=now+timedelta(hours=5)
    second=now+timedelta(hours=6)
    date=first.astimezone(SYD).date().isoformat()
    path=tmp_path/"doubles"/(date+".json")
    path.parent.mkdir(parents=True)
    packet={"mode":"prospective","status":"frozen_pre_kickoff",
            "sydney_date":date,"captured_at_utc":now.isoformat(),
            "first":{"fixture_id":"1","kickoff_utc":first.isoformat(),
                     "home_team":"North","away_team":"South","model_key":"v8_near"},
            "second":{"fixture_id":"2","kickoff_utc":second.isoformat(),
                      "home_team":"East","away_team":"West","model_key":"v8_near"},
            "estimated_coverage":.054,
            "five_doubles":[{"score1":f"{i}-1","score2":"1-0",
                             "joint_probability":.0108}
                             for i in range(5)]}
    path.write_text(json.dumps(packet))
    selected=read_upcoming(tmp_path,now)
    assert selected["first"]["model_key"]=="v8_near"
    assert len(selected["five_doubles"])==5
    assert read_upcoming(tmp_path,now+timedelta(hours=10)) is None
    packet["captured_at_utc"]=(second+timedelta(minutes=2)).isoformat()
    path.write_text(json.dumps(packet))
    assert read_upcoming(tmp_path,now) is None


def test_automatic_doubles_outcome_remains_pending_until_verified(tmp_path):
    packet={"sydney_date":"2027-01-11"}
    file=tmp_path/"performance.json"
    file.write_text(json.dumps({"five_doubles":{"rows":[]}}))
    assert result_status(packet,file)["status"]=="awaiting_verified_results"
    file.write_text(json.dumps({"five_doubles":{"rows":[{"sydney_date":"2027-01-11",
                            "status":"verified","hit":True,"actual_scores":["1-0","1-1"]}]}}))
    assert result_status(packet,file)["hit"] is True


def test_explicit_sydney_date_never_substitutes_another_day(tmp_path):
    now=datetime(2027,1,11,10,tzinfo=SYD).astimezone(timezone.utc)
    folder=tmp_path/"doubles"
    folder.mkdir()
    for offset in (0,1):
        first=now+timedelta(days=offset,hours=2)
        second=first+timedelta(hours=1)
        day=first.astimezone(SYD).date().isoformat()
        packet={"mode":"prospective","status":"frozen_pre_kickoff","sydney_date":day,
                "captured_at_utc":now.isoformat(),
                "first":{"kickoff_utc":first.isoformat()},
                "second":{"kickoff_utc":second.isoformat()},
                "estimated_coverage":.05,
                "five_doubles":[{"score1":f"{i}-0","score2":"1-0","joint_probability":.01} for i in range(5)]}
        (folder/(day+".json")).write_text(json.dumps(packet))
    assert read_upcoming(tmp_path,now)["sydney_date"]=="2027-01-11"
    assert read_upcoming(tmp_path,now,target_day="2027-01-12")["sydney_date"]=="2027-01-12"
    assert read_upcoming(tmp_path,now,target_day="2027-01-13") is None
    path=folder/"2027-01-12.json"
    packet=json.loads(path.read_text())
    packet["captured_at_utc"]=(now+timedelta(minutes=1)).isoformat()
    path.write_text(json.dumps(packet))
    assert read_upcoming(tmp_path,now,target_day="2027-01-12") is None
    packet["captured_at_utc"]=now.isoformat()
    packet["second"]["kickoff_utc"]=(now+timedelta(days=2)).isoformat()
    path.write_text(json.dumps(packet))
    assert read_upcoming(tmp_path,now,target_day="2027-01-12") is None


def test_daily_revision_requires_fresh_same_pair_and_pre_kickoff(tmp_path):
    from automatic_doubles_ui import read_daily_revision
    now=datetime(2026,11,29,10,tzinfo=timezone.utc)
    original=now-timedelta(days=1)
    first=now+timedelta(hours=4)
    second=now+timedelta(hours=8)
    packet={"sydney_date":"2026-11-30","captured_at_utc":original.isoformat(),
            "first":{"fixture_id":"1","provider":"API-Football","kickoff_utc":first.isoformat()},
            "second":{"fixture_id":"2","provider":"API-Football","kickoff_utc":second.isoformat()}}
    row={"original_pair_key":"frozen_daily:2026-11-30","mode":"upcoming",
         "original_was_pre_kickoff":True,"excluded_from_original_accuracy":True,
         "original_captured_at_utc":original.isoformat(),"rescored_at_utc":now.isoformat(),
         "history_as_of_utc":[(now-timedelta(minutes=5)).isoformat()]*2,
         "first_fixture_id":"1","second_fixture_id":"2","first_provider":"API-Football",
         "second_provider":"API-Football","first_kickoff_utc":first.isoformat(),
         "second_kickoff_utc":second.isoformat(),"leg_revision_ids":["a","b"],
         "updated_five_doubles":[{"score1":f"{i}-0","score2":"1-0","probability":.01} for i in range(5)],
         "estimated_coverage":.05}
    path=tmp_path/"report.json"
    path.write_text(json.dumps({"revisions":[row]}))
    assert read_daily_revision(packet,path,now)==row
    daily=tmp_path/"daily_revisions"/packet["sydney_date"]
    daily.mkdir(parents=True)
    durable=dict(row, revision_id="saved")
    archived=daily/"saved.json"
    archived.write_text(json.dumps(durable))
    path.write_text(json.dumps({"revisions":[]}))
    assert read_daily_revision(packet,path,now)==durable
    path.unlink()
    assert read_daily_revision(packet,path,now)==durable
    assert read_daily_revision(packet,path,first) is None
    archived.unlink()
    for change in ({"second_fixture_id":"3"},{"mode":"retrospective"},
                   {"estimated_coverage":.7},{"rescored_at_utc":second.isoformat()},
                   {"history_as_of_utc":[(original-timedelta(days=1)).isoformat()]*2},
                   {"original_was_pre_kickoff":False}):
        path.write_text(json.dumps({"revisions":[dict(row,**change)]}))
        assert read_daily_revision(packet,path,now) is None


def test_default_date_skips_started_pair_and_survives_midnight(tmp_path):
    from automatic_doubles_ui import default_research_date
    now=datetime(2026,11,29,23,50,tzinfo=SYD).astimezone(timezone.utc)
    first=now+timedelta(minutes=75)
    second=first+timedelta(hours=2)
    day=first.astimezone(SYD).date().isoformat()
    folder=tmp_path/"doubles"
    folder.mkdir()
    packet={"mode":"prospective","status":"frozen_pre_kickoff","sydney_date":day,
            "captured_at_utc":now.isoformat(),
            "first":{"kickoff_utc":first.isoformat()},
            "second":{"kickoff_utc":second.isoformat()},
            "estimated_coverage":.05,
            "five_doubles":[{"score1":f"{i}-0","score2":"1-0","joint_probability":.01} for i in range(5)]}
    path=folder/(day+".json")
    path.write_text(json.dumps(packet))
    before=path.read_bytes()
    assert default_research_date(tmp_path,now)=="Tomorrow"
    assert default_research_date(tmp_path,now+timedelta(minutes=20))=="Today"
    assert default_research_date(tmp_path,first)=="Next available"
    assert read_upcoming(tmp_path,first,target_day=day)==packet
    assert read_upcoming(tmp_path,first,pre_kickoff_only=True) is None
    assert path.read_bytes()==before


def test_malformed_frozen_packets_do_not_hide_valid_later_date(tmp_path):
    now=datetime(2027,1,11,10,tzinfo=SYD).astimezone(timezone.utc)
    folder=tmp_path/"doubles"
    folder.mkdir()
    def packet(offset):
        first=now+timedelta(days=offset,hours=2)
        second=first+timedelta(hours=1)
        day=first.astimezone(SYD).date().isoformat()
        return {"mode":"prospective","status":"frozen_pre_kickoff","sydney_date":day,
                "captured_at_utc":now.isoformat(),"first":{"kickoff_utc":first.isoformat()},
                "second":{"kickoff_utc":second.isoformat()},"estimated_coverage":.05,
                "five_doubles":[{"score1":f"{i}-0","score2":"1-0","joint_probability":.01} for i in range(5)]}
    good=packet(1)
    (folder/(good["sydney_date"]+".json")).write_text(json.dumps(good))
    bad=packet(0)
    path=folder/(bad["sydney_date"]+".json")
    for invalid in (None,[],dict(bad,estimated_coverage=.7),
                    dict(bad,five_doubles=[None]*5)):
        path.write_text(json.dumps(invalid))
        assert read_upcoming(tmp_path,now)==good
    for key,value in (("joint_probability",float("nan")),("joint_probability",-.1),
                      ("score1","unknown"),("joint_probability",None)):
        broken=packet(0)
        broken["five_doubles"][0][key]=value
        path.write_text(json.dumps(broken))
        assert read_upcoming(tmp_path,now)==good
    path.write_text(json.dumps(bad))
    assert read_upcoming(tmp_path,now)==bad
