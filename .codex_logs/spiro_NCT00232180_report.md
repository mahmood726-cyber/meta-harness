# NCT00232180: read-only evidence and pipeline review

Review date: 2026-10-17. Working branch: `v15c/enforce-2026-10-13`, HEAD `ba3da37c8e268ef6a05497391f4ca691d4e57d27`. Comparison: local `origin/main` at `85be8d4b11580f7caff7f75174cc4afc80df1b81`, read with `git show origin/main:<path>`; no fetch, checkout, regeneration, or commit was performed. This report is the only intended write.

## Finding in brief

NCT00232180 is **EMPHASIS-HF, eplerenone versus placebo**, linked explicitly to PMID **21073363**, DOI **10.1056/NEJMoa1009492**. Its randomized double-blind HFrEF phase is eligible under the actual amended topic protocol. It is not a spironolactone trial, but the protocol explicitly includes eplerenone. The later open-label extension is not an eligible randomized placebo contrast.

The branch serves the primary publication's all-cause-mortality **HR 0.76 (95% CI 0.62–0.93)** and includes it in the mortality analysis. That tuple is correct against the held abstract, the held registry analysis rounded to two decimals, and the G1 comparator's figure. The main defects are inconsistent phase/eligibility handling, a branch regression in endpoint/timepoint metadata, faulty second-source selection, and contradictory or unsynchronized audit artifacts. There is **no mortality declared-absent/refusal row for this publication** in either served review examined.

Notation below: `R` = `docs/reviews/spironolactone-hfref-mortality/review.json`; `C` = `cache/spironolactone-hfref-mortality/records.json`; `G` = `outputs/k_gap/g1/spironolactone-hfref-mortality.json`. JSON paths are selectors, with zero-based array indexes where stated. These paths are evidence locations, not inferred field names. Historical snapshots are distinguished from the served record set.

## Source identity, phases, and eligibility

**Primary publication.** `C:31–45`, `records[id="21073363"]`, names the paper *Eplerenone in patients with systolic heart failure and mild symptoms*, year `2011`, the DOI above, and `nct: "NCT00232180"`. Its held abstract says:

> In this randomized, double-blind trial, we randomly assigned 2737 patients with New York Heart Association class II heart failure and an ejection fraction of no more than 35% to receive eplerenone (up to 50 mg daily) or placebo, in addition to recommended therapy.

It separately states:

> The trial was stopped prematurely, according to prespecified rules, after a median follow-up period of 21 months.

> A total of 12.5% of patients receiving eplerenone and 15.5% of those receiving placebo died (hazard ratio, 0.76; 95% CI, 0.62 to 0.93; P=0.008)

The same abstract distinguishes cardiovascular mortality, **0.76 (0.61–0.94)**, and the primary CV-death/HF-hospitalization composite, **0.63 (0.54–0.74)**. Those are not the target mortality tuple.

**Registry identity and extension.** Direct reads of the specified AACT snapshot produced:

* `F:/AACT-storage/AACT/2026-08-30/studies.txt:547039`, NCT00232180: acronym `EMPHASIS-HF`; title `A Comparison Of Outcomes In Patients In New York Heart Association (NYHA) Class II Heart Failure When Treated With Eplerenone Or Placebo In Addition To Standard Heart Failure Medicines`; status `COMPLETED`. The held family lifecycle separately exposes registration `2005-10-04`, start `2006-03-31`, results posting `2011-06-27`, completion `2012-01-31` (`R.trial_families[family_id="NCT00232180"].lifecycle`). These are registration-level dates, not the publication's randomized analysis cut-off.
* `designs.txt:573841`: `227965993|NCT00232180|NON_RANDOMIZED|SINGLE_GROUP||TREATMENT||NONE||||||`.
* `design_groups.txt:544514`: `434556825|NCT00232180|ACTIVE_COMPARATOR|Eplerenone arm|Eplerenone administered on top of background standard heart failure therapy`.
* `interventions.txt:353194`: `389543685|NCT00232180|DRUG|Eplerenone|Eplerenone administered on top of background standard heart failure therapy`.
* `eligibilities.txt:470322`, row `229531441`, minimum age `55 Years`, includes: `Should have participated in the double-blind phase of the EMPHASIS-HF trial`.
* Crucially, `brief_summaries.txt:213319`, row `229529959`, says: `the ESC recommended that all the patients in the trial should be transferred to open-label eplerenone. The Open Label Extension eplerenone arm will last for 12 months.` It also says: `On May 26, 2010, further enrollment into EMPHASIS-HF was stopped.`

