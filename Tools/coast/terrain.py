"""Procedural foreshore in m. Stagger irregular forms in coast-relative space."""
import numpy as np
from mesh import grid


def smooth(a,b,t):
    z=np.clip((t-a)/(b-a),0,1)
    return z*z*(3-2*z)


def coast(x):
    # Shape applies to the supratidal zone, shallows and water grid alike.
    x=np.asarray(x)
    return (.64*np.sin(x*.163)+.29*np.sin(.39*x)+1.4*np.sin(.048*x)
            +.28*(np.cos(.071*x)-1)+8*np.sin(.009*x)**2 + .00019*x*x)


def surfbar(x):
    return 222 + 16*np.sin(x*.014) + 32*np.sin(x*.0035) + 5.2*np.sin(x*.05)


def shoal(x,off):
    """Orbital ripples between the surf and the darker lagoon floor (m).

    The coast-relative coordinate prevents rows crossing dry land. A slowly
    varying mixture of two differently oriented trains produces forks, curved
    crests and quiet patches. Slope, occlusion, rubble elevations and the
    coarser walking surface come from this same relief, not a screen normal.
    """
    cover=smooth(1.81,2.52,off)*(1.-smooth(5.41,6.,off))*smooth(62.,48.,abs(x))
    # Competing modes bend where a shallow bar diverts the returning current.
    # Phase and energy decorrelate; large stretches between rows smooth out.
    s=off+.053*np.sin(1.75*x-1.65*off)+.025*np.cos(2.71*x+2.42*off)
    s+=.014*np.cos(5.16*x+.28*np.sin(1.35*x)+3.03*off)
    flow=.41*x+.24*off+.38*np.sin(.907*x+.24*off)
    branch=.5+.3*np.sin(flow)+.143*np.cos(1.6*off+.78*x)+.098*np.cos(1.65*x-.46*off)
    u=32.82*s+.86*x+1.89*np.sin(2.71*off+.64*x)+1.2*np.cos(1.38*x-.83*off)
    v=42.28*s-2.08*x+1.29*np.cos(1.86*x+3.33*off)+.71*np.sin(4.6*x-.4*off)
    # The long orbital marks survive in quiet water. Strong oblique
    # return currents replace sections rather than embossing a second
    # regular set over them. Their curved axes splay and coalesce; the
    # weak central section is left smooth as the two fluxes oppose.
    divert=.56*np.cos(1.34*x-.92*off+.38*np.sin(flow))+.39*np.sin(1.79*off-.97*x)+.28*np.cos(.49*x+2.03*off)
    cut=smooth(-.26,.78,divert)
    skew=.30*np.sin(1.35*x-.79*off)+.13*np.cos(2.07*off+.9*x)
    u+=5.56*np.sin(2.12*x+.62*s)+2.35*np.cos(2.23*x-1.19*s)
    v-=4.67*np.sin(2.94*x-.95*s)+2.89*np.sin(2.11*x+2.*s)
    w=28.71*s+16.2*x+3.32*np.sin(2.16*x+.58*off)+1.55*np.cos(1.25*x-2.45*off+skew)
    k=33.84*s-18.82*x+2.74*np.cos(2.45*x-2.63*off)+1.08*np.sin(1.9*x+2.9*off-skew)
    frontal=branch*np.cos(u)+(1.-branch)*np.cos(v)
    lateral=(.5+skew)*np.cos(w)+(.5-skew)*np.cos(k)
    crest=(1.-.83*cut)*frontal+(.07+.86*cut)*lateral
    # Light sharper crests, gently rounded troughs; the buried features are
    # static over a walk. Capillary and caustic motion are separate fields.
    energy=.72+.24*np.cos(.93*x-.86*off)+.21*np.sin(.73*x+1.81*off)
    gap=.76*np.sin(1.4*x+2.83*off)+.49*np.sin(.36*x-2.05*off)+.27*np.cos(2.58*x-4.08*off)
    ridges=.00717*energy*(crest+.16*(crest*crest-.33))*(1.-.88*smooth(.28,1.08,gap))
    pools=.020*np.cos(flow+.83*s)+.010*np.sin(1.89*s-.57*x+.54*np.sin(x))
    return cover*(ridges+pools)


