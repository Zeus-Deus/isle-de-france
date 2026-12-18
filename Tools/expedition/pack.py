"""Package the artist's tread centre, belay sections and planted landscape.
All transforms use the same metre-to-centimetre conversion as ShoreWorkshop.
"""
from pathlib import Path
import sys,json,struct,hashlib,math
import numpy as np
from assets import load

BASE=Path(__file__).resolve().parents[2]

def layout(directory,bed,stands=()):
    directory.mkdir(exist_ok=True,parents=True)
    art=json.loads((bed/'manifest.json').read_text())
    trail=json.loads((bed/'trail.json').read_text());q=np.asarray(trail['line']);climbs=np.asarray(trail['scrambles'])
    fixed=[item['name']for item in art['meshes'] if item['name'].startswith('SM_SpurBed')]
    assert len(fixed)>3 and np.isfinite(q).all() and len(q)>1500
    items=[];cylinders=[]
    for sub in stands:
        data=json.loads((sub/'placement.json').read_text())
        assert not data['solids'];items+=data['stands'];cylinders+=data.get('clearing',[])
    # The route and the art must be published together. Reject a partial
    # inventory instead of booting with a missing reach or non-solid slope.
    raw=bytearray(struct.pack('<6I',0x32524d4c,len(q),len(climbs),len(fixed),len(items),len(cylinders)))
    raw+=(q*100).astype('<f4').tobytes()+climbs.astype('<i4').tobytes()
    def name(k):
        assert k.startswith('SM_') and 3<len(k)<48 and k.replace('_','').isalnum() and k.isascii()
        raw.extend(struct.pack('<48s',k.encode()))
    for k in fixed:name(k)
    for g in items:
        name(g['mesh']);v=np.array(g['poses'],dtype='<f4');n=len(v)
        assert 0<n<=100000 and v.shape==(n,9) and np.isfinite(v).all() and np.min(v[:,6:])>.001
        raw+=struct.pack('<iiiii',n,int(g['cull']),g['shadow'],g['trace'],g['collision'])+v.tobytes()
    if cylinders:
        walls=np.asarray(cylinders,dtype='<f4');assert walls.shape==(len(cylinders),3) and np.isfinite(walls).all() and min(walls[:,2])>.01
        raw+=(walls*100).astype('<f4').tobytes()
    f=directory/'Spur.trail';f.write_bytes(raw)
    print('Route / fixed / stands / poses / roots',len(q),len(fixed),len(items),sum(len(s['poses'])for s in items),len(cylinders),len(raw),hashlib.sha256(raw).hexdigest())

if __name__=='__main__':layout(Path(sys.argv[1]),Path(sys.argv[2]),[Path(p)for p in sys.argv[3:]])
