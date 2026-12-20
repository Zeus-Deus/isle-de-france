"""Physical separation of the sliding heat shield, moving dogs and freight.
Usage: check_hatch_fit.py STONE IRON HATCH_TRACE (check_brake_hatch output).
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from check_brake_fit import load,Tree


def check(stone,iron,trace):
    p,f=load(iron,'FreightHatch');gate=Tree(p,f)
    a,b,c=p[f].transpose(1,0,2)
    assert np.min(np.linalg.norm(np.cross(b-a,c-a),axis=1))>1.e-10
    assert p[:,2].min()>.0004 and p[:,2].max()>.3
    assert p[:,1].max()>.24 and p[:,1].min()<-.24
    bodies={k:load(iron,k) for k in ('FreightFrame','FreightFork','FilterSling','ClayDisc')}
    bodies['Undercroft']=load(stone,'Undercroft')
    actors={k:Tree(*x)for k,x in bodies.items()}
    rows=np.loadtxt(trace);assert np.isfinite(rows).all() and rows.shape[1]==9
    for n in (1,2):
        trip=rows[rows[:,0]==n];assert set(trip[:,2])=={3,4,5} and set(trip[:,3])=={0,n}
        assert np.all(np.diff(trip[:,1])==1)
        shut=0;free=0
        for _,frame,job,count,time,X,Y,Z,D in trip:
            gate.move(p+[X,Y,Z]);move=[D,Y,-2.514]
            actors['FreightFork'].move(bodies['FreightFork'][0]+move)
            if Z==-2.514:shut+=1
            if Z>-2.34:free+=1
            def clear(name):
                contacts,i,j=gate.against(actors[name])
                assert not contacts,(name,n,frame,time,contacts,gate.p[f[i]].mean(0),actors[name].p[actors[name].t[j]].mean(0))
            for k in ('FreightFrame','FreightFork','Undercroft'):clear(k)
            if count:
                for name,h in [('FilterSling',0.),('ClayDisc',.022),('ClayDisc',.068)][:int(count)+1]:
                    actors[name].move(bodies[name][0]*[-1.,-1.,1.]+move+[0.,0.,h]);clear(name)
        assert min(shut,free)>80
        print(n,len(trip),'samples: closed',shut,'wide',free,'no contacts')


if __name__=='__main__':check(*map(Path,sys.argv[1:]))
