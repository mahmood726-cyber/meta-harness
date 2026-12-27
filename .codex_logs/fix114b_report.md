# fix114b audit

Root cause: an absent null-conclusion-change flag was rendered as unchanged point-estimate direction.

| Item | Static or dynamic | Source |
| --- | --- | --- |
| Direction thresholds and wording | Static rules | Ratio null 1; MD/SMD null 0 |
| Notice values, IDs, dates, hashes and audit lists | Dynamic | Stored notices, named review objects, shared renderer |

## Other false or unsupported direction sentences
- dpp4-mace-t2d | Hospitalization for heart failure | 2026-09-20T23:30:00Z | BATCH_SEEN_AND_SIGNED | 1.1296 -> 1.0: The direction of the estimate is changed.
- dpp4-mace-t2d | Hospitalization for heart failure | 2026-10-06T22:31:33Z | SEEN_AND_SIGNED | 1.0 -> 1.1296: The direction of the estimate is changed.

## Signed notices whose text would change under v2 (left untouched)
- omega3-cardiovascular-events | Major vascular events / MACE | 2026-10-11T08:14:51Z | SEEN_AND_SIGNED
- colchicine-recurrent-pericarditis | Recurrent pericarditis | 2026-10-09T17:27:52Z | SEEN_AND_SIGNED
- tocilizumab-covid19-mortality | 28-day all-cause mortality | 2026-10-09T17:27:52Z | SEEN_AND_SIGNED
- corticosteroids-covid19-mortality | 28-day all-cause mortality | 2026-10-09T13:06:28Z | SEEN_AND_SIGNED
- noac-vs-warfarin-af-stroke | Stroke or systemic embolism | 2026-10-09T09:59:40Z | SEEN_AND_SIGNED
- probiotics-aad-prevention | Antibiotic-associated diarrhoea | 2026-10-02T23:50:49Z | BATCH_SEEN_AND_SIGNED
- semaglutide-obesity-weight | Percent change in body weight | 2026-10-02T22:14:39Z | BATCH_SEEN_AND_SIGNED
- omega3-cardiovascular-events | Major vascular events / MACE | 2026-10-01T15:00:50Z | BATCH_SEEN_AND_SIGNED
- omega3-cardiovascular-events | Atrial fibrillation | 2026-10-01T22:58:05Z | SEEN_AND_SIGNED
- probiotics-aad-prevention | Antibiotic-associated diarrhoea | 2026-10-01T13:36:56Z | BATCH_SEEN_AND_SIGNED
- spironolactone-hfref-mortality | All-cause mortality | 2026-10-01T13:36:56Z | SEEN_AND_SIGNED
- colchicine-postop-af | Treatment discontinuation | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- colchicine-recurrent-pericarditis | Adverse events (gastrointestinal) | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- dpp4-mace-t2d | Hospitalization for heart failure | 2026-09-20T23:30:00Z | BATCH_SEEN_AND_SIGNED
- esketamine-trd-madrs | Observed-case Day-28 raw change-score MADRS MD | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- noac-vs-warfarin-af-stroke | Major bleeding | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- omega3-cardiovascular-events | Major vascular events / MACE | 2026-09-21T01:30:00Z | BATCH_SEEN_AND_SIGNED
- pcsk9-mace | Major adverse cardiovascular events | 2026-09-20T23:30:00Z | BATCH_SEEN_AND_SIGNED
- pcsk9-mace | Injection-site reactions | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- probiotics-aad-prevention | Antibiotic-associated diarrhoea | 2026-09-20T23:30:00Z | BATCH_SEEN_AND_SIGNED
- probiotics-aad-prevention | Any adverse events | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- probiotics-aad-prevention | Serious adverse events | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- tocilizumab-covid19-mortality | Serious adverse events | 2026-09-20T23:30:00Z | BATCH_SEEN_AND_SIGNED
- tranexamic-acid-pph | Thromboembolic events | 2026-09-20T23:30:00Z | SEEN_AND_SIGNED
- dapagliflozin-hfpef-hosp | Composite cardiovascular death or worsening heart failure | 2026-10-05T08:26:37Z | SEEN_AND_SIGNED
- dpp4-mace-t2d | 3-point major adverse cardiovascular events | 2026-10-05T08:26:37Z | BATCH_SEEN_AND_SIGNED
- empagliflozin-hfpef-hosp | Composite cardiovascular death or worsening heart failure | 2026-10-05T08:26:37Z | SEEN_AND_SIGNED
- probiotics-aad-prevention | Antibiotic-associated diarrhoea | 2026-10-05T08:26:37Z | BATCH_SEEN_AND_SIGNED
- tocilizumab-covid19-mortality | 28-day all-cause mortality | 2026-10-05T08:26:37Z | SEEN_AND_SIGNED
- dapagliflozin-hfpef-hosp | Composite cardiovascular death or worsening heart failure | 2026-10-05T17:01:45Z | SEEN_AND_SIGNED
- empagliflozin-hfpef-hosp | Composite cardiovascular death or worsening heart failure | 2026-10-05T17:01:45Z | SEEN_AND_SIGNED
- dpp4-mace-t2d | Hospitalization for heart failure | 2026-10-06T22:31:33Z | SEEN_AND_SIGNED
- esketamine-trd-madrs | Observed-case Day-28 raw change-score MADRS MD | 2026-10-07T22:47:42Z | SEEN_AND_SIGNED

## Regenerated OPEN notice

Result changedHospitalization for heart failure: the pooled result changed on 2026-10-16. Previously served: k = 2, 1.13 (interval not served). Now: k = 3, 0.97 (0.41 to 2.33). The direction of the estimate is changed. The conclusion about no difference cannot be compared: an interval was not served. The current interval includes the null. Entered the pool: PMID 28893244. Why: fix114: the cached abstract was abridged. Deterministic extraction from the retained, SHA-256-verified PubMed acquisition recovers the source-defined hHF result for PMID 28893244: HR 0.6 (0.35 to 1.05). The exact verbatim span is bound to registry/source_acquisitions/dpp4-mace-t2d/pubmed_efetch_2026-10-11/28893244.xml. The prior hHF synthesis was suppressed for unresolved reported harm and had no served pooled CI under K2_SINGLE_DF. Recovery resolves that extraction debt and produces the displayed three-study synthesis; its interval includes the null. No primary MACE or other harm result changes. No source value was hand-entered; scripts/recover_dpp4_hhf.py reproduces the extraction. Entering trials are new evidence, not a correction: the previously served number is not asserted wrong; it was computed without the held document(s) this topic now admits to pool construction. PMID 28893244 entered the pool contributing HR 0.6 (0.35 to 1.05) (source fulltext_verified). — Claude Opus 5.5 (captain lane) via Codex.Reviewer countersignature: OPEN — this notice has not yet been seen and signed.

rendered_sha256: fbe172c0993d260352f05044245beb607a624c191fb2bb9a19fc8b0f33f278e1

The recorded before CI is absent. Therefore this notice cannot truthfully say both intervals include the null. The synthetic plant with two null-including intervals verifies that separate unchanged-conclusion case.

Audited 34 notices; all signed records and rendered blocks preserved; only the target OPEN notice record changed.
