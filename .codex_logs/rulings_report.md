# 16 Oct rulings completion report

Implemented without commits or site builds/renders. Captain rendering remains the next external step. All data outputs were generated from held records and notices.

| Change | Red -> green test |
|---|---|
| R1-R6 item effects | `test_v15c_dispatch_item_decisions` |
| TRANSFORM-1 conversion and unchanged MADRS | `test_v15c_conversion_and_unchanged_madrs` |
| Licence-await and RECOVERY individual result | `test_v15c_licence_await_single_trials` |
| Licence-only scope | `test_v15c_licence_rule_does_not_touch_evidence_refusals` |
| Blast radius | `test_v15c_dispatch_blast_radius` |
| Per-item provenance and V6-01 record | `test_v15c_dispatch_provenance_and_v6_01_ack` |
| V6-01 served value equals acknowledgement | `test_served_mace_equals_the_signed_v6_01_after` |
| No false Mahmood attribution | `test_v15c_dispatch_enforcement_never_claims_mahmood_signed` |

Red evidence: `rulings_red.txt` (seven initial failures, then the attribution failure before its fix).

Verification:
- `.codex_logs/rulings_green_attempt2.txt`: 123 passed, 6448 deselected, 7 xfailed, 1 warning in 432.03s (0:07:12)
- `.codex_logs/rulings_green_final.txt`: 45 passed, 3 xfailed in 315.08s (0:05:15)

The full requested selection passed before the final attribution-label correction. The final focused run covers that correction plus decisions, enforcement, conversion, licence serving, ncsrc and V6-01. Counts overlap and must not be summed. Existing expected failures were retained; no V6-01 xfail was needed because its existing test had no publishing-signature requirement.

The first focused attempt also exposed an inaccessible external pytest temp directory; successful runs used basetemp under .codex_logs. The full selection emitted an existing invalid-escape SyntaxWarning in tests/test_record_licence.py.

## Licence-rule blast radius
- tocilizumab-covid19-mortality / 28-day all-cause mortality

Measured across every decision in the enforcement registry. Only explicit licence-class REFUSE decisions that are not evidence refusals trigger the rule. A guard stops generation if any other outcome is touched. Source review confirms all other decision rows and the key set are unchanged.

## Decisions SHA-256

- Before: `902d4b49b440a237b63fe5dc64cbe693621c778dac9cbadc5aceba9c2a460c83`
- After: `4c8a676715664113f5e6e7813ad3d7968d2d36498c75c6d5f047d3173b445914`

## Which checks consume which records

- scripts/v15c_decisions.py consumes the classified panel records and the six held rereads through scripts/v15c_dispatch_rulings.py. It regenerates the decisions, a separate provenance record, and individual R1-R6 / V6-01 entries in registry/v15c_signatures.json.
- registry/v15c_signatures.json is provenance, not a notice publishing countersignature. Each new item explicitly records Dispatch, DECIDED_BY_DISPATCH_ON_DELEGATION and the prescribed item-by-item basis. It references registry/v15c_dispatch_rulings_2026-10-16.json; the decisions reference that file too.
- harness/enforcement.decisions checks the original packet header and whole-file DECISIONS_SHA256. harness/enforcement.apply consumes the individual decisions and carries Dispatch provenance without claiming an original-packet signature.
- harness/gate.py passes result-change notices to harness/result_changes.signature_problem. That check reads reviewer_countersignature on the notice, not the provenance registries. All seven Dispatch items were tested as candidate countersignatures and rejected: state DECIDED_BY_DISPATCH_ON_DELEGATION is not a recognised act (OPEN / SEEN_AND_SIGNED / BATCH_SEEN_AND_SIGNED). _delegation_problem itself does not reject this state; signature_problem does.
- No signature/delegation rule or result-change notice was edited. No publishing signature was added. The V6-01 acknowledgement has reviewer_countersignature OPEN; its after-value is derived from the existing TECOS-removal notice and checked against the served review.

## Source and arithmetic verification

- R1-R6 source identities and SHA-256 values revalidated against held bytes. Licence statements copied verbatim.
- R4 selects the recorded primary MADRS table by its exact held title, joins measurements and denominators by group ID, and computes both-dose combination. Inputs, formula, reference, output and source are wired into the trial-input page block.
- Formula reference: [Cochrane Handbook 6.5.2.10, Table 6.5.a](https://training.cochrane.org/handbook/current/chapter-06#section-6-5-2-10).
- No live page was rendered or visually verified, per instruction. Page wiring and data contracts were checked without a site build.
- Detailed source checks: rulings_second_pass.json; publishing rejection checks: rulings_signature_checks.json.

## Static-versus-dynamic disclosure

| Field | Static or dynamic | Source |
|---|---|---|
| Item scope, state, basis | Static instruction | rulings_spec.md including amendment |
| R1-R3 tuples and bindings | Dynamic | recorded pretriage; held CT.gov source identity and SHA verified |
| R4 inputs | Dynamic | held records.json arm table selected by recorded title |
| R4 output | Dynamic | Handbook 6.5.2.10 computation; agrees with served tuple |
| Licence text | Dynamic, verbatim | pretriage and held report permissions |
| Counts and trial names | Dynamic | enforcement absent/admitted data; remaining trial title |
| V6-01 before/after | Dynamic | existing TECOS-removal notice |
| Decisions pin | Dynamic | SHA-256 of generated decisions |