Thus the held source itself explains the coexistence of a randomized double-blind comparison and later single-arm open-label treatment. It does not establish that the AACT export is erroneous. The family cache retains extension-entry criteria but its expanded payload has no `brief_summaries` raw table: `family_registry.payload.json.gz`, expanded `data.records.NCT00232180.raw`. This is a source-coverage limitation relevant to the misinterpretation.

**Actual protocol.** `protocols/spironolactone-hfref-mortality.md:8–35` specifies adult HFrEF, `spironolactone or eplerenone`, placebo, randomized and double-blind. It explicitly says: `Eligibility is NOT on the outcome axis.` Lines 61–68 document the retrospective **2026-09-16** MRA-class scope amendment while retaining the slug. `topics/spironolactone-hfref-mortality.json` likewise includes eplerenone, names PMID 21073363 as a positive control, and declares RR/HR mortality inputs.

| Axis | Evidence-based determination |
|---|---|
| Population | HFrEF/systolic HF, NYHA II, EF ≤35% in the primary abstract; registry entry age 55 years and older. |
| Intervention/comparator | Eplerenone versus placebo on recommended therapy in the randomized phase. Eligible under the amended MRA protocol; not eligible under a hypothetical spironolactone-only protocol. |
| Design | Randomized, double-blind publication phase is eligible. The open-label single-group extension is not. |
| Outcome | All-cause death explicitly reported with HR and CI; extraction is possible even though mortality is not the trial's primary composite endpoint. |
| Timepoint | Published HR is the early cut-off analysis; the registry additionally holds complete-double-blind-phase counts. Selection against the protocol's longest-follow-up wording needs explicit adjudication (finding 6). |

## End-to-end treatment actually recorded

**Retrieval and screening.** `R.search` identifies `C` as the active cache and calls this `KNOWN_ITEM_RETRIEVAL`, not a systematic search. `R.screening.records[id="21073363"]` (`R:264–280`) records `decision: "include"`, `rule_id: "INCLUDE"`, and:

> eligible double-blind/placebo-controlled RCT: intervention eplerenone, comparator placebo, population heart failure — P/I/C/design met.

Its family is `NCT00232180`, publication role `primary`, completeness `eligible+completed+results_available`, and retrieval tag `legacy_unrecorded#1`. The dual-screen ledger records screener 1 `include`, screener 2 `exclude`, with `Adjudicator: screener 1.` This is a rule precedence decision, not independent clinical adjudication.

There is **no standalone NCT00232180 row in the current served screening ledger or active `C.ctgov` array**. The publication is linked to registry evidence through the family/results layers. A historical retrieved registry record does exist in `cache/spironolactone-hfref-mortality/snapshots/2026-09-15r3-search_v2/records.json`, `records[id="NCT00232180"]`, with `allocation: "NON_RANDOMIZED"`, `masking: "NONE"`, `interventions: ["Eplerenone"]`, and `found_by: ["ctgov_condition_intervention#1"]`. That historical record must not be represented as the current served screening decision. `harness/screen.py:276–285` accepts the publication's RCT indexing, whereas a registry record with explicit NON_RANDOMIZED fails its RCT predicate.

**Family identity.** `R.trial_families[family_id="NCT00232180"]` starts at `R:6031`. The compact `cache/.../families.json` also links report 21073363 as `PRIMARY`; `family_registry.json.report_links["21073363"]` carries AACT study-reference row `430479530`, type `DERIVED`, NCT00232180. These independently agree with the NCT printed in the abstract. The family has one registry arm (`NCT00232180:434556825`, `Eplerenone arm`), no `randomised_contrasts`, and structural eligibility `INELIGIBLE` from design row `227965993`.

