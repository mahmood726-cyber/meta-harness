import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness import page, result_changes

logs = ROOT / '.codex_logs'
rel = 'docs/reviews/dpp4-mace-t2d/review.json'
before = json.loads(subprocess.check_output(['git', 'show', 'HEAD:' + rel]))
after = json.loads((ROOT / rel).read_text(encoding='utf-8'))
def served(review):
    return {o['name']: {'result': o.get('result'), 'trials': o.get('trials'),
                        'declared_absent_trials': o.get('declared_absent_trials')}
            for o in review['outcomes']}
diff = ''.join(difflib.unified_diff(json.dumps(served(before), indent=2, sort_keys=True).splitlines(True),
                                  json.dumps(served(after), indent=2, sort_keys=True).splitlines(True),
                                  fromfile='HEAD served', tofile='working served'))
(logs / 'fix114c_served.diff').write_text(diff, encoding='utf-8')
prior = json.loads((logs / 'fix114c_before_notices.json').read_text(encoding='utf-8'))
current = [n for n in result_changes.load() if n.get('slug') == 'dpp4-mace-t2d'
           and n.get('outcome') == 'Hospitalization for heart failure']
notice_check = [{'when': n.get('when_utc'), 'sha': result_changes.rendered_sha256(page.result_change_block(n)),
                 'rendered_unchanged': page.result_change_block(n) == old['rendered']}
                for n, old in zip(current, prior)]
assert len(prior) == len(current)
census = json.loads((ROOT / 'outputs/provenance_census.json').read_text(encoding='utf-8'))
rows = [r for r in census['served']['rows'] if r.get('slug') == 'dpp4-mace-t2d'
        and '28893244' in json.dumps(r) and 'Hospitalization for heart failure' in json.dumps(r)]
summary = {'census_rows': rows, 'notices': notice_check,
           'results_unchanged_vs_HEAD': {o['name']: o.get('result') == next(x for x in before['outcomes'] if x['name'] == o['name']).get('result') for o in after['outcomes']},
           'extract_unchanged_vs_HEAD': (ROOT / 'harness/extract.py').read_bytes().replace(b'\r\n', b'\n') == subprocess.check_output(['git','show','HEAD:harness/extract.py']),
           'extract_sha256': hashlib.sha256((ROOT / 'harness/extract.py').read_bytes()).hexdigest()}
(logs / 'fix114c_report.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary, indent=2))
