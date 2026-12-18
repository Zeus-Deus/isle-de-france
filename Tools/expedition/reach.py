"""Phalanges on a flat ledge, sleeve against the elbow and a running locker.
Millimetres for the wrist and digits, metres at the transfer boundary. Local
+X points into the cliff, +Y outside the right hand, +Z uphill. The fingertip
contact plane is at Z 97 mm and starts 18 mm beyond the wrist origin.
"""
import sys
import numpy as np
from scipy.interpolate import CubicSpline,LinearNDInterpolator
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
from assets import Assets,mesh,block
from library import shader
from hardware import Kit
from hand import union,smooth,unit,segment
import belay


def palm(lib):
    start=np.array([-41.,-93.,-53.]);pitch=1.071
    x,y,z=[a.astype('f') for a in np.ogrid[tuple(slice(float(a),float(b),pitch) for a,b in zip(start,[92.,68.,166.]))]]
    sdf=np.full((x.size,y.size,z.size),1.e4,dtype='f')
    def chain(ray,k):
        nonlocal sdf
        line=np.array(ray,dtype='f');d=None
        for a,b in zip(line,line[1:]):
            tube=segment(a[:3],b[:3],a[3],b[3],(x,y,z));d=tube if d is None else union(d,tube,3.)
        sdf=union(sdf,d,k)
    def pad(p,r,k):
        nonlocal sdf
        q=np.sqrt(((x-p[0])/r[0])**2+((y-p[1])/r[1])**2+((z-p[2])/r[2])**2)
        sdf=union(sdf,(q-1)*min(r),k)
    pad((0,0,1),(22.5,29.3,36),12.)
    pad((-2.,0,37.),(17.6,35.9,54.),14.)
    pad((1,-3,68),(17.3,43.,28.),12.)
    pad((2,21,38),(15.6,18.3,41.),12.)
    pad((4,-19,43),(16.,18.,39.),10.)
    rays=[]
    for i,(lateral,base,pip,tip) in enumerate([(-32.,74.,111.,57.),(-11.,80.,117.,67.),(10.,75.,111.,61.),(30.,65.,102.,48.)]):
        scale=[1.,1.053,.972,.873][i];splay=[-3.1,-.8,1.,3.7][i]
        v=np.array([(-2.,lateral,base,12.23*scale),(10.,lateral+.43*splay,pip,10.32*scale),
                    (tip*.61,lateral+splay,112.+[1.,5.,2.,-3.][i],8.92*scale),(tip,lateral+.49*splay,104.+i*.25,8.48*scale)])
        rays.append(v);chain(v,9.3)
    thumb=np.array([(6,-24,23,17),(5,-43,45,14.78),(2,-53,64,12.71),(3,-60.,82.3,10.4)])
    chain(thumb,10.7);rays.append(thumb)
    pressed=sdf
    # Cut the web spaces from the joined knuckle masses. Each saddle
    # rises towards the ledge; the proximal side of the web sits lower.
    # Flare away from the contact plane, not through the pressed pads.
    for i,(centre,lean,height,width) in enumerate(((-21.7,-1.62,85.,1.36),
            (-.5,.1,84.,1.16),(19.8,2.1,79.,1.62),(-46.,-1.6,68.,1.82))):
        across=centre+lean*smooth((z-height+4)/30.)+.027*(x-6.)
        notch=np.abs(y-across)-width
        root=height+.12*x+(.008 if i<3 else .036)*(x-4.)**2
        if i<3:
            root+=smooth((x-10.)/13.)*(98.7-root)*smooth((47.-x)/12.)
            notch=notch+(.28,.22,.46)[i]*np.exp(-((z-112.+i*2.)/7.)**2)
        slot=-union(-notch,z-root,2.1)
        sdf=-union(-sdf,slot,3.8)
    # Distinct pads, drawn against the same chip profile as the rock sculpt.
    def sculpt(sdf):
        sdf=-union(-sdf,np.maximum(17.65-x,z-96.7),2.1)
        p,f,_,_=marching_cubes(sdf,level=0.,spacing=(pitch,)*3,allow_degenerate=False,gradient_direction='ascent');p=p.astype(float)+start
        edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);N=len(p)
        conn=coo_matrix((np.ones(len(edges)),edges.T),shape=(N,N)).tocsr();mass=conn.sum(1).A
        for step in (.56,-.44,.52,-.37,.37):p+=step*(conn@p/mass-p)
        if np.einsum('ij,ij->',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]]))<0:f=f[:,[0,2,1]]
        n=mesh.unit(mesh.accum(N,f,np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])))
        return p,f,n
    p,f,n=sculpt(sdf)
    # Subdivision smoothing can carry small changes six rings beyond a
    # web. Keep the uncut surface solution in the support patches, where
    # the tessellation is identical, including the little finger heel.
    ref,_,normals=sculpt(pressed)
    def support(q):return (q[:,0]>17.9)&(q[:,2]<97.5)
    keep,old=support(p),support(ref)
    assert np.allclose(p[keep],ref[old],atol=.01)
    p[keep]=ref[old];n[keep]=normals[old]
    N=len(p)
    x,y,z=p.T;heat=np.zeros(N);lines=np.zeros(N);tendons=np.zeros(N)
    for i,ray in enumerate(rays):
        for j in (1,2):
            d=p-ray[j,:3];u=d@unit(ray[j+1,:3]-ray[j-1,:3]);d2=(d*d).sum(1)
            bent=u+.76*np.sin(.26*y+.122*x+.27*i)+.056*d[:,1];win=np.exp(-d2/(ray[j,3]*1.47)**2)
            lines+=win*(np.exp(-((bent-1.6)/.917)**2)+.55*np.exp(-((bent+1.23)/1.07)**2))
            heat+=win
        if i!=4:
            groove=(y-ray[0,1]*(.34+.00864*z)+.61*np.cos(z*.173))/3.
            tendons+=np.exp(-groove**2)*np.exp(-((z-48.)/36.)**2)*smooth((-x-3.)/12.)
    wrist=z-7.-.047*y+.51*np.sin(y*.34)
    lines+=.58*np.exp(-(wrist/1.49)**2)+.37*np.exp(-((wrist-4.1)/1.91)**2)
    vein=smooth((-x-4.)/13.)*np.exp(-((z-21)/49.)**2)*np.exp(-((y+.22*z-13.+3.*np.sin(.072*z))/2.1)**2)
    fluct=.028*np.cos(z*.289+x*.17)*np.sin(.086*y+1.25)-.027*np.sin(.82*x-.43*y)*np.sin(.58*z)
    # The arm can swing away from the normal of the ledge. Keep the
    # interlocking heel intact and pull the dorsal wrist into the hand
    # with a broad radial plane and a small ulnar styloid, not a band.
    def bell(v,w):return np.exp(-(v/w)**2)
    back=smooth((-x-1.)/11.)
    relief=1.86*bell(y-23.,8.4)*bell(z-14.,11.)+.95*bell(y+23.,10.)*bell(z-18.,15.)
    relief+=back*(.74*bell(z-15.,18.)-.96*bell(y-2.,11.)*bell(z-43.,21.))
    load=np.zeros(N);valley=np.zeros(N);fold=np.zeros(N)
    for i,ray in enumerate(rays[:4]):
        (_,base,h,_),(jx,jy,jz,r)=ray[:2]
        mid=base+(jy-base)*smooth((z-h+3.)/33.)
        lane=y-mid
        # Stagger the four heads. Flatten the top into a plane flanked
        # by collateral ridges, then hollow either side of the tendon.
        arch=bell(z-h+1.6-.13*lane,9.3)*back
        load+=arch*bell(lane,7.1)
        valley+=arch*bell(lane+10.,3.7)
        peak=bell(lane,6.)*bell(z-h-1.,6.8)
        relief+=back*(1.46*peak+arch*(1.54*bell(lane,9.)-1.61*bell(lane+10.,4.)))
        # Shorter transitions under tension between the two flexion
        # lines; axial creases run off the sides at unequal heights.
        t=(z-h)/(jz-h)
        stem=bell(t-.52,.25)*bell(x-1.,10.)*bell(lane,12.)
        relief-=stem*(.94+.54*bell(np.abs(lane)-8.,3.))
        heel=bell(x-jx+6.,10.)*bell(z-jz-2.,10.)*bell(lane,11.)
        relief+=heel*(1.47*bell(np.abs(lane)-4.,3.6)+.63*bell(lane,8.))
        load+=heel*.56
        crease=z-h-.027*lane*lane-.62*np.sin(.39*lane+i)
        fold+=back*bell(lane,6.)*(.54*bell(crease,1.08)+.44*bell(crease+3.1,1.16))
        valley+=bell(lane+10.,3.1)*bell(z-h-20.,23.)*bell(x,18.)
    # Sculpt only the exposed surface. Preserve the contact patch and
    # fade out on the inside of the web where the skin is compressed.
    mask=smooth((z-1.)/12.)*smooth((17.-x)/10.)
    relief+=.18*tendons+.18*vein-.31*fold-.34*valley
    relief+=.62*lines*bell(z-9.,9.)
    p+=n*(.53*vein+1.1*tendons-.69*lines+mask*relief)[:,None]
    heat=np.clip(heat+.48*lines+.21*tendons+.51*load,0.,1.)
    # Red dust from the approach sticks in the flexion lines and the heel
    # of the hand. Freckles, shallow veins and chalk deflect the highlight.
    soil=.49+.17*np.sin(.29*x+.16*y+.26*z)+.27*np.cos(.043*z-.135*x)+.104*np.cos(.53*y+.44*z)
    dust=np.clip(.53*soil+.47*lines+.13*tendons,.03,.87)
    c=([.313,.154,.101]+heat[:,None]*[.076,.007,.002]-vein[:,None]*[.079,.012,.004])*(1.+fluct-.23*lines-.18*smooth((-z-11)/13))[:,None]
    c=c*(1.-dust[:,None]*[.74,.81,.82])+dust[:,None]*[.029,.026,.014]
    c*=(1.-.153*valley-.21*fold-.035*mask+.041*load)[:,None]
    # Match the shadowed end of the forearm where it rolls into the
    # carpus. Soften the transverse folds under dorsal tension.
    join=smooth((18.-z)/19.)*smooth((z+31.)/15.)
    c+=(np.array([.242,.121,.074])-c)*(.68*join)[:,None]
    flex=smooth((x-1.6)/21.)*smooth((z-76.)/18.)*smooth((y+54.)/10.)
    k=Kit();k.add(p*.001,f,(np.c_[c,.508-.102*heat+.031*vein+.177*dust],np.c_[np.full(N,5.),flex]),np.c_[x-.227*z+.447*y,z+.413*y-.062*x]/92.)
    for i,ray in enumerate(rays):
        tip=ray[-1,:3];axis=unit(tip-ray[-2,:3]);back=unit(np.array([-.57,-.72,.1]) if i==4 else np.array([-.15,0.,1.]))
        side=unit(np.cross(axis,back));dorsal=np.cross(side,axis);o=tip-axis*2.7
        local=(p-o)@np.stack([side,axis,dorsal]).T
        sel=(np.abs(local[:,0])<14)&(np.abs(local[:,1])<17)&(local[:,2]>0)&(local[:,2]<16)&((n@dorsal)>.12)
        surface=LinearNDInterpolator(local[sel,:2],local[sel,2])
        # Continuous cuticle and a clipped free margin. One centre
        # vertex and concentric, welded loops avoid a pinhole and a
        # lighting seam along the sidewall of the curved nail.
        count=40
        a,r=np.meshgrid(np.arange(count)*2.*np.pi/count,np.linspace(.085,1.,12))
        sx=np.r_[0.,(np.sign(np.cos(a))*np.abs(np.cos(a))**.596*r).ravel()]
        sy=np.r_[0.,(np.sign(np.sin(a))*np.abs(np.sin(a))**.614*r).ravel()]
        r=np.r_[0.,r.ravel()]
        nx=sx*[5.4,5.75,5.31,4.35,6.65][i]*(1.+.061*sy)
        ny=(sy-.14*sx*sx+.043*sx)*[6.39,6.86,6.24,5.48,7.61][i]-.74
        height=surface(nx,ny);assert np.isfinite(height).all(),('missing nail bed',i)
        free=smooth((sy-.704+.13*sx*sx)*6.7)
        moon=smooth((-.67-sy-.29*sx*sx)*9.)
        rim=smooth((r-.78)/.22)
        rise=.435+.084*sy-.104*sx*sx+.09*free-rim*(.54-.12*free)
        plate=o+nx[:,None]*side+ny[:,None]*axis+(height+rise)[:,None]*dorsal
        warm=np.array([.428,.226,.173])+(.81*free+.18*moon)[:,None]*[.21,.23,.197]
        warm*=1.-.206*rim[:,None]
        ring=np.arange(1,count+1);next_ring=np.roll(ring,-1)
        fan=np.column_stack([np.zeros(count,dtype=int),ring,next_ring])
        band=np.column_stack([ring,ring+count,next_ring+count,ring,next_ring+count,next_ring])
        faces=np.vstack([fan]+[band.reshape(-1,3)+j*count for j in range(11)])
        k.add(plate*.001,faces,(np.c_[warm,.335+.068*rim],np.tile((6.,0. if i==4 else 1.),(r.size,1))),np.c_[nx,ny]/35.)
    k.write(lib,'SM_EdgeGrip','M_EdgeGrip')


