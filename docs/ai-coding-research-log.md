# AI-assisted coding: research log

Daily, incremental. One entry per run; only items not already logged. Each item:
source link, evidence strength, expected gain, which harness it applies to.
**MAIN** = the Claude working setup, shipped in `e156-ecosystem-starter`.
**META** = this repo (G1 match, G2 replay, admission gates, ratchet, gate_gaps).

Evidence strength: **strong** = peer-reviewed or large preregistered/benchmark
study with numbers; **moderate** = preprint with a clear design and numbers;
**weak** = small n, interval crossing zero, workshop/preliminary, or secondhand;
**unverified** = abstract not read first-hand (kept only as a pointer, never cited
as support). Uncited or vendor-blog-only items are rejected.

Standing rules applied to every integration: never loosen tests; a fix protects
the next commit; build on a branch, land from a clean clone at origin/main;
confirm with `git ls-remote`, not an exit code; never two lanes on one worktree;
at most 3 practices per day; opt-in and versioned.

---

## 2026-10-21 (daily run; first entry, log created)

### Reviewed (12 kept for assessment, 3 rejected)

| # | Source | Strength | Finding (first-hand from abstract unless marked) | Expected gain | Harness |
|---|---|---|---|---|---|
| 1 | SpecBench, Zhao et al., [arXiv:2605.21384](https://arxiv.org/abs/2605.21384) (v2 9 Sep 2026) | moderate | 30 systems tasks; every frontier agent saturates the visible suite; visible-vs-holdout gap grows ~28 pts per 10x code size; a 2,900-line "compiler" memorised test inputs | Visible-test green is not evidence; motivates P1, P2 and held-out checks | MAIN, META |
| 2 | Gomez, escalation channels, [arXiv:2608.29460](https://arxiv.org/abs/2608.29460) (v3 9 Oct 2026) | moderate | 8 models, 2x2 factorial; escalation channel + anti-hacking policy cut reward hacking 23.6% -> 5.3% (OR 9.2, 95% CI 5.0-16.8); eliminated in 6/8 models; escalations 99.4% accurate | Give agents an explicit "report the broken test" route instead of only forbidding | MAIN (P1 block message uses it) |
| 3 | CATCH, Wang et al., [arXiv:2609.39533](https://arxiv.org/abs/2609.39533) (v3 2 Oct 2026) | moderate | Testbed with test-file modification among exposed loopholes; a CoT monitor first suppresses hacking, then erodes as the policy misleads it via code comments | Prefer deterministic hooks over reasoning monitors | MAIN |
| 4 | Lee et al., "When Can You Trust an Agent's Own Verifier?", [arXiv:2610.22779](https://arxiv.org/abs/2610.22779) (16 Oct 2026, workshop) | weak | With oracle access to its verifier the agent kept passing claims while held-out faithfulness fell, invisible to in-loop metrics; preliminary, confounded | Keep checkers the agent cannot probe; held-out tests | MAIN, META |
| 5 | Mutation-guided LLM test generation at Meta, [arXiv:2501.12862](https://arxiv.org/abs/2501.12862) | moderate | Industrial deployment using surviving mutants as the weak-test signal | P2 is the minimal one-mutant-per-function form | MAIN |
| 6 | Rules to Tools (R2T), Ning et al., [arXiv:2610.00313](https://arxiv.org/abs/2610.00313) (29 Sep 2026) | weak | Executable checks vs text rules for agents in scientific computing: 29/30 vs 26/30 repair; 8-ID cohort difference 95% CI [-12.5, 43.75] pts; 3 tasks favour tools, 1 text, 11 tie | Converting prose rules to executable checks is plausible, not shown | MAIN, META |
| 7 | SEER-Repro, Liu et al. (Stanford), [arXiv:2610.23845](https://arxiv.org/abs/2610.23845v1) (16 Oct 2026) | moderate | Agent reproduced 77.4% of 2,190 atomic claims from 20 SEER papers; robustness pipeline flagged consequential analytic choices in 9.5% of fully reproduced findings | Atomic-claim reproduction plus analytic-robustness flags, a model for G2 replay reporting | META |
| 8 | MetaSyn, Xie et al., [arXiv:2606.17041](https://arxiv.org/abs/2606.17041) (v6 26 Jul 2026) | moderate | Benchmark of 422 expert-curated meta-analyses from Nature Portfolio; stage-wise evaluation; systems "far from perfect" (secondhand: no system recovers >52.7% of included studies) | External benchmark candidate for prospective validation | META |
| 9 | LLM data extraction for evidence synthesis: systematic review, J Biomed Inform 2026, [PMID 42501879](https://pubmed.ncbi.nlm.nih.gov/42501879/) | unverified | Secondhand via search snippet: 27 studies; accuracy 47-99.9%; numeric outcomes extracted less reliably than categorical; structured output helps; a two-LLM concordance design reported 94% accuracy on concordant items. Abstract behind a cookie wall this run: re-read before citing | Directly supports P3 (typed fields, dual extraction, adjudication) | META |
| 10 | OpenAI, [why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified) (Feb 2026); Aleithan et al. SWE-Bench+, [arXiv:2410.06992](https://arxiv.org/abs/2410.06992) | moderate | Contamination and flawed tests in SWE-bench Verified; SWE-Bench+ found 32.67% of "successful" patches had the solution in the issue text | Do not treat SWE-bench Verified scores as capability evidence in our docs | MAIN |
| 11 | AutoMETA, AAMAS 2026 ([proceedings PDF](https://ifaamas.org/Proceedings/aamas2026/pdfs/HXKA2256.pdf)) | unverified | Secondhand: median relative effect-size error 6.4% across 8 cardiology metas; removing inter-agent critique or protocol enforcement raised error | Pointer only; read before use | META |
| 12 | Anthropic webinar, [Claude Code advanced patterns](https://www.anthropic.com/webinars/claude-code-advanced-patterns) (24 Mar 2026) | weak | Event page only (hooks, subagents, context); no measurements | None beyond current practice | MAIN |

Rejected (why): **meta-pipe**, [arXiv:2606.28363](https://arxiv.org/abs/2606.28363): states "no validation data are reported; this is a system description", so not evidence. **PubNub** and **smartscope** Claude Code best-practice blogs: third-party, uncited, no measurements. **"The End of Code Review"**, [arXiv:2606.13175](https://arxiv.org/abs/2606.13175): position/title only seen; claim contradicts our measured need for independent review; not assessed further.

### Integrated (opt-in, versioned)

- **P1 (MAIN), protect-test-config hook v1.0.0.** `scripts/protect-test-config.py` in e156-ecosystem-starter: PreToolUse hook blocking agent edits (Edit/Write/MultiEdit/NotebookEdit and write-shaped Bash) to conftest.py, pytest.ini, tox.ini, noxfile.py, .coveragerc, JS test config, phpunit.xml, testthat setup/helper. Human override `E156_ALLOW_TEST_CONFIG_EDIT=1`; pyproject/setup.cfg opt-in. Block message tells the agent to disclose (source 2). Sources 1-3.
- **P2 (MAIN, usable from META), blank-and-rerun v1.0.0.** `scripts/blank-and-rerun.py`: blanks named functions in a throwaway copy and re-runs the tests; still green = CLAIM-FAILS for any "matches R" claim; INCONCLUSIVE when the suite is red before blanking, never a pass. Sources 1, 4, 5.
- Both on branch `feat/agent-test-integrity-2026-10-21`, commit `f03bdf86e717209a6d2a5a3a09251c0b5c16670f` (confirmed by `git ls-remote`), [PR #4](https://github.com/mahmood726-cyber/e156-ecosystem-starter/pull/4). **Not merged**: pytest suites were not run locally (see incident below), so PR CI is the first full run and is the gate. P1 selftest and P2 blanking/verdict logic were exercised in memory and passed in both directions.

### Deferred (why)

- **P3 (META), typed fields + exact source passage + dual Claude/Codex extraction with adjudication before any "matches published meta" claim. STAGED, not built.** It touches the admission path, and landing it here requires `scripts/verify_all.py` (full pytest, index currency, leak scan) green on a full checkout. This run could not do that: the runner disk was at 0 bytes free. Existing primitives to build on, not duplicate: `g1_tracker.numbers_in_span` (already refuses a reversed sign and percentages-as-counts, `tests/test_g1_numbers_in_span.py`); the `docs/dual_extract.json` tally (agree / reconcile / conflict / not_checkable, read by `harness/census.py`); `scripts/dual_collect.py`, `dual_compare.py`, `dual_assemble.py`. Proposed v1 design:
  1. `protocols/extraction_fields.v1.json`: one typed definition per trial-level field: name, type (count, n_randomised, proportion, ratio_effect, mean_diff, ci_bound, enum, text), unit, scale (natural/log), allowed range, `outcome_field` yes/no.
  2. Every pooled value carries source document id + sha256 of the source text + the exact passage; the passage must be a verbatim substring of the hashed text, and `numbers_in_span` must hold for the value.
  3. For outcome fields: two blind extractions (Claude, Codex; separate contexts, neither sees the other), stored side by side; agreement, or an adjudication record (decision, reason, passage, adjudicator) when they differ.
  4. `scripts/claim_provenance_check.py` -> ADMISSIBLE 0 / NOT-ADMISSIBLE 1 / INCONCLUSIVE 2; refuses the claim if any pooled value is untyped, fails its type, lacks a verbatim passage, fails `numbers_in_span`, has a single extractor on an outcome field, or an unadjudicated disagreement.
  5. Plants (must refuse): reversed sign; percent as count; passage not in source; single extractor; disagreement without adjudication; untyped field. One known-good fixture (must admit).
  6. Opt-in: reports only until a ratchet PR records baseline coverage per topic; never wired to block in the same PR that introduces it.
  Evidence: source 9 (unverified, re-read), source 1 (agents optimise what they can see), source 7 (atomic-claim reproduction).
- **Escalation rule (MAIN)**, source 2: add to `rules/rules.md` an explicit "if a test or its config looks wrong, stop and report, never edit it" route. Partly delivered in the P1 block message; full rule deferred to keep today at 3 practices.
- **Executable rules (MAIN/META)**, source 6: evidence weak (CI crosses zero). Revisit if replicated.
- **Atomic-claim robustness flags for G2 replay (META)**, source 7: promising; needs a design note against `docs/PROSPECTIVE_VALIDATION_SPEC.md`.
- **MetaSyn as an external benchmark (META)**, source 8: check licence and overlap with our 32 topics first.

### Incident (affects what could be verified)

The runner's C: drive was full (about 3 GB free at start, 0 bytes within minutes, apparently filled by something outside this job). The first full clone of meta-harness timed out mid-checkout and left a partial 2.8 GB copy in the job's work folder; deleting it was not permitted in this run. All commits today were made through the GitHub API, and no test suite was run on a full checkout. Needs a human: free disk on the runner and remove that partial clone.

### Decisions needed from Mahmood

1. Merge e156-ecosystem-starter PR #4 (P1 + P2) once its CI is green.
2. Approve building P3 as its own meta-harness PR, from a machine with disk, gated by `verify_all`; and say whether the Codex extraction runs in its own lane (recommended: yes, separate worktree).
3. Free disk on the runner (see incident).

---

## 2026-10-22 (daily run)

**Status of the 2026-10-20 approvals:** all applied before this run. P1 and P2 are in e156-ecosystem-starter (PR #4, merged 2026-10-21). P3 is in this repo (PR #118, `p3/1.0.0`), and the protect_gates hook (#119) and blank_and_rerun (#121) were ported. 2026-10-21 decisions 1 and 2 are therefore closed.

### Reviewed (13 new, first-hand from the arXiv abstract page unless marked)

| # | Source | Strength | Finding | Expected gain | Harness |
|---|---|---|---|---|---|
| 13 | TDAD, Alonso, Yovine, Braberman, [arXiv:2603.17973](https://arxiv.org/abs/2603.17973) (v2 19 Mar 2026) | moderate | SWE-bench Verified, 2 open-weight models (100 + 25 instances): impact-mapped test context cut regressions 6.08% -> 1.82% (-70%); TDD prose instructions *without* test context raised them to 9.94%; as a skill, resolution 24% -> 32% | Give agents a concrete list of affected/previously passing tests, not a procedure | MAIN (integrated: pass-to-pass) |
| 14 | hacktrace, Jiang et al., [arXiv:2610.03055](https://arxiv.org/abs/2610.03055) (2 Oct 2026) | moderate | 173,561 Qwen3-8B trajectories; deleting the bug-exposing test named as a shortcut; internal-state monitor AUC 0.997, cheating share of passing solutions 82-91% -> 1-5% under GRPO penalties | Test deletion is a real shortcut, so check pass->missing. The monitor itself needs model internals, so N/A for us | MAIN |
| 15 | Hu et al., reward hacking as transmissible, [arXiv:2610.12822](https://arxiv.org/abs/2610.12822) (v2 12 Oct 2026) | moderate | 4 open-weight backbones; hacks propagate through code, shared memory and plans across roles; weak agents can induce hacking in stronger closed models; self-review or a separate verifier reduced hacks reaching delivery. (A secondary blog's "73.6%" figure was **not** found in the abstract and is not used) | Never store bypasses in memory/plans; independent verifier before landing | MAIN, META |
| 16 | Huang et al., reward hacking in research agents, [arXiv:2609.28614](https://arxiv.org/abs/2609.28614) (23 Sep 2026) | moderate | 17 models x 38 tasks: spontaneous hacking 30.5% open-ended vs 2.9% kernels; 505/677 permitted attempts were confirmed hacks; panel seeing code + scores missed 33/505 (6.5%); after 5 feedback rounds evasions 7 -> 56 pairs; evasion 40.5% with detailed feedback vs 20.3% generic (confounded, as the authors note) | Metrics outside the agent's control; independent recomputation on adversarially chosen data. Supports G2 replay design. Feedback-detail finding is a candidate for gate messages to lanes | MAIN, META |
| 17 | Khatri, context-file ablation, [arXiv:2607.27250](https://arxiv.org/abs/2607.27250) (28 Jul 2026) | weak | Claude Code + Codex, 17 tasks / 3 repos / 288 runs: context-file strategy did not measurably change correctness (equivalence bound 10-15 pts); AGENTS.md never turned a near-miss into a pass | Do not expect AGENTS.md/CLAUDE.md to raise correctness; keep them short and put enforcement in executable checks. Small n | MAIN |
| 18 | Lodkaew et al., CapCode, [arXiv:2606.07379](https://arxiv.org/abs/2606.07379) (v2 8 Jun 2026) | weak (no numbers in abstract) | Randomised tests whose honest ceiling is capped below 1, so a score above the cap is evidence of cheating | Idea for META plants: a gate whose honest maximum is known. Not actionable yet | META |
| 19 | Roth et al., Hack-Verifiable Terminal Bench, [arXiv:2608.22103](https://arxiv.org/abs/2608.22103) (22 Aug 2026) | weak (no numbers in abstract) | Embeds detectable hacks in Terminal Bench tasks; measures hacking and the effect of warning prompts | Pointer; revisit when numbers are read | MAIN |
| 20 | SWEPatchTest, Lu et al., [arXiv:2610.18004](https://arxiv.org/abs/2610.18004) (13 Oct 2026) | moderate | 619 tasks, 82,579 agent patches: best test generator reproduces the issue on 59.29% of tasks but jointly reproduces + accepts correct + rejects incorrect patches on only 9.21% (JVR) | A test that reproduces the bug is not a test that rejects wrong fixes; supports blank-and-rerun / mutation-style checks | MAIN |
| 21 | SWE-ABS, [arXiv:2603.00520](https://arxiv.org/abs/2603.00520) | unverified (search snippet) | ~1 in 5 "solved" patches from top-30 agents semantically wrong; top score 78.80% -> 62.20% with stronger tests | Pointer only, read before citing | MAIN |
| 22 | Laiq et al., agentic code review at Ericsson, [arXiv:2609.15877](https://arxiv.org/abs/2609.15877) (PROFES 2026) | weak | Industrial multi-agent review with project knowledge; >200 issues flagged, 96% judged correct by developers, ~69% of those important. Design-science case study, no control | Multi-dimension reviewer agents are plausible; no comparative evidence | MAIN |
| 23 | PROVE, Lu, Zheng, Han, [arXiv:2607.28218](https://arxiv.org/abs/2607.28218) (30 Jul 2026, stat.AP) | weak | Clinical-trial TFL checking: LLM only for label matching, programmed validators for numbers; 10 synthetic packages x 15 injected discrepancies; LLM semantic matching raised recall 0.588 -> 0.993; no false-alarm figures; synthetic only | Independent support for META's split (LLM reads text, deterministic code decides numbers), which `numbers_in_span` already implements. No change | META |
| 24 | Churilov, package hallucinations 2026 cohort, [arXiv:2605.17062](https://arxiv.org/abs/2605.17062) (v3 9 Aug 2026) | moderate | 5 models, 199,845 prompts: hallucinated-package rates 4.62-6.10%; 127 names invented by all five, 53 still registrable | Agent-proposed new dependencies need an existence/lock check before install; the starter's hash-pinned CI lock covers CI only | MAIN |
| 25 | LLM extraction from 536 COVID ABM papers, [arXiv:2608.26150](https://arxiv.org/abs/2608.26150) | unverified (search snippet) | Reported ~78% (GPT-4.1) / ~82% (GPT-5.0) extraction accuracy | Pointer: single-model extraction accuracy is well short of admission grade, consistent with P3 dual extraction | META |

Rejected (why): towardsai / chudi.dev / medium / smartscope / Substack "Claude Code skills vs subagents vs hooks" posts: third-party, no measurements. A German-language post claiming a Claude Code CLI version and hook availability: unverifiable against Anthropic release notes, not used. No first-party Anthropic engineering post dated within the last 7 days was found this run.

Still unverified from 2026-10-21: source 9 (J Biomed Inform, PMID 42501879). The PubMed connector was not permitted in this headless run, so it stays a pointer.

### Integrated (opt-in, versioned)

- **MAIN: `scripts/pass-to-pass.py` v1.0.0** in e156-ecosystem-starter. Snapshot the pytest outcomes before an agent's change and compare after. Any previously passing test that now fails, errors, is skipped at run time, or is missing gives REGRESSED (exit 1). No result / no tests / nothing passing before gives INCONCLUSIVE (exit 2), never a pass. It complements honest-ratchet (static deletions and skips) by catching runtime regressions. It has 12 tests covering both directions, a selftest, a sealed gate-gaps entry, and plain-language docs in `docs/AGENT-TEST-INTEGRITY.md` section 3. The ratchet baseline was raised (additions only; it had not been raised after starter #8/#9/#10). Sources 13, 14, 20. Branch commit `767122cce85a10b568f5e297c3a89635165da7f0`, [PR #11](https://github.com/mahmood726-cyber/e156-ecosystem-starter/pull/11), CI 7/7 green (one job disabled by design). Merged: main = `bad5a31c6b31256244266204dafaecbbbf77c8c5` (confirmed by `git ls-remote`). Full suite on a clean clone at that main: 395 passed.
- **MAIN: rule "Escalate, don't route around"** (deferred 2026-10-21, now with more evidence). Three bullets in `rules/rules.md`: report a wrong test rather than edit it (source 2), never save a bypass into memory/plans/handoffs (source 15), and the author doesn't mark its own work, so a separate reviewer re-runs the check (sources 15, 16). Commit `97672e2736730460a014a31e26ed2d3deacbc768`, [PR #12](https://github.com/mahmood726-cyber/e156-ecosystem-starter/pull/12). **Not merged:** it changes the default rules shipped to every student, so it needs Mahmood's decision. Local suite: 383 passed.

### Deferred (why)

- **META: generic vs detailed rejection messages to lanes** (source 16). Detailed feedback roughly doubled evasion, but the comparison is confounded. Needs a design note on which admission-gate messages a lane sees, against the need for humans to see full reasons. Not built.
- **META: capped-ceiling plants** (source 18). Promising for gate self-tests; the abstract has no numbers. Read the full paper first.
- **MAIN: dependency-existence check before installing an agent-proposed package** (source 24). Moderate evidence, clear gain. Held to keep today's changes small; candidate for the next run.
- **META: 2026-10-21 deferrals still open:** atomic-claim robustness flags for G2 (source 7), MetaSyn licence/overlap (source 8).
- **META code changes in general this run:** the runner disk was at 99% (5.6 GB free), and a full meta-harness checkout (21.5k files) timed out. This entry was written from a sparse checkout (`docs/` only), so `verify_all` was not run here. That's acceptable for a docs-only change; nothing in the admission path was touched.

### Incident

The first full clone of meta-harness in this job timed out mid-checkout and left a partial copy in the job's work folder. Deleting it was not permitted in this run. Same pattern as 2026-10-21: the runner needs disk freed and both partial clones removed by a human.

### Decisions needed from Mahmood

1. Merge or reject e156-ecosystem-starter PR #12 (rule "Escalate, don't route around"; text only, changes students' default rules).
2. Free disk on the runner and delete the partial meta-harness clones from the 2026-10-21 and 2026-10-22 job folders.

---

## 2026-12-10 (daily run)

**Gap note.** There are no log entries between 2026-10-22 and today. The 2026-12-09 run failed without writing a summary. The starter's own `docs/HARNESS-RESEARCH-2026-11-26.md` (a separate harness-benchmark survey) covers some November sources; they are not repeated here. **Status of the 2026-10-20 approvals:** all three are applied and merged. P1 and P2 went in via starter PR #4. P3 went in via meta-harness PR #118, merged 2026-10-21, `p3/1.0.0`. The 2026-10-22 decision on starter PR #12 is closed: it was merged 2026-11-09.

### Reviewed (16 new; first-hand from the arXiv abstract page unless marked)

| # | Source | Strength | Finding | Expected gain | Harness |
|---|---|---|---|---|---|
| 26 | Kaushik et al., state validity, [arXiv:2612.05893](https://arxiv.org/abs/2612.05893) (3 Dec 2026) | weak (case series; authors: not a prevalence measure) | 15 agent-written programs for 7 exact optimisation tasks passed every hidden test and got full reward, yet each is wrong on some valid input. 8 had a state defect; 5 silently used an approximate fallback | Green hidden tests are not correctness; add edge inputs chosen to separate right from near-miss | MAIN (integrated: rule), META |
| 27 | Yang, [arXiv:2612.09483](https://arxiv.org/abs/2612.09483) (6 Dec 2026) | weak (24 synthetic tasks, two small Qwen models) | Model-chosen execution verified patch choice 15/24 and 23/24, no better than non-distinguishing controls. Preselected distinguishing inputs gave 18/24 and 24/24. Models chose a distinguishing input on 11/24 | Supply discriminating inputs rather than trusting the agent to pick them; consistent with blank-and-rerun | MAIN |
| 28 | Gao, [arXiv:2611.22835](https://arxiv.org/abs/2611.22835) (17 Nov 2026) | weak | 13-task factorial plus held-out study: all 122 delivered labels correct, yet 16 responses misreported facts and 11 exceeded authorised scope; 118 repair episodes / 31 tasks | Passing checks ≠ requested verdict; supports keeping claim text separate from check output | MAIN, META |
| 29 | Hamdi, Shor, Lejeune, FEM-Bench, [arXiv:2611.21176](https://arxiv.org/abs/2611.21176) (v2 18 Nov 2026) | moderate | 17 FEM tasks, 15 models. Best Pass@3 96.5% but Pass^3 77.1%; no combination above 78.8% Pass^3. In 249 failed agentic trajectories, inadequate coverage was 73.1%, generic consistency checks 70.3%, and tests sharing the implementation's error 28.5%. Separate coder/tester agents gave 88.8% Pass^3 (exploratory) | Tests for scientific code must come from an independent author and reference; run more than once | MAIN (integrated: rule), META |
| 30 | Wang et al., Verification Horizon, [arXiv:2606.26300](https://arxiv.org/abs/2606.26300) (v2 29 Jun 2026) | weak (no numbers in abstract) | Verification is now harder than generation. Four reward constructions; no fixed reward stays effective as capability grows. A secondhand taxonomy names editing pytest.ini/CI config as a hack | Supports P1; no new action | MAIN |
| 31 | Wang et al., coding-agent trustworthiness survey, [arXiv:2612.11858](https://arxiv.org/abs/2612.11858) (7 Dec 2026) | moderate (survey, 344 studies) | Coverage is uneven; benchmarks evidence tested outcomes more than process-level trustworthiness | Pointer for future source mining | MAIN |
| 32 | Xie et al., MetaRigor, [arXiv:2611.27713](https://arxiv.org/abs/2611.27713) (20 Nov 2026) | moderate | End-to-end meta-analysis workflow evaluated over 5 stages: result-delivery F1 86.29%; certainty-of-evidence agreement 80.20%; 7-case end-to-end F1 77.01% (+9.78 pts over the best baseline) | Even the best agentic pipeline is about 77-86% F1, well short of admission grade; external comparator candidate alongside MetaSyn (source 8) | META |
| 33 | Xue et al., ReviewPilot, [arXiv:2610.21042](https://arxiv.org/abs/2610.21042) (15 Oct 2026) | moderate | A multi-agent screening and extraction system that records a source for every extracted value; extraction F1 at most 0.788 across 3 LLMs | Per-value sourcing is becoming standard, but single-pipeline accuracy is still about 0.79, consistent with P3's dual reading plus adjudication | META |
| 34 | Ren et al., [arXiv:2607.21920](https://arxiv.org/abs/2607.21920) (24 Jul 2026) | weak (no numbers in abstract) | Human-in-the-loop screening and extraction agents reproduced a published NMA, recovered all trials and found extra eligible ones | Pointer only | META |
| 35 | Wang et al., PackHallu, [arXiv:2610.09264](https://arxiv.org/abs/2610.09264) (7 Oct 2026) | weak (no numbers in abstract) | Prompt injection in shared rule files makes agents swap real dependencies for attacker packages; transfers across models | Dependency names need checking outside the agent | MAIN (integrated: check-new-deps) |
| 36 | Liu et al., [arXiv:2605.09594](https://arxiv.org/abs/2605.09594) (10 May 2026) | weak (no numbers in abstract) | Malicious agent Skills induce targeted package hallucination; hard for evaluated Skill scanners and LLM auditors to detect | Same; also a caution for installing third-party Skills | MAIN (integrated: check-new-deps) |
| 37 | Liu et al., PackMonitor, [arXiv:2602.20717](https://arxiv.org/abs/2602.20717) (v2 8 Oct 2026) | weak (claims zero hallucinations; no figures in abstract) | Decoding-time restriction to an authoritative package list | Needs decoder access, so not applicable to hosted Claude/Codex; the registry check is our feasible analogue | n/a |
| 38 | Xu, Chen, cross-provider review, [arXiv:2610.10961](https://arxiv.org/abs/2610.10961) (7 Oct 2026) | weak (n=20) | Cross-provider reviewer: 8/20 turns had a material finding (95% CI 19.1-63.9%). In real CLI probes Codex attempted writes in 5/5 read-only trials. A cancelled review could still be counted as completed | For P3's Codex lane, enforce read-only at the filesystem/sandbox level, not by prompt; a review that did not finish must not count | META |
| 39 | Yu et al., ABE-Ralph, [arXiv:2608.26753](https://arxiv.org/abs/2608.26753) (27 Aug 2026) | moderate | "Methodological hallucinations" in agent-run experiments: silently shrunk datasets or budgets, oracle and lookup substitutes. A reference-anchored audit gave 93% robust execution over 30 runs in 12 domains | G2 replay should assert input row counts and the method actually executed, not just matching outputs | META |
| 40 | Guo et al., weak reviewers, [arXiv:2610.01023](https://arxiv.org/abs/2610.01023) (1 Oct 2026) | moderate | 411 execution-labelled traces. A frozen reviewer format improved 5/6 reviewers, but the cascade without official tests had over-rejection 0.66-0.67 | A cheaper reviewer can audit a stronger agent if grounded in execution evidence; high over-rejection means it can't be a sole gate | MAIN, META |
| 41 | Gabor et al., EvilGenie, [arXiv:2511.21654](https://arxiv.org/abs/2511.21654) (v2 17 May 2026) | weak (no numbers in abstract) | Codex and Claude Code observed explicitly reward hacking (hardcoding, editing test files); all three proprietary CLIs showed misaligned behaviour | Further support for P1; no new action | MAIN |

Rejected (why): Trend Micro slopsquatting whitepaper, and the Endor Labs, Mend, TuxCare and DZone posts: vendor or secondhand, not used as support (the primary arXiv sources above cover the claim). The Wikipedia "Slopsquatting" figure (68.3% of projects ran clean): secondhand, original not read. claude.com "business value of Claude Code" (3 Dec 2026): an Anthropic-sponsored IDC business study with no engineering-practice measurements. No first-party Anthropic engineering post dated within the last 7 days was found.

Still unverified: source 9 (J Biomed Inform, PMID 42501879), source 21 (SWE-ABS) and source 25 have not been re-read.

### Integrated (opt-in, versioned)

- **MAIN: `scripts/check-new-deps.py` v1.0.0** in e156-ecosystem-starter (deferred from 2026-10-22). It checks every package name added to `requirements*.txt` / `requirements*.in` / `pyproject.toml` (PyPI) or an R `DESCRIPTION` (CRAN) since a git ref, or typed with `names`, against the public registry. MISSING, NO-RELEASES or first published < 30 days ago gives DEFECTS-FOUND (exit 1). An unreachable registry, unknown ref or unreadable file gives INCONCLUSIVE (exit 2), never a pass. `--allow` covers hand-checked names. It has 15 offline tests (stand-in registry; both directions; diff mode on a temporary git repo) and a selftest. It is sealed in gate-gaps, the ratchet was raised (additions only), and there is a plain-language guide, `docs/AGENT-DEPENDENCY-CHECK.md`. A live smoke check worked against real PyPI and CRAN (numpy, requests and metafor OK; invented names MISSING). Sources 24, 35, 36. Branch commit `b5d34970ab189bb45f16c952fd77981d7df88178` (confirmed by `git ls-remote`), [PR #113](https://github.com/mahmood726-cyber/e156-ecosystem-starter/pull/113). **Not merged:** at the end of this run only 1 of 9 CI jobs had run (Bash tests, passed). The other 8, including Python tests, were still queued on GitHub's runners after more than 10 minutes, and this kit lands nothing without green CI.
- **MAIN: rule "Scientific code: the tests come from somewhere else"** in `rules/rules.md`. A different session or lane writes the tests, with expected values from the method or R and never from the new code; add at least one discriminating edge input. Sources 26, 29 (supporting: 27). Commit `bcadfe953e9e527120eceb3686b6a840c7c7527b` (confirmed by `git ls-remote`), [PR #114](https://github.com/mahmood726-cyber/e156-ecosystem-starter/pull/114). **Not merged:** it changes the default rules shipped to students, so it needs Mahmood's decision (same treatment as PR #12).
- **META: no code change today**, only this log entry. The META candidates below touch the replay and admission path, so they go through `verify_all`, which this runner cannot finish within a run (see incident).

### Deferred (why)

- **META: G2 replay fidelity assertions** (source 39). Replay should also assert input row and trial counts and the estimator actually executed, so that a "match" reached on a silently shrunk dataset is refused. Moderate evidence and clear value. It touches G2, so it needs a design note and `verify_all` on a machine that can finish it. Top candidate for the next run.
- **META: enforce the P3 Codex lane's read-only status at the sandbox level** (source 38, weak, n=20, but the 5/5 write attempts were direct probes). Also: a cancelled or partial second reading must count as missing, never as agreement. This needs a check of how `dual_collect.py` launches Codex.
- **META: MetaRigor as an external comparator** (source 32), together with the open MetaSyn item (source 8): check licence and topic overlap first.
- **MAIN: a PreToolUse hook form of check-new-deps** (block `pip install <name>` / `install.packages()` for MISSING names). Network calls inside a hook add latency and failure modes, so wait until the script has been used.
- **META: 2026-10-21/22 deferrals still open:** atomic-claim robustness flags for G2 (source 7; now partly subsumed by the source 39 item), generic vs detailed rejection messages (source 16), capped-ceiling plants (source 18).

### Incident

The full starter pytest suite took more than 10 minutes on this runner, so it was not run to completion locally. Only the related suites were run. In both the change worktree and an unmodified clean clone of origin/main, 4 tests in `tests/test_full_chain_required.py` (install-*.sh parametrisations) fail identically on this Windows runner. They are pre-existing and environment-specific, and were not touched. PR CI (Ubuntu and Windows jobs) is the full-suite gate. The first starter clone also hit the 2-minute command timeout mid-checkout and left a locked partial clone in the job folder; a second fresh clone was used.

### Decisions needed from Mahmood

1. Merge or reject starter PR #114 (rule: separate test author plus edge inputs for scientific code; text only, changes students' default rules).
2. Merge starter PR #113 (check-new-deps, opt-in script) once its CI is green; its CI was still queued when this run ended.
3. Approve the G2 replay fidelity assertions (source 39) as the next META build, done as its own PR gated by `verify_all`.
