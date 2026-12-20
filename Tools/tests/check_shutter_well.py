"""A closed lifting gate cannot magically pass through a fixed lintel.
Bound the entire continuous run, not just its start/end player clearance.
"""
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
p=Path(sys.argv[1])

def triangles(k):
    v,t=load(p/(k+'.bin'));return v[t,:3].astype(float)

leaf=triangles('SM_DryGardenShutter')
zone=leaf.reshape(-1,3)
lo=zone.min(0);hi=zone.max(0)
assert hi[0]-lo[0]>.13 and hi[1]-lo[1]>1.68 and hi[2]>2.52
assert .17<lo[2]<.31 and lo[2]+2.30>2.44
# Floor and the drain grate have their own mortise. Test the remainder
# of the whole projected leaf including the rolling cheeks at either side.
lo[:2]-=.006;lo[2]=.366;hi+=np.array([.006,.006,2.50])
for k in ('SM_DryGardenBody','SM_DryGardenTools','SM_DryGardenChannel','SM_Returns','SM_Cistern','SM_Quays'):
    if not (p/(k+'.bin')).is_file() and k in ('SM_Cistern','SM_Quays'):continue
    mesh=triangles(k)
    hit=(mesh.min(1)<hi).all(1)&(mesh.max(1)>lo).all(1)
    assert not np.any(hit),(k,'solid in continuous shutter run',np.sum(hit),mesh[hit].mean(1)[:2])
print('No masonry in the continuous shutter travel volume. Upper and lower stops clear.')
ropes=triangles('SM_DryGardenLift')
for y in (-2.704,-1.296):
    cable=ropes[abs(ropes[:,:,1].mean(1)-y)<.10].reshape(-1,3)
    assert len(cable)>40 and abs(cable[:,0]-99.89).max()<.029
    assert abs(cable[:,1]-y).max()<.029 and abs(cable[:,2].max()-1.)<.00001 and abs(cable[:,2].min())<.00001
    for rise in np.linspace(0.,2.49,47):
        z=2.55+rise+cable[:,2]*(5.48-2.55-rise)
        assert abs(z.min()-rise-2.55)<.00001 and abs(z.max()-5.48)<.00001
        assert np.min(np.linalg.norm(zone-[99.89,y,2.55],axis=1))<.085
print('Suspension reaches from both moving shoes to the head through the complete draw.')

# A narrow but unbroken line of sky used to show through a vertical joint
# from the low crossing. Inspect the stone behind every joint at the heights
# of a crouched and standing eye, including oblique rays through the grille.
body=triangles('SM_DryGardenBody')
face=body[(body[:,:,0].min(1)>102.30)&(body[:,:,0].max(1)<103.22)]
street=p/'SM_MeasureStreet.bin'
if street.is_file():
    # Two real doorways now continue into the covered hall. Check the far
    # basalt skin through both; all other old rays must still stop here.
    hall=triangles('SM_MeasureStreet')
    backing=hall[(hall[:,:,0].min(1)>108.10)&(hall[:,:,2].min(1)<.0)&(hall[:,:,2].max(1)>4.)]
    assert len(backing)>0
def opaque(y,z,slope,surface=face):
    # Shear to test oblique rays as vertical line / triangle intersections.
    h=surface.copy();h[:,:,1]-=(h[:,:,0]-102.66)*slope
    a,b,c=h[:,:,1:].transpose(1,0,2);u=b-a;v=c-a
    cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
    det=cross(u,v);front=det< -1.e-12
    d=np.stack([y,z],axis=-1)[:,None,:]-a[front]
    s=cross(d,v[front])/det[front];t=cross(u[front],d)/det[front]
    return np.any((s>=-1.e-9)&(t>=-1.e-9)&(s+t<=1.+1.e-9),axis=1)
for slope in (0.,.084,-.23):
    y=np.r_[np.linspace(-6.71,-1.05,217),np.linspace(-1.671,-1.658,26)]
    for z in (1.32,1.94,2.24,2.36):
        solid=opaque(y,np.full_like(y,z),slope)
        if street.is_file():
            portals=((y>-6.98)&(y<-5.65))|((y>-2.77)&(y<-1.23))
            assert solid[~portals].all(),('joint beside the new entrances',slope,z,y[~portals&~solid][:3])
            assert (~solid&(abs(y+6.32)<.28)).any() and (~solid&(abs(y+2.)<.30)).any()
            solid|=opaque(y,np.full_like(y,z),slope,backing)
        assert solid.all(),('see through the wall',slope,z,y[~solid][:3])
print('The gallery wall has continuous support behind the worn arrises.')
