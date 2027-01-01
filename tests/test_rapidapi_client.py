"""RapidAPI's only door: no request that could cost money, no other host, and the key never leaves it."""
import json
import shutil

import pytest

import rapidapi_client as R
import rapidapi_probe as P
from v67_world import REPO

API, KEY, NOW = "free-api-live-football-data.p.rapidapi.com", "0123456789mshSECRET", "2027-01-01T09:00:00+00:00"


def client(root, *answers, now=NOW, key=KEY):
    (root/"rapidapi").mkdir(exist_ok=True)
    shutil.copy(REPO/"data/rapidapi/catalogue.json", root/"rapidapi/catalogue.json")
    sent = []

    def send(url, headers, params):
        sent.append((url, headers, params))
        return answers[min(len(sent), len(answers)) - 1]
    c = R.Rapid(root, now, {"RAPIDAPI_KEY": key}, send)
    c.seen = sent
    return c


def head(remaining, limit=100, reset=2_600_000):
    return {"X-RateLimit-Requests-Limit": str(limit), "X-RateLimit-Requests-Remaining": str(remaining), "X-RateLimit-Requests-Reset": str(reset), "x-ratelimit-limit": "5", "x-ratelimit-remaining": "0"}


def test_it_stops_at_a_tenth_of_the_allowance_and_opens_again_after_the_reset(tmp_path):
    c = client(tmp_path, (200, head(11), {}), (200, head(10), {}))
    c.get(API, "/a")
    c.get(API, "/a")
    with pytest.raises(R.Closed, match="could cost money"):
        c.get(API, "/a")
    assert len(c.seen) == 2
    again = client(tmp_path, (200, head(99), {}), now="2027-02-02T09:00:00+00:00")
    assert again.get(API, "/a")["status"] == 200


def test_any_billing_object_can_close_it_and_the_speed_limit_cannot(tmp_path):
    c = client(tmp_path, (200, {**head(90), "x-ratelimit-odds-limit": "20", "x-ratelimit-odds-remaining": "2"}, {}))
    c.get(API, "/a")
    assert "odds" in c.why_not(API)
    assert R.allowances(head(50)) == {"requests": {"limit": 100, "remaining": 50, "reset_seconds": 2_600_000}}


def test_a_plan_that_names_no_allowance_gets_one_request_a_day(tmp_path):
    c = client(tmp_path, (200, {}, {}))
    c.get(API, "/a")
    with pytest.raises(R.Closed):
        c.get(API, "/a")


@pytest.mark.parametrize("host,path", [("evil.example", "/a"), ("api.p.rapidapi.com.evil.example", "/a"), ("unknown-api.p.rapidapi.com", "/a"), (API, "/../a"), (API, f"/{KEY}"), (API, "//x?y=1")])
def test_no_other_host_and_no_strange_address(tmp_path, host, path):
    c = client(tmp_path, (200, head(90), {}))
    with pytest.raises(R.Closed) as said:
        c.get(host, path)
    assert not c.seen and KEY not in str(said.value)


def test_the_key_is_in_one_header_and_in_no_file(tmp_path):
    c = client(tmp_path, (200, head(90), {"x": 1}))
    c.get(API, "/a", {"date": "20270102"})
    url, headers, params = c.seen[0]
    assert headers["x-rapidapi-key"] == KEY and KEY not in url + json.dumps(params)
    assert all(KEY not in p.read_text() for p in tmp_path.rglob("*.json"))


def test_a_network_fault_counts_and_says_only_its_kind(tmp_path):
    c = client(tmp_path, (200, head(90), {}))
    c.send = lambda *a: (_ for _ in ()).throw(OSError("https://x?key=" + KEY))
    got = c.get(API, "/a")
    assert got["state"] == "failed" and got["error"] == "OSError" and KEY not in c.path.read_text() and c.usage["hosts"][API]["sent"] == {"2027-01-01": 1}


def test_no_key_asks_nothing(tmp_path):
    c = client(tmp_path, (200, {}, {}), key="")
    with pytest.raises(R.Closed, match="no RAPIDAPI_KEY"):
        c.get(API, "/a")
    assert not c.seen


@pytest.mark.parametrize("status,body,state", [(403, {"message": "You are not subscribed to this API."}, "not subscribed"), (404, {"message": "Endpoint '/zz' does not exist"}, "subscribed"), (404, {"message": "API doesn't exists"}, "no such API"), (429, {"message": "slow"}, "rate limited"), (500, "Oops", "failed"), (200, {}, "subscribed")])
def test_what_an_answer_says_about_the_subscription(status, body, state):
    assert R.state_of(status, body) == state


def test_a_new_subscription_is_found_although_it_was_refused_before(tmp_path):
    c = client(tmp_path, (403, {}, {"message": "You are not subscribed to this API."}), (404, {}, {"message": "Endpoint does not exist"}))
    assert P.look(c, only={API}, pause=0)[API]["state"] == "not subscribed"
    with pytest.raises(R.Closed):
        c.get(API, "/a")
    assert P.look(c, only={API}, pause=0)[API]["state"] == "subscribed"
