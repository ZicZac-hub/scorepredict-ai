"""Refresh V45 settlement from the current checkout without reissuing forecasts."""
import json
from pathlib import Path

from v45_daily_selection import evaluate
from v45_lineups import _atomic_status


def refresh(root=Path("data")):
    root = Path(root)
    path = root / "v45_daily_selection" / "status.json"
    previous = json.loads(path.read_text(encoding="utf-8"))
    current = evaluate(root=root)
    if "scan" in previous:
        current["scan"] = previous["scan"]
    # Do not turn a previously authenticated settlement into a pending or
    # invalid result merely because a concurrent source publication changed.
    verified = {r["day"]: r for r in current["rows"] if r["status"] == "verified"}
    for row in previous["rows"]:
        if row["status"] == "verified":
            new = verified.get(row["day"])
            if new is None or (new["actual_scores"], new["hit"]) != (row["actual_scores"], row["hit"]):
                raise ValueError("previous_verified_settlement_changed")
    if current["invalid_records"] > previous["invalid_records"]:
        raise ValueError("new_invalid_v45_record")
    _atomic_status(path, current)
    return current


if __name__ == "__main__":
    refresh()
