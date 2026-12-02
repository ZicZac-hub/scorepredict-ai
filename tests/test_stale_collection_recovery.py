"""Recovery dispatch is guarded by actual collection history, not forecast scores."""
import json
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest

ROOT=Path(__file__).resolve().parents[1]/".github/workflows"
WATCH=ROOT/"stale-collection-recovery.yml"


def test_recovery_workflow_trust_and_normal_budget_cadence():
    text=WATCH.read_text()
    assert "actions: write" in text
    assert "contents: read" in text
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in text
    assert "github.event.workflow_run.head_branch == 'main'" in text
    assert "github.event.workflow_run.conclusion == 'success'" in text
    assert "github.event.workflow_run.event == 'push'" in text
    assert "ref: 'main'" in text
    assert "inputs: {recovery_light: 'true'}" in text
    collector=(ROOT/"prematch-evidence.yml").read_text()
    assert "RECOVERY_LIGHT:" in collector
    assert "heavy=manual_heavy or now-last>=timedelta(hours=6)" in collector
    assert "inputs.recovery_light != true && vars.V45_SPORTMONKS_FIXTURE_ID" in collector


@pytest.mark.skipif(shutil.which("node") is None, reason="Node required to exercise inline GitHub script")
@pytest.mark.parametrize("runs,expected",[
    ([],0),
    ([{"status":"in_progress","created_at":"2032-07-03T09:00:00Z"}],0),
    ([{"status":"queued","created_at":"2032-07-03T09:00:00Z"}],0),
    ([{"status":"completed","created_at":"2032-07-03T11:45:00Z"}],0),
    ([{"status":"completed","created_at":"2032-07-03T11:00:00Z"},
      {"status":"completed","created_at":"2032-07-03T11:55:00Z"}],0),
    ([{"status":"completed","created_at":"invalid"}],0),
    ([{"status":"completed","created_at":"2032-07-03T11:15:00Z"}],1),
])
def test_recovery_decision_uses_cooldown_and_active_run_guard(runs,expected):
    script=textwrap.dedent(WATCH.read_text().split("script: |\n",1)[1])
    setup="""
const assert = require('node:assert/strict');
const calls = [];
const context = {repo:{owner:'owner',repo:'repo'}};
const core = {warning:()=>{},info:()=>{},notice:()=>{}};
Date.now = () => Date.parse('2032-07-03T12:00:00Z');
const github = {rest:{actions:{
    listWorkflowRuns: async (params) => {
        assert.equal(params.branch,'main');
        return {data:{workflow_runs:RUNS}};
    },
    createWorkflowDispatch: async (params) => {calls.push(params);}
}}};
""".replace("RUNS",json.dumps(runs))
    verify="""
assert.equal(calls.length,EXPECTED);
if(calls.length){
  assert.equal(calls[0].workflow_id,'prematch-evidence.yml');
  assert.equal(calls[0].ref,'main');
  assert.deepEqual(calls[0].inputs,{recovery_light:'true'});
}
""".replace("EXPECTED",str(expected))
    subprocess.run(["node","-e",setup+"\n(async()=>{\n"+script+"\n})().then(()=>{\n"+verify+"\n}).catch(e=>{console.error(e);process.exit(1);});"],check=True)
