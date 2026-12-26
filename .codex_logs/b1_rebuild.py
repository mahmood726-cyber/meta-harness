import os, subprocess, concurrent.futures, json
from pathlib import Path
slugs = ["dapagliflozin-hfpef-hosp", "esketamine-trd-madrs", "glp1-ra-mace-t2d", "melatonin-primary-insomnia-sol", "probiotics-aad-prevention", "sglt2-ckd-progression", "sglt2-primary-prevention-hf"]
def run(slug):
    env=dict(os.environ, CAPTAIN_DATA_ONLY="1")
    with Path(f".codex_logs/b1_build_{slug}.txt").open("w", encoding="utf8") as f:
        result=subprocess.run(["python", "scripts/build_topic_recorded.py", slug, "--now", "2026-09-11"],env=env,stdout=f,stderr=subprocess.STDOUT)
    return slug, result.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    results=dict(pool.map(run,slugs))
Path(".codex_logs/b1_build_results.json").write_text(json.dumps(results,indent=2),encoding="utf8")
print(results)
