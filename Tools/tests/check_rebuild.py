"""Check tested tool prerequisites, intentionally no shell or Unreal launch."""
from pathlib import Path
import sys
q=Path(__file__).resolve().parents[2]
p=q/'Tools/rebuild.py';assert p.is_file(),'missing single build command'
import subprocess
r=subprocess.run([sys.executable,str(p),'--help'],capture_output=True,text=True)
assert r.returncode==0 and all(x in r.stdout for x in ('--cache','--stage','--root'))
print('Content rebuild CLI help complete')
