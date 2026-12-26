from pathlib import Path
import os
import subprocess
import sys
patterns = ['test_extract*.py', 'test_b1_r2.py', 'test_b1_known_limits.py', 'test_regex_freeze.py', 'test_m2_battery.py', 'test_provenance*.py']
paths = sorted({str(p).replace('\\', '/') for pattern in patterns for p in Path('tests').glob(pattern)})
assert all(Path(p).is_file() for p in paths)
command = [sys.executable, '-m', 'pytest', '-q', *paths, '--basetemp', './.codex_logs/pt3']
with Path('.codex_logs/b1_r3_tests.txt').open('a', encoding='utf-8', newline='\n') as log:
    log.write(' '.join(command) + '\n'); log.flush()
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUTF8='1'))
print('pytest exit:', result.returncode)
raise SystemExit(result.returncode)
