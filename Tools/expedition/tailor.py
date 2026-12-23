"""The fourth bowl and washhouse. Offline: python -IB tailor.py INPUT OUTPUT.

Requires NumPy, Pillow and SciPy. worker_sources.json pins the graphical data in
INPUT/scaffold from MPFB (MakeHuman Team, CC0 1.0; see LICENSE.md section C).
No add-on, clothing pack, material, photo or donor script is loaded.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))


def manifest():
    blob=Path(__file__).with_name('worker_sources.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!='4bf5b0410bd6906f02faa9e6edd24ada1105fa649275561b15273fd1328d2211':
        raise ValueError('Unverified scaffold manifest')
    book=json.loads(blob)
    return book['grant']+book['art']


def acquire(root):
    # Download only the graphical inputs and the two notices at a fixed
    # revision. A damaged pre-existing input fails instead of being replaced.
    from urllib.request import urlopen
    for item in manifest():
        path=root/'scaffold'/item['path']
        if path.exists():continue
        with urlopen(item['url'],timeout=60)as src:data=src.read(item['size']+1)
        if len(data)!=item['size'] or hashlib.sha256(data).hexdigest()!=item['sha']:
            raise ValueError('Unexpected graphic: '+path.name)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(data)
    load(root)


def load(root):
    files={}
    for item in manifest():
        f=root/'scaffold'/item['path']
        data=f.read_bytes()
        if hashlib.sha256(data).hexdigest()!=item['sha'] or len(data)!=item['size']:
            raise ValueError('Unverified scaffold item: '+f.name)
        files[f.name]=f
    return files


def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


class Pattern:
    """Measure the dressed figure from the MPFB cage. Keep only head and hands."""
    def __init__(self,files,neri):
        self.neri=neri
        self.name='Neri' if neri else 'Senn'
        self.rng=np.random.default_rng(413 if neri else 928)
        points=[];faces={}
        for l in files['base.obj'].read_text().splitlines():
            q=l.split()
            if not q:continue
            if q[0]=='v':points.append(q[1:])
            if q[0]=='g':group=faces.setdefault(q[1],[])
            if q[0]=='f':group.append([int(a.split('/')[0])-1 for a in q[1:]])
        morph=[.06,.22,.11] if neri else [.56,.10,.13]
        v=np.array(points,float)
        for origin,alpha in zip(['african','asian','caucasian'],morph):
            target=origin+('-female' if neri else '-male')+'-old.target.gz'
            delta=np.loadtxt(files[target]);v[delta[:,0].astype(int)]+=alpha*delta[:,1:]
        # MPFB X points left, Y up, Z forward. The XYZ conversion is a reflection.
        v=v[:,[2,0,1]]*[.1,-.1,.1]
        g=json.loads(files['basemesh_vertex_groups.json'].read_bytes())
        def centroid(group):
            return v[np.concatenate([np.arange(a,b+1) for a,b in g[group]])].mean(0)
        rig=json.loads(files['rig.game_engine.json'].read_bytes())
        self.names=[];self.parents=[];self.J={'Root':np.zeros(3)}
        v[:,2]-=v[:13380,2].min()
        x,y,z=v.T
        scale=(1.824 if neri else 1.627)/z[:13380].max()
        # Preserve the skull and fingers when shortening the stride.
        z[:]=z*scale+.022
        neck=centroid('joint-neck')[2]
        z[:]+=(z-neck)*ramp(neck-.07,neck+.05,z)*((1.015 if neri else .976)/scale-1)
        x*=.985 if neri else 1.066
        y*=.984 if neri else 1.094
        # Bring feet toward a useable neutral stance, preserve shoe widths.
        y-=np.sign(y)*ramp(.82,.12,z)*(.091 if neri else .072)
        x-=centroid('joint-l-ankle')[0]+.046
        while len(self.names)<len(rig):
            for k,entry in rig.items():
                parent=entry['parent']
                if k not in self.names and (not parent or parent in self.names):
                    self.names.append(k);self.parents.append(self.names.index(parent) if parent else -1)
                    if parent:self.J[k]=centroid(entry['head']['cube_name'])
        for side in ['r','l']:
            center=centroid('joint-'+side+'-eye')
            center[2]-=.00045 if neri else .00195
            for name in ['lid_upper_','lid_lower_','brow_']:
                self.names.append(name+side);self.parents.append(self.names.index('head'))
                self.J[name+side]=center+([-.018,0,.018] if name=='brow_' else [-.001,0,-.00095])
        for side in ['r','l']:
            self.names.append('eye_'+side);self.parents.append(self.names.index('head'))
            self.J['eye_'+side]=centroid('joint-'+side+'-eye')
            self.J['eye_'+side][2]-=.00045 if neri else .00195
        self.weights=np.zeros((len(v),len(self.names)))
        for k,items in json.loads(files['weights.game_engine.json'].read_bytes())['weights'].items():
            if items:
                rows=np.array(items);self.weights[rows[:,0].astype(int),self.names.index(k)]=rows[:,1]
        self.eye=centroid('joint-r-eye');self.chin=centroid('joint-jaw')
        self.v=v;self.faces=faces;self.groups=g
        self.h=z[:13380].max()
        self.pieces=[]

    def one(self,key):
        a=np.zeros(len(self.names));a[self.names.index(key)]=1
        return a


def build(root,out):
    import tailor_mesh as mesh
    import tailor_paint as paint
    import tailor_portrait as portrait
    import tailor_work as work
    import lockkeeper
    import baker
    import stallkeeper
    import porter
    files=load(root)
    out.mkdir(exist_ok=True,parents=True)
    for neri in (False,True):
        a=Pattern(files,neri)
        work.trousers(a);work.body(a)
        portrait.hands(a);portrait.portrait(a)
        mesh.save(a,out);paint.atlas(a,out)
    lockkeeper.dress(root,out)
    baker.dress(root,out)
    stallkeeper.dress(root,out)
    porter.dress(root,out)


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: tailor.py --acquire INPUT | tailor.py INPUT OUTPUT')
    if sys.argv[1]=='--acquire':acquire(Path(sys.argv[2]))
    else:build(Path(sys.argv[1]),Path(sys.argv[2]))
