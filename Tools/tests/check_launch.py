"""Published controls and device-free play entry points for the Linux build."""
from pathlib import Path
import sys,os,subprocess
root=Path(__file__).resolve().parents[2]
for file in ('play.sh','editor.sh','build.sh','package.sh'):
    p=root/file
    assert p.is_file() and os.access(p,os.X_OK),file
    subprocess.run(['bash','-n',str(p)],check=True)
for file in ('play.sh','editor.sh'):
    cmd=subprocess.run([str(root/file),'--check'],cwd=Path.home(),capture_output=True,text=True,timeout=12)
    assert cmd.returncode==0,(cmd.stdout,cmd.stderr)
    assert 'Morne.uproject' in cmd.stdout and '5.9' in cmd.stdout
print('Linux launch preflight outside the project: OK')
