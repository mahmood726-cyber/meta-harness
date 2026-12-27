"""Write the measured before/after report from the saved HEAD and rebuilt review."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
logs = ROOT / ".codex_logs"
old = json.loads((logs / "fix114_head_review.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / "docs/reviews/dpp4-mace-t2d/review.json").read_text(encoding="utf-8"))
keys = ("k", "estimate", "ci_low", "ci_high", "tau2", "i2", "pi_low", "pi_high",
        "harm_reporting_trials_n", "harm_extracted_trials_n", "harms_incomplete", "harms_synthesis_suppressed")
diff = []
for b, a in zip(old["outcomes"], new["outcomes"]):
    assert b["name"] == a["name"]
    diff.append({"outcome": a["name"], "before": {k: b["result"].get(k) for k in keys},
                 "after": {k: a["result"].get(k) for k in keys},
                 "entered": sorted(set(t["id"] for t in a["trials"]) - set(t["id"] for t in b["trials"])),
                 "left": sorted(set(t["id"] for t in b["trials"]) - set(t["id"] for t in a["trials"]))})
(logs / "fix114_pooled_harm_diff.json").write_text(json.dumps(diff, indent=2) + "\n", encoding="utf-8")
unchanged = [r["outcome"] for r in diff if r["before"] == r["after"] and not r["entered"] and not r["left"]]
hhf = diff[-1]
report = """fix114 report (no commit)

1. Regex inventory
Root: harness/extract.py:145,147,152 added three inline alias sites without plants.
Change: regex_layer/specs.py adds accept/refuse plants for all three sites, including mutation checks through the existing tests.
Red: existing test_owned_sites_without_plants_only_shrink fails (fix114_red.txt).
Green: focused inventory/alias plants/source-recovery tests: 23 passed (fix114_green.txt).
The inventory/debt list and all gates remain unchanged.

2. hHF reporting/extraction debt
Root: harness/source_coverage.py::coverage_for supplies the complete retained acquisition to absence classification,
while harness/pipeline.py:1448 extracts from the abridged cached abstract. The alias correctly exposes an hHF
effect in the retained acquisition, but the extractor's cached input lacks that sentence.
Change: scripts/recover_dpp4_hhf.py generates one extracted_effect entry in
cache/dpp4-mace-t2d/verified_effects.json. No clinical value or source span is hand-entered.
It validates PMID and source SHA-256, requires exactly one alias/keyword-scoped effect, checks agreement with
extract_trial, and preserves the exact verbatim sentence. Tests require canonical-loader validation and
BOUND/EXACT_TARGET classification against the held source. Existing refusals remain intact.
Source: registry/source_acquisitions/dpp4-mace-t2d/pubmed_efetch_2026-10-11/28893244.xml.
Second-pass identity/date checks: fix114_identifier_review.json (PMID, DOI, publication year and NCT agree).
Red: missing generated entry and HARMS_INCOMPLETE (fix114_red.txt).
Green: the initial completed rebuild passed the publication gate (fix114_gate.txt).
Final publication state is separately recorded after adding the required result-change notice.

3. Honest ratchet
Root: harness/absence.py::classify_reason now reads the retained complete acquisition and defined alias;
harness/limitations.py:1160 returns a stronger harms-incomplete limitation before the k2-CI limitation at line 1223.
Exactly three OUTCOME_NOT_IN_SOURCE hits disappear: one in PMID 28893244's included-study outcome summary,
two in its detailed hHF row (state and state_basis). They become EXTRACTION_NOT_PERFORMED /
KNOWN_REPORTED_NOT_YET_EXTRACTED, and are now resolved by the generated source-backed extraction.
The single NOT_ASSESSED loss is the hHF k2-ci-refused hazard-consumer row. It was replaced by
HARMS_INCOMPLETE; after recovery the three-study synthesis no longer has a k2 limitation.
Change: two exact-count marker acknowledgements, with requested by attribution and final replacements.
Counts are measured from HTML: declared_absent 83 -> 80; not_assessed 24 -> 23.
Red: unacknowledged marker losses in fix114_red.txt.
Green: unchanged marker, block (including historical floor), parity and result comparisons on the two named
affected pages pass: fix114_full_scoped_ratchet.json.

Result-change notice
The recovered trial changes a served result, so the unchanged ratchet requires docs/result_changes.json.
Its notice is generated from measured tuples and pool membership; no numbers were typed.
The existing publication gate requires a human countersignature on the exact notice. OPEN is retained
until the user reviews it; no signature is invented. Review: fix114_notice.html and fix114_notice.json.

Verification limitations
Full verify_all was not run (large-tree/scope constraint).
The optional complete regex test-file run timed out at 240 seconds; it is not claimed green.
The focused tests passed after moving pytest temporary files into .codex_logs to avoid the inaccessible default temp root.
The first rebuild failed on an incorrect input kind; corrected to extracted_effect and covered by loader validation.
Named-path diff --check passed for the edited source-data/acknowledgement files; initial larger scoped diff timed out.
Only dpp4-mace-t2d was rebuilt. The standard builder also updates its blind page, global index and blind map.
The launcher substitutes named-path execution metadata for the builder's whole-tree git status; it does not alter
analysis or any gate. Execution record explicitly records inspection_scope and whole_tree_inspected=false.

Static versus dynamic disclosure
| Static configuration | Dynamic evidence/output |
| --- | --- |
| Target topic and PMID; outcome selected from topic config | Source identity checked against retained XML |
| Existing keyword/alias matcher and effect extractor | Effect and CI extracted from exact retained span |
| Regex plant inputs (test fixtures only) | Inventory sites derived from source AST |
| Acknowledgement prose and requested attribution | Counts derived from base/final HTML |
| Result-notice explanation | Before/after tuples and entering trial derived from review.json |

"""
report += "Unchanged outcomes: " + "; ".join(unchanged) + ".\n\n"
report += "hHF before/after vs HEAD (all values read from review.json):\n" + json.dumps(hhf, indent=2) + "\n"
(logs / "fix114_report.txt").write_text(report, encoding="utf-8")
(logs / "fix114_regex_all.txt").write_text("INCOMPLETE: optional full regex test-file run exceeded its 240-second bound. Focused 23 tests passed.\n", encoding="utf-8")
print("Wrote fix114_report.txt and fix114_pooled_harm_diff.json")
