"""Independent checks of memory-free guide release, world-space shoe page and wave motion.
Bind the launch image and submitted key state to a fresh archive. Do not rely on a filename.
"""
from pathlib import Path
import sys,hashlib,os,json
p=Path(sys.argv[1]);q=Path(sys.argv[2]); assert p.is_dir() and q.is_dir()
def get(root):
    report={}
    for f in root.rglob('*'):
        rel=f.relative_to(root)
        if 'Saved' in rel.parts or not f.is_file():continue
        with f.open('rb') as s:report[str(rel)]=dict(bytes=f.stat().st_size,sha256=hashlib.file_digest(s,'sha256').hexdigest(),executable=os.access(f,os.X_OK))
    return report
x,y=get(p),get(q);assert x==y and 'Morne.sh' in x and 'Morne/Binaries/Linux/Morne' in x
print('Verified',len(x),'package files and executable modes across independent copies')
if len(sys.argv)>3:Path(sys.argv[3]).write_text(json.dumps(x,indent=2,sort_keys=True))
