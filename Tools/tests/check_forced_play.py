"""An explicit -game test may not silently select a stale staged West Shore binary."""
from pathlib import Path
import subprocess,os
p=Path(__file__).resolve().parents[2]
env={**os.environ,'MORNE_EDITOR_GAME':'1'}
x=subprocess.run([p/'play.sh','--check'],cwd=p,env=env,text=True,capture_output=True,check=True)
assert '(game mode)' in x.stdout and '/Builds/Linux' not in x.stdout,x.stdout
no=subprocess.run([p/'play.sh','--check'],cwd=p,env={**env,'UE_ROOT':str(p/'EngineNotInstalledHere')},capture_output=True,text=True)
assert no.returncode and 'Missing UE' in no.stderr
print('Explicit editor check verifies the editor path, including if a package exists')
