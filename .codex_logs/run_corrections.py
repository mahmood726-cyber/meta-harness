from pathlib import Path
import datetime, html, json, re, subprocess, sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import page, result_changes as rc, review_tabs
from scripts.correct_result_change import draft, render
from scripts.countersign_result_change import _annotated
path = ROOT / rc.PATH
raw = path.read_bytes()
data = json.loads(raw)
slug = "dpp4-mace-t2d"
outcome = "Hospitalization for heart failure"
originals = [n for n in data["notices"] if n["slug"] == slug and n["outcome"] == outcome and n["reviewer_countersignature"]["state"] in rc.SIGNED_STATES]
assert len(originals) == 2
before = [page.result_change_block(_annotated(n)) for n in originals]
(ROOT / ".codex_logs/corrections_originals.json").write_bytes(raw)
when = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
corrections = draft(path, slug, outcome, "Codex", when)
assert len(corrections) == 2
assert json.loads(path.read_bytes())["notices"] == data["notices"]
assert path.read_bytes().startswith(raw[:raw.rfind(b"}")].rstrip())
render(path, slug, outcome, ROOT / ".codex_logs")
review_path = ROOT / "docs/reviews" / slug / "review.json"
review = json.loads(review_path.read_bytes())
tab = review_tabs.changes_tab(review)
index = review_path.with_name("index.html")
old_html = index.read_bytes()
new_html = old_html
report = ["# Correction drafts", "", "Both corrections are OPEN. No signature was recorded.", "",
"| Item | Static or dynamic | Source |", "| --- | --- | --- |",
"| Direction wording and null rule | Static | Existing direction_sentence |",
"| Dates, estimates, original hashes | Dynamic | Signed notice records |",
"| Correction hashes | Dynamic | Shared correction renderer |", ""]
for c, n, original_html in zip(corrections, originals, before):
    block = page.correction_block(c, _annotated(n))
    assert original_html + block in tab
    original_bytes = original_html.encode("utf-8")
    assert new_html.count(original_bytes) == 1
    new_html = new_html.replace(original_bytes, original_bytes + block.encode("utf-8"), 1)
    sha = rc.rendered_sha256(block.split("<p class='muted'>Reviewer countersignature")[0])
    plain = " ".join(html.unescape(re.sub("<[^>]+>", " ", block)).split())
    report += ["## Original " + n["when_utc"], "", plain, "", "rendered_sha256: " + sha, ""]
for b in before:
    assert new_html.count(b.encode("utf-8")) == old_html.count(b.encode("utf-8")) == 1
index.write_bytes(new_html)
report += ["All pre-existing notice records, JSON bytes, signed HTML blocks and original hashes preserved.", "Corrections placed directly after the originals on the local page.", ""]
(ROOT / ".codex_logs/corrections_report.md").write_text("\n".join(report), encoding="utf-8")
print("Draft/render/preservation/adjacency checks PASS", flush=True)
with (ROOT / ".codex_logs/corrections_tests.log").open("w", encoding="utf-8") as log:
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/", "-k", "result_change or notice or correction"], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
print("Requested tests exit:", result.returncode, flush=True)
sys.exit(result.returncode)