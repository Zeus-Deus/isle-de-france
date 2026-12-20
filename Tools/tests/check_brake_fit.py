"""Check exported freight against the exact motion at both gauges.
Usage: check_brake_fit.py STONE IRON TRACE (check_brake_rig output).
IRON is the sling and hoist together. All transforms in survey metres.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_neri_contact import Tree,mesh
from check_brake_bore import test as bore


def load(folder,key):
    p=folder/('SM_'+key+'.bin')
    assert p.is_file(),('missing part',key)
    v,f=mesh(p)
    assert np.unique(f).size==len(v) and np.isfinite(v).all()
    assert np.max(abs(np.linalg.norm(v[:,3:6],axis=1)-1.))<.001
    return v[:,:3].astype(float),f


def check(stone,iron,trace):
    bore(stone,iron)
    rows=np.loadtxt(trace);assert rows.shape[1]==27 and np.isfinite(rows).all()
    moving=['Tray','Rings','Fork','Wheel','Shoe','Line']
    data={n:load(iron,'Freight'+n) for n in moving+['Frame']}
    data.update({n:load(iron,n) for n in ['FilterSling','ClayDisc','SlingDock']})
    for key in ('MeasureStreet','Headworks','Undercroft'):
        v,f=load(stone,key);g=v[f]
        keep=(g.min(1)<[107.56,7.2,3.2]).all(1)&(g.max(1)>[105.76,5.51,-3.22]).all(1)
        data[key]=(v,f[keep])
    bodies={n:Tree(p,t) for n,(p,t) in data.items()}
    bodies['Other']=Tree(*data['ClayDisc']);bodies['Far']=Tree(*data['Line'])
    frame=data['Frame'][0];assert frame[:,0].min()>105.83
    assert frame[:,2].min()<=-3.52 and frame[:,2].max()>2.55
    # The upper and lower runs share a neutral rope. Its ends, the groove
    # centres and both knots are functional dimensions, not decorative marks.
    line=data['Line'][0];assert abs(line[:,2].min())<1.e-6 and abs(line[:,2].max()-1.)<1.e-6
    assert .006<np.linalg.norm(line[:,:2],axis=1).max()<.011
    tray=data['Tray'][0];top=tray[abs(tray[:,2])<1.e-7]
    for sign in (-1,1):
        bearing=top[np.abs(top[:,1]-sign*.071)<.021]
        assert len(bearing)>3 and bearing[:,0].min()<-.10 and bearing[:,0].max()>.126
    shoe=data['Shoe'][0];drum=data['Wheel'][0]
    assert abs(shoe[:,2].min()-np.max(np.hypot(drum[drum[:,0]<-.057,1],drum[drum[:,0]<-.057,2])))<.0002
    for n in ('Tray','Rings'):
        p=data[n][0]
        assert np.min(np.linalg.norm(p-[-.206,0.,.069],axis=1))<.001
    errors={};volume=[]
    def against(a,ids):
        for b in ids:
            count,i,j=bodies[a].against(bodies[b])
            if count and (a,b) not in errors:
                errors[a,b]=(int(tick),int(count),bodies[a].p[bodies[a].t[i]].mean(0).round(5),bodies[b].p[bodies[b].t[j]].mean(0).round(5))
    fixed=['SlingDock','Frame','MeasureStreet','Headworks','Undercroft']
    for amount in (1,2):
        trip=rows[rows[:,0]==amount];assert set(trip[:,2])==set(range(7))
        assert np.all(np.diff(trip[:,1])==2) and set(trip[:,3])=={0,amount}
        cast=trip[trip[:,3]>0.];assert cast[0,7]==1.326 and cast[-1,7]==-2.514
        assert np.max(np.linalg.norm(np.diff(cast[:,14:17],axis=0),axis=1))<.017
        assert np.max(abs(trip[:,23]+trip[:,24]-6.05))<1.e-6
        for row in trip:
            _,tick,job,count,age=row[:5];a,b,c,x,y,z=row[5:23].reshape(6,3)
            left,right,turn,gap=row[23:]
            for k,q in [('Tray',a),('Rings',b),('Fork',c)]:bodies[k].move(data[k][0]+q)
            for k,h,q in [('Line',left,a),('Far',right,b)]:
                rope=bodies[k].move(data['Line'][0]*[1.,1.,h]+[105.959,q[1],q[2]+.069])
                assert abs(rope.p[:,2].max()-2.50)<1.e-6
            axle=np.array([105.959,6.30,2.50])
            bodies['Wheel'].move(Rotation.from_rotvec([turn,0.,0.]).apply(drum)+axle)
            bodies['Shoe'].move(shoe+axle+[0.,0.,gap])
            against('Tray',fixed+['Fork','Rings']);against('Rings',fixed);against('Fork',fixed)
            against('Shoe',['Wheel']);against('Line',fixed);against('Far',fixed)
            if not count:continue
            live=['FilterSling','ClayDisc','Other'][:int(count)+1]
            for name,q in zip(live,(x,y,z)):
                p=data['ClayDisc' if name=='Other' else name][0]
                bodies[name].move(p*[-1.,-1.,1.]+q)
                against(name,fixed+['Tray','Fork','Line','Far','Rings'])
            # At any transfer position, the contact annulus must still
            # overlap at least one of the twin runners on both sides.
            rail=frame[abs(frame[:,2]+2.514)<2.e-6] if job==4 else np.empty((0,3))
            for sign in (-1,1):
                deck=top[abs(top[:,1]-.071*sign)<.021,0]+a[0]
                runs=[(deck.min(),deck.max())]
                if job==4:
                    bed=rail[abs(rail[:,1]-x[1]-.071*sign)<.021,0];runs.append((bed.min(),bed.max()))
                assert max(min(x[0]+.076,h)-max(x[0]-.076,l)for l,h in runs)>.034
            volume.append((tick,count,x[2]))
    print('proper intersections',errors,'loaded samples',len(volume),flush=True)
    assert not errors,errors
    print('Both manifests: full fall and return, guards, shoe, support across both seams.')


if __name__=='__main__':check(*(Path(x)for x in sys.argv[1:]))
