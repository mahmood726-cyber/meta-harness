import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from harness.typed_routes import ROUTES

def diff(a,b,path=""):
    if type(a) is not type(b): return [{"path":path,"before":a,"after":b}]
    if isinstance(a,dict):
        out=[]
        for k in sorted(set(a)|set(b)):
            if k not in a:out.append({"path":path+"/"+k,"added":b[k]})
            elif k not in b:out.append({"path":path+"/"+k,"removed":a[k]})
            else:out+=diff(a[k],b[k],path+"/"+k)
        return out
    if a!=b:return [{"path":path,"before":a,"after":b}]
    return []
report=[]
for slug,outcome,pid in ROUTES:
    before=json.loads(Path(f".codex_logs/b1_before_{slug}.json").read_text(encoding="utf8"))
    after=json.loads(Path(f"docs/reviews/{slug}/review.json").read_text(encoding="utf8"))
    ob=next(o for o in before["outcomes"] if o["name"]==outcome)
    oa=next(o for o in after["outcomes"] if o["name"]==outcome)
    b=next(t for t in ob["trials"] if t["id"]=="PMID "+pid)
    a=next((t for t in oa["trials"] if t["id"]=="PMID "+pid),None)
    item={"slug":slug,"outcome":outcome,"pmid":pid,"status":"REFUSED" if a is None else "CONVERTED"}
    if a is None:
        item["refusal"]=next(t for t in oa["declared_absent_trials"] if t["id"]=="PMID "+pid)
        item["pool_before"]=ob.get("result");item["pool_after"]=oa.get("result")
    else:
        keys=("ai","n1i","ci","n2i","effect","ci_low","ci_high","scale")
        item["values"]={k:a[k] for k in keys if k in a}
        item["numbers_byte_identical"]=json.dumps({k:a.get(k) for k in keys})==json.dumps({k:b.get(k) for k in keys})
        item["study_effect_numbers_identical"]=all(a.get("study_effect",{}).get(k)==b.get("study_effect",{}).get(k) for k in ("effect_estimate","standard_error"))
        item["pool_result_identical"]=oa.get("result")==ob.get("result")
        item["pool_statistics_identical"]={k:v for k,v in (oa.get("result") or {}).items() if k != "harm_reporting_trials"} == {k:v for k,v in (ob.get("result") or {}).items() if k != "harm_reporting_trials"}
        item["diff"]=diff(b,a)
    report.append(item)
Path(".codex_logs/b1_row_diff.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
for x in report:print(x["pmid"],x["outcome"],x["status"],x.get("numbers_byte_identical"),x.get("pool_result_identical"),[d["path"] for d in x.get("diff",[])])