def sand(x,y):
    a=y-coast(x)
    # Broad dry berm, a finer lower lip and then the lagoon shelf. The fins between coral
    # heads are raised and scoured at different frequencies; no vertical wall at the reef.
    z=.083*a-.022*smooth(.0,4,a)*np.clip(a-3.5,0,12.5)
    z=np.where(a>16,1.053+.016*(a-16),z)
    z=np.where(a>40,1.437+.002*(a-40),z)
    w=smooth(-.4,4,a)*(.57+.43*smooth(8,14,a))
    z=z+w*(.104*np.sin(.191*x+.316*y)+.064*np.cos(.313*x-.55*y)+.052*np.sin(1.46*y+.17*x)*np.sin(.47*x-.7*y)
           +.014*np.cos(1.93*x+1.23*y)+.013*np.cos(2.5*x-3.7*y)+.0065*np.sin(4.21*x+y)*np.cos(8*y+5*x))
    z=z+.007*np.sin(1.92*x-.41*y)*np.sin(2.23*y+.24*x)+.004*np.cos(3.55*x+1.33*y)*np.sin(3.7*y)
    z=z+smooth(7,22,a)*(.24*np.cos(.28*x+.16*y)+.2*np.cos(.24*x-.33*y))
    # Crossed wet-side capillary relief dies away on the dry lip. A regular
    # product of sines across the whole dry berm reads as embossed diamonds
    # under the low light; the aperiodic dry relief comes from geology.dune.
    z=z+.0022*np.sin(x*11.09+y*4.3)*np.cos(y*18.4+x*.4)*smooth(-.8,1.3,a)*(1.-smooth(.4,2.1,a))
    b=surfbar(x); dist=-a
    reef=np.exp(-((b-dist)/13)**2)
    depth=.83+.0068*dist+.25*np.sin(.125*x+.193*y)+.12*np.cos(.46*x-.253*y)+.14*np.sin(.61*x+.31*y)
    depth=np.maximum(.17,depth*(1-.82*reef))
    drop=smooth(-1,95,dist-b)
    sandfan=np.exp(-((x+180+np.sin(.035*dist)*23)/64)**2)*smooth(-50,90,dist-b)
    depth+=drop*(89+9*np.sin(x*.055-y*.041)+42*sandfan)
    # Only sample full-frequency ripples in the relatively fine inner strip.
    band=(dist>1.81)&(dist<6.)&(abs(x)<62.)
    bottom=z+smooth(5,15,dist)*(-depth-z)
    if np.any(band):
        xx,dd=np.broadcast_arrays(x,dist)
        if np.ndim(bottom)==0:return bottom+shoal(xx,dd)
        bottom[band]+=shoal(xx[band],dd[band])
    return bottom


def footfall(x,y,side):
    """Old steps with slumped walls, an imperfect sand lip and softened toe pits."""
    y=y*side
    # The second wash has half-filled the toe pits, rather than dissolving every
    # hollow equally. Keep this function shared by the coarse grid and stitched fan.
    x=x+.0022*np.sin(71*y+23*x)+.0011*np.cos(103*y-45*x)
    y=y+.0019*np.sin(75*x-26*y)+.0014*np.sin(96*y+19*x)
    def oval(cx,cy,rx,ry): return ((x-cx)/rx)**2+((y-cy)/ry)**2
    ball=oval(.047,.001,.054,.051)
    heel=oval(-.081,.002,.052,.037)
    outer=oval(-.018,.021,.077,.022)
    arch=oval(-.025,.006,.076,.031)
    mound=np.minimum(np.minimum(ball,heel),outer)
    # The heel and ball retain a deep core, but the sunward walls have
    # slumped. Fine grains fill the bridge between them more slowly.
    depression=.0077*np.exp(-.87*heel**1.12)+.0065*np.exp(-.89*ball**1.19)+.00263*np.exp(-.91*outer**1.18)+.00213*np.exp(-arch**1.2)
    for i,(tx,ty,sz) in enumerate(((.110,-.032,.014),(.112,-.008,.011),(.105,.011,.010),(.097,.029,.009),(.088,.044,.008))):
        toe=oval(tx,ty,sz*1.35,sz)
        depression+=.00385*np.exp(-toe*.91)*(1-.054*i)
        mound=np.minimum(mound,toe)
    lip=.00179*np.exp(-((mound-2.03)/1.16)**2)
    return lip*(.94+.23*np.sin(72*x-34*y)+.17*np.sin(108*y+17*x))-depression


def old_tracks():
    rng=np.random.default_rng(814)
    for j in range(2):
        x,y=(-17.4,1.85) if j==0 else (7.,4.7)
        for i in range(53 if j==0 else 21):
            side=(-1)**i
            x+=rng.uniform(.52,.74)
            yy=coast(x)+y+side*rng.uniform(.069,.105)+.24*np.sin(x*.52)
            if j: yy+=.115*(x-7.)
            a=np.arctan2(float(coast(x+.25)-coast(x-.25)),.5)+rng.uniform(-.13,.14)+side*.08
            if j:a+=np.pi
            yield x,yy,a,side,rng.uniform(.38,.925) *(.76 if j else 1.)


def shore_mesh(xs,ys,water=False,tracks=True):
    x,a=np.meshgrid(xs,ys,indexing='ij');x=x.ravel();a=a.ravel()
    y=a+coast(x); z=np.zeros_like(x) if water else sand(x,y)
    if not water and tracks:
        for cx,cy,r,s,f in old_tracks():
            if cx<xs[0]-.2 or cx>xs[-1]+.2 or cy-coast(cx)<ys[0]-.2 or cy-coast(cx)>ys[-1]+.2: continue
            lo,hi=np.searchsorted(xs,[cx-.2,cx+.2])*len(ys); mask=slice(lo,hi)
            dx,dy=x[mask]-cx,y[mask]-cy
            z[mask]+=footfall(dx*np.cos(r)+dy*np.sin(r),dy*np.cos(r)-dx*np.sin(r),s)*f
    p=np.stack((x,y,z),axis=-1)
    t=grid(len(xs),len(ys))
    return p,t,p[:,:2],np.stack((a,surfbar(x)),axis=-1)
