"""Wind-built berm relief taken from the foot of the actual filao scans.

The coarser walker and the rendered beach share this displacement. The ridge
on the windward side fades toward an eroded trough on the downhill side.
No light or camera direction enters the calculation. All distances in metres.
"""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from terrain import smooth,coast,sand


def anchors(d):
    from field import Field
    from tideline import grove
    f=Field();grove(f)
    for stand in f.stands.values():
        name=stand['mesh']
        if not (stand['collision'] and name.endswith('Bark')):continue
        file=Path(d)/(name+'.bin');_,n,_,_=np.fromfile(file,'<u4',4)
        vertices=np.memmap(file,'<f4',mode='r',offset=16,shape=(int(n),18))[:,:3]
        spread=np.linalg.norm(vertices[:,:2],axis=1)
        exposed=vertices[(vertices[:,2]<.49)&(vertices[:,2]>-.27)&(spread>.19)]
        for row in stand['poses']:
            x,y,z,yaw,pitch,roll,sx,sy,sz=row
            points=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(exposed*[sx,sy,sz])+np.array([x,y,z])*.01
            h=points[:,2]-sand(points[:,0],points[:,1]);live=(h>-.08)&(h<.17)
            if np.any(live):yield (x*.01,y*.01),points[live,:2]


def lee_sculpt(p):
    """Shallow gouges and drift lips above the swash, on both the physics
    and visual surface. Do not disturb the old shoreline trail, the hydraulic
    apron or the cliff. Uphill relief is disordered and physical, not a row
    of identical ellipses, nor a shadow painted into the sand colour.
    """
    x,y,z=p.T;b=y-coast(x)
    mask=(np.abs(x)<53.)&(b>2.65)&(b<13.9)&(y>4.44)
    xx,yy=x[mask],y[mask];off=b[mask]
    def grain(u,v):
        # A C2 reconstruction avoids a grid of flat shelves in raking light.
        i=np.floor(u);j=np.floor(v);s=u-i;t=v-j
        def q(r):return r**3*(r*(r*6.-15.)+10.)
        def h(a,b):
            f=np.sin(43.153*a+171.16*b+1.213)*15698.6234
            return (f-np.floor(f))*2.-1.
        sx,sy=q(s),q(t)
        return (h(i,j)*(1.-sx)+h(i+1,j)*sx)*(1.-sy)+(h(i,j+1)*(1.-sx)+h(i+1,j+1)*sx)*sy
    along=.9397*xx-.342*yy;across=.342*xx+.9397*yy
    pocket=grain(.87*xx+.48*yy,.86*yy-.48*xx)
    loose=grain(1.66*along-.58*across+2.921,2.1*across-1.024)
    banks=grain(2.85*along+.23*pocket,3.54*across+.32*loose)
    nib=grain(-2.87*xx+3.03*yy,3.73*xx+3.36*yy+.14*loose)
    shoulder=np.tanh(.94*banks+.41*nib+.98*loose+.49*pocket)
    gouge=grain(3.21*xx+.54*yy+.115*nib,5.21*yy-1.17*xx-.27*pocket)
    collapse=.0118*shoulder+.0031*nib+.0035*gouge
    collapse+=.00203*np.exp(-((gouge+.33)/.24)**2)-.00317*smooth(.42,.91,-gouge)
    taper=smooth(2.65,4.35,off)*smooth(13.9,10.43,off)*smooth(4.44,5.78,yy)*smooth(53.,32.,abs(xx))
    p[mask,2]+=taper*collapse


def redistribute(d,p):
    lee_sculpt(p)
    rows=list(anchors(d));assert rows,'Missing imported near filao geometry'
    origins=cKDTree([a[0]for a in rows]);buds=np.vstack([a[1] for a in rows]);fans=cKDTree(np.unique(np.round(buds,2),axis=0))
    x,y,z=p.T;b=y-coast(x);mask=(np.abs(x)<65)&(b>5.86)&(b<30)
    x,y=x[mask],y[mask];dist,i=origins.query(p[mask,:2]);delta=p[mask,:2]-origins.data[i]
    # Broad leeward heap, narrow sand collar enveloping low runners,
    # wind-scoured channels between the root toes. No round stump halos.
    a=fans.query(p[mask,:2],distance_upper_bound=.95)[0]
    fx,fy=delta.T;phi=np.sin(3.21*x-2.95*y)+.73*np.cos(5.36*x+4.7*y)
    toe=smooth(.64,.032,a)*(.83+.19*phi)
    hill=smooth(2.84,.22,np.hypot(fx-.115*phi,fy+.30))
    lee=(.32+.46*smooth(.0,.48,fy)+.21*phi)
    kink=(.76+.18*np.sin(4.1*x+6.23*y)+.11*np.sin(10.03*x-9.17*y))
    slump=(.024*hill+.031*toe)*kink+.012*lee*hill-.009*smooth(.2,.52,a)*hill
    drifts=smooth(5.96,7.53,b[mask])*smooth(30,26,b[mask])
    dz=drifts*np.clip(slump,-.012,.067)
    p[mask,2]+=dz
    print('Sand collars',len(rows),'near trees, affected samples',int(np.count_nonzero(dz)), 'peak mm',round(float(dz.max())*1000,2))
