"""Read a clothed Iri and exercise the real transfer, not the fitting object.

python -IB Tools/tests/check_baker.py FITTED EMPTY_TRANSFER_DIR
"""
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS/'tests'), str(TOOLS/'expedition')]
import check_tailor
import workers


def unpack(path):
    fields = 'p n uv albedo rough surface joint weight'.split()
    record = np.dtype(list(zip(fields, ['<3f4','<3f4','<2f4','<3f4','<f4','<u4','4u1','4u1'])))
    with path.open('rb') as f:
        magic, n, m, count = struct.unpack('<4sIII', f.read(16))
        assert magic == b'WRK1' and count == 61 and 0 < n <= 200000 and 0 < m <= 100000
        labels, parents, *xyz = zip(*(struct.unpack('<32si3f', f.read(48)) for _ in range(count)))
        points = np.fromfile(f, record, n)
        tri = np.fromfile(f, '<u4', m*3).reshape(m,3)
        assert len(points) == n and not f.read(1)
    return dict(**{k:points[k] for k in fields}, bones=np.array(labels).astype('U'),
                parent=np.array(parents), pivot=np.array(xyz).T, tri=tri)


def unit(v):
    return v/np.linalg.norm(v)


def pose(d, kind, amount=1.):
    """Local right-handed rotation vectors in degrees. No component/world turn."""
    turns = np.zeros((61,3))
    ids = {key:i for i,key in enumerate(d['bones'])}
    for side, sign in [('l',-1),('r',1)]:
        def bone(key):
            return ids[key+'_'+side]
        if kind == 'swing':
            turns[bone('thigh')] = [0,-19*sign,0]
            turns[bone('calf')] = [0,6 if sign>0 else 21,0]
            turns[bone('foot')] = [0,13 if sign>0 else -22,0]
            turns[bone('upperarm')] = [-20*sign,17*sign,0]
        if kind == 'block' and sign < 0:
            turns[bone('upperarm')] = [21,-27,3]
            turns[bone('lowerarm')] = [29,-43,36]
            turns[bone('hand')] = [3,-4,12]
        if kind == 'raised' and sign > 0:
            turns[bone('clavicle')] = [8,0,-5]
            turns[bone('upperarm')] = [-12,-60,-12]
            turns[bone('lowerarm')] = [-8,-50,-9]
            turns[bone('hand')] = [6,4,0]
            turns[bone('brow')] = [0,-7,0]
        J = d['pivot']
        wrist = J[bone('hand')]
        palm = -sign*unit(np.cross(J[bone('index_01')]-wrist, J[bone('pinky_01')]-wrist))
        for digit, extra in zip(('index','middle','ring','pinky'), (0,3,7,9)):
            axis = unit(np.cross(J[bone(digit+'_02')]-J[bone(digit+'_01')],palm))
            for k, angle in enumerate([12,19,8], 1):
                turns[bone(f'{digit}_0{k}')] = axis*(angle+extra)*(.46 if kind=='raised' else 1.)
        turns[bone('thumb_02')] = [sign*4,7,sign*5]
    return turns*amount


def skin(d, turns):
    rest = d['pivot']
    rot = Rotation.from_rotvec(turns,degrees=True).as_matrix()
    piv = rest.copy()
    for i, par in enumerate(d['parent'][1:],1):
        piv[i] = piv[par]+rot[par]@(rest[i]-rest[par])
        rot[i] = rot[par]@rot[i]
    j = d['joint']
    rel = d['p'][:,None]-rest[j]
    pts = np.einsum('nkij,nkj->nki',rot[j],rel)+piv[j]
    return np.einsum('nk,nkj->nj',d['weight']/255.,pts), piv, rot


