import os
import subprocess
from pathlib import Path
paths = ["tests/test_b1_r2.py", "tests/test_extract_b1_typed.py", "tests/test_extract_class.py", "tests/test_extract_values.py", "tests/test_regex_freeze.py", "tests/test_m2_battery.py", "tests/test_provenance_census.py"]
command = ["python", "-m", "pytest", "-q", *paths, "--basetemp", "./.codex_logs/pt"]
with Path(".codex_logs/b1_r2_tests.txt").open("a", encoding="utf-8", newline="\n") as log:
    log.write("\nFINAL VERIFICATION ROUND 2\n" + " ".join(command) + "\n")
    log.flush()
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUTF8="1"))
print(result.returncode)
raise SystemExit(result.returncode)
