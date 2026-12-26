from pathlib import Path
import subprocess, json, re, hashlib

def edit(path, transform):
    p=Path(path)
    p.write_text(transform(p.read_text(encoding='utf-8')),encoding='utf-8',newline='\n')

Path('harness/target_endpoint.py').write_bytes(subprocess.check_output(['git','show','0d95190c29:harness/target_endpoint.py']))

admission='''def _admit_rows(spec, trials):
    """Replay typed evidence and apply the hand binder's analysis-identity checks."""
    from . import hand_binding, typed_routes
    kept, refused = [], []
    for row in trials:
        if row.get("provenance") != "typed_held_source":
            k, r = target_endpoint_mod.admit_rows(spec, [row])
            kept.extend(k)
            refused.extend(r)
            continue
        cand = {"text": row.get("source_span", ""),
                "column_header": " ".join(b["span"] for b in row.get("typed_bindings", [])
                                           if b["role"] in ("header", "count_type"))}
        problems = [hand_binding._scale_ok(row.get("scale") if row.get("effect") is not None else None, cand),
                    hand_binding._ci_pct_ok(row.get("ci_pct"), cand),
                    hand_binding._direction_ok(row.get("comparator_direction"), cand),
                    hand_binding._analysis_set_ok(row.get("analysis_set"), cand)]
        if not typed_routes.validate_row(row, spec.get("name")):
            problems.append("typed source replay disagrees")
        reason = next((p for p in problems if p), None)
        row.update(target_endpoint_class="ENDPOINT_UNBOUND" if reason else "EXACT_TARGET",
                   endpoint_binding="typed_held_source_replay",
                   endpoint_binding_reason=reason or "typed endpoint, arm and analysis identity bound",
                   endpoint_admissibility="ENDPOINT_UNBOUND" if reason else "EXACT_TARGET")
        if reason:
            refused.append(dict(id=row.get("id"), label=row.get("label"),
                                absent_kind="refused_on_evidence", state="REFUSED_ON_EVIDENCE",
                                reason_code="ENDPOINT_UNBOUND", reason=reason,
                                provenance=row.get("provenance"), source=row.get("source"),
                                refused_effect={k: row[k] for k in ("ai", "n1i", "ci", "n2i", "effect", "ci_low", "ci_high", "scale") if k in row}))
        else:
            kept.append(row)
    return kept, refused


'''
edit('harness/pipeline.py',lambda s:s.replace('def _hand_fields(',admission+'def _hand_fields(',1).replace('trials, _inadmissible = target_endpoint_mod.admit_rows(spec, trials)','trials, _inadmissible = _admit_rows(spec, trials)'))

local='''    # A local label following a count owns that count. Preamble arm order is
    # not evidence about the order in a later clause; totals have no local arm.
    labelled = []
    clause_ids = []
    boundaries = list(re.finditer(r";\\s+|,\\s+(?:and|whereas)\\s+", sentence, re.I))
    for j, g in enumerate(groups):
        end = groups[j + 1][0] if j + 1 < len(groups) else len(sentence)
        boundary = next((b.start() for b in boundaries if g[0] < b.start() < end), end)
        tail = sentence[g[0]:boundary].lower()
        # The colon terminates an aggregate-count prefix.
        tail = tail.split(":", 1)[0]
        has_i = any(re.search(r"\\b" + re.escape(t.lower()) + r"\\b", tail) for t in interv_terms)
        has_c = any(re.search(r"\\b" + re.escape(t.lower()) + r"\\b", tail) for t in comp_terms)
        if has_i != has_c:
            labelled.append(("i" if has_i else "c", g))
            clause_ids.append(sum(b.end() <= g[0] for b in boundaries))
    if len(labelled) == 2 and {a for a, g in labelled} == {"i", "c"} and len(set(clause_ids)) == 1:
        arms = dict(labelled)
        return ArmCounts(arms["i"][1], arms["i"][2], arms["c"][1], arms["c"][2])
    if len(groups) > 2:
        return None
'''
def fix_extract(s):
    start=s.index('    # A total safety population preceding a colon')
    end=s.index('    if len(groups) < 2:',start)
    return s[:start]+local+s[end:]
edit('harness/extract.py',fix_extract)

def fix_routes(s):
    s=s.replace('start = prior[-1].end() if prior else 0','start = prior[-1].end() if prior else 0\n            boundaries = list(re.finditer(r";\\s+|,\\s+and\\s+|,\\s+whereas\\b", sentence[:match.start()], re.I))\n            if boundaries:\n                start = max(start, boundaries[-1].end())')
    s=s.replace('r"\\bdeath\\b|\\bfatal\\b|\\bcomposite\\b"','r"\\bdeath\\b|\\bfatal\\b|\\bcomposite\\b|\\bor\\b|\\band\\b"')
    s=s.replace('    return {pid: extract_bound(s, o, pid, root=root) for s, o, pid in ROUTES if s == slug and o == outcome}', '''    result = {}
    for s, o, pid in ROUTES:
        if s != slug or o != outcome:
            continue
        try:
            result[pid] = extract_bound(s, o, pid, root=root)
        except (OSError, ValueError) as error:
            result[pid] = dict(outcome=o, absent=True, override=True, kind="typed_refusal",
                               provenance="REFUSED_ON_EVIDENCE", state="RETRIEVED_REFUSED_WITH_REASON",
                               reason_code="TYPED_SOURCE_REFUSED", reason=f"{type(error).__name__}: {error}")
    return result''')
    return s
edit('harness/typed_routes.py',fix_routes)

# Capture once from the captain's pinned tree; never read a live served answer.
from harness.typed_routes import ROUTES
reviews={}
for slug in sorted({k[0] for k in ROUTES}):
    path=f'docs/reviews/{slug}/review.json'
    raw=subprocess.check_output(['git','show','0d95190c29:'+path])
    doc=json.loads(raw)
    reviews[slug]={'source':path,'sha256':hashlib.sha256(raw).hexdigest(),'outcomes':doc['outcomes']}
Path('tests/fixtures/b1_served_values_0d95190c29.json').write_text(json.dumps({'commit':'0d95190c29','reviews':reviews},indent=2)+'\n',encoding='utf-8',newline='\n')
edit('tests/test_extract_b1_typed.py',lambda s:s.replace('expected values come from the served review','expected values come from the pinned 0d95190c29 served review').replace('read(f"docs/reviews/{slug}/review.json")','read("tests/fixtures/b1_served_values_0d95190c29.json")["reviews"][slug]').replace('read("docs/reviews/probiotics-aad-prevention/review.json")','read("tests/fixtures/b1_served_values_0d95190c29.json")["reviews"]["probiotics-aad-prevention"]'))
