from datetime import datetime, timedelta, timezone

import v47_archive as arc
import v47_pro_five as v47


def odds_item(fid, kickoff, update, scores=None, books=3):
    scores = scores or {"1:0": 6.5, "0:0": 7.5, "1:1": 6.0, "0:1": 9.0, "2:0": 9.5, "2:1": 9.0,
                        "1:2": 13.0, "0:2": 15.0, "2:2": 15.0, "3:0": 17.0, "3:1": 19.0, "0:3": 34.0,
                        "1:3": 41.0, "3:2": 34.0, "2:3": 51.0}
    return {"fixture": {"id": fid, "date": kickoff.isoformat()},
            "league": {"id": 887, "name": "Low League", "country": "Testland"},
            "update": update.isoformat() if update else None,
            "bookmakers": [{"name": f"Book{b}", "bets": [
                {"name": "Exact Score", "values": [{"value": k, "odd": str(o)} for k, o in scores.items()]},
                {"name": "Match Winner", "values": [{"value": "Home", "odd": "2.0"}]}]}
                for b in range(books)]}


def test_archived_market_publication_is_not_a_local_receipt():
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    cutoff = ko - timedelta(hours=1)
    rec = arc.compact_odds([odds_item(42, ko, ko - timedelta(hours=3))])["42"]
    quotes = arc._archive_quotes("42", rec)
    assert quotes and all(q["observed_at_utc"] is None for q in quotes)
    assert v47.market_distribution(quotes, cutoff=cutoff, kickoff=ko) is None
    proxy = v47.market_distribution(quotes, cutoff=cutoff, kickoff=ko, publication_only=True)
    assert proxy and "newest_publication_utc" in proxy
    assert "newest_observed_utc" not in proxy
    rec["observed_at_utc"] = (ko + timedelta(hours=1)).isoformat()
    quotes = arc._archive_quotes("42", rec)
    assert all(q["observed_at_utc"] == rec["observed_at_utc"] for q in quotes)
    assert v47.market_distribution(quotes, cutoff=cutoff, kickoff=ko) is None
    rec["observed_at_utc"] = (ko - timedelta(hours=2)).isoformat()
    assert v47.market_distribution(arc._archive_quotes("42", rec), cutoff=cutoff, kickoff=ko)


def test_other_market_reader_does_not_invent_receipt_timestamp():
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    update = (ko - timedelta(hours=3)).isoformat()
    records = {f"Book{i}": {
        "1x2": {"update_utc": update, "prices": {"Home": 2.0, "Draw": 3.0, "Away": 4.0}},
        "over_under": {"update_utc": update, "prices": {"Over 2.5": 2.0, "Under 2.5": 1.9}},
    } for i in range(3)}
    quotes = v47.other_market_quotes(records, None)
    assert quotes and all(q["observed_at_utc"] is None for q in quotes)
    cutoff = ko - timedelta(hours=1)
    assert v47.other_market_consensus(quotes, cutoff=cutoff, kickoff=ko) is None
    assert v47.other_market_consensus(quotes, cutoff=cutoff, kickoff=ko, publication_only=True)
    late = v47.other_market_quotes(records, (ko + timedelta(hours=1)).isoformat())
    assert v47.other_market_consensus(late, cutoff=cutoff, kickoff=ko) is None
    impossible = v47.other_market_quotes(records, (ko - timedelta(hours=4)).isoformat())
    assert v47.other_market_consensus(impossible, cutoff=cutoff, kickoff=ko) is None
    early = v47.other_market_quotes(records, (ko - timedelta(hours=2)).isoformat())
    assert v47.other_market_consensus(early, cutoff=cutoff, kickoff=ko)


def test_money_reader_archive_proxy_is_explicit_and_strict_by_default():
    from v48_money import book_prices
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    cutoff = ko - timedelta(hours=1)
    rec = arc.compact_odds([odds_item(42, ko, ko - timedelta(hours=3))])["42"]
    rec["observed_at_utc"] = (ko + timedelta(hours=1)).isoformat()
    quotes = arc._archive_quotes("42", rec)
    assert not book_prices(quotes, cutoff=cutoff, kickoff=ko)
    assert len(book_prices(quotes, cutoff=cutoff, kickoff=ko, publication_only=True)) == 3
    rec["observed_at_utc"] = (ko - timedelta(hours=2)).isoformat()
    assert len(book_prices(arc._archive_quotes("42", rec), cutoff=cutoff, kickoff=ko)) == 3
