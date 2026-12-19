"""One stable application root for handheld props, survey map and rigging checks."""
from pathlib import Path
import sys,json,numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/coast'))
import mesh
from library import Library,block

def load(p):
    p=Path(p);magic,n,m,flags=np.fromfile(p,'<u4',4)
    assert magic==0x314d5349 and n>0 and m>0 and flags==0
    assert p.stat().st_size==16+72*int(n)+12*int(m)
    v=np.memmap(p,mode='r',dtype='<f4',offset=16,shape=(int(n),18))
    t=np.memmap(p,mode='r',dtype='<u4',offset=16+int(n)*72,shape=(int(m),3))
    return v,t

class Assets(Library):
    def __init__(self,d):
        d=Path(d);d.mkdir(exist_ok=True,parents=True);super().__init__(d)
    def add(self,name,mat,p,t,uv=None,uv1=None,c=None,n=None,nanite=False,collision=False):
        assert name.startswith('SM_') and name not in self.meshes
        count=mesh.encode(self.d/(name+'.bin'),p,t,uv=uv,uv1=uv1,c=c,n=n)
        self.mesh(name,mat,nanite,collision);print(name,*count,flush=True)
    def join(self,other):
        import shutil
        data=json.loads((other/'manifest.json').read_text())
        for k,items in data.items():
            target=getattr(self,k)
            for i in items:
                assert i['name'] not in target
                target[i['name']]=i
                if 'file'in i:
                    source=(other/i['file']).resolve();target=(self.d/i['file']).resolve()
                    if source!=target:shutil.copyfile(source,target)
