"""Owner, 29 Dec 2026: top leagues are priced more often, and older prices never take the place of newer ones."""
import json
from datetime import timedelta

import pytest

import v47_pro_five as V
import v62_prices as P
from test_v63_repairs import FIXTURE, KO, M, answer

NOW = KO - 600*M


def save(out, update, received, phase="early"):
    return V._save_quotes(out, FIXTURE, answer(update), received, received.isoformat(), phase, {"fixture": 5})


def test_older_prices_never_replace_newer_ones(tmp_path):
    """Hull City v Leeds, 29 Dec 2026: prices of 11:01 received at 11:46, prices of 07:02 received at 11:59."""
    out = tmp_path / V.OUT_NAME
    assert save(out, NOW - 45*M, NOW)
    assert save(out, NOW - 284*M, NOW + 13*M, "late") == 0 and V._last_capture(out, "5") == NOW
    seen = P.for_fixture(tmp_path, FIXTURE, NOW + 14*M)
    assert seen["state"] == P.READY and {r["provider_update"] for r in seen["lists"]} == {NOW - 45*M}
    assert save(out, NOW - 45*M, NOW + 20*M) and save(out, NOW + 10*M, NOW + 30*M)              # the same or newer ones are stored


def test_an_older_valid_list_is_kept_once_the_newer_answer_is_running_out(tmp_path):
    """A receipt counts for 90 minutes. Refusing the provider's only answer for longer would leave a lock without prices."""
    out = tmp_path / V.OUT_NAME
    save(out, NOW - 45*M, NOW)
    assert save(out, NOW - 60*M, NOW + V.NEWER_KEPT) == 0
    assert save(out, NOW - 60*M, NOW + V.NEWER_KEPT + M)
    assert P.for_fixture(tmp_path, FIXTURE, NOW + 100*M)["ok"]


def test_prices_of_an_earlier_kickoff_do_not_count_as_newer(tmp_path):
    out = tmp_path / V.OUT_NAME
    save(out, NOW - 45*M, NOW)
    path, = (out / "odds" / "5").glob("*.json")
    rec = json.loads(path.read_text())
    for q in rec["correct_score_market_quotes"]:
        q["kickoff_utc"] = (KO - 1440*M).isoformat()
    path.write_text(json.dumps(rec))
    assert save(out, NOW - 284*M, NOW + 13*M)


@pytest.mark.parametrize("age, spent, asked", [(181, 0, 1), (179, 0, 0), (181, V.TOP_PER_DAY, 0)])
def test_top_leagues_are_asked_again_after_three_hours_inside_their_share(tmp_path, monkeypatch, age, spent, asked):
    out, sent = tmp_path / V.OUT_NAME, []
    save(out, NOW - (age + 10)*M, NOW - age*M)
    monkeypatch.setattr(V, "latest_forecasts", lambda root, cutoff, **k: {"5": {**FIXTURE, "competition": {"code": "PL"}}})
    requests = out / "requests" / f"{NOW.date().isoformat()}.json"
    requests.parent.mkdir(parents=True)
    requests.write_text(json.dumps({"requests": spent, "by_kind": {"top": spent}}))

    def request(key, endpoint, params, **_):
        if endpoint == "/odds":
            sent.append(dict(params))
        return {"data": answer(NOW - 5*M) if endpoint == "/odds" else [], "metadata": {"fetched_at_utc": NOW.isoformat()}}
    report = V.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={"V47_ARCHIVE": "false", "V47_WORLDWIDE": "false"}, request=request)
    assert not report["errors"] and len(sent) == asked == report["top_fixtures_priced"]
    if asked:
        assert sent[0]["league"] == V.LEAGUE_IDS["PL"] and sent[0]["date"] == KO.date().isoformat() and V._last_capture(out, "5") == NOW
        used = json.loads(requests.read_text())
        assert used["by_kind"]["top"] == 1
        V.capture_odds(root=tmp_path, now=NOW + 5*M, api_key="k", environ={"V47_ARCHIVE": "false", "V47_WORLDWIDE": "false"}, request=request)
        assert len(sent) == 1
    assert timedelta(hours=3) == V.TOP_RECAPTURE_AFTER < P.PROVIDER_LIMIT
