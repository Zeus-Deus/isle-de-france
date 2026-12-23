"""Read an isolated or merged expedition art directory; test the moving pair in metres."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

EXPEDITION = Path(__file__).resolve().parents[1] / 'expedition'
sys.path.insert(0,str(EXPEDITION))
from assets import load

STROKE = np.array([.76,0.,0.])
# Points *on triangles* of the rose thread and grip, baked closed.
MARK = np.array([106.90656026,-5.44465081,-2.31046565])
GRIP = np.array([106.63813782,-5.49911070,-2.21456671])


def dot(a,b):
    return (a*b).sum(axis=-1)


def pierce(origin,direction,tri):
    """Two-sided Möller-Trumbore. Keep obstructions even on the return walk."""
    a,b,c = tri.transpose(1,0,2)
    e,f,s = b-a,c-a,origin-a
    h = np.cross(direction,f)
    det = dot(e,h)
    scale = np.where(abs(det)<1.e-16,1.,det)
    q = np.cross(s,e)
    u,v = dot(s,h)/scale,dot(direction,q)/scale
    valid = (abs(det)>=1.e-16)&(u>=-1.e-7)&(v>=-1.e-7)&(u+v<=1.0000001)
    return np.where(valid,dot(f,q)/scale,np.inf)


def touches(part,other):
    # Broad-phase solid overlaps alone can pass a floating pin, handle or
    # stitch. Require an actual triangle crossing/touch in the support chain.
    a,b = part.min(1),part.max(1)
    c,d = other.min(1),other.max(1)
    for i in range(0,len(a),128):
        hit = (b[i:i+128,None]>=c).all(2)&(a[i:i+128,None]<=d).all(2)
        x,y = np.where(hit)
        if not len(x):
            continue
        for p,q in ((part[x+i],other[y]),(other[y],part[x+i])):
            for k in range(3):
                t = pierce(p[:,k],p[:,(k+1)%3]-p[:,k],q)
                if ((t>=-1.e-6)&(t<=1.000001)).any():
                    return True
    return False


class Shape:
    def __init__(self,path,cloth=False):
        v,t = load(path)
        assert len(np.unique(t))==len(v) and np.isfinite(v).all()
        p = v[:,:3].astype(float)
        self.tri = p[t]
        self.uv = v[t,10:12].astype(float)
        a,b,c = self.tri.transpose(1,0,2)
        cross = np.cross(b-a,c-a)
        area = np.linalg.norm(cross,axis=1)
        assert area.min()>1.e-10
        n,tan = v[:,3:6],v[:,6:9]
        for vector in (n,tan):
            assert np.allclose(np.linalg.norm(vector,axis=1),1.)
        assert abs(dot(n,tan)).max()<1.e-4 and (abs(v[:,9])==1.).all()
        cosine = dot(cross[:,None,:],n[t])/area[:,None]
        assert cosine.min()>.2,(path.name,'inward corner',cosine.min())
        u,w = (self.uv[:,1:]-self.uv[:,:1]).transpose(1,0,2)
        determinant = u[:,0]*w[:,1]-u[:,1]*w[:,0]
        assert (abs(determinant)>1.e-13).all()
        assert (np.sign(determinant)[:,None]==v[t,9]).all(),'inverted tangent basis'
        if cloth:
            assert self.uv.min()>0 and self.uv.max()<1
        # Across UV and hard normal cuts, weld exact exported positions. Each
        # directed edge has one opposite, and each shell encloses positive volume.
        points,weld = np.unique(p,axis=0,return_inverse=True)
        faces = weld.reshape(-1)[t]
        edges = np.vstack([faces[:,[j,(j+1)%3]] for j in range(3)])
        assert len(np.unique(edges,axis=0))==len(edges)==2*len(np.unique(np.sort(edges,axis=1),axis=0))
        graph = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(points),)*2)
        count,labels = connected_components(graph,directed=False)
        self.part = labels[faces[:,0]]
        volume = np.bincount(self.part,weights=dot(a-p.mean(0),cross)/6)
        assert (volume>1.e-12).all()
        self.lo = np.full((count,3),np.inf)
        self.hi = -self.lo.copy()
        np.minimum.at(self.lo,labels,points)
        np.maximum.at(self.hi,labels,points)
        links = np.eye(count,dtype=bool)
        groups = [self.tri[self.part==i] for i in range(count)]
        for i,j in np.argwhere(np.triu(overlap(self,self)>=0,1)):
            links[i,j] = touches(groups[i],groups[j])
        components,self.group = connected_components(links,directed=False)
        assert components==(2 if cloth else 1),(path.name,'unsupported item',components)
        print(path.stem,len(t),'triangles;',count,'closed parts; worst corner',round(cosine.min(),4))

    def first(self,eye,target):
        t = pierce(eye,target-eye,self.tri)
        t[t<=0.] = np.inf
        i = t.argmin()
        return t[i],i


def overlap(a,b,stroke=0.):
    # Sweep the bounds of *each solid* over the whole linear stroke, not
    # just over two end poses. A negative result separates the actual meshes.
    return (np.minimum(a.hi[:,None],b.hi)-np.maximum(a.lo[:,None],b.lo-stroke)).min(2)


def mechanism(case,horse,sheet):
    for part in (case,horse,sheet):
        start = part.lo.min(0)-(STROKE if part is not case else 0.)
        assert (start>=[105.87,-7.12,-3.535]).all()
        assert (part.hi.max(0)<=[107.68,-4.01,-1.06]).all()
    assert case.lo[:,2].min()<=-3.52
    assert overlap(case,horse,STROKE).max()<=1.e-6
    assert overlap(case,sheet,STROKE).max()<-.008
    # T shoes captive in fixed guideways. Shoot both ways out from each
    # bearing into the two mating faces at both ends of the engaged length.
    for z,sign in [(-1.263,1),(-3.289,-1)]:
        for y in (-5.537,-5.463):
            for f in (0.,.5,1.):
                for x in (max(106.7,106.76-.76*f),107.558-.76*f):
                    point = np.array([x,y,z])
                    normal = np.array([0.,0.,sign*.005])
                    assert abs(case.first(point-normal,point)[0]-1.)<.001
                    assert abs(horse.first(point+normal+STROKE*f,point+STROKE*f)[0]-1.)<.001
    # The only possible cloth/hardware contacts are the two transverse
    # sticks. Match the actual polygonal bearings; inspect every wrap face
    # against the separating half-spaces of the stick, not a circle through it.
    pairs = np.argwhere(overlap(horse,sheet)>0.)
    assert len(pairs)==2
    supports = set()
    for h,s in pairs:
        pole = horse.tri[horse.part==h]
        cloth = sheet.tri[sheet.part==s]
        top = horse.hi[h,2]
        supports.add((round(top,3),sheet.group[s]))
        assert horse.lo[h,0]<sheet.lo[s,0] and sheet.hi[s,0]<horse.hi[h,0]
        assert .027<np.ptp(pole[:,:,1])<.033
        centre = (horse.hi[h,1:]+horse.lo[h,1:])/2
        ring = np.unique(pole[:,:,1:].reshape(-1,2),axis=0)-centre
        ring = ring[np.argsort(np.arctan2(ring[:,1],ring[:,0]))]
        axes = ring+np.roll(ring,1,axis=0)
        axes /= np.linalg.norm(axes,axis=1,keepdims=True)
        spacing = ((cloth[:,:,1:]-centre)@axes.T-dot(axes,ring)).min(1).max(1)
        assert spacing.min()>-2.e-6 and np.count_nonzero(abs(spacing)<2.e-6)>=45
        assert .001<sheet.hi[s,2]-top<.004
        assert np.ptp(cloth[:,:,1])>.10
        assert (cloth[:,:,2]<top-.29).any()
    assert {z for z,_ in supports}=={-1.504,-2.631} and len({g for _,g in supports})==2
    # Reserve knuckle room behind the spindle, measured on the hardware,
    # not from a nominal grip centre to a nominal board centre.
    for z in (-2.25,-2.216,-2.177):
        space = np.array([106.70,-5.5,z])
        front = horse.first(space,space-[1.,0.,0.])[0]
        back = horse.first(space,space+[1.,0.,0.])[0]
        assert min(front,back)>.015 and .05<front+back<.07
    # Open space below both hems, and between their leaves.
    for x,z in [(107.011,-2.155),(107.063,-2.898)]:
        p = np.array([x,-5.5,z])
        for side in (-1,1):
            d,_ = sheet.first(p,p+[0.,side,0.])
            assert .006<d<.11
    for z in (-2.565,-3.092):
        eye = np.array([107.011,-5.2,z])
        assert sheet.first(eye,eye-[0.,.6,0.])[0]>1.


def exposure(case,horse,sheet):
    def nearest(eye,point,f):
        hits = []
        for i,part in enumerate((case,horse,sheet)):
            shift = STROKE*f if i else 0.
            distance,tri = part.first(eye+shift,point-STROKE*f+shift)
            hits.append((distance,i,tri))
        return min(hits)
    # Measure only raised stitches. A generous painted swatch off the mesh
    # or the blue towel stripe must not qualify as a visible ownership mark.
    tex = sheet.uv.mean(1)*2048
    ink = (abs(tex[:,1]-1620)<45)&((abs(tex[:,0]-1410)<45)|(abs(tex[:,0]-1630)<45))
    yarn = sheet.tri[ink].mean(1)
    span = np.ptp(yarn,axis=0)
    assert .07<span[0]<.09 and .015<span[2]<.032
    assert yarn[:,0].min()>106.70 and yarn[:,0].max()<106.96
    assert yarn[:,1].min()>-5.50 and np.linalg.norm(yarn-MARK,axis=1).min()<.00002
    assert .9<np.linalg.norm(MARK-STROKE-[105.4,-4.92,-1.9])<1.1
    for y in (-4.75,-4.92,-5.02):
        eye = np.array([105.40,y,-1.90])
        t,obj,face = nearest(eye,MARK,1.)
        assert obj==2 and abs(t-1.)<.00002,(eye,t,obj)
        assert np.linalg.norm(sheet.uv[face].mean(0)*2048-[1630,1620])<45,'not rose yarn'
        d,obj,_ = nearest(eye,MARK,0.)
        assert obj in (0,1) and d<.95,'closed screen leaks'
        for f in (0.,.5,1.):
            d,obj,_ = nearest(eye,GRIP,f)
            assert obj==1 and abs(d-1.)<.00002,'lost grip'
    # Opening must expose a span, not just one ray through a crack. For
    # each little stretch take an outward sample on an actual thread face.
    eye = np.array([105.4,-4.92,-1.90])
    angles = []
    for subset in np.array_split(yarn,12):
        spot = subset[np.argmax(subset[:,1]-.65*(subset[:,0]-subset[:,0].mean()))]
        assert nearest(eye,spot,0.)[0]<.96
        d,obj,_ = nearest(eye,spot,1.)
        assert obj==2 and abs(d-1.)<.005
        angles.append(np.arctan2(spot[1]-eye[1],spot[0]-.76-eye[0]))
    assert np.rad2deg(np.ptp(angles))>2.5
    # Distinguish the opposite leaf from the mark, and the back of the
    # cupboard from an unobstructed view. No distance-only reading.
    reverse = np.array([105.4,-5.99,-1.90])
    assert sheet.first(reverse+STROKE,MARK)[0]<.95
    assert nearest(reverse,MARK,1.)[0]<.95
    assert nearest(np.array([107.85,-5.42,-1.98]),MARK,0.)[1]==0
    d = MARK-STROKE-eye
    angles = np.rad2deg([np.arctan2(d[1],d[0]),np.arctan2(d[2],np.linalg.norm(d[:2]))])
    print('closed mark',MARK,'grip',GRIP,'open aim yaw/pitch',angles.round(3))


def inspect(folder):
    manifest = json.loads((folder/'manifest.json').read_text())
    def record(group,name):
        row, = [r for r in manifest[group] if r['name']==name]
        return row
    mat = record('materials','M_WardLinen')
    assert mat['kind']=='surface' and not any(mat[k] for k in ('double','world_normal','mask','instance','nanite'))
    block, = mat['blocks']
    assert block['outputs']=='Albedo Nrm Rough Spec'.split()
    assert block['inputs']==dict(Chart='UV',Linen='T_WardLinen',Weft='T_WardWeft')
    assert block['code']==(EXPEDITION/'shaders/linen.hlsl').read_text()
    assert all(x in block['code'] for x in ('Texture2DSample(Linen,','Texture2DSample(Weft,','normalize(','return '))
    for name,mode,size in [('T_WardLinen','color',2048),('T_WardWeft','data',1024)]:
        row = record('textures',name)
        assert row['mode']==mode and row['file']==name+'.png'
        with Image.open(folder/row['file']) as image:
            assert image.mode=='RGB' and image.size==(size,size) and not image.info
            tex = np.asarray(image).astype(float)
            if mode=='color':
                field = tex[75:1378,32:1060]
                assert np.allclose(field.mean((0,1)),[222,213,190],atol=6)
                assert 4<field[:,:,0].std()<19
                assert field[771:857,269:332,0].mean()<204,'missing patch'
                # Keep both control bands clear of the patch at x=214..380.
                controls = max(field[:,a:a+29,0].std() for a in (430,571))
                assert field[:,501:530,0].std()>controls+3.,'flat join'
                r,g,b = field.transpose(2,0,1)
                navy = (r<94)&(b>r+22)
                rose = (r>g+40)&(g<134)&(abs(b-g)<10)
                for mask in (navy,rose):
                    y,x = np.where(mask)
                    assert 47<len(x)<540 and x.min()>44 and x.max()<198 and y.min()>1170
            else:
                assert np.allclose(tex[:,:,:2].mean((0,1)),127.5,atol=1.)
                assert tex[:,:,:2].std()>4. and tex[:,:,2].min()>150
    parts = []
    for suffix in ('Dryer','Horse','Linen'):
        row = record('meshes','SM_Freight'+suffix)
        cloth = suffix=='Linen'
        assert row['mat']==('M_WardLinen' if cloth else 'M_SurveyMetal')
        assert not row['collision'] and not row['nanite'] and row['file']==row['name']+'.bin'
        parts.append(Shape(folder/row['file'],cloth))
        assert (30000<=len(parts[-1].tri)<=42000) if cloth else len(parts[-1].tri)<31000
    assert sum(len(p.tri) for p in parts)<=90000
    mechanism(*parts)
    exposure(*parts)
    print('Linen: charts, outward solids, supports, swept clearance and first hits OK')


if __name__=='__main__':
    inspect(Path(sys.argv[1]))
