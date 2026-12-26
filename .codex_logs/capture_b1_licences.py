"""Capture source responses; no licence or research values inferred from memory."""
import json, hashlib, urllib.request, re, datetime
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from harness import copy_licence
from harness.typed_routes import ROUTES

registry = {}
folder=Path('registry/typed_source_licences')
folder.mkdir(exist_ok=True)
for pid,slug,file in [
    ('26819227','sglt2-primary-prevention-hf','pmc_26819227_fulltext.txt'),
    ('29526832','sglt2-primary-prevention-hf','records.json'),
    ('33026243','sglt2-primary-prevention-hf','records.json'),
    ('34711976','dapagliflozin-hfpef-hosp','records.json')]:
    url=f'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:{pid}%20AND%20SRC:MED&resultType=core&format=json'
    saved=folder/(pid+'.europepmc.json')
    raw=saved.read_bytes() if saved.exists() else urllib.request.urlopen(url,timeout=60).read()
    rec=json.loads(raw)['resultList']['result']
    assert len(rec)==1 and rec[0]['id']==pid
    rec=rec[0]
    evidence=folder/(pid+'.europepmc.json')
    evidence.write_bytes(raw)
    lic=rec.get('license','')
    if lic.lower().startswith('cc'):
        kind='CC_RESTRICTED' if any(x in lic.lower() for x in ('nc','nd','sa')) else 'CC'
    elif rec.get('isAuthorManuscript')=='Y':
        kind='PMC_AUTHOR_MANUSCRIPT'
    else:
        kind='NOT_OPEN'
    ref=f'cache/{slug}/{file}'
    registry[pid]=dict(document_ref=ref,document_sha256=hashlib.sha256(Path(ref).read_bytes()).hexdigest(),
                       license=lic,isOpenAccess=rec.get('isOpenAccess'),pmcid=rec.get('pmcid'),
                       copy_licence=kind,source_url=url,retrieved=datetime.date.today().isoformat(),
                       response_ref=evidence.as_posix(),response_sha256=hashlib.sha256(raw).hexdigest())
    print(pid,lic,kind,rec.get('isOpenAccess'),flush=True)
for (slug,outcome,pid),selector in ROUTES.items():
    if selector.get('abstract') or selector.get('route')=='aact_abstract' or selector.get('file'):
        continue
    ref=f'cache/{slug}/ft_{pid}.txt'
    raw=Path(ref).read_bytes()
    text=raw.decode('utf-8')
    kind,statement=copy_licence.classify_permissions(text)
    permission=re.search(r'<permissions>.*?</permissions>',text,re.S)
    assert permission and copy_licence.typed_may_read(kind)
    registry[pid]=dict(document_ref=ref,document_sha256=hashlib.sha256(raw).hexdigest(),
                       copy_licence=kind,evidence_span=permission.group(),copy_statement=statement)
ref='outputs/handover/in3/aact/reported_event_totals.txt'
url='https://aact.ctti-clinicaltrials.org/landing'
raw=urllib.request.urlopen(url,timeout=60).read()
p=folder/'aact_terms.html'
p.write_bytes(raw)
registry['AACT']=dict(document_ref=ref,document_sha256=hashlib.sha256(Path(ref).read_bytes()).hexdigest(),
                      source_rule='AACT_PUBLIC_REGISTRY',source_url=url,response_ref=p.as_posix(),
                      response_sha256=hashlib.sha256(raw).hexdigest(),
                      rationale='AACT public ClinicalTrials.gov registry export; structured registry data, not journal prose.')
Path('registry/typed_source_licences.json').write_text(json.dumps(registry,indent=2)+'\n',encoding='utf-8',newline='\n')