**Mortality extraction and pool.** `R.outcomes[0].trials[id="PMID 21073363"]` serves HR 0.76, lower 0.62, upper 0.93; `provenance: "abstract"`, `derivation: "reported"`, `selection_rule: "KEEP_REPORTED_EFFECT"`, `selected_estimator: "published_effect_ci"`. On this branch it has `endpoint_admissibility: "SIGNED_BINDING"`, `endpoint_binding: "signed_panel_binding"`, and the exact death sentence as `endpoint_result_span`. The recorded readers are `mc-c28c6ba92ecd3a1b2fac948f80ffa507`, `mc-3e13e7e5185b317de20d5a9e751b22c6`, and adjudicator `mc-350c61fc903e2a3fea3213266859b774`. These are existing artifact assertions, not new model calls or signatures from this review.

`R.outcomes[0].membership.pooled` contains `PMID 10471456` and `PMID 21073363`; `pooled_family_ids` contains NCT00232180. The family mortality state is `POOLED`, `analysis_input: true`, `poolable_value: true`, with `in_primary_pool.state: "YES"`. The branch's two-row summary is 0.7218, labeled `pooled first-event ratio (1 HR + 1 RR)`. Its pooled HKSJ confidence interval is refused with `K2_SINGLE_DF` and `NO_POOLED_CLAIM_K2`; that pooled-interval refusal does **not** mean EMPHASIS-HF's individual HR was refused. RALES remains an unresolved synthetic family candidate, so a registered-family count of one is not itself evidence of losing a second trial row.

**Harms.** `R.outcomes[name="Hyperkalemia"].declared_absent_trials[id="PMID 21073363"]` and `cache/.../verified_effects.json["21073363"]` record `REFUSED_ON_EVIDENCE` and:

> The source gives potassium-threshold percentages only; AACT separates serious and nonserious investigator-coded hyperkalemia and hospitalization, which do not reconstruct the unique patients exceeding that laboratory threshold.

The held abstract actually reports `11.8%` versus `7.2%` for potassium exceeding `5.5 mmol per liter`; no HR/CI or exact matching arm counts are served for this harm. `harm_absence_state` is `RETRIEVED_REFUSED_WITH_REASON`. This is not proof the harm was unreported.

For gynecomastia/breast pain the declared-absent row is `machine_absent`, `OUTCOME_NOT_IN_SOURCE`, `RETRIEVED_OUTCOME_NOT_REPORTED`, with reason `no percentage-corroborated arm counts or effect+CI for this outcome found in the abstract`. The family layer instead remains `UNKNOWN`/`NO_VERIFIED_OUTCOME_SPAN`. No quantitative harm effect for this trial is pooled.

## Anomalies, evidence, and proposed repairs (not applied)

### 1. Registration-level extension design is applied to the randomized family; the same family is then pooled

`R.trial_families[family_id="NCT00232180"].eligibility` says `"state": "INELIGIBLE"`, citing `NON_RANDOMIZED / SINGLE_GROUP / NONE`; its mortality poolability says `"state": "POOLED"`. `R.family_count_chain.contributing_without_structural_eligibility` explicitly contains `"NCT00232180"` (`R:112260`). `harness/trial_family.py:443–444` returns INELIGIBLE immediately for any non-RANDOMIZED allocation, before phase reconciliation. Its own docstring at lines 433–435 acknowledges: `It is additive; legacy membership is retained and discrepancies are exposed.` Lines 663–671 derive pooling from review rows, independently of structural eligibility.

The mortality row's `design.design_action` (`R:3578–3583`) also says `DESIGN_UNPROVEN`, `validity_critical: false`, and `pooled through the parallel path on an assumption the harness could not verify`. Both main and the branch retain this contradiction. The explicit disclosure is useful, but is not a reconciled eligibility decision.

**Proposed repair:** model the randomized and open-label phases under one registration, bind PMID 21073363 and its outcome to the randomized contrast, and keep extension arms/dates separate. Apply one phase-aware eligibility decision to screening, design, family membership, and G1. Until reconciled, expose a phase conflict rather than presenting both unequivocal family ineligibility and eligible pooling. Do not globally overwrite AACT allocation to RANDOMIZED.

### 2. The “AACT registry data error” explanation is unsupported by the held phase evidence

`R.rob_spancheck.defect_found_and_fixed` (`R:5507`) says:

> EMPHASIS-HF (PMID 21073363, NCT00232180) D1 rated on AACT allocation=NON_RANDOMIZED, contradicted by the abstract ("randomized, double-blind ... randomly assigned 2737 patients") -- an AACT registry data error; D1/D2 corrected to low with an abstract-based basis.

