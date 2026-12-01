"""Regression tests for the December research protocol restart."""
from datetime import datetime, timezone
import importlib
import json

import pytest

NOW = datetime(2032, 12, 1, tzinfo=timezone.utc)

@pytest.mark.parametrize("old_name,new_name", [
    ("professional_paired_study", "professional_paired_study_v4"),
    ("v40_poisson_xg_ablation", "v40_poisson_xg_ablation_v2"),
    ("v41_unified_trial", "v41_unified_trial_v2"),
])
def test_new_protocol_is_independent_and_still_enforces_integrity(tmp_path, old_name, new_name):
    old = importlib.import_module(old_name)
    new = importlib.import_module(new_name)
    assert old.ROOT != new.ROOT
    assert old.VERSION != new.VERSION
    assert new.PROTOCOL["automatic_model_promotion"] is False
    assert new.PROTOCOL["target_70_percent_proven"] is False
    assert new_name + ".py" in new._implementation()
    old_root = tmp_path / "old"
    new_root = tmp_path / "new"
    old_record = old.register_protocol(root=old_root, now=NOW)
    old_bytes = (old_root / "protocol.json").read_bytes()
    registered = new.register_protocol(root=new_root, now=NOW)
    assert old_record["protocol_sha256"] != registered["protocol_sha256"]
    assert new.register_protocol(root=new_root, now=NOW) == registered
    assert (old_root / "protocol.json").read_bytes() == old_bytes
    with pytest.raises(ValueError, match="fixed_protocol_or_implementation_changed"):
        new.register_protocol(root=old_root, now=NOW)
    assert (old_root / "protocol.json").read_bytes() == old_bytes

    damaged = dict(registered, implementation_sha256={})
    (new_root / "protocol.json").write_text(json.dumps(damaged))
    with pytest.raises(ValueError, match="fixed_protocol_or_implementation_changed"):
        new.register_protocol(root=new_root, now=NOW)
