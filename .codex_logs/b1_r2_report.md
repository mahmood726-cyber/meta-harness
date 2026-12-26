B1 review round 2 ? completed locally, no commit

Branch: m1/b1-typed-readers-2026-10-15. HEAD remains 74c631f3d5f6f7b655d97a50b222de57949486bd.

- R1: restored harness/target_endpoint.py byte-for-byte from 0d95190c29. The docs mirror is untouched. Typed admission now lives in harness/pipeline.py and reuses the hand binder's scale, CI-level, comparator-direction and analysis-set checks in addition to source replay.
- R2: expanded header rowspans and colspans; required count typing from column headers or explicit table-wide declarations; rejected KM/estimate/percentage-only/SE/mean/median headers; matched multiple denominators to the outcome analysis set, refusing unknown sets; constrained HR/RR/OR columns to the selected period; replaced the CI separator with ASCII source containing Unicode escapes.
- R3: following local arm labels determine count ownership. Exactly two distinct labelled arms from the requested outcome clause can be selected from a sentence containing additional count groups. Other outcomes cannot reuse that pair.
- R4: HR ownership respects the nearest clause boundary and rejects composite endpoint clauses. The real HHF extractions remain 0.65, 0.67 and 0.70, matching the pinned source-derived expectations.
- R5: OSError/ValueError and changed source bytes produce per-row typed refusals. The missing-source integration plant proves the topic still builds, another trial remains available, the original error is retained, and the refusal flag survives topic assembly.
- R6: every typed source has a licence record with held evidence and digests. Abstracts pass typed_may_read. AACT uses a recorded public-registry source rule with held AACT webpage evidence. PMID 26819227's raw Europe PMC response is held at registry/typed_source_licences/26819227.europepmc.json; the ledger records its SHA-256. Source and evidence digests, Europe PMC identities, and embedded JATS PMIDs passed the second-pass audit.
- R7: B1 expected values now come exclusively from tests/fixtures/b1_served_values_0d95190c29.json, captured from named historical review blobs. The fixture records each original blob's SHA-256; a regression verifies its values against those pinned blobs.
- Related provenance repair: the census can independently replay typed sources to classify matching legacy served numerical values. This classification does not admit rows to a pool or adjudicate legacy analysis annotations; pipeline admission applies the identity checks separately.

Verification:

- Initial requested suite: 22 failed, 113 passed, 2 xfailed.
- Corrected rowspan plant against the original branch reader: 1 failed before repair.
- Supplemental red plants cover outcome-clause leakage, provenance replay, generic captions, unknown analysis sets, and topic-level refusal preservation. Their logs include the corrected test-input/output-key probes.
- Focused B1 suite before the final integration addition: 54 passed.
- Final requested suite: 141 passed, 3 xfailed, zero failures (381.68 seconds). The three xfails are existing strict, explicitly documented regex-freeze limitation tests.
- Final command: python -m pytest -q tests/test_b1_r2.py tests/test_extract_b1_typed.py tests/test_extract_class.py tests/test_extract_values.py tests/test_regex_freeze.py tests/test_m2_battery.py tests/test_provenance_census.py --basetemp ./.codex_logs/pt

The complete full-suite red and green output is in .codex_logs/b1_r2_tests.txt. Supplemental red logs, focused results, and source-integrity checks are listed in .codex_logs/b1_r2_files.txt. That manifest is UTF-8 without BOM, one path per line, LF endings.

| Input or result | Static versus dynamic |
|---|---|
| Route selectors and endpoint aliases | Static source locators; no numerical research answers |
| Pinned expected-value fixture | Static historical oracle from 0d95190c29, with original source hashes |
| Counts, denominators, percentages, HRs and CIs | Dynamically extracted from held source bytes |
| Licence ledger | Static captured evidence references and digests, dynamically validated on reads |
| Synthetic XML/prose plants | Explicit adversarial test inputs; never presented as research output |

No git status/diff, repository-wide scan, staging, commit, push or deployment was performed. No served review files were regenerated.
