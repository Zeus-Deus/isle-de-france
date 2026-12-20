"""Measure the work at the lower seed pans from the exported triangles (metres)."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def triangles(name, tag=None):
    v,t=load(Path(sys.argv[1])/('SM_DryGarden'+name+'.bin'))
    if tag is not None:t=t[np.isclose(v[t[:,0],17],tag,atol=.003)]
    return v[t,:3].astype(float)


def heights(faces, xy):
    """Vertical intersections at plan samples, retaining gaps as -inf."""
    lo=faces[:,:,:2].min(1);hi=faces[:,:,:2].max(1)
    def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    result=[]
    for p in xy:
        a,b,c=faces[((lo<=p)&(hi>=p)).all(1)].transpose(1,0,2)
        u,v=b-a,c-a;d=p-a[:,:2]
        with np.errstate(divide='ignore',invalid='ignore'):
            r=cross(d,v)/cross(u,v);s=cross(u,d)/cross(u,v)
        hit=(r>=-1.e-6)&(s>=-1.e-6)&(r+s<=1.000001)
        result.append(np.max(a[hit,2]+u[hit,2]*r[hit]+v[hit,2]*s[hit],initial=-np.inf))
    return np.array(result)


def welded_edges(faces):
    xyz,index=np.unique(faces.reshape(-1,3),axis=0,return_inverse=True)
    pairs=index.reshape(-1,3)[:,[0,1,1,2,2,0]].reshape(-1,2)
    edges,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)
    return xyz,edges,count


def delivery():
    water=triangles('Flow');masonry=triangles('Body');dirt=triangles('Channel',.82)
    leaves=triangles('Channel',.65).reshape(-1,3)
    lower=np.vstack((masonry[masonry[:,:,2].min(1)<1.1],dirt))
    # No floating cut edges or cracks at the T-junction. Count after welding
    # the projection splits, not by component counts in the authoring code.
    xyz,edges,count=welded_edges(water)
    shore=xyz[np.unique(edges[count==1])]
    for y,end in [(-1.52,95.82),(-3.205,96.10)]:
        x=np.linspace(97.25,end,140)
        local=lower[(lower[:,:,1].min(1)<y+.2)&(lower[:,:,1].max(1)>y-.2)]
        for offset in (0,-.035,.035):
            plan=np.column_stack((x,np.full_like(x,y+offset)))
            film=heights(water,plan)
            assert np.isfinite(film).all(),('missing feed',y,x[~np.isfinite(film)][0])
            depth=film-heights(local,plan)
            assert depth.min()>.002 and depth.max()<.046,('invert or obstruction',y,depth.min(),depth.max())
            assert np.diff(film).max()<1.e-6 and film[0]-film[-1]>.032,('uphill or no drop',y)
            # Runtime lowers Flow with the second draw. The seedlings must lose the film.
            assert (depth[x<96.76]<.024*(1-.08/.62)).all(),('still flooded',y)
            if not offset:print('feed',y,'fall mm',round(1000*(film[0]-film[-1]),1),'depth mm',np.round([1000*depth.min(),1000*depth.max()],1))
        for side in (-1,1):
            bank=heights(local,[(x,y+side*.155) for x in (97.10,96.94)])
            assert np.all(bank>.681+.022*y+.015),('no retaining cheeks',y,side)
            shoots=leaves[(leaves[:,0]<96.8)&(leaves[:,0]>end)&(abs(leaves[:,1]-y-side*.21)<.13)]
            assert len(shoots)>50 and np.ptp(shoots[:,0])>.32,('bare bank',y,side)
        edge=shore[(abs(shore[:,1]-y)<.155)&(shore[:,0]<97.161)]
        assert len(edge)>10 and np.max(edge[:,2]-heights(local,edge[:,:2]))<.0005,('unsupported water edge',y)
    # The valve housings may bridge, but not dam, the main race.
    for y in (1.43,-4.62):
        near=lower[(lower[:,:,1].min(1)<y+.4)&(lower[:,:,1].max(1)>y-.4)]
        plan=[(x,v) for v in np.linspace(y-.34,y+.34,37) for x in (97.21,97.29,97.37)]
        assert (heights(water,plan)>heights(near[near[:,:,2].min(1)<.80],plan)).all(),('blocked race',y)
        # A conservative box for the 64 mm barrel plus a hand behind it,
        # throughout the rotation. The handle's own yoke is part of Handle.
        grip=triangles('Handle').reshape(-1,3)
        barrel=grip[(abs(grip[:,2])<.11)&(abs(grip[:,0])<.04)]
        assert .063<np.ptp(barrel[:,1])<.068
        rear=97.70-barrel[:,0].max()
        lo=masonry.min(1);hi=masonry.max(1)
        hand=(lo[:,0]<97.81)&(hi[:,0]>rear-.064)&(lo[:,1]<y+.18)&(hi[:,1]>y-.18)
        assert not (hand&(hi[:,2]>1.35)&(lo[:,2]<1.73)).any(),('hand clearance',y)
    # The drawn race still carries a trickle. Isolated puddles on the old
    # stepped liner are not a supply, even if both lateral cuts work at full head.
    race=lower[(lower[:,:,2].min(1)<.8)&(lower[:,:,0].min(1)<97.4)&(lower[:,:,0].max(1)>97.19)]
    plan=[(97.29,y) for y in np.linspace(-5.55,2.25,420)]
    depth=heights(water,plan)-heights(race,plan)-.024*(1-.08/.62)
    assert depth.min()>.002 and depth.max()<.017,('broken trickle',depth.min(),depth.max())
    print('drawn race mm',np.round([1000*depth.min(),1000*depth.max()],1))


def components(faces):
    # Weld the UV/normal splits before separating the turned and cut pieces.
    xyz,index=np.unique(faces.reshape(-1,3),axis=0,return_inverse=True)
    index=index.reshape(-1,3)
    group=np.arange(len(xyz))
    while True:
        old=group.copy()
        np.minimum.at(group,index,group[index].min(1)[:,None])
        group=group[group]
        if np.array_equal(old,group):break
    labels=group[index[:,0]]
    return [faces[labels==i] for i in np.unique(labels)]


def bounds(f):
    p=f.reshape(-1,3)
    return p.min(0),p.max(0)


def centre(f):return np.mean(bounds(f),0)
def size(f):return np.ptp(f.reshape(-1,3),axis=0)


def seedlings():
    # Thin blades still need closed edges at a grazing angle. The eastern
    # stock is a separate planting, not part of the two serviced rows.
    shoots=triangles('Channel',.65)
    rows=shoots[(shoots[:,:,0].max(1)<97)&(shoots[:,:,1].max(1)<-1)]
    assert len(rows)>0
    xyz,_,count=welded_edges(rows)
    assert (count==2).all(),('open blade edges',np.sum(count==1))
    bed=triangles('Channel',.82)
    tips=xyz[xyz[:,2]>.675]
    stone=triangles('Body')
    stone=stone[(stone[:,:,0].min(1)<97)&(stone[:,:,0].max(1)>95.29)&(stone[:,:,2].min(1)<.9)&(stone[:,:,2].max(1)>.55)]
    assert np.all(tips[:,2]>heights(stone,tips[:,:2])),'shoot into stone'
    groups=components(rows)
    roots=[]
    for group in groups:
        p=group.reshape(-1,3)
        roots.append(p[p[:,2].argmin()])
    roots=np.array(roots)
    assert (roots[:,2]<heights(bed,roots[:,:2])).all(),'floating shoots'
    print('closed, rooted seedling groups',len(roots))


def project(f,eye,yaw,pitch):
    # Perspective-correct ray depth is reciprocal in screen space.
    yaw,pitch=np.radians([yaw,pitch])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    view=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
    d=f-eye
    depth=d@view
    assert (depth>0).all()
    uv=d@np.array([right,np.cross(view,right)]).T/np.tan(np.radians(40))
    return np.dstack((uv,np.ones_like(depth)))/depth[:,:,None]


def ledger():
    tools=triangles('Tools')
    rack=tools[tools[:,:,0].min(1)>101.8]
    parts=components(rack)
    bars=sorted([f for f in parts if size(f)[1]>.6 and size(f)[2]<.04],key=lambda f:centre(f)[2])
    assert len(bars)==3 and max(size(f)[1] for f in bars)<1, 'bars span beyond the reading station'
    assert bounds(rack)[1][1]<-2.91,'stock across gallery exit'
    camera=([101.41,-4.12,1.94],4,-21)
    screen=project(rack,*camera)
    def frame(f):
        uv=project(f,*camera)[:,:,:2]
        assert np.all(abs(uv)<[.96,.535]),('cropped',centre(f))
    cheeks=[f for f in parts if size(f)[2]>.41 and size(f)[0]>.25]
    assert len(cheeks)==2,'wall attachments'
    ceramic=np.vstack([triangles('Tools',tag) for tag in (.5,.7)])
    pieces=[f for f in components(ceramic) if centre(f)[0]>101.8 and .09<size(f)[0]<.13]
    discs=[f for f in pieces if size(f)[1]<.09]
    assert len(discs)==20 and len(pieces)==21,'one missing share and one loose disc'
    for piece in pieces:
        image=project(piece,*camera)
        # A visible edge alone is insufficient. Test a patch across each face.
        a,b=bounds(image)
        probes=[(x,y) for x in np.linspace(a[0],b[0],5)[1:-1] for y in np.linspace(a[1],b[1],5)[1:-1]]
        front=heights(image,probes)
        assert (np.isfinite(front)&(front==heights(screen,probes))).sum()>=5,'occluded counter'
    colours=[]
    for tag in (.5,.7):
        tagged=components(triangles('Tools',tag))
        colours.append(sum(centre(f)[0]>101.8 and .09<size(f)[0]<.13 for f in tagged))
    assert colours==[12,9],('ceramic pattern',colours)
    columns=[]
    wall=triangles('Body');wall=wall[wall[:,:,0].min(1)>102.3]
    for bar,expected in zip(bars,(7,6,7)):
        frame(bar)
        x,y,z=centre(bar)
        for end,cheek in zip(bounds(bar),sorted(cheeks,key=lambda f:centre(f)[1])):
            a,b=bounds(cheek)
            assert a[1]+.015<end[1]<b[1]-.015 and a[0]+.02<x<b[0] and b[0]>102.4,'unseated bar'
            section=cheek[:,:,[0,2,1]]
            for sign in (-1,1):
                surface=heights(section*[1,1,sign],[(x,z)])[0]
                assert surface-sign*end[1]>.015,'rod end outside stone section'
            probe=[(centre(cheek)[1],z)]
            face=-heights(wall[:,:,[1,2,0]]*[1,1,-1],probe)[0]
            assert heights(cheek[:,:,[1,2,0]],probe)[0]>face+.035,'unanchored bracket'
        row=[f for f in discs if abs(centre(f)[2]-z)<.004]
        assert len(row)==expected
        for f in row:
            frame(f)
            radial=np.linalg.norm(f[:,:,[0,2]]-[x,z],axis=2)
            gap=radial.min()-size(bar)[0]/2
            assert .0002<gap<.004,'bore fit'
            assert gap<.0005,'disc must settle against rod'
        columns.append(sorted(centre(f)[1] for f in row))
    assert np.allclose(columns[0],columns[2],atol=.004)
    assert np.allclose(np.delete(columns[0],3),columns[1],atol=.004) and np.ptp(np.diff(columns[0]))<.01
    loose,=[f for f in pieces if size(f)[2]<.09]
    frame(loose)
    shelf,=[f for f in parts if size(f)[1]>.72 and .045<size(f)[2]<.09 and centre(f)[2]<1.45]
    contact=heights(shelf,[centre(loose)[:2]+[.035,0]])[0]-bounds(loose)[0][2]
    assert -.0001<contact<.003,'loose piece not resting on ledge'
    print('ledger 7/6/7; central vacancy mm',round(1000*(np.diff(columns[1]).max()-size(loose)[2])))


def rake():
    tools=triangles('Tools')
    assert len(tools)<32000
    parts=components(tools[(tools[:,:,0].max(1)<97)&(tools[:,:,1].max(1)<-1)])
    shaft,=[f for f in parts if size(f)[1]>1.45]
    edges=shaft[:,[0,1,1,2,2,0]].reshape(-1,2,3)
    p=np.unique(np.linspace(edges[:,0],edges[:,1],33).reshape(-1,3),axis=0)
    length=np.linalg.norm(size(shaft))
    assert 1.8<length<2.1 and size(shaft)[0]>.55,('rake length',length)
    body=triangles('Body');soil=triangles('Channel',.82)
    curb=body[(body[:,:,2].max(1)<.9)&(body[:,:,1].max(1)>-2.95)&(body[:,:,1].min(1)<-2.45)]
    def clearance(points,surface):
        return (points[:,2]-heights(surface,points[:,:2])).min()
    rest=clearance(p,curb)
    assert -.003<rest<.0005,('shaft not on coping',rest)
    head,=[f for f in parts if size(f)[0]>.5 and size(f)[1]<.14]
    teeth=sorted([f for f in parts if size(f)[0]<.07 and size(f)[1]>.04 and centre(f)[1]<centre(head)[1]],key=lambda f:centre(f)[0])
    assert len(teeth)>=10
    lengths=np.array([size(f)[1] for f in teeth]);broken=lengths.argmin()
    assert lengths[broken]<.45*np.median(lengths) and (lengths>.13).sum()==len(teeth)-1,'broken tine'
    bed=soil[(soil[:,:,1].max(1)<-3.75)&(soil[:,:,1].min(1)>-4.3)]
    gaps=np.array([clearance(np.unique(f.reshape(-1,3),axis=0),bed) for f in teeth])
    assert gaps[broken]>.022 and gaps.min()>-.011 and np.delete(gaps,broken).max()<.001,('tooth contacts',gaps)
    # At the lower walk a short peg can disappear behind the rail entirely.
    camera=([98.54,-3.04,1.94],-144,-23)
    stub=project(teeth[broken],*camera)
    a,b=bounds(stub)
    assert np.all(abs(stub[:,:,:2])<[1.,.5625])
    probes=[(x,y) for x in np.arange(a[0],b[0],1/640) for y in np.arange(a[1],b[1],1/640)]
    front=heights(stub,probes)
    visible=(np.isfinite(front)&(front==heights(project(np.vstack(parts),*camera),probes))).sum()
    assert visible>=40,('stump hidden by rake',visible)
    print('rake m',round(length,3),'coping mm',round(rest*1000,2),'tine gaps mm',np.round(gaps*1000,1))


def harvest():
    salt=triangles('Salt');soil=triangles('Channel',.82)
    xs=np.arange(96.08,96.46,.06)
    ys=np.arange(-4.42,-3.93,.01)
    points=[(x,y) for x in xs for y in ys]
    ridge=heights(salt,points)-heights(soil,points)
    widths=.01*(ridge.reshape(len(xs),-1)>.003).sum(1)
    assert .26<np.median(widths)<.41 and np.ptp(widths)>.025,('windrow widths',widths)
    assert .046<ridge.max()<.105,('gathered crust height',ridge.max())
    # A worked swathe behind the head; earth, not a second layer of crust.
    sweep=[(x,y) for x in xs for y in np.arange(-3.76,-3.56,.02)]
    assert np.isfinite(heights(salt,sweep)).mean()<.05
    assert np.ptp(heights(soil,sweep))>.021,'no gathered earth'
    for y in (-1.52,-3.205):
        assert not np.isfinite(heights(salt,[(x,y) for x in np.linspace(96.1,97,40)])).any(),'crust across mouth'
    rind=[size(f)[0] for f in components(salt) if centre(f)[0]>96.75]
    assert len(rind)>20 and min(rind)<.018 and .072<max(rind)<.10,'mineral edge variation'
    print('windrow widths mm',np.round(1000*widths),'peak mm',round(ridge.max()*1000,1))


if __name__=='__main__':
    checks={f.__name__:f for f in (delivery,ledger,rake,harvest,seedlings)}
    for name in sys.argv[2:] or checks:checks[name]()
