import subprocess, sys
from pathlib import Path
args = ['-q','-p','no:cacheprovider','tests/','-k','v15c or tocilizumab or conversion or licence','--basetemp=.codex_logs/covacta_required_temp2']
code = "import faulthandler,pytest; faulthandler.dump_traceback_later(90, repeat=True); raise SystemExit(pytest.main(" + repr(args) + "))"
with open('.codex_logs/covacta_required_diagnostic.log','w',encoding='utf8') as log:
    process = subprocess.Popen([sys.executable,'-u','-c',code],stdout=log,stderr=subprocess.STDOUT)
    try:
        status = process.wait(timeout=240)
    except subprocess.TimeoutExpired:
        process.kill(); process.wait(); status=124
        log.write('\nBLOCKED: required selection exceeded 240-second diagnostic bound.\n')
Path('.codex_logs/covacta_required_exit.txt').write_text(str(status),encoding='utf8')
print('required selection exit:',status)
