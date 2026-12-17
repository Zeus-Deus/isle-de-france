"""Tessellate shore and shelf in nested strips; tightly sample the two old trails."""
from pathlib import Path
import numpy as np
import mesh,terrain


def axis(pairs):
    start=pairs[0]
    result=[]
    for stop,step in pairs[1:]:
        n=max(1,int(np.ceil((stop-start)/step)))
        result.append(np.linspace(start,stop,n+1)[:-1]);start=stop
    return np.concatenate(result+[[start]])


def dune(x,y):
    # Maintain a degree of pixel- and grazing-angle relief in dry sand without a
    # landscape displacement dependency in the cooked game.
    # The wet edge gets finer slope noise in the shader. Dune relief is coherent but
    # aperiodic over the entire walk. Shared by visual, contact and scattered geometry.
    # Smoothly interpolated lattice values give each flank an independent runout.
    def band(u,v):
        i=np.floor(u);j=np.floor(v);fx=u-i;fy=v-j
        fx=fx*fx*(3.-2.*fx);fy=fy*fy*(3.-2.*fy)
        def rand(s,t):
            a=np.sin(s*127.1+t*311.7+17.25)*43758.5453
            return 2.*(a-np.floor(a))-1.
        return (rand(i,j)*(1.-fx)+rand(i+1,j)*fx)*(1.-fy)+(rand(i,j+1)*(1.-fx)+rand(i+1,j+1)*fx)*fy
    p=x*.827-y*.562;q=y*.827+x*.562
    swell=band(x*.93-5.62,y*.85+13.8)
    warp=band(p*2.,q*1.35)
    b=band(p*5.13+swell*.82,q*4.68-warp*.63)*.00385
    c=band(x*8.75+y*2.35-6.1,y*8.3+2.86)*.00128
    return (b+c+.00156*warp)*(.86+.39*swell)+.00052*swell+.00115*band(6.6*x,8.13*y+.53*warp)


def build(d):
    d=Path(d);d.mkdir(exist_ok=True,parents=True)
    xs=axis([-850,(-165,4),(-62,.6),(-16,.12),(-6,.049),(13,.038),(28,.07),(62,.125),(180,.6),(850,4)])
    ys=axis([-1400,(-310,15),(-180,2.4),(-20,1),(-6,.29),(-1,.032),(1.2,.063),(6.9,.036),(13,.077),(19,.086),(30,.24),(65,1.1),(350,12)])
    # Single continuous collision surface; small directional changes over tens of metres
    # avoid a staged flat beach. Limit coarse sea extent beyond the shelf for bounds.
    a,t,uv,aux=terrain.shore_mesh(xs,ys)
    a[:,2]+=dune(a[:,0],a[:,1])*terrain.smooth(.6,3,aux[:,0])*(1-terrain.smooth(7,13,aux[:,0]))
    import toes,json
    a,t,uv,aux=toes.stitch(a,t,uv,aux,xs,ys,dune)
    import collars
    collars.redistribute(d,a)
    (d/'grid.json').write_text(json.dumps([len(xs),len(ys)]))
    print('Beach',mesh.encode(d/'SM_Beach.bin',a,t,uv=uv,uv1=aux),flush=True)
    import breakwater
    breakwater.build(d,axis)
    # Closed, inward-facing background sphere. No actor dependency on EngineSky assets.
    lat=np.linspace(-np.pi/2+.0001,np.pi/2-.0001,49);a=np.linspace(-np.pi,np.pi,113)
    phi,theta=np.meshgrid(a,lat,indexing='ij');phi=phi.ravel();theta=theta.ravel()
    n=np.stack((np.cos(theta)*np.cos(phi),np.cos(theta)*np.sin(phi),np.sin(theta)),axis=-1)
    t=mesh.grid(len(a),len(lat))[:,[0,2,1]]
    print('Dome',mesh.encode(d/'SM_Dome.bin',n*16000,t,n=-n,uv=np.stack((phi,theta),axis=-1)))

if __name__=='__main__':
    import sys
    build(sys.argv[1])
