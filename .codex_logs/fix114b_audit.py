import json
import re
from html import unescape
from pathlib import Path
from scripts.countersign_result_change import _block_and_sha, _annotated
from harness import result_changes

root = Path(__file__).resolve().parents[1]
old = json.loads((root / '.codex_logs/fix114b_before.json').read_text(encoding='utf-8'))
data = json.loads((root / 'docs/result_changes.json').read_text(encoding='utf-8'))
rows = []
for i, (baseline, n) in enumerate(zip(old, data['notices'])):
    ann = _annotated(n)
    preview = dict(n, rendering_version=2)
    _, corrected, sha = _block_and_sha(preview)
    _, actual, actual_sha = _block_and_sha(n)
    state = (n.get('reviewer_countersignature') or {}).get('state')
    signed = str(state).endswith('SIGNED')
    if signed:
        assert n == baseline['notice']
        assert actual == baseline['block'], (n['slug'], n['outcome'])
    direction = result_changes.direction_sentence(n['before'], n['after'], ann.get('scale'))
    false_sentence = ('The direction of the estimate is unchanged.' in baseline['block']
                      and direction != 'The direction of the estimate is unchanged.')
    rows.append(dict(index=i, slug=n['slug'], outcome=n['outcome'], when_utc=n['when_utc'],
                     state=state, before=n['before'], after=n['after'], scale=ann.get('scale'),
                     false_or_unsupported_direction_sentence=false_sentence, corrected_direction=direction,
                     rendered_text_would_change=corrected != baseline['block'],
                     old_sha256=baseline['sha'], corrected_sha256=sha,
                     signed_bytes_preserved=(actual == baseline['block']) if signed else None))
assert len(old) == len(data['notices'])
changed = [i for i, (a,b) in enumerate(zip(old,data['notices'])) if a['notice'] != b]
assert len(changed) == 1
n = data['notices'][changed[0]]
assert n['slug'] == 'dpp4-mace-t2d' and n['outcome'] == 'Hospitalization for heart failure'
assert (n.get('reviewer_countersignature') or {}).get('state') == 'OPEN'
full, block, sha = _block_and_sha(n)
text = unescape(re.sub('<[^>]+>', '', full))
(root / '.codex_logs/fix114b_audit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
lines = ['# fix114b audit', '', 'Root cause: an absent null-conclusion-change flag was rendered as unchanged point-estimate direction.', '',
         '| Item | Static or dynamic | Source |', '| --- | --- | --- |',
         '| Direction thresholds and wording | Static rules | Ratio null 1; MD/SMD null 0 |',
         '| Notice values, IDs, dates, hashes and audit lists | Dynamic | Stored notices, named review objects, shared renderer |', '',
         '## Other false or unsupported direction sentences']
for row in rows:
    if row['index'] != changed[0] and row['false_or_unsupported_direction_sentence']:
        lines.append(f"- {row['slug']} | {row['outcome']} | {row['when_utc']} | {row['state']} | {row['before']['estimate']} -> {row['after']['estimate']}: {row['corrected_direction']}")
lines += ['', '## Signed notices whose text would change under v2 (left untouched)']
for row in rows:
    if str(row['state']).endswith('SIGNED') and row['rendered_text_would_change']:
        lines.append(f"- {row['slug']} | {row['outcome']} | {row['when_utc']} | {row['state']}")
lines += ['', '## Regenerated OPEN notice', '', text, '', 'rendered_sha256: ' + sha, '',
          'The recorded before CI is absent. Therefore this notice cannot truthfully say both intervals include the null. The synthetic plant with two null-including intervals verifies that separate unchanged-conclusion case.', '',
          f"Audited {len(rows)} notices; all signed records and rendered blocks preserved; only the target OPEN notice record changed."]
(root / '.codex_logs/fix114b_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
