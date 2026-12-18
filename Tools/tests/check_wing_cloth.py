"""Read the actual moving sleeves in bag space. The packed sail is entirely
inside the shell bound and its handle block. A separating axis for each face
is stronger than a single arm-centre measurement or a screenshot silhouette."""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
p,sail,kit=map(Path,sys.argv[1:]);m=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'wing.csv').open()));assert len(q)==m['frames'] and m['route']=='downwind'
assert 'lower00' in q[0] and 'upper00' in q[0],'missing actual sleeve transforms'
bag,_=load(sail/'SM_SailBag.bin');g=bag[:,:3].astype(float)*100
above=g[g[:,2]>30.5];assert len(above)>100
parts=[load(kit/(key+'.bin'))for key in ('SM_LoadArm','SM_ReachSleeve')]
for name,(mesh,t) in zip(('lower','upper'),parts):
    closest=[(1.e6,0)]*3
    for row in q:
        if row['pickup']!='1':continue
        mat=np.array([float(row[name+str(i)+str(j)])for i in range(3)for j in range(4)]).reshape(3,4)
        assert abs(np.linalg.det(mat[:,:3])-1.)<.0001
        v=mesh[:,:3].astype(float)*100@mat[:,:3].T+mat[:,3]
        for k,b in enumerate((g[g[:,2]<=30.5],above,g)):
            lo,hi=b.min(0),b.max(0)
            # Six faces of the bounding box, tested over all vertices of a
            # triangle at once. No geometry inside an individual box passes.
            gaps=np.maximum(v[t].min(1)-hi,lo-v[t].max(1));d=gaps.max(1).min()
            if d<closest[k][0]:closest[k]=(float(d),int(row['frame']))
    print(name,'minimum envelope clearance cm (body, handle, whole) / frame',closest)
    assert all(.05<d<150 for d,i in closest),'sleeve not separated from packed wing'