The direct AACT brief summary and eligibility text quoted above explain a later open-label extension. The cache's design values match the original AACT row; this is not a demonstrated export corruption. Nor does the short phrase “randomized, double-blind” alone demonstrate every requirement for low risk in the randomization and deviations domains.

**Proposed repair:** replace the categorical “data error” claim with a documented phase reconciliation, ingest the relevant brief-summary evidence, and reassess domain judgments using phase-specific methods evidence. Preserve any unresolved allocation-concealment/deviation information rather than infer it from RCT terminology.

### 3. Branch endpoint metadata regresses to the wrong outcome, despite a correct signed result binding

`R.outcomes[0].trials[id="PMID 21073363"].endpoint_definition` (`R:3620`) is:

> primary outcome was a composite of death from cardiovascular causes or hospitalization for heart failure

The same composite text enters `compat_dimensions.endpoint_definition` and `outcomes[0].compat_underlying`, yielding endpoint heterogeneity against RALES. But `endpoint_result_span` binds **all-cause deaths**, not that composite. `git show origin/main:docs/reviews/spironolactone-hfref-mortality/review.json` instead has `endpoint_definition: "All-cause mortality"`; main identifies that compatibility label's provenance as `outcome.name`, `trial_reported: false`. Main's binding is `UNBOUND_LEGACY`, so the branch improves numeric binding while regressing metadata.

**Proposed repair:** derive compatibility endpoint metadata from the selected and adjudicated effect's target definition, not the first trial-primary-outcome sentence. Assert consistency between result span, canonical endpoint, and compatibility diagnostics. Do not treat the unselected primary composite as a constituent of the mortality pool.

### 4. Second-source selection misses an exact held registry HR and combines different timepoint denominators

`R.outcomes[0].trials[id="PMID 21073363"].cross_source` (`R:3508` onward) quotes:

> COUNT_OF_PARTICIPANTS 270/1367 (Eplerenone: Double-blind) vs 376/1376 (Placebo: Double-blind Ph)

It gives `ctgov_rr: 0.723`, `registry_selected_timepoint: "Up to 50 months (cut-off) (n= 1364, 1373)"`, and `SECOND_SOURCE_DIFFERENT_ENDPOINT`. The selected registry title is mortality **or HF hospitalization**, not mortality alone. Its cut-off numerator pair 270/376 belongs to the 1364/1373 class, whereas 1367/1376 are the complete-double-blind-phase denominators (`C.ctgov_results.NCT00232180[2].classes`, `.denoms`). Thus even this non-corrobating RR is assembled across timepoint populations. The near-equal ratios do not make the pairing valid.

More importantly, the next held record, `C.ctgov_results.NCT00232180[3]`, is `Number of Participants With First Occurrence of All-Cause Mortality (Adjudicated)`, description `Death due to any cause.` Its `analyses[0]` explicitly supplies HR `0.761`, CI `0.622`–`0.932`, 95%, two-sided, Cox proportional hazards, with the statement:

> The statistical analysis was only performed on the adjudicated endpoint data up to cut-off.

The registry also names adjustment covariates, while the served design object still says `adjustment_status: "UNRESOLVED"`. The exact-outcome registry row is retained in the family cache too: outcomes row `258813602`, SHA-256 `aba9c2e2a5f8f6661cb85649c1d38c8adb9b2a12bb142b5529563abecc24320d`.

**Proposed repair:** match endpoint, phase, analysis time, population, measure, and group IDs before selecting a corroborator; prefer the matching reported HR/CI. Preserve timepoint-specific denominators and refuse count reconstruction when they cannot be joined. Populate adjustment provenance only after the report/registry analysis identity is established. The existing different-endpoint warning correctly prevents a false corroboration claim, but does not complete the search for the valid match. This cross-source defect is also present on main.

### 5. An unselected alternative carries the cardiovascular-death interval under a mortality extraction

The mortality row's `alternatives[0]` contains `effect: 0.76`, `ci_low: 0.61`, `ci_high: 0.94`, `not_selected_reason: "source_hierarchy_lower_precedence"`; its displayed source span begins with the all-cause-death sentence. In `C.records[id="21073363"].abstract`, **0.61–0.94** belongs to the subsequent cardiovascular-death clause. The served chosen interval **0.62–0.93** is correct; the unselected alternative is not another lower-precedence estimate of the same endpoint. This alternative is identical on main.

