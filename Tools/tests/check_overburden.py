"""Survey the joined volcanic bank through the actual transfer format."""
from pathlib import Path
import sys,struct,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);bank=Path(sys.argv[2]);m=json.loads((p/'manifest.json').read_text());v={s['name']:s for s in m['meshes']}
assert {'SM_Overburden','SM_Scarp','SM_Tongue','SM_AshRamp'}<=set(v),'open ceiling and suspended cross section at the lip'
for key in v:
 if key not in ('SM_Overburden','SM_Scarp','SM_Tongue','SM_AshRamp'):continue
 a,t=load(p/v[key]['file']);assert np.unique(t).size==len(a) and len(t)>8500 and not v[key]['nanite'] and v[key]['mat']=='M_Spillway'
 assert a[:,2].max()<10.62 and a[:,2].min()>-190.
 print(key,len(t),'xyz bounds',np.round(np.stack((a[:,:3].min(0),a[:,:3].max(0))),2))
info=(p/'Tongue.cave').read_bytes();tag,w,h,x0,y0,step=struct.unpack_from('<4sIIfff',info)
assert tag==b'FOL1' and w>480 and h>150 and len(info)==24+4*w*h and step<=.25
field=np.frombuffer(info,'<i2',offset=24).reshape(w,h,2)/100.
cap,pad=np.moveaxis(field,2,0);assert np.isfinite(cap+pad).all() and cap.max()<10.62 and cap.min()>-190.
a,t=load(p/'SM_Overburden.bin');b,f=load(p/'SM_Tongue.bin')
for points,z in [(a,cap),(b,pad)]:
 assert len(points)==w*h
 x,y,u=points[:,:3].reshape(w,h,3).transpose(2,0,1)
 assert np.max(abs(x-(x0+step*np.arange(w)[:,None])))<.00002 and np.max(abs(y-(y0+step*np.arange(h))))<.00002
 assert np.max(abs(u-z))<.0055
sample=lambda a,x,y:a[int(round((x-x0)/step)),int(round((y-y0)/step))]
assert sample(pad,-18.,0.)<-22. and -3.49<sample(pad,-7.,-1.6)<-2.42
for x in np.arange(-3,9,.25):assert sample(pad,x,0.)< -2.72
for x,half,top in [(x,5.,5.65) for x in range(-2,22)]+[(x,8.5,7.36) for x in range(22,60)]+[(x,9.1,7.81)for x in range(60,73)]+[(x,10.4,9.36)for x in range(73,104)]:
 for y in np.linspace(-half,half,61):assert sample(cap,x,y)>top,(x,y,top,sample(cap,x,y))
# Check the actual triangles, not a second invocation of the terrain formula.
base,f=load(bank/'SM_OuterBank.bin');xyz=base[:,:3].reshape(905,374,3);xx=xyz[:,0,0];yy=xyz[0,:,1];zz=xyz[:,:,2]
for points in (a,b):
 c,s=np.cos(np.deg2rad(-158)),np.sin(np.deg2rad(-158));px,py=points[:,0],points[:,1];x=-544.+c*px-s*py;y=-785.+s*px+c*py
 i=np.searchsorted(xx,x)-1;j=np.searchsorted(yy,y)-1;u=(x-xx[i])/(xx[i+1]-xx[i]);v0=(y-yy[j])/(yy[j+1]-yy[j]);ground=12.5+(1.-np.maximum(u,v0))*zz[i,j]+np.minimum(u,v0)*zz[i+1,j+1]+np.maximum(v0-u,0.)*zz[i,j+1]+np.maximum(u-v0,0.)*zz[i+1,j]
 edge=(py<y0+.02)|(py>y0+(h-1)*step-.02)|(px>x0+(w-1)*step-.02)
 if points is b:edge|=(px<x0+.02)
 assert np.max(points[edge,2]-ground[edge])<-.12
 inside=(px>=-3.)&(px<103.)&(abs(py)<3.6);assert np.max(ground[inside])<-4.1
 print('Rim burial and central clearance',round(float(np.max(points[edge,2]-ground[edge])),2),round(float(np.max(ground[inside])),2))
print('Registered shelter roof, return bank and exposed sediment lip. Check top, sides, below, first and last light in engine.')
