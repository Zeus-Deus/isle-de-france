"""Bind the working gantry to real seats, wheels, ceiling and room for heads.

check_wind_line.py COURT GLASS_ART ROUTE RIG. ROUTE is check_glass_path output;
RIG is check_wind_rig output. Use the complete, reopened artist mesh buffers.
"""
from pathlib import Path
import sys
import json
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_wind_court import read_art, room, load, DOCK, AXIS, wheel
from check_hearth_fit import parts, support, within, distances, sees
from check_wind_trim import conflicts


def read(root):
    groups={}
    book=json.loads((root/'manifest.json').read_bytes())['meshes']
    for key in ('WindRail','DrawHead','ClutchWheel','ReedTube','PeelFork'):
        name='SM_'+key
        assert (root/(name+'.bin')).is_file(), ('no bearing for the load',name)
        row,=[m for m in book if m['name']==name]
        assert row==dict(name=name,file=name+'.bin',mat='M_SurveyMetal',nanite=False,collision=False)
        v,t=load(root/row['file'])
        assert 0<len(t)<36000 and np.array_equal(np.unique(t),np.arange(len(v)))
        assert v[:,13].max()<.78 and .22<v[:,17].min() and v[:,17].max()<.88
        groups[key]=parts(v,t)
        assert not conflicts(np.concatenate(groups[key])),('coincident faces',name)
    return groups


def limits(f):
    return np.array([f.min((0,1)),f.max((0,1))])


def clear(arch,low,high):
    clash=within(arch,low,high)
    assert not len(clash),('obstacle',low,high,clash[:1])


def headroom(g,areas):
    low,high=limits(g)
    if low[2]<=2.52:
        gaps=np.maximum.reduce((areas[:,0]-high[0],low[0]-areas[:,1],areas[:,2]-high[1],low[1]-areas[:,3]))
        assert gaps.min()>.42,('into footway',low,high,gaps.min())


def line(root,glass,route,rig):
    home,throat,window,east,y,low,high,beam,sleeve,num=map(float,next(l for l in rig.read_text().splitlines() if l.startswith('line ')).split()[1:])
    assert window==77.09 and east>81.92 and throat-home>.4 and y==DOCK[1] and low==DOCK[2]
    assert num==6 and high>2.58
    shift=[home-DOCK[0],0.,0.]
    areas=np.array([v.split()[1:] for v in route.read_text().splitlines() if v.startswith('area ')],float)
    assert len(areas)==20
    groups=read(root)
    bed,rack,tray,fruit,sail=read_art(root)
    walls,ground=room(glass)
    arch=within(walls,[73.4,-16.5,.30],[83.85,-13.,3.7])
    ground=within(ground,[73.6,-16.2,.30],[75.2,-13.3,.33])
    fixed=np.concatenate(bed+rack)+shift
    headroom(fixed,areas)
    support([g+shift for g in bed+rack],ground)
    rail,car,rim,shell,fork=(np.concatenate(v) for v in groups.values())
    support(groups['WindRail'],arch)
    for k in ('DrawHead','ClutchWheel','ReedTube','PeelFork'):
        support(groups[k])
    assert limits(rail)[0,2]>2.935
    assert limits(car)[1,2]+beam<3.10
    assert limits(shell)[0,2]>=-1.e-6 and abs(limits(shell)[1,2]-sleeve)<1.e-6
    radial=np.linalg.norm(shell[:,:,[0,1]],axis=2)
    assert radial.max()*.82<radial.min()+1.e-6 and radial.max()<.03
    assert limits(fork)[0,2]>-.063 and limits(fork)[1,0]<.287
    load=np.concatenate(tray+fruit)
    assert not conflicts(np.concatenate([fork,load])), 'overlap on the lift'
    # Broad bearing underneath two of the cross-laths, well inside the runners.
    for sign in (-1,1):
        for x in np.linspace(-.137,.142,11):
            for v in (-.002,0,.002):
                q=np.array([x,sign*.217+v,-.0185]);up=q+[0.,0.,1.]
                assert abs(distances(fork,q,up).max())<1.e-5
                assert abs(distances(load,q,up).min())<1.e-5
    foot=np.concatenate([fork,load]);a,b=limits(foot)
    # Keep only the actual support cuts in the horizontal withdrawal sweep.
    for piece in groups['PeelFork']:
        near,far=limits(piece)
        clear(fixed,near+[home,y,low],far+[throat,y,low])
    clear(fixed,limits(load)[0]+[home,y,low+.00001],limits(load)[1]+[throat,y,low])
    clear(fixed,a+[throat,y,low],b+[throat,y,high])
    headroom(foot+[throat,y,low],areas)
    assert a[2]+high>2.52 and b[2]+high<beam-.11
    clear(arch,a+[throat,y,high],b+[east,y,high])
    clear(rail,a+[throat,y,high],b+[east,y,high])
    # The guide is always forward of the leading edge of the chest, even
    # while fully extended. Each has a real bearing on the fork and head.
    pivot=AXIS+shift
    rotor=wheel(np.concatenate(sail),np.concatenate((fixed,foot+[home,y,low],rail,arch))-pivot)
    for sign in (-1,1):
        v=sign*.217
        assert abs(v-(pivot[1]-y))>.29
        clear(fixed,[home+.225,y+v-.03,low-.04],[east+.285,y+v+.03,beam])
        for i in range(6):
            scale=.82**i
            inner=shell*[scale,scale,1.]
            if i:
                assert abs(inner[:,:,0]).max()<previous-1.e-5
            previous=radial.min()*scale
        support([inner+[.255,v,-.033]],fork)
        support([shell+[0,v,-sleeve]],car)
    # The actual wheel carries the spindle in a bore. The contact annulus
    # must stay on the bright face throughout travel, not just at the ends.
    track=rim[np.abs(rim[:,:,1]).max(1)<.01301]
    assert len(track)>12
    assert abs(np.linalg.norm(track[:,:,[0,2]],axis=2).max()-.036)<1.e-6
    for dx in (-.112,.112):
        for v in (-.217,.217):
            for x in np.linspace(home+.255+dx,east+.255+dx,75):
                for dy in (-.005,.005):
                    where=np.array([x,y+v+dy,3.]);probe=distances(rail,where,where+[0.,0.,1.])
                    assert abs(probe[probe<.018].max())<.00001
    for shape,z in ((car,beam),(rim,3.036)):
        lo,hi=limits(shape)
        clear(arch,lo+[home+.143,y-.217,z],hi+[east+.367,y+.217,z])
    # Real assembly at both endpoints and the cold end. The fixed vane
    # and the loose paring remain visible from a redirected working eye.
    for x,z in [(home,low),(throat,low),(throat,high),(window,high),(east,high)]:
        body=car+[x+.255,y,beam]
        full=np.concatenate((fixed,rail,body,foot+[x,y,z]))
        assert not conflicts(full), ('coplanar finish',x,z)
        if x==home:
            scene=np.concatenate([full,arch])
            for eye in ([75.76,y,1.94],[77.12,y,1.94]):
                for point in ([74.78573731,-14.74080114,1.43168712],[74.93831144,-14.60933333,1.41878586]):
                    assert sees(scene,eye,np.array(point)+shift),('obstructed',eye,point)
    print('Two pickup faces, rolling track, nested guides, 19 aisle strips; minimum overhead mm',round((high+a[2]-2.52)*1000,3))


if __name__=='__main__':line(*map(Path,sys.argv[1:]))
