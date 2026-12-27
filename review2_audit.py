import json, pathlib, sys, re, subprocess, xml.etree.ElementTree as ET
from harness import extract, fulltext

def save(name, data):
    pathlib.Path(name).write_text(json.dumps(data, indent=2, ensure_ascii=True), encoding='utf-8')

def getallowed(tp, kw, span=''):
    loc = {}
    def trace(f, event, arg):
        if f.f_code is extract.outcome_window_mismatch.__code__ and event == 'return':
            loc.update(f.f_locals)
        return trace
    sys.settrace(trace)
    try:
        reason = extract.outcome_window_mismatch(tp, kw, span)
    finally:
        sys.settrace(None)
    return sorted(loc.get('allowed', [])), reason

fs = subprocess.check_output(['git', 'ls-files', '*ft_*.txt'], text=True).splitlines()
caps = json.loads(pathlib.Path('review2_captions.json').read_text())[:149]
for f in fs:
    t = pathlib.Path(f).read_text(encoding='utf-8')
    root = ET.fromstring(t)
    for tw in root.findall('.//table-wrap'):
        if not fulltext._render_one_table(tw):
            label = fulltext._clean(' '.join(tw.find('label').itertext())) if tw.find('label') is not None else ''
            cap = fulltext._clean(' '.join(tw.find('caption').itertext())) if tw.find('caption') is not None else ''
            line = 'TABLE ' + label + (': ' + cap if cap else '')
            row = dict(n=len(caps)+1, file=f, input=line, verdict='REFUSED' if extract.table_role_refusal(line) else 'ADMITTED', image_only=True)
            caps.append(row)
            print('EXTRA_CAPTION', json.dumps(row))
save('review2_captions.json', caps)
windows, rows = [], []
for p in sorted(pathlib.Path('topics').glob('*.json')):
    cfg = json.loads(p.read_text(encoding='utf-8'))
    specs = [cfg['primary_outcome']] + cfg.get('secondary_outcomes', []) + cfg.get('harm_outcomes', [])
    windows.append(dict(topic=p.stem, outcomes=[dict(name=s['name'], timepoint=s.get('timepoint'), allowed=getallowed(s.get('timepoint'), s.get('keywords'))[0]) for s in specs]))
    rp = pathlib.Path('docs/reviews') / p.stem / 'review.json'
    if not rp.exists():
        print('NO_REVIEW', p.stem)
        continue
    review = json.loads(rp.read_text(encoding='utf-8'))
    for o in review['outcomes']:
        spec = next((s for s in specs if s['name']==o['name']), {})
        assert spec, (p, o['name'])
        for r in o.get('trials', []):
            spans = list(dict.fromkeys(s for s in [r.get('source'), r.get('source_span'), r.get('study_effect', {}).get('source_provenance', {}).get('span')] if s))
            row = dict(file=rp.as_posix(), outcome=o['name'], id=r.get('id'), timepoint=spec.get('timepoint'), allowed=getallowed(spec.get('timepoint'),spec.get('keywords'))[0], spans=spans, verdicts=[getallowed(spec.get('timepoint'),spec.get('keywords'),s)[1] for s in spans])
            rows.append(row)
save('review2_windows.json', windows)
save('review2_rows.json', rows)
for w in windows:
    print('WINDOW', json.dumps(w))
print('ROWS', len(rows), 'SPANLESS', sum(not r['spans'] for r in rows), 'REFUSED', sum(any(r['verdicts']) for r in rows))
for r in rows:
    if any(r['verdicts']) or (r['allowed'] and any(re.search(r'\b(?:day|days|week|weeks|month|months|year|years)\b',s,re.I) for s in r['spans'])):
        print('ROW', json.dumps(r))
