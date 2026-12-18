"""Survey pitch. Endpoints, transfer steps, contacts and rope outside rock."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from traverse import Thread
from assets import load
p,bed=map(Path,sys.argv[1:]);m=json.loads((p/'manifest.json').read_text());q={v['name']:v for v in m['meshes']};t=Thread();g=Field(bed)
for i,(a,b)in enumerate(t.pitches):
    start,end=t.points[[a,b]];f=t.d[a,:2];r=t.right[a];root=start[:2]
    for tag in ('Pitch','Line'):
        name='SM_'+tag+str(i);assert name in q,name+' is absent'
        v,tri=load(p/q[name]['file']);assert np.isfinite(v).all() and len(tri)>1500
        assert np.min(np.linalg.norm(v[:,3:6],axis=1))>.99
        if tag=='Pitch':
            assert q[name]['mat']=='M_Rindstone' and q[name]['nanite']
            assert np.ptp(v[:,1])>2.65 and np.ptp(v[:,2])>end[2]-start[2]
        else:
            assert q[name]['mat']=='M_SurveyMetal'
            # The line is a separate braided surface, and should never emerge
            # from the bare rock. Exclude its inlet and outlet (belay points).
            sel=v[(v[:,2]>1.0)&(v[:,2]<end[2]-start[2]-.34)]
            p0=root+sel[:,0:1]*f+sel[:,1:2]*r
            z=g.surface(p0)[0];diff=start[2]+sel[:,2]-z
            assert np.percentile(diff,1)>.04,('line below surface',i,np.min(diff))
            assert np.max(sel[:,1])<.77 and np.min(sel[:,1])>.28
    posed=np.loadtxt(p/f'pitch{i}.csv',delimiter=',',skiprows=1)
    boot=posed[:,0:3];hands=posed[:,3:6]
    assert np.all(np.diff(boot[:,2])>0) and len(boot)>14
    assert np.max(np.diff(boot[:,2]))<.304 and np.max(np.diff(boot[:,0]))<.41
    assert np.max(abs(boot[:,1]))<.29 and np.mean(np.abs(hands[:,1]))<.35
    assert np.mean(hands[:,2]-boot[:,2])>1.18
    assert np.max(np.linalg.norm(np.diff(hands,axis=0),axis=1))<.87
    print('Pitch',i,'pairs',len(boot),'rising',round(boot[-1,2],2),'line air',round(min(diff),3))
