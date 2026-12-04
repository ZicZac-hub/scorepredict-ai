import json
import pytest
import v45_refresh_settlement_status as refresh

def test_refresh_settlement_preserves_scan_and_original(tmp_path, monkeypatch):
    folder=tmp_path/"v45_daily_selection"
    (folder/"sets").mkdir(parents=True)
    original=folder/"sets"/"2026-12-04.json"
    original.write_text("immutable original")
    old={"rows":[{"day":"2026-12-04","status":"pending","actual_scores":["1-1",None],"hit":None}],
         "scan":{"checked_at_utc":"original"}, "invalid_records":0}
    path=folder/"status.json"
    path.write_text(json.dumps(old))
    final={"rows":[{"day":"2026-12-04","status":"verified","actual_scores":["1-1","0-0"],"hit":False}],
           "invalid_records":0,"verified_pairs":1,"hits":0}
    monkeypatch.setattr(refresh,"evaluate",lambda **kw:final.copy())
    result=refresh.refresh(tmp_path)
    assert result["rows"][0]["hit"] is False
    assert result["scan"]==old["scan"]
    assert json.loads(path.read_text())==result
    assert original.read_text()=="immutable original"
    before=path.read_bytes()
    monkeypatch.setattr(refresh,"evaluate",lambda **kw:old.copy())
    with pytest.raises(ValueError,match="previous_verified_settlement_changed"):
        refresh.refresh(tmp_path)
    assert path.read_bytes()==before
