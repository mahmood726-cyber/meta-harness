"""Refresh only the primary tocilizumab notice, without rendering reviews.
Static: topic and historical baseline commit. Dynamic: source-bound pipeline outcome and notice.
"""
import copy
import json
import sys
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import refresh_result_change_notices as refresh
from harness import pipeline, served_pool_additions
slug = "tocilizumab-covid19-mortality"
before = refresh._before("66219d315", slug)
old = copy.deepcopy(before["outcomes"][0])
spec = json.loads((ROOT / "topics" / (slug + ".json")).read_text(encoding="utf8"))["primary_outcome"]
records = json.loads((ROOT / "cache" / slug / "records.json").read_text(encoding="utf8"))["records"]
with patch.object(served_pool_additions,"admitted_rows",return_value=old["trials"]):
    outcome = pipeline._build_outcome(spec,"efficacy",[],{str(r["id"]):r for r in records},[],[],slug=slug)
assert outcome["result"]["reason"] == "No admissible pooled result: 1 of 3 eligible trials (TOCIBRAS) awaits an open-licence source"
assert [r["label"] for r in outcome["single_trial_results"]] == ["RECOVERY","COVACTA"]
(ROOT / ".codex_logs/covacta_outcome.json").write_text(json.dumps(outcome,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
original = refresh.read if hasattr(refresh,"read") else None
notices_before = json.loads(refresh.PATH.read_text(encoding="utf8"))["notices"]
with patch.object(refresh,"_before",return_value={"outcomes":[old]}), patch.object(refresh,"_after",return_value={"outcomes":[outcome]}):
    refresh.refresh("66219d315","Codex; Dispatch option b, 16 Oct","2026-10-17T00:00:00Z",slugs=[slug])
notices_after = json.loads(refresh.PATH.read_text(encoding="utf8"))["notices"]
def untouched(ns):
    return [n for n in ns if not (n["slug"] == slug and n["outcome"] == spec["name"] and n.get("reviewer_countersignature",{}).get("state") == "OPEN")]
assert untouched(notices_before) == untouched(notices_after), "unrelated/signed notices changed"
print(outcome["result"]["reason"])
