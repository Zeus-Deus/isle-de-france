"""One physical reversible photograph against two impressions from the current die.

Usage: check_proof_art.py ART [REOPENED_STREET]. Omit the second name on the
full intake. Exercise both mounted stops, check the spine during travel and
measure the stored image itself, not just the drawing script's parameters.
"""
from pathlib import Path
import sys,json,re
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'Tools'/'expedition'),str(Path(__file__).resolve().parent)]
from assets import load
from check_hearth_fit import distances,sees


def pixels(art):
    # The centre of the web and two teeth sit on the old slip. Only the
    # later pulling scar is visible on the two red impressions below it.
    plates=[]
    for name in ('T_ProofSilver','T_ProofRest'):
        with Image.open(art/(name+'.png')) as im:
            assert im.mode=='RGB' and im.size==(1024,1024) and not im.info
            plates.append(np.asarray(im.convert('L')).astype(float))
    old,new=plates
    def level(im,x,y):
        u=round(512+(-.4*x+.916515*y)*6);v=round(512+(.916515*x+.4*y)*6)
        return im[v-5:v+6,u-5:u+6].mean()
    for im in plates:
        for t in np.linspace(0,1,18):
            x,y=-39+36*t+24*t*t,15-104*t+85*t*t
            assert level(im,x,y)<130,(x,y,level(im,x,y))
        assert level(im,0.,10.)>161
    for p in ((24,-16),(29,-23),(36,-32)):
        assert level(old,*p)>170 and level(new,*p)<135,('old or current tear',p,level(old,*p),level(new,*p))
    # An old image read from behind has the same amount of silver. It
    # does not register with the rubbing, even discounting the edges.
    a,b=[v[210:814,210:814]<119 for v in plates]
    def fit(x):return np.count_nonzero(x&b)/np.count_nonzero(x|b)
    assert fit(a)>.58 and fit(a[:,::-1])<.37,(fit(a),fit(a[:,::-1]))
    print('Front/back image overlap',round(fit(a),3),round(fit(a[:,::-1]),3))
    text=(root/'Source/Morne/ProofVisit.h').read_text(encoding='ascii')
    notes=re.findall(r'^    \{".*"\},?$',text,re.M);assert len(notes)==12
    with Image.open(art/'T_WatchCopies.png')as im:
        assert im.size==(4096,2048) and im.mode=='RGB' and not im.info
        for i in range(len(notes)):
            x=i%4*1024;y=i//4*672
            tile=np.asarray(im.crop((x,y,x+1024,y+672)).convert('L'))
            assert (tile[121:519,38:986]<91).mean()>.027 and not (tile[122:514,981:1000]<80).any(),i
            if i==9:
                for a in [49,535]:assert (tile[545:613,a:a+403]<101).mean()>.32
                assert (tile[545:610,492:525]>155).mean()>.9


