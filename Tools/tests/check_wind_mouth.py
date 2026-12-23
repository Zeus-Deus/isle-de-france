"""check_wind_mouth.py COURT GLASS_ART ROUTE. Geometry, not an airflow solver.
A real second inlet with a gate, worn wheel stops and a strip of sewn linen.
"""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_wind_court import room, load, parts, sees, support, distances, within, linked
from check_wind_line import headroom, limits, conflicts


PIVOT=np.array([83.175,-14.73,2.795])


def bundle(path):
    groups=[]
    entries=json.loads((path/'manifest.json').read_text())['meshes']
    for key in ('EastThroat','EastGate','EastTell'):
        name='SM_'+key
        assert (path/(name+'.bin')).is_file(),('no working inlet',name)
        assert [x for x in entries if x['name']==name]==[
            dict(name=name,file=name+'.bin',mat='M_SurveyMetal',nanite=False,collision=False)]
        v,t=load(path/(name+'.bin'))
        assert len(t)<25000 and len(np.unique(t))==len(v)
        if key=='EastTell':assert (v[:,13]>.92).sum()>120 and (v[:,14]>.3).sum()>120
        g=parts(v,t)
        assert not conflicts(np.concatenate(g)),('co-directed overlap',name)
        groups.append(g)
    return groups


def scene(art,glass,route):
    port,grid,tip=bundle(art)
    walls,_=room(glass)
    boxes=np.array([line.split()[1:] for line in route.read_text().splitlines() if line.startswith('area ')],float)
    assert len(boxes)==20
    fixed=np.concatenate(port);slide=np.concatenate(grid);flag=np.concatenate(tip)
    stone=within(walls,[83.,-15.91,2.08],[83.85,-13.51,3.54])
    v,t=load(art/'SM_WindRail.bin');rail=within(v[t,:3].astype(float),[82.,-15.4,2.9],[83.6,-14.,3.4])
    support(port,np.concatenate((stone,rail)))
    support(grid);support(tip)
    headroom(fixed,boxes);headroom(slide,boxes)
    for s in (-1,1):
        # The leading rim bottoms on a replaceable shoe, not mid-rail.
        p=np.array([82.847,-14.73+s*.217,3.036]);h=distances(fixed,p,p+[1,0,0])
        assert abs(min(h[h>0.])-.036)<.00001,'slips past the stop'
    assert not len(within(fixed,[75.,-15.05,2.539],[82.78,-14.41,2.849]))
    assert not len(within(fixed,[82.47,-15.,2.868],[82.8829,-14.45,3.076]))
    assert not conflicts(np.concatenate((fixed,rail)))
    closed=np.concatenate((fixed,slide));open_gate=np.concatenate((fixed,slide+[0.,0.,.052]))
    # Air can turn the corner into all three slots. Closed is not just
    # a different tint: every one of these rays must hit the sliding leaf.
    flow=0
    for y in np.linspace(-15.053,-14.407,11):
        elbow=np.array([83.43,y,2.71])
        assert sees(fixed,elbow,elbow+[0.,0.,.457])
        for z in (2.598,2.702,2.806):
            for dz in (-.016,0.,.016):
                b=np.array([83.43,y,z+dz]);a=b-[.57,0.,0.]
                assert sees(open_gate,a,b) and not sees(closed,a,b),('blade',y,z,dz)
                flow+=1
    # Both slides remain borne in their own channels. No overlap with
    # the fixed grille between the guides or with the passing basket.
    for dz in np.linspace(0.,.052,9):
        pane=slide+[0.,0.,dz];support([pane],fixed)
        lo,hi=limits(pane);assert lo[0]>83.19 and hi[0]<83.35
        assert not len(within(fixed,[lo[0]+1.e-5,-15.08,lo[2]],[hi[0]-1.e-5,-14.38,hi[2]]))
        assert not conflicts(np.concatenate((pane,fixed)))
    hull=np.concatenate((fixed,open_gate,stone,rail))
    x=[]
    for theta in np.linspace(0.,.69,21):
        f=flag@Rotation.from_euler('y',theta).as_matrix().T+PIVOT
        headroom(f,boxes);lo,hi=limits(f);assert lo[0]>82.93 and lo[2]>2.52 and hi[2]<2.90
        assert hi[0]<83.201
        x.append(lo[0]);support([f],fixed)
        # Leave the axle journal in place; the tail below the hem must
        # never run through its housing or the moving guides.
        tail=within(f,lo-.001,[hi[0]+.001,hi[1]+.001,PIVOT[2]-.039]);a,b=limits(tail)
        assert not len(within(hull,a-.001,b+.001))
        witness=tail[tail[:,:,2].mean(1).argmin()].mean(0)
        assert sees(hull,[81.92,-13.19,1.94],witness)
        assert sees(hull,[82.23,-15.46,1.94],witness)
    assert x[0]-x[-1]>.111
    print(flow,'streams open then blocked, two wheel seats, guide contact and moving cloth mm',round(1000*(x[0]-x[-1]),2))


if __name__=='__main__':scene(*map(Path,sys.argv[1:]))
