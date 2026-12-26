from pathlib import Path
import subprocess, sys, json, difflib
root = Path(__file__).resolve().parents[1]
paths = ["harness/typed_routes.py", "registry/provenance_hand_entered.json", "tests/test_extract_b1_typed.py"]
saved = {p: (root / p).read_bytes() for p in paths}
try:
    p = root / paths[0]
    text = p.read_text(encoding="utf-8")
    marker = '    ("sglt2-ckd-progression", "Diabetic ketoacidosis", "36331190"): {'
    route = (root / ".codex_logs/b1_row7_route.txt").read_text(encoding="utf-8")
    assert marker in text
    p.write_text(text.replace(marker, route + marker), encoding="utf-8")
    p = root / paths[1]
    data = json.loads(p.read_text(encoding="utf-8"))
    data["rows"].remove("served|probiotics-aad-prevention|Serious adverse events|PMID 34541475")
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    p = root / paths[2]
    text = p.read_text(encoding="utf-8")
    text = text[:text.index("def test_row7_remains_hand_entered_and_served():")]
    text += (root / ".codex_logs/b1_row7_tests.txt").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    patch = "".join("".join(difflib.unified_diff(saved[p].decode().splitlines(True), (root/p).read_text(encoding="utf-8").splitlines(True), fromfile="a/"+p, tofile="b/"+p)) for p in paths)
    (root / ".codex_logs/b1_commit_b.patch").write_text(patch, encoding="utf-8")
    (root / ".codex_logs/b1_commit_b_files.txt").write_text("\n".join(paths)+"\n", encoding="utf-8")
    targets = sorted(set(str(p.relative_to(root)).replace("\\", "/") for pattern in ["test_extract*.py", "test_m2_battery.py", "test_provenance*.py"] for p in (root/"tests").glob(pattern)))
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short", "--basetemp=.codex_logs/pytest_b1_b", *targets]
    with (root/".codex_logs/b1_split_tests.txt").open("a",encoding="utf-8") as log:
        log.write("\nCommit B candidate (temporary; Git commits blocked)\nCommand: " + " ".join(cmd) + "\n")
        log.flush()
        result = subprocess.run(cmd, cwd=root, stdout=log, stderr=subprocess.STDOUT)
        log.write("\nExit code: " + str(result.returncode) + "\n")
    print("Commit B candidate exit:", result.returncode)
finally:
    for p, content in saved.items(): (root/p).write_bytes(content)
    print("Restored commit A candidate")