def cuff_section(d,p,J,side):
    # Exit rays through actual sleeve triangles. A median cuff colour alone
    # won't catch the coat poking through a fold on the outside of the elbow.
    shaft = 19+side
    wrist = J[shaft+2]
    axis = unit(J[shaft]-wrist)
    u = unit(np.cross(axis,[0,0,1]))
    v = np.cross(axis,u)
    q = (p-wrist)@np.column_stack([u,v,axis])
    t = d['tri']
    t = t[(d['joint'][t,0]==shaft).all(1)&(d['surface'][t[:,0]]==2)]
    angle = np.linspace(-np.pi,np.pi,128,endpoint=False)
    rays = np.column_stack([np.cos(angle),np.sin(angle),angle*0])
    for z in ([.07,.12,.15,.18,.19] if side==0 else [.12,.14,.16]):
        ring = t[(q[t,2].min(1)<z)&(q[t,2].max(1)>z)]
        A,B,C = q[ring].transpose(1,0,2)
        e,f,o = B-A,C-A,A-[0,0,z]
        normal = np.cross(e,f)
        det = rays@normal.T
        a = -rays@np.cross(o,f).T
        b = -rays@np.cross(e,o).T
        hit = (det>0)&(a>=0)&(b>=0)&(a+b<=det)
        dist = np.where(hit,(o*normal).sum(1)/np.maximum(det,1.e-12),0.)
        assert dist.max(1).min()>.039 and dist.max()<.083, (side,z)
        green = d['albedo'][ring[dist.argmax(1)],1].mean(1)
        if side==0:
            assert green.min()>.13, ('coat through heat cloth',z,(green<=.13).sum())
        else:
            assert np.median(green)<.12


def check_pose(d):
    t = d['tri']
    a,b = t[:,[0,1,2]].ravel(), t[:,[1,2,0]].ravel()
    def lengths(p):
        return np.linalg.norm(p[b]-p[a],axis=1)
    ref = lengths(d['p'].astype(float))
    j = d['joint'][:,0]
    for kind in ('swing','block','raised'):
        for phase in (0.,.25,.5,.75,1.):
            p,J,R = skin(d,pose(d,kind,phase))
            if not phase:
                assert np.allclose(p,d['p'],atol=1.e-7)
            ratio = lengths(p)/ref
            lo,hi = np.quantile(ratio,[.005,.995])
            assert np.isfinite(p).all() and lo>.49 and hi<1.6, (kind,phase,lo,hi)
            for arm,hand in ((19,21),(20,22)):
                cloth = (j==arm)&(d['surface']==2)
                axis = unit(J[hand]-J[arm])
                gap = ((J[hand]-p[cloth])@axis).min()
                assert .019 < gap < .098, (kind,hand,gap)
                tip = p[j==hand+30]
                assert len(tip)>12 and np.linalg.norm(tip-J[hand],axis=1).max()>.09
            if phase == 1:
                for i in range(2):
                    cuff_section(d,p,J,i)
                print(kind,'wrist mm',np.round(J[21:23]*1000,1),'edge p0.5/99.5',round(lo,3),round(hi,3))
                if kind=='block':
                    assert J[21,0]>.25 and J[21,2]>1.13 and J[21,1]>-.23
                if kind=='raised':
                    assert p[j==28,2].max()>J[18,2] and J[22,0]>.27
                if kind=='swing':
                    assert p[j==12,0].mean()-p[j==11,0].mean()>.45
                    assert J[21,0]-J[22,0]>.16


