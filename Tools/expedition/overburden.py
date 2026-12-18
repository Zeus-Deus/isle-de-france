"""The scar on the western wall of the pass. Local metres; independent
roof and floor surveyed against the same indexed triangles as the game.
Supply the original sounding bake, not another heightfield approximation.
"""
from pathlib import Path
import struct,sys
import numpy as np
from scipy.ndimage import map_coordinates
from assets import Assets,load,mesh

X0,Y0,H=-24.,-24.,.25
W,N=609,193
C,S=np.cos(np.deg2rad(-158)),np.sin(np.deg2rad(-158))


def ease(a,b,x):
    p=np.clip((x-a)/(b-a),0.,1.);return p*p*(3.-2.*p)


def base(source,x,y):
    v,t=load(source/'SM_OuterBank.bin');assert np.array_equal(t,mesh.grid(905,374))
    bed=v[:,:3].reshape(905,374,3);xx=bed[:,0,0];yy=bed[0,:,1];z=bed[:,:,2]
    east=-544.+C*x-S*y;north=-785.+S*x+C*y
    i=np.searchsorted(xx,east)-1;j=np.searchsorted(yy,north)-1
    assert i.min()>=0 and i.max()<len(xx)-1 and j.min()>=0 and j.max()<len(yy)-1
    a=(east-xx[i])/(xx[i+1]-xx[i]);b=(north-yy[j])/(yy[j+1]-yy[j])
    return 12.5+((1.-np.maximum(a,b))*z[i,j]+np.minimum(a,b)*z[i+1,j+1]+
                 np.maximum(a-b,0.)*z[i+1,j]+np.maximum(b-a,0.)*z[i,j+1])


def relief(source):
    rng=np.random.default_rng(591635)
    x,y=np.meshgrid(X0+H*np.arange(W),Y0+H*np.arange(N),indexing='ij')
    ground=base(source,x,y)
    def band(u,v,angle):
        a=(x*np.cos(angle)+y*np.sin(angle))/u;b=(-x*np.sin(angle)+y*np.cos(angle))/v
        a-=a.min();b-=b.min();dots=rng.standard_normal((int(a.max()+6),int(b.max()+6)))
        return map_coordinates(dots,[2.+a,2.+b],order=3)
    long=band(8.,4.7,.22);coarse=band(3.42,1.8,-.52);channels=band(3.1,.58,-.38)
    split=band(1.02,.37,.31);fines=band(.43,.34,-.53);nick=band(.47,.68,.45)
    seams=np.exp(-np.abs(channels+.3*coarse)*6.8)
    grain=.13*coarse+.092*channels+.052*split+.03*fines-.139*seams
    # The softer beds run diagonally. Slumped shoulders widen less on the
    # landward side. Bury skirts against the rendered face, including the
    # diagonal chosen by the authoring mesh grid, not a bilinear blend.
    spread=7.95+4.05*ease(8.,22.,x)+1.2*ease(52.,76.,x)
    width=spread+np.clip(.77*long+.84*coarse+.34*channels,-1.7,2.1)
    ridge=ease(22.7,width,np.abs(y))*ease(126.,107.,x+np.clip(long,-2.,2.))
    shell=6.91+1.94*ease(7.5,20.5,x)+1.17*ease(53.,71.,x)+.20*long+grain
    floor=np.interp(x,[-24.,-20.,-16.,-13.,-11.,-9.,-7.5,-5.,-3.,-1.,30.,70.,112.,128.],
                       [-43.,-34.,-25.,-18.,-7.2,-4.32,-3.04,-3.04,-3.41,-3.6,-4.2,-4.34,-5.7,-47.])
    # A thin raised nose of dark lava under the sandy apron. The cascade
    # leaves from two parallel notches on the sides, not the swimmer's line.
    relief=np.clip(.39*long+.36*coarse+.17*channels+.07*split,-1.8,1.8)
    tongue=1.-ease(-11.25,-7.55,x)
    edge=ease(2.42,6.8,abs(y-.29*np.sin(.8*x)))*ease(1.,-5.,x)
    spill=np.exp(-((y-4.9-.59*np.sin(.56*x))/1.18)**2)+.72*np.exp(-((y+5.25+.46*np.cos(.62*x))/1.32)**2)
    pad=floor+relief*(.1+1.46*tongue+.72*edge)+grain*.41-.89*spill*ease(3.,-4.5,x)-edge*(.86+.25*np.sin(.87*x))
    pad=np.where((x>=-4.)&(abs(y)<5.),np.minimum(pad,-3.19-.26*ease(-3.,.0,x)),pad)
    pad=np.where((x>=-7.5)&(x<=-4.)&(abs(y)<2.15),np.clip(pad,-3.31,-2.83),pad)
    pad=ground-.85+(pad-ground+.85)*ridge*ease(-23.,-16.,x)
    # The crown is a separate skin. Stop before the opening, not a ramp
    # through it. The scarp below joins its exposed leading edge to the lip.
    cap=np.clip(shell,5.92+1.76*ease(12.,20.,x)+1.77*ease(51.,71.,x),10.49)
    cap=ground-1.42+(cap-ground+1.42)*ridge
    return x,y,ground,cap,pad,grain,coarse,fines,spill


