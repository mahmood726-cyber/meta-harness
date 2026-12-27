"""Run the unchanged ratchet comparisons on the two named affected pages only."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import honest_ratchet as hr

base = "85be8d4b11"
acks = json.loads((ROOT / "docs/ratchet_acknowledgements.json").read_text(encoding="utf-8"))
notices = json.loads((ROOT / "docs/result_changes.json").read_text(encoding="utf-8"))
errors = []
for page in ("docs/reviews/dpp4-mace-t2d/index.html", "docs/index.html"):
    raw, err = hr._show(ROOT, base, page)
    assert not err, err
    new = (ROOT / page).read_text(encoding="utf-8")
    errors.extend(hr.compare(raw, new, acks, page))
    for ref in hr._block_base_refs(ROOT, base):
        if ref != base and page == "docs/index.html":
            continue
        raw, err = hr._show(ROOT, ref, page)
        assert not err, err
        errors.extend(hr.compare_blocks(hr.blocks(raw), hr.blocks(new), acks, page))
raw, err = hr._show(ROOT, base, "docs/reviews/dpp4-mace-t2d/review.json")
assert not err, err
old = json.loads(raw)
new = json.loads((ROOT / "docs/reviews/dpp4-mace-t2d/review.json").read_text(encoding="utf-8"))
errors.extend(hr.compare_parity(old, new, acks, "dpp4-mace-t2d"))
errors.extend(hr.compare_results(old, new, notices, "dpp4-mace-t2d"))
result = dict(base=base, pages=["docs/reviews/dpp4-mace-t2d/index.html", "docs/index.html"],
              block_floor_refs=hr._block_base_refs(ROOT, base), errors=errors)
(ROOT / ".codex_logs/fix114_full_scoped_ratchet.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(bool(errors))