def arm(lib):
    def weave(k,profile,kind):
        chart=np.array(profile);u,v=np.meshgrid(np.linspace(0,len(chart)-1,97),np.linspace(-np.pi,np.pi,82),indexing='ij')
        z,x,y,rx,ry=np.moveaxis(CubicSpline(np.arange(len(chart)),chart)(u),-1,0)
        if kind==5:
            relief=.27*np.sin(7*v-.03*z)+.34*np.cos(5*v+.11*u)
            flow=np.exp(-((v+1.32-.33*np.cos(z*.042))/.099)**2)*smooth((z+127.)/47.)
            relief+=.74*flow
            dye=np.array([.303,.151,.093])*(1.+.037*relief-.21*smooth((-z-83)/37)-.199*smooth((z+54.)/51))[:,:,None]-flow[...,None]*[.056,.002,.001]
            gloss=.53+.014*relief
        else:
            pleats=(1.03*np.sin(8*v+u*.44)+1.55*np.cos(5*v+.157*u)+.7*np.cos(19*v+u*.672))
            seam=np.exp(-(np.sin(v-.14+.024*u)/.096)**2)
            crease=(.6-.4*np.cos(3*v))*np.sin(.181*z+4.*v+np.sin(.03*z+2.*v))
            relief=pleats+1.23*seam+1.59*crease
            dye=(.95+.059*pleats+.291*seam+.098*crease)[...,None]*[.105,.186,.221]
            gloss=.82-.019*seam
        p=np.stack([x+(rx+relief)*np.cos(v),y+(ry+relief)*np.sin(v),z+.9*np.sin(v*3+u*.22)],-1)
        k.add(p*.001,mesh.grid(*u.shape)[:,[0,2,1]],(np.c_[dye.reshape(-1,3),gloss.ravel()],np.tile((kind,0.),(u.size,1))),np.stack([v*.312,-z*.0065],-1))
    k=Kit()
    weave(k,[[-141,-2,0,27,24],[-116,-2,0,33,32],[-79,1,1,29,30],[-48,1,0,23,30],[-22,0,0,21,27],[-9,0,0,21,28],[0,0,0,19,26],[14,-3,0,16,19],[22,-3,0,7,9]],5)
    weave(k,[[-276,0,0,41,38],[-270,0,0,49,46],[-254,0,0,54,49],[-223,2,1,53,49],[-192,2,2,49,48],[-169,3,1,54,49],[-147,3,0,48,41],[-132,2,0,46,43],[-124,1,0,47,44],[-115,0,0,46,42],[-102,-1,0,46,42],[-98,-2,0,41,38],[-103,-2,0,36,33],[-115,-2,0,31,29]],1)
    k.write(lib,'SM_LoadArm','M_Stride')
    k=Kit();weave(k,[[-348,0,0,19,17],[-336,0,0,42,38],[-315,0,0,52,49],[-293,0,0,56,51],[-262,0,0,58,53],[-231,-2,2,57,51],[-173,-2,0,68,61],[-126,-3,0,69,65],[-65,0,1,74,71],[-21,1,0,72,65],[6,0,0,62,54],[31,0,0,42,39],[46,0,0,9,7]],1)
    k.write(lib,'SM_ReachSleeve','M_Stride')


