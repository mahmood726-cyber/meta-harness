# B1 typed provenance conversion report

11 converted; 1 source-backed refusal; 0 blocked. All converted values are byte-identical JSON to the pre-edit served snapshots. Derived study effects and pooled statistics are unchanged. Only extraction/provenance/binding fields changed on the converted rows.

| Audit row | PMID | Outcome | Result | Numeric diff |
|---|---|---|---|---|
| 1 | 34711976 | Adverse events | EXTRACTOR: 44/162 vs 38/162 | none |
| 2 | 37025256 | Adverse events | EXTRACTOR: 120/126 vs 89/126 | none |
| 3 | 27295427 | Adverse events leading to discontinuation | EXTRACTOR: 444/4668 vs 339/4672 | none |
| 4 | 20712869 | Adverse events | EXTRACTOR: 136/394 vs 142/395 | none |
| 5 | 39529939 | Any adverse events | EXTRACTOR: 7/285 vs 3/279 | none |
| 6 | 41699149 | Any adverse events | EXTRACTOR: 64/125 vs 69/130 | none |
| 7 | 34541475 | Serious adverse events | REFUSED: ENDPOINT_UNBOUND: severe != serious | authorized removal |
| 8 | 36331190 | Diabetic ketoacidosis | EXTRACTOR: 6/3304 vs 1/3305 | none |
| 9 | 36331190 | Lower-limb amputation | EXTRACTOR: HR 1.43 (0.8-2.57) | none |
| 10 | 26378978 | Hospitalization for heart failure | EXTRACTOR: HR 0.65 (0.5-0.85) | none |
| 11 | 28605608 | Hospitalization for heart failure | EXTRACTOR: HR 0.67 (0.52-0.87) | none |
| 12 | 32966714 | Hospitalization for heart failure | EXTRACTOR: HR 0.7 (0.54-0.9) | none |

Row 7 separately: PMID 34541475 was the sole trial in the served serious-adverse-events pool. Its removal changes k=1 (RR 0.6556, CI 0.1882?2.284) to no estimable pool. The held source names severe adverse events, never serious adverse events. The served refusal is RETRIEVED_REFUSED_WITH_REASON with ENDPOINT_UNBOUND and held source evidence.

Row 10 licence: Europe PMC core metadata for companion PMID 26819227 reports license="cc by-nc", isOpenAccess="Y" (PMC4872285). This is CC_RESTRICTED and permitted by typed_may_read. The licence response hash and held-copy hash are recorded in registry/typed_source_licences.json; the response is b1_europepmc_26819227.json. No model calls were used.

## Verification

- 107 unique tests validated: 31 B1 tests, 41 existing extractor tests, 30 M2 tests, and 5 provenance tests. See b1_tests.txt for the original run and successful targeted reruns.
- Red plants: b1_red.txt has 13 failures before implementation; b1_wiring_red.txt has 12 pipeline failures before wiring.
- Initial full-suite run: 76 passed, 30 fixture errors (pytest temp directory outside the writable root), and 1 census failure while topic rebuilds were pending. M2 rerun with a fresh .codex_logs basetemp: 30 passed. Final provenance rerun: 5 passed. Final reader rerun: 19 passed. Final CKD header-context rerun: 4 passed.
- Seven requested topic rebuilds completed with --now 2026-09-11 and CAPTAIN_DATA_ONLY=1. The CKD topic was rebuilt again after preserving the bound effect header context. No HTML rendering, certification, git status/diff, or commits.
- All converted served rows replayed against the final extractor. Across every trial in all seven rebuilt topics, the only numeric/membership change is row 7 (b1_all_topic_numeric_diff.json).
- Final census: HAND_ENTERED=0 in served reviews and tracker. registry/provenance_hand_entered.json is empty; the three tracker rows now inherit EXTRACTOR from the converted primary pool.

## Per-row JSON diff

b1_row_diff.json records every changed JSON path and before/after value for each converted row, plus the separately changed refusal pool. The allowed changes are source/provenance fields, typed bindings and digests, endpoint-binding metadata, and evidence-span text. The comparison asserts byte-identical numeric fields and unchanged derived effects and pooled statistics. b1_before_<slug>.json files preserve the original served snapshots.

## Static versus dynamic disclosure

| Item | Static configuration | Derived from held bytes |
|---|---|---|
| Route identity | Topic, outcome, parent/companion PMID, table/row/group/period labels | PMID fields were checked against held JATS/records; source SHA-256 computed at read time |
| Arm binding | Topic vocabulary and source-defined aliases | Header arm labels, Ns, treatment-period columns, alias-definition spans |
| Values | No stored numerical answers | Counts, percentages/proportions, HR and CI; corroboration against Ns |
| AACT denominator | Report route uses linked trial NCT | Equal subjects_at_risk values read from AACT; both abstract percentages must agree |
| Refusal | Severe is not the declared serious endpoint | Severe table span and absence of serious-adverse wording in held source |
| Licence | typed_may_read policy | Held permissions or recorded Europe PMC metadata and copy digest |

Data-only rebuilds explicitly mark review.json as not rendered or certified. Existing HTML and release certificates were not renewed.
