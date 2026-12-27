"""Derive the result notice from measured outcomes; leave human countersignature OPEN."""
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import result_changes as rc
from harness.page import result_change_block
from harness.honest_ratchet import compare_results

slug = "dpp4-mace-t2d"
old = json.loads((ROOT / ".codex_logs/fix114_head_review.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / f"docs/reviews/{slug}/review.json").read_text(encoding="utf-8"))
p = ROOT / "docs/result_changes.json"
d = json.loads(p.read_text(encoding="utf-8"))
notices = []
for before, after in zip(old["outcomes"], new["outcomes"]):
    assert before["name"] == after["name"]
    b, a = rc.result_tuple(before["result"]), rc.result_tuple(after["result"])
    if rc._same(b, a):
        continue
    left = sorted(set(t["id"] for t in before["trials"]) - set(t["id"] for t in after["trials"]))
    entered = sorted(set(t["id"] for t in after["trials"]) - set(t["id"] for t in before["trials"]))
    row = next(t for t in after["trials"] if t["id"] in entered)
    reason = ("fix114: the cached abstract was abridged. Deterministic extraction from the retained, SHA-256-verified "
              "PubMed acquisition recovers the source-defined hHF result for " + row["id"] + ": "
              + row["scale"] + " " + str(row["effect"]) + " (" + str(row["ci_low"]) + " to " + str(row["ci_high"])
              + "). The exact verbatim span is bound to " + row["document_ref"]
              + ". The prior hHF synthesis was suppressed for unresolved reported harm and had no served pooled CI "
              "under K2_SINGLE_DF. Recovery resolves that extraction debt and produces the displayed three-study "
              "synthesis; its interval includes the null. No primary MACE or other harm result changes. "
              "No source value was hand-entered; scripts/recover_dpp4_hhf.py reproduces the extraction.")
    notice = dict(slug=slug, outcome=after["name"], before=b, after=a, left_pool=left, entered_pool=entered,
                  reason=reason, by="Claude Opus 5.5 (captain lane) via Codex",
                  when_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  reviewer_countersignature={"state": "OPEN", "note": "Awaiting review of this exact measured change."})
    # The raw old result retains a suppressed estimate. Explicitly disclose the newly served synthesis above.
    conclusion = rc.conclusion_changed(b, a, after["result"].get("scale"))
    if conclusion:
        notice["conclusion_changed"] = conclusion
    assert not rc.notice_for(d["notices"], slug, after["name"], b, a, left, entered)
    d["notices"].append(notice)
    notices.append(notice)
assert len(notices) == 1
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
block = result_change_block(notices[0])
(ROOT / ".codex_logs/fix114_notice.html").write_text(block, encoding="utf-8")
(ROOT / ".codex_logs/fix114_notice.json").write_text(json.dumps(
    {"notice": notices[0], "rendered_sha256": rc.rendered_sha256(block)}, indent=2) + "\n", encoding="utf-8")
assert not compare_results(old, new, d, slug)
print("Exact measured result-change notice prepared; human signature OPEN.")