def build(lib):
    lib.material('M_EdgeGrip',block('Red dust / four fingers',shader('stride'),'Albedo Nrm Rough Spec',TUV='UV',Tailor='UV1',Tone='Vertex',Matte='Alpha',Weave='T_StrideWeave',ClothN='T_StrideNormal',P='World',Wick='V:-8,-1,-8',Dirt='T_Patch'),
        block('Unload distal joints','''
float3 v=Site-Knuckle;
float2 xy=float2(dot(v,Inward),dot(v,Raised));
float k=1.18*Flex.y*Uncurl;
float2 shift=(cos(k)-1.)*xy+sin(k)*float2(-xy.y,xy.x);
return Inward*shift.x+Raised*shift.y;''','Bend',Site='Original',Knuckle='V:0,0,0',Raised='V:0,0,1',Inward='V:1,0,0',Flex='UV1',Uncurl='S:0'))
    palm(lib);arm(lib)
    k=Kit();belay.clip(k,np.zeros(3),body=belay.ALLOY);k.write(lib,'SM_Runner')
    k=Kit();belay.line(k,np.linspace([0.,0.,0.],[0.,0.,1.],168),diameter=.012,up_axis=belay.Y);k.write(lib,'SM_Jackline')

if __name__=='__main__':
    lib=Assets(sys.argv[1]);build(lib);lib.commit()
