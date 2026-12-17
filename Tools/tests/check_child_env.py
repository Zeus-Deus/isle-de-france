"""Rebuild launched under another Python app must not import its site-packages.
Actually run a CLI child under a conflicting import directory. Never change
the caller's path or touch the global environment.
"""
from pathlib import Path
import sys,tempfile,os,subprocess
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as temp:
    other=Path(temp); (other/'numpy.py').write_text("raise RuntimeError('foreign host imported')\n")
    code='import sys; sys.path.insert(0,"Tools"); import rebuild; rebuild.run("tests/check_shore")'
    r=subprocess.run([sys.executable,'-c',code],cwd=root,env={**os.environ,'PYTHONPATH':str(other)},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if r.returncode:print(r.stdout[-790:])
    assert r.returncode==0 and 'Shore profile' in r.stdout,'foreign interpreter search path reached child'
print('Procedural child imports from the selected Python, not the parent application')
