B1 round 3: captain-directed revert (no commit)

- Restored harness/extract.py byte-for-byte from 0d95190c29 with subprocess.check_output and write_bytes (avoids PowerShell encoding conversion). git diff --quiet 0d95190c29 -- harness/extract.py passed.
- Kept harness/verify.py: its only baseline change replays typed_held_source rows for verification.
- Kept harness/provenance_class.py: its changes recognize typed_held_source and replay matching legacy served tuples for provenance classification. Neither module supports the reverted shared count/multi-group/clause-keyword logic; neither was modified this turn.
- Added a route-local following-label sentence-count reader, used in production only by sentence_counts. The AACT route continues to use main's extract_arm_counts with its held denominator; sentence_hr uses main's sentence/effect helpers.
- Every extracted route must have a complete pinned served value; extraction must equal that value. for_outcome preserves TYPED_ROUTE_UNPINNED / TYPED_ROUTE_VALUE_MISMATCH as row refusal codes. Build plants cover an extra unpinned route, a removed pin, and an altered pin.
- Updated round-2 tests to use the local count helper and to freeze restored main behavior instead of claiming the reverted shared clause-keyword repair.
- Added P1-1 regression and exact-main byte test.
- Added seven strict known-limit xfails. IMPORTANT: their inputs are reconstructions from the captain's descriptions, not verified copies of the reviewer's complete inputs. The full round-3 review location was requested; no exact-input claim is made. This part remains pending reviewer input confirmation.

| Item | Static / dynamic disclosure |
|---|---|
| Route selectors | Static report and endpoint locators |
| Pinned served fixture | Existing static historical admission oracle, never extraction fallback |
| Counts / denominators / HRs / CIs | Dynamically re-read from held sources |
| Known-limit inputs | Synthetic reconstructions; not source data |

Verification: first full run 146 passed, 9 xfailed, 2 failed (525.51s). Both failures were test-input issues: the reconstructed dual-N ordering caused a safe ValueError rather than the intended wrong-denominator result, and the artificial unregistered route has no included build trial. Corrected those plants; final full rerun PASSED: 147 passed, 10 xfailed, zero failures, exit 0 (652.61s). The ten xfails are seven new strict B1 known-limit plants plus three existing regex-freeze known limits. Full red and green outputs are in b1_r3_tests.txt. Isolated known-limit suite: 7 strict xfails. Manifest: b1_r3_files.txt (LF, one path per line, no log paths).
No shared parser limitation was repaired; no commit, staging, push, or served-review rebuild was performed.
