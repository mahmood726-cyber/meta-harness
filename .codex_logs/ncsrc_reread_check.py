import hashlib
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from test_ncsrc_v15c import rows
from scripts.m2_pretriage import open_source
from harness.enforcement import DECISIONS_SHA256

results = []
for row in rows():
    source = open_source(row)
    assert source is not None, row["id"]
    text, ref, sha = source
    tokens = re.findall(r"(?<![\w.])[-+]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?(?![\w.])", text)
    checks = {}
    for key, value in row["served"].items():
        matches = [token for token in tokens if Decimal(token) == Decimal(str(value))]
        checks[key] = {"served": value, "source_tokens": sorted(set(matches)),
                       "literal_token_present": str(value) in matches,
                       "numeric_token_present": bool(matches)}
    results.append({"id": row["id"], "slug": row["slug"], "outcome": row["outcome"],
                    "served_baseline": "66219d315", "family_report_id": row.get("family_report_id"),
                    "source_ref": ref, "source_sha256": sha,
                    "licence_class": source.licence_class, "licence_statement": source.licence_statement,
                    "admissible": source.admissible,
                    "state": "RESOLVED" if source.admissible else "NOT_ADMISSIBLE_LICENCE",
                    "numbers": checks,
                    "all_served_numbers_verbatim": bool(checks) and all(c["literal_token_present"] for c in checks.values()),
                    "all_served_numbers_numeric_tokens": bool(checks) and all(c["numeric_token_present"] for c in checks.values())})
assert len(results) == 6
raw = (ROOT / "registry/v15c_decisions.json").read_bytes()
assert hashlib.sha256(raw).hexdigest() == DECISIONS_SHA256
summary = {"rows": len(results), "admissible": sum(r["admissible"] for r in results),
           "licence_refused": sum(not r["admissible"] for r in results),
           "all_numbers_verbatim": sum(r["all_served_numbers_verbatim"] for r in results),
           "all_numbers_numeric_tokens": sum(r["all_served_numbers_numeric_tokens"] for r in results)}
doc = {"summary": summary, "signed_decisions_sha256_unchanged": DECISIONS_SHA256,
       "check": "Literal matches require a complete numeric token. Numeric-token matches allow only decimal formatting differences, not rounding or arithmetic. Neither establishes endpoint/arm attribution.",
       "hardcode_disclosure": {"static": ["source ordering and D8 licence policy", "pre-enforcement revision and requested review names"],
                              "dynamic": ["served values and family links from named baseline review objects", "source text, licence statement and hashes from held files", "matches and summary counts calculated at runtime"]},
       "rows": results}
(ROOT / ".codex_logs/ncsrc_rereads.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
print(json.dumps(summary))
for r in results:
    print(r["id"], r["licence_class"], "verbatim", r["all_served_numbers_verbatim"], "missing", [k for k,v in r["numbers"].items() if not v["numeric_token_present"]])
