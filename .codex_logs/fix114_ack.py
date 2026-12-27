"""Write exact-count acknowledgements from the reviewed HTML pairs, never guessed counts."""
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.honest_ratchet import compare, inventory

page = "docs/reviews/dpp4-mace-t2d/index.html"
base = (ROOT / ".codex_logs/fix114_base.html").read_text(encoding="utf-8")
head = (ROOT / ".codex_logs/fix114_head.html").read_text(encoding="utf-8")
path = ROOT / "docs/ratchet_acknowledgements.json"
acks = json.loads(path.read_text(encoding="utf-8"))
before, after = inventory(base), inventory(head)
reasons = {
    "declared_absent": (
        "All lost markers concern PMID 28893244, Hospitalization for heart failure: one OUTCOME_NOT_IN_SOURCE "
        "in the included-study outcome summary and two in its detailed absent-trial row (state and state_basis). "
        "The retained acquisition and source-defined hHF alias expose a reported HR, so these become "
        "EXTRACTION_NOT_PERFORMED / KNOWN_REPORTED_NOT_YET_EXTRACTED with the effect span and acquisition path. "
        "No trial disappears; this records reporting and extraction debt instead of false absence.",
        "Included-study summary and hHF trial row: EXTRACTION_NOT_PERFORMED; harm ledger: "
        "KNOWN_REPORTED_NOT_YET_EXTRACTED and HARMS_INCOMPLETE."),
    "not_assessed": (
        "The lost marker is the hazard-consumer row "
        "topic:dpp4-mace-t2d:harms:3:hospitalization-for-heart-failure:k2-ci-refused "
        "(GRADE_CERTAINTY / NOT_ASSESSED). limitations._add_outcome_limitations returns after adding "
        "the stronger HARMS_INCOMPLETE / BLOCKS_CLAIM limitation when PMID 28893244 becomes known-reported. "
        "The hHF section suppresses synthesis and names the unresolved trial; no uncertainty is presented as safety.",
        "topic:dpp4-mace-t2d:harms:3:hospitalization-for-heart-failure:harms-incomplete; "
        "HARMS EXTRACTION INCOMPLETE with the per-trial reporting ledger."),
}
for kind, (reason, replacement) in reasons.items():
    assert before[kind] > after[kind]
    entry = dict(page=page, kind=kind, base_count=before[kind], new_count=after[kind], reason=reason,
                 when_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 by="Claude Opus 5.5 (captain lane) via Codex", replaced_by=replacement)
    rows = acks["marker_acknowledgements"]
    if not any(all(e.get(k) == entry[k] for k in ("page", "kind", "base_count", "new_count")) for e in rows):
        rows.append(entry)
assert not compare(base, head, acks, page)
path.write_text(json.dumps(acks, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("Original base-to-HEAD marker losses acknowledged:", {k: (before[k], after[k]) for k in reasons})
