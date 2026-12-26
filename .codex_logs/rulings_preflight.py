import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import result_changes as rc

spec = (ROOT / '.codex_logs/rulings_spec.md').read_text(encoding='utf-8')
state = re.search(r'DECIDED_BY_DISPATCH_ON_DELEGATION', spec).group()
basis = re.search(r'basis "([^"]+)"', spec).group(1)
sig = {'state': state, 'by': 'Dispatch', 'how_it_reached_the_reviewer': basis}
dec_path = ROOT / 'registry/v15c_decisions.json'
dec = json.loads(dec_path.read_text(encoding='utf-8'))
pretriage = json.loads((ROOT / 'outputs/m2_pretriage/ncsrc-2026-10-16/pretriage.json').read_text(encoding='utf-8'))
rows = {(r['slug'], r['outcome'], r['id']): r for r in dec['rows']}
for r in pretriage:
    if r['state'] == 'NOT_ADMISSIBLE_LICENCE':
        rows[(r['slug'], r['outcome'], r['id'])] = dict(r, decision='REFUSE', kind='abstain', **{'class': r['state']})
affected = {}
for r in rows.values():
    if r.get('decision') == 'REFUSE' and r.get('kind') != 'refused_on_evidence' and r.get('class') == 'NOT_ADMISSIBLE_LICENCE':
        affected.setdefault((r['slug'], r['outcome']), []).append({'id': r['id'], 'label': r.get('label')})
report = {
    'state': state,
    'basis': basis,
    'delegation_problem': rc._delegation_problem(sig, {}),
    'signature_problem': rc.signature_problem({'reviewer_countersignature': sig}, ''),
    'decisions_sha256_before': hashlib.sha256(dec_path.read_bytes()).hexdigest(),
    'decisions_sha256_after': hashlib.sha256(dec_path.read_bytes()).hexdigest(),
    'prospective_licence_blast_radius': [dict(slug=k[0], outcome=k[1], trials=v) for k, v in sorted(affected.items())],
    'scope': 'Existing decisions across all topics plus the specified licence reread rulings; no pipeline build or render.',
    'changes_applied': False,
}
out = ROOT / '.codex_logs/rulings_gate_probe.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report, indent=2))
