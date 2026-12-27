"""Run the authorized single-topic builder without its whole-worktree git status.

Only execution-record metadata is adapted. Analysis, rendering and gates are unchanged.
The execution record explicitly describes the named-path scope (never whole-tree CLEAN).
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import execution_record

slug = "dpp4-mace-t2d"
rd = f"docs/reviews/{slug}"
names = [f"{rd}/{n}" for n in ("index.html", "review.json", "manifest.json", "CERTIFICATE.json",
                                      "REPRODUCTION.json", "EXECUTION_RECORD.json")]
tokens = ["m" + hashlib.sha1(f"{slug}|{role}|mh-blind-v1".encode()).hexdigest()[:8]
          for role in ("harness", "comparator")]
outputs = names + [f"docs/m/{t}/index.html" for t in tokens] + ["docs/index.html", "registry/blind_map.json"]
scope = outputs + ["regex_layer/specs.py", "scripts/recover_dpp4_hhf.py", "tests/test_fix114_hhf.py",
                   f"cache/{slug}/verified_effects.json", "docs/ratchet_acknowledgements.json", "docs/result_changes.json"]
backup = ROOT / ".codex_logs/fix114_before_build"
for name in outputs:
    p = ROOT / name
    if p.is_file():
        dst = backup / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            dst.write_bytes(p.read_bytes())


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def scoped_git_state():
    dirty = git("diff", "--name-only", "HEAD", "--", *scope).splitlines()
    untracked = git("ls-files", "--others", "--exclude-standard", "--", *scope).splitlines()
    return {"generating_commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "tree_state": "SCOPED_DIRTY" if dirty or untracked else "SCOPED_CLEAN",
            "dirty_paths": sorted(set(dirty + untracked)), "inspection_scope": scope,
            "whole_tree_inspected": False,
            "meaning": "Named-path inspection only, per user instruction; no whole-tree cleanliness claim."}


execution_record.git_state = scoped_git_state
os.environ["AACT_DIR"] = "F:/AACT-storage/AACT/2026-08-30"
sys.argv = ["scripts/build_topic_recorded.py", slug, "--now", "2026-09-11"]
with (ROOT / ".codex_logs/fix114_rebuild.txt").open("w", encoding="utf-8") as log:
    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        print("Authorized builder; execution_record.git_state uses named paths only.")
        runpy.run_path(sys.argv[0], run_name="__main__")