def landmarks(d):
    p,s,uv,w,j,J = (d[k] for k in 'p surface uv weight joint pivot'.split())
    assert set(s)==set(range(8)) and set(j[w>0])>=set(range(1,61))
    assert uv.min()>=12/2048 and uv.max()<=1-12/2048
    assert 1.65<=p[:,2].max()<=1.72 and .054<J[59,1]-J[60,1]<.071
    assert J[15,1]-J[14,1]>.34 and 1.31<J[15,2]<1.4
    assert (p[(s==0)&(abs(p[:,1])<.09),0].max()-J[59,0])>.033
    assert ((s==1)&(p[:,2]>1.51)&(d['albedo'][:,0]>.23)).sum()>80
    assert (p[s==2,2].max()-J[59,2])>.103
    # No body cage under the overcoat or under the trousers. A dedicated
    # lower-left chart covers the apron, from high bib to below the fork.
    assert not ((s==0)&(abs(p[:,1])<.26)&(p[:,2]<1.33)).any()
    apron = (s==2)&(uv[:,0]<.5)&(uv[:,1]>.5)
    assert apron.sum()>600 and p[apron,2].min()<.79 and p[apron,2].max()>1.23
    assert p[apron,0].min()>0 and np.ptp(p[apron,1])>.315
    for i,sign in enumerate((-1,1)):
        base = p[(p[:,1]*sign>0)&(p[:,2]==0)]
        assert np.ptp(base[:,0])>.18 and np.ptp(base[:,1])>.083
        assert (base[:,0]<J[11+i,0]).any() and (base[:,0]>J[16+i,0]).any()
        facets = p[d['tri']]
        tread = facets[(facets[:,:,2]==0).all(1)&(facets[:,0,1]*sign>0)]
        for pad in (tread[tread[:,0,0]<0],tread[tread[:,0,0]>0]):
            a,b,c = pad.transpose(1,0,2)
            assert -np.cross(b-a,c-a)[:,2].sum()*.5>.001, 'no flat heel or forefoot patch'
        S,E,W = J[[14+i,19+i,21+i]]
        assert .255<np.linalg.norm(S-E)<.33 and .225<np.linalg.norm(W-E)<.29
        assert S[2]>E[2]>W[2] and W[0]>E[0] and J[27+i,0]>W[0]
        axis = unit(W-E)
        palm = -sign*unit(np.cross(J[23+i]-W,J[35+i]-W))
        cuff = (j[:,0]==19+i)&(s==2)&((p-E)@axis>.101)
        assert cuff.sum()>100 and (.02<((W-p[cuff])@axis).min()<.095)
        red,green,blue = np.median(d['albedo'][cuff],axis=0)
        assert (green>.22 if i==0 else red>green*2 and green<.12)
        for idx in (27,33,39,45,51):
            tip = (j[:,0]==idx+i)
            assert tip.sum()>12 and (s[tip]==0).all()
            assert np.linalg.norm(p[tip]-J[idx+i],axis=1).min()<.013
        print('LR'[i],'sole',base.min(0),base.max(0),'fore',axis.round(4),'palm',palm.round(4))


def inspect(folder,destination):
    packet = folder/'Iri.npz'
    assert packet.is_file(), 'missing dressed Iri at Glass Row'
    check_tailor.check(packet)
    with Image.open(folder/'T_Iri.png') as im:
        assert im.size==(2048,2048) and im.mode=='RGB' and 'transparency' not in im.info
        assert im.info.get('srgb')==0
        rgb = np.asarray(im)
        for tile in (rgb[:1024,:1024],rgb[1024:,:1024],rgb[1024:,1024:]):
            assert tile.std()>6 and np.ptp(tile)>35
    destination.mkdir(parents=True,exist_ok=True)
    assert not any(destination.iterdir()), 'expected empty transfer directory'
    target = destination/'SK_Iri.bin'
    with np.load(packet,allow_pickle=False) as data:
        workers.encode(target,data)
        d = unpack(target)
        assert set(d)==set(data.files)
        for key in d:
            assert np.array_equal(data[key],d[key]),key
    rig = (Path(workers.__file__).resolve().parents[2]/'Source/Morne/WorkRig.h').read_text()
    assert re.search(r'Count\s*=\s*61;',rig)
    assert d['bones'].tolist()==re.findall(r'"(\w+)"',rig.split('Bone[Count]={')[1].split('};')[0])
    assert d['parent'].tolist()==list(map(int,rig.split('Parent[Count]={')[1].split('};')[0].split(',')))
    landmarks(d)
    check_pose(d)
    print('Iri: offline WorkRig, fitted layers, pivots, WRK1 reload and sampled poses PASS')


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('usage: check_baker.py FITTED EMPTY_TRANSFER_DIR')
    inspect(*map(Path,sys.argv[1:]))