**Proposed repair:** bind each candidate's complete tuple to its own clause and endpoint before precedence ranking; classify the CV-death tuple as a different outcome, not an eligible same-target alternative. Retain both for an audit with truthful endpoint labels.

### 6. Follow-up provenance regresses, and the longest-randomized-follow-up rule is not reconciled with the chosen cut-off HR

Protocol line 17 says `trial end / longest randomised follow-up reported for all-cause mortality`. Main's trial row says `follow_up_window: "21 months"` with a trial-level quote; this branch replaces it with `trial end / longest randomised follow-up`, sourced to the protocol/outcome rather than a trial observation. The held abstract gives a **median** 21 months. That is not the same quantity as the registry's maximum observation window.

`C.ctgov_results.NCT00232180[3].classes` supplies:

* `Up to 50 months (cut-off) (n= 1364, 1373)` with deaths **171/213**;
* `Up to 59.5 months (complete DB) (n= 1367, 1376)` with deaths **205/253**.

The registry time frame dates the cut-off to **25 May 2010** and complete double-blind phase to **18 March 2011**. Its published HR analysis explicitly stops at cut-off. The registration's completion **2012-01-31** should not be presented as the randomized result timepoint. Topic selection also says “prefer published HR,” creating a choice between a reported cut-off HR and later count-based data that is not resolved by a generic longest-follow-up label.

**Proposed repair:** distinguish median follow-up, maximum time window, analysis cut-off, randomized-phase end, and registration completion. Preserve the HR with its actual cut-off and source. Explicitly adjudicate the protocol's longest-follow-up versus published-HR preference; do not silently replace an HR with an RR or combine the later counts with the earlier analysis. This is a selection-policy ambiguity plus a branch metadata regression, not evidence that the HR itself is wrong.

### 7. Harm state layers disagree about what “extractable” and “not reported” mean

For hyperkalemia, the served harm row refuses the laboratory-threshold quantity for the sound endpoint-specific reason quoted above. Yet `R.trial_families[family_id="NCT00232180"].poolability[outcome="Hyperkalemia"]` says `EXTRACTABLE`, supported by `Number of Participants With First Occurrence of Hospitalization Due to Hyperkalemia (Adjudicated)`, AACT outcome `258813614`, a sampled value **4** (measurement `1930387636`) and HR **1.154** (analysis `129066444`). Hospitalization due to hyperkalemia does not establish extractability of the potassium >5.5 threshold endpoint. The family object does qualify its statement as `Typed registry outcome values; not automatically a poolable contrast or target effect measure.` That qualification prevents treating it as an admitted harm estimate, but the target-named YES/EXTRACTABLE states remain misleading.

The same harm row's `reason_code_audit` says `REASON_WRONG_KIND` / `value absent from held source, but the code names a value-present/refusal cause`, while its `harm_source_reported` is true and the typed refusal explicitly discusses available percentages and incompatible registry endpoints.

For gynecomastia, `reason_code_audit` says `value absent from every held source inspected; code is consistent`, and the harm state is `RETRIEVED_OUTCOME_NOT_REPORTED`, but the actual reason only establishes absence from the abstract; the family remains UNKNOWN. This review does not claim a missing gynecomastia effect exists. The anomaly is overbroad absence certification relative to the documented search/unknown state.

**Proposed repair:** separate “some related registry numbers exist” from target-exact extractability; use typed endpoint/timepoint/measure matches in family and harm audits. Distinguish numerical reporting from poolable-effect availability, and scope negative claims to sources actually inspected. Keep the current quantitative harm refusal until a matching value is supported. These contradictions also appear in the main artifacts examined.

### 8. G1 agrees on this trial's number, but eligibility and aggregate currency are not aligned with the served review

`G.trials[label="EMPHASIS-HF2011"]` says `route: "PRIMARY"`, `in_our_pool: true`, `our_refusal: null`, `agreement_with_comparator_row: "AGREE"`, `coverage: "INDEPENDENT"`. Both `our_value` and `comparator_row` are HR **0.76 (0.62–0.93)**. But G1's `screen_eligibility` says `"state": "ELIGIBLE", "basis": "POOLED"`, while the served structural family says INELIGIBLE. Pooled status is not independent eligibility evidence.