def check(art,street=None):
    street=street or art
    items={r['name']:r for g in json.loads((art/'manifest.json').read_text()).values() for r in g}
    assert 'SM_ProofLeaf' in items,'no market copy at the actual hinge'
    for name,mat in (('ProofLeaf','SurveyMetal'),('ProofBed','SurveyMetal'),('ProofLatch','SurveyMetal'),
                     ('ProofGlass','ProofGlass'),('ProofRub','ProofRub'),('OvenRail','SurveyMetal')):
        entry=items['SM_'+name]
        assert entry['mat']=='M_'+mat and not entry['collision'] and not entry['nanite']
        v,tri=load(art/entry['file']);assert np.isfinite(v).all() and len(tri)<32000
    b,=items['M_WatchRoll']['blocks'];assert b['inputs']['PaperRoll']=='T_WatchCopies'
    assert all(b['inputs'][k]=='S:0' for k in ('Leaf','LastLeaf','Feed','Select'))
    assert items['M_ProofGlass']['double'] and items['M_ProofGlass']['kind']=='silver'
    pixels(art)
    base,glass,leaf,latch,rub,rail=[load(art/('SM_'+n+'.bin'))for n in ('ProofBed','ProofGlass','ProofLeaf','ProofLatch','ProofRub','OvenRail')]
    def p(part):return part[0][:,:3].astype(float)
    floor,stone,oven,stock,slip=[load(street/('SM_'+n+'.bin')) for n in ('RowFlags4','RowNorth2','BreadOven','OvenStock','Carbon')]
    origin=np.array([48.57,-10.928,1.485]);hinge=Rotation.from_euler('xyz',[0,32,90],degrees=True)
    def world(a):return hinge.apply(a)+origin
    pts=p(glass);centre=pts.mean(0)
    assert abs(centre[1]-.143)<1.e-6 and np.ptp(pts[:,0])<1.e-6 and np.max(np.abs(pts[:,0]))<1.e-6
    assert np.corrcoef(pts[:,1],glass[0][:,10])[0,1]<-.99999 and (glass[0][:,3]>.999).all()
    assert np.corrcoef(pts[:,2],glass[0][:,11])[0,1]<-.99999
    fixed=p(rub);assert .004<fixed[:,0].min()<=fixed[:,0].max()<.008
    for side in (-1,1):
        take=side*fixed[:,1]>0
        assert np.corrcoef(fixed[take,1],rub[0][take,10])[0,1]>.99999
        assert np.corrcoef(fixed[take,2],rub[0][take,11])[0,1]<-.99999
        want=pts if side==1 else pts*[-1.,-1.,1.]
        def coords(v):return v[np.lexsort((v[:,2],v[:,1])),1:]
        assert abs(coords(want)-coords(fixed[take])).max()<1.e-6
    leafpts=np.vstack([p(leaf),pts]);assert abs(leafpts[:,2]).max()<.145
    pad=p(latch);q=pad[np.abs(pad[:,0]+.01266)<.00001]
    assert len(q)>8 and np.min(np.linalg.norm(q[:,1:]-[-.353,0.],axis=1))<.0001
    assert pad[:,0].min()>-.01267 and pad[:,1].max()<-.295
    for degrees in range(181):
        z=Rotation.from_euler('z',degrees,degrees=True).apply(leafpts)
        assert world(z)[:,1].min()>-11.30,('carrier in aisle',degrees)
        assert z[:,1].min()>pad[:,1].max()+.02
        assert z[:,0].max()<.0055,('leaf catches paper',degrees)
    def faces(piece):return p(piece)[piece[1]]
    basep=world(p(base));counter=faces(stone);top=faces(floor)
    for legs,tri,z in ((basep,counter,1.139),(p(rail),top,.319)):
        # The roundover lifts away from the floor. Check every point on
        # both flat bearing faces rather than sampling vertices on a radius.
        contact=legs[legs[:,2]<legs[:,2].min()+.000003];assert len(contact)>=8 and z-.002<legs[:,2].min()<z+.0005
        assert np.ptp(contact[:,0 if z>1 else 1])>.35
        for pt in contact:
            d=distances(tri,pt,pt+[0,0,1]);assert len(d) and -.00001<=d.max()<.0025,('unseated foot',pt,d)
    screen=Rotation.from_euler('y',22,degrees=True).apply(p(slip))+[98.4,-14.92,1.485]
    assert screen[:,0].min()>98.30 and screen[:,0].max()<98.55
    assert np.max(p(rail)[:,0])<98.55 and np.min(p(rail)[:,0])>98.30
    assert p(rail)[:,2].max()>1.45
    for x in (97.74,97.92,98.05):
        for y in (-14.99,-14.86):
            for point in ([-.016,0.,0.],[-.016,-.12,-.116],[-.016,.12,-.116],[-.01266,-.263,0.]):
                target=Rotation.from_euler('y',22,degrees=True).apply(point)+[98.4,-14.92,1.485]
                assert sees(np.concatenate([faces(oven),faces(stock),faces(rail)]),[x,y,1.94],target)
    print('181 carrier poses, two fixed rubbings, seated feet, choice rows and press in sight.')


if __name__=='__main__':check(*map(Path,sys.argv[1:]))