def add(lib,name,p,colour,kind,uv,flip=False):
    parts=[];cells=[];tint=[];seat=[];start=0
    for pos,col,code,tex,rev in zip(p,colour,kind,uv,flip if isinstance(flip,list) else [flip]*len(p)):
        q=pos.reshape(-1,3);t=mesh.grid(*pos.shape[:2]);parts.append(q);cells.append((t[:,::-1] if rev else t)+start);start+=len(q)
        tint.append(np.c_[np.broadcast_to(col,pos.shape).reshape(-1,3),np.full(len(q),code)])
        seat.append(tex.reshape(-1,2))
    lib.add(name,'M_Spillway',np.concatenate(parts),np.concatenate(cells),uv=np.concatenate(seat),c=np.concatenate(tint))


def build_at(lib,source):
    x,y,g,c,p,grain,coarse,dust,spill=relief(source)
    # A survey covers the entire patch; entries seaward of the overhang
    # collapse under the native bottom. Keep the seam at a single station.
    rim=int(round((-3.-X0)/H));c[:rim]=g[:rim]-1.13
    assert np.isfinite(c+p).all() and np.max(np.abs([c,p]))<190.
    # No triangle can span the front door. Terminate the top grid one
    # row earlier and wrap those otherwise unused points under the shelf.
    uv=np.stack([x,y],2)
    def basalt(v):return np.array([.101,.088,.074])*np.clip(v,.46,1.83)[...,None]
    top=basalt(1.23+.40*grain+.153*coarse+.041*dust)
    lower=basalt(1.08+.36*grain+.14*coarse+.047*dust)
    cap=np.stack([x,y,c],2);pad=np.stack([x,y,p],2)
    # Keep every sample addressable in both terrain and proxy; no ramp
    # crosses the mouth. The independent face closes the cut below.
    tri=mesh.grid(W,N);tri=tri[tri[:,0]//N!=rim-1]
    lib.add('SM_Overburden','M_Spillway',cap.reshape(-1,3),tri,uv=uv.reshape(-1,2),c=np.c_[top.reshape(-1,3),np.full(x.size,.1)])
    add(lib,'SM_Tongue',[pad],[lower],[.1],[uv])
    (lib.d/'Tongue.cave').write_bytes(struct.pack('<4sIIfff',b'FOL1',W,N,X0,Y0,H)+np.rint(np.stack([c,p],2)*100.).astype('<i2').tobytes())
    # Weathered curtain around the aperture. Its lower edge sits inside
    # the threshold at centre, buried in the bank at the wings. Even deep
    # in the cleft, looking out must not reveal a suspended apron.
    r,b=np.meshgrid(np.linspace(0.,1.,85),y[rim],indexing='ij')
    loose=np.sin(1.43*b+3.1*r)+.28*np.sin(5.5*b+11.7*r)+.13*np.cos(11.9*b-13*r)
    lintel=5.36+.145*np.cos(b*2.7)
    inner=ease(3.41,2.99,abs(b));bottom=(p[rim]-.55)*(1.-inner)+lintel*inner
    z=bottom+(c[rim]-bottom)*r
    cut=-3.-np.sin(np.pi*r)*(.95+.34*loose+.14*np.sin(z*1.35+.57*b))
    face=np.stack([cut,b,z],2);stone=basalt(1.03+.16*loose+.13*np.sin(2.75*z-.68*b))
    # First axis from foot to crest, second towards right: normal -X.
    add(lib,'SM_Scarp',[face],[stone],[.1],[np.stack([b,z],2)])
    # Rounded, wind-sorted aprons over the steep runs. Cut out three
    # gullies, each with a washed, chalk-white central streak and a dark
    # contact line; never a floating veil across the entire entrance.
    from scipy.ndimage import map_coordinates as sample
    surfaces=[];shades=[];coords=[]
    for i,(side,span,end) in enumerate(((4.9,1.85,-1.1),(-5.3,1.31,-2.7),(1.05,1.3,-4.15))):
        a,u=np.meshgrid(np.linspace(-21.75 if i<2 else -10.,end,89),np.linspace(-1.,1.,38),indexing='ij')
        b=side+(.18-.24*i)*np.sin(.71*a)+.17*np.sin(.49*a+.36*i)+u*span*(.88+.12*np.cos(.98*a+i))
        row=[(a-X0)/H,(b-Y0)/H]
        height=sample(p,row,order=1)
        cover=ease(1.,.51,abs(u+.056*np.sin(3.*a+2.*u)))*ease(end,end-1.34,a)*ease(a[0,0],a[0,0]+1.56,a)
        ripple=.014*np.sin(16.2*a+2.6*np.cos(2.9*b)+.43*np.sin(7.*a-b))
        z=height-.265+cover*(.346+ripple+.023*np.sin(6.82*b-.49*a))
        surfaces.append(np.stack([a,b,z],2));coords.append(np.stack([a,b],2));shades.append(np.array([.46,.392,.283])*(.84+.10*cover+.068*np.cos(19.*b+.7*a)+.37*ripple)[...,None])
    add(lib,'SM_AshRamp',surfaces,shades,[.9]*len(surfaces),coords)


def build(lib):
    if (lib.d/'SM_OuterBank.bin').is_file():build_at(lib,lib.d)
    else:
        import sounding,tempfile
        with tempfile.TemporaryDirectory(dir=lib.d) as work:
            chart,h=sounding.sound();sounding.shelf(Assets(Path(work)),h,chart);build_at(lib,Path(work))


if __name__=='__main__':
    out=Assets(Path(sys.argv[1]));build_at(out,Path(sys.argv[2]));out.commit()