The full topic G1 file is identical between branch and main. It records `ours: {"k": 3, "estimate": 0.8759, "ci_low": 0.2918, "ci_high": 2.629, "scale": "HR"}`, `ours_not_in_comparator: ["PMID 28824029"]`, and `served_pool_lags: []`. The branch's actual served analysis has **two** rows, estimate **0.7218**, and PMID 28824029 in `membership.declared_absent`. G1 declares its build basis as `k_gap_counterfactual.build_with_held_sources`; therefore this is specifically a **counterfactual/served-artifact mismatch**, not proof that its counterfactual calculation is arithmetically wrong.

G1's `same_trials` also says `method_basis: "comparator positive control not reproduced: PM default"`, although `g1r_reproduction` says `REPRODUCED`, methods `["FE"]`. With one comparable trial, this does not alter EMPHASIS-HF's tuple, but the provenance statements disagree.

**Proposed repair:** carry a source-bound phase eligibility decision into G1 instead of inferring it from pooled membership. Pin each G1 comparison to its actual input digest and explicitly distinguish counterfactual and served results; compute/refresh lag indicators. Propagate the accepted comparator model consistently. Do not interpret the existing `G1_MATCHED` label as validation of every current served artifact.

### 9. The served comparator summary still claims unavailable trial membership despite a held, accepted G1 reading

`R.comparator.overlap` says `shared_k: "not exactly verifiable (comparator trial table not machine-exposed)"` and `method: "publication-date + design identity (comparator trial list not extracted from source)"`. `R.comparator_panel[0]` (`R:113411` onward) has `trial_set: []`, `k: null`, `effect: null`, and `scope_note: "Registered comparator identity; unextracted quantities and trial membership remain unknown."`

The named G1 forest artifact has an accepted per-trial reading for this exact topic and endpoint, including EMPHASIS-HF, and a reproduced comparator pool. The held comparator Table 1 text also labels EMPHASIS-HF `HFpEF, LVEF < 35%` (`cache/.../comparator_fulltext.txt`, Table 1 context mirrored in `R.comparator.truth.completeness.present`). This is a contradiction in the comparator's own population label; it should not override the primary HFrEF evidence or Figure 4's HFrEF panel.

**Proposed repair:** reconcile the served comparator panel with the accepted source artifact, retaining the comparator's actual scope and source errors. Report endpoint-specific membership rather than mixing nine overall RCTs, six drug-resolved comparator units, and three Figure 4D trials as though they were one denominator.

## G1 comparator: direct check and limitations

The comparator is Zhang et al. (2025), PMID **40959489**, DOI **10.3389/fcvm.2025.1667236**. `registry/model_proposals/g1_forest_reader.json.results["spironolactone-hfref-mortality"]` records Figure **F4**, panel **D**, outcome **All-cause mortality**, measure HR, model label `IV, Fixed, 95% CI`, state `ACCEPTED`. Its EMPHASIS-HF2011 row is **0.76 [0.62, 0.93]**. The named held image `cache/comparators/40959489/2026-09-29_kgap_fcvm-12-1667236-g004.jpg` was directly viewed in this review: panel D confirms that row, while panel B shows the distinct CV-death interval **0.76 [0.61, 0.94]**. No fresh model reading was requested.

The image's recorded SHA-256 is `cfaff093e757dda3dcd2ccbcd3ff348a2ab2270efd7f0a4f7537a4ce9b19f6ff`. The recorded dual readers are `mc-6b5ca53e14d834b0d87bb6f98a2d4a85` and `mc-85b289cc8d4b0d0c13da497df7cd51d5`. This figure artifact's topic result is identical on main.

Figure 4D includes RALES2000, EPHESUS 2003, and EMPHASIS-HF2011, with comparator pool **0.78 [0.72, 0.85]**. EPHESUS is outside this topic's post-MI exclusion rule; G1 names that scope difference. RALES is reported as RR in our primary source and HR in the comparator figure, so G1 marks it `NOT_COMPARABLE:RR_VS_HR`. `G.same_trials` is consequently `ONE_COMPARABLE_TRIAL`, namely EMPHASIS-HF, not a replication of the entire meta-analysis. Its participant-share rule uses the held abstract counts 2737 and 1663, share 0.622. The G1 artifact's recorded FE reproduction of the comparator is **0.7841 [0.7196, 0.8544]**, not the branch's registered PM/HKSJ result.

