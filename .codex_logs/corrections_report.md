# Correction drafts

Both corrections are OPEN. No signature was recorded.

| Item | Static or dynamic | Source |
| --- | --- | --- |
| Direction wording and null rule | Static | Existing direction_sentence |
| Dates, estimates, original hashes | Dynamic | Signed notice records |
| Correction hashes | Dynamic | Shared correction renderer |

## Original 2026-09-20T23:30:00Z

CORRECTION Correction to dpp4-mace-t2d / Hospitalization for heart failure / 2026-09-20T23:30:00Z; original rendered_sha256: eb1fe986638139d90275062fa796eecf5fa3d68aa497ae59a3c6757d178c5fa0 . The original sentence “The direction of the estimate is unchanged.” is incorrect. Corrected sentence: The direction of the estimate is changed. The recorded point estimate changed from 1.1296 to 1.0 on the HR scale (null 1.0). This corrects the direction wording only; the original signed notice is retained unchanged. By Codex on 2026-10-17T21:45:35Z. Reviewer countersignature: OPEN — this correction has not yet been seen and signed.

rendered_sha256: 120c696df5e4b0b8fad07464e157af60152959954dc83ebae234a9b970e40fa9

## Original 2026-10-06T22:31:33Z

CORRECTION Correction to dpp4-mace-t2d / Hospitalization for heart failure / 2026-10-06T22:31:33Z; original rendered_sha256: b92a3369acd3440265511c947b1c6f12b5ac69463eb78a2c66477b9ae3350282 . The original sentence “The direction of the estimate is unchanged.” is incorrect. Corrected sentence: The direction of the estimate is changed. The recorded point estimate changed from 1.0 to 1.1296 on the HR scale (null 1.0). This corrects the direction wording only; the original signed notice is retained unchanged. By Codex on 2026-10-17T21:45:35Z. Reviewer countersignature: OPEN — this correction has not yet been seen and signed.

rendered_sha256: b6fe303f0a0ce2e245ccca348ef84178aec8252075536521c30aebdd80b8c148

All pre-existing notice records, JSON bytes, signed HTML blocks and original hashes preserved.
Corrections placed directly after the originals on the local page.

## Verification

Plant first: 4 expected failures for the missing correction mechanism.
Requested selection initially: 73 passed, 11 temporary-directory permission errors.
Rerun with TMP/TEMP/PYTEST_DEBUG_TEMPROOT inside .codex_logs:

........................................................................ [ 85%]
............                                                             [100%]
============================== warnings summary ===============================
tests\test_record_licence.py:107
  F:\captain3-l111\tests\test_record_licence.py:107: SyntaxWarning: invalid escape sequence '\s'
    """'[^\s)]+' cut a Lancet-family DOI at its own '(' block: 10.1016/s2213-8587(25)00222-0 -> '...(25', so a CC BY text

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
84 passed, 10380 deselected, 1 warning in 248.81s (0:04:08)

Scoped git diff --check: PASS. No commits made.