## Branch/main comparison summary

| Evidence or state | Branch | `origin/main` |
|---|---|---|
| Topic/protocol and active `records.json` | Same text | Same text |
| Compact `families.json` | Same; contributing/pooled registered-family counts 2/2 | Same |
| Served EMPHASIS mortality tuple | HR 0.76 [0.62, 0.93] | Same |
| Binding | SIGNED_BINDING, exact death clause | UNBOUND_LEGACY |
| Endpoint metadata | CV-death/HF-hospitalization composite | All-cause mortality |
| Follow-up metadata | Generic protocol longest-follow-up label | Trial quote, median 21 months |
| Structural family eligibility | INELIGIBLE, yet POOLED | Same contradiction |
| Served primary rows | RALES + EMPHASIS-HF | RALES + EMPHASIS-HF + J-EMPHASIS-HF |
| Served registered-family contributing/pooled counts | 1/1 | 2/2 |
| G1 topic artifact | Same three-row counterfactual summary | Same |

The compact family's persisted counts agree with main but not the branch's served count chain. That does not change EMPHASIS-HF's own membership, but it is another reason to bind/cache derivative states to their generating input set. This report does not adjudicate the unrelated J-EMPHASIS-HF refusal beyond documenting its effect on this topic's artifacts.

## Verification, disclosure, and bounded scope

All substantive conclusions above come from held files, direct reads of the requested AACT snapshot, or explicit in-memory JSON comparisons to `git show origin/main:<path>`. Named G1 files and the figure were followed from paths in `scripts/g1_tracker.py` and `scripts/g1_forest_reader.py`; searches stayed within the requested directory scopes. No repository-wide content scan was performed. The required session-start index/workbook were read, not edited. No external medical claims or live registry updates are substituted for the specified snapshot.

| Item | Static vs dynamic | Treatment |
|---|---|---|
| Protocol agent list, positive-control PMIDs, trial annotations | Static configuration | Read as declared scope, not proof of trial eligibility or results. |
| Abstract, cached registry results, AACT rows, comparator figure | Held source evidence | Read directly; different phases/endpoints/timepoints retained. |
| Signed-binding and G1 reader/adjudicator IDs | Existing recorded assertions | Reported as provenance; no new signatures or model calls generated. |
| Served pool/family/G1 states | Persisted derived outputs | Compared in memory; not assumed current merely because they say verified/matched. |
| Registry HR rounding, CI-derived SE, count-ratio checks | In-memory numerical checks | Recomputed from held values; no simulated research output. |

Verification results: **PASS** for registry-HR/CI rounding to the served tuple; **PASS** for the CI-derived log-scale standard error, `0.10343687723509756`, exactly matching the stored value; **PASS** for the held figure SHA-256 against its recorded digest. Cut-off mortality percentages recompute as `171/1364 = 12.5367%` and `213/1373 = 15.5135%`, consistent with the abstract's one-decimal percentages. The defective composite pairing recomputes to `0.7228128064250028`; using that class's proper cut-off denominators gives `0.7228232045922505`. The tiny numerical difference does not cure the timepoint join error or the wrong endpoint. Direct `git show` comparisons also confirmed identical registry-design and typed-harm-refusal caches on main. The two screening/family Python modules differ between branches; conclusions about shared defects above are based on the observed artifacts, not an assumption that the code is identical.

The report was read back successfully as UTF-8 without BOM and checked for all nine numbered findings. This was an audit, not a code change or release. Pipeline/E2E/test runners were not invoked because they can regenerate files and the user authorized only this report. Tool startup intermittently timed out; successful reads, rather than failed commands, support the findings. Proposed repairs have not been applied. No claim of Overmind certification, release readiness, exhaustive trial discovery, or complete adverse-event retrieval is made.

Final worktree condition: a scoped read-only diff check showed changes in `harness/enforcement.py`, `harness/page.py`, `scripts/refresh_result_change_notices.py`, and `scripts/v15c_dispatch_rulings.py` (30 insertions, 5 deletions in aggregate). This review did not edit those files or attribute their changes to a cause; no fixes or cleanup were applied. Branch evidence above describes the files as read during this review, while main comparisons use the pinned Git objects. The only file written by this review is this report.
