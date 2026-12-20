"""Workers' hands, expression, eyes and fitted grooms."""
import numpy as np
from numpy import pi,cos,sin,exp
from tailor_mesh import add,tri,compact,grid,unit,normals,refine,asuv,loop,thread,path,sphere


def smooth(x):
    t=np.clip(x,0,1);return t*t*(3-2*t)


def g(x,c,w):return exp(-((x-c)/w)**2)


def cast(v,t,rays,origin):
    """Exit distance from the head, or front surface depth at projected brow samples."""
    a,b,c=(v[t]-origin).transpose(1,0,2);e=b-a;f=c-a;n=np.cross(e,f)
    if rays.shape[-1]==2:
        h=rays.reshape(-1,2)
        idx=(n[:,0]>0)&(a[:,0]>.025)&(abs(a[:,2])<.044)
        a,e,f,n=[q[idx] for q in (a,e,f,n)]
        y=h[:,0,None]-a[:,1];z=h[:,1,None]-a[:,2]
        u=(y*f[:,2]-z*f[:,1])/n[:,0];w=(z*e[:,1]-y*e[:,2])/n[:,0]
        return np.where((u>=0)&(w>=0)&(w+u<=1),a[:,0]+u*e[:,0]+w*f[:,0],-1).max(1).reshape(rays.shape[:-1])
    d=(n*a).sum(1);idx=d>0
    a,e,f,n,d=[q[idx] for q in (a,e,f,n,d)];gu=np.cross(a,f);gw=np.cross(e,a)
    result=[]
    for r in np.array_split(rays.reshape(-1,3),max(1,rays.size//300)):
        det=r@n.T;u=-(r@gu.T);w=-(r@gw.T)
        good=(det>0)&(u>=0)&(w>=0)&(u+w<=det)
        result.append(np.where(good,d/np.maximum(det,1.e-14),1).min(1))
    return np.concatenate(result).reshape(rays.shape[:-1])


def hands(a):
    q=np.array(a.faces['body'])[:,::-1];c=a.v[q].mean(1)
    for side,sign in [('r',1),('l',-1)]:
        elbow=a.J['lowerarm_'+side];hand=a.J['hand_'+side];axis=unit(hand-elbow)
        select=((c-elbow)@axis>.032)&(c[:,1]*sign>elbow[1]*sign-.05)
        v,b,w=compact(a.v,q[select],a.weights)
        # Keep the final hidden loop well inside the gather when the wrist
        # swings past the narrow return of the rolled cuff.
        along=(v-elbow)@axis
        rad=v-elbow-along[:,None]*axis
        v-=.23*smooth((.109-along)/.035)[:,None]*rad
        # Broaden the finger creases over neighbouring loops. Use topology,
        # not spatial proximity, to avoid blending adjacent fingers together.
        for _ in range(2):
            ring=np.zeros_like(w);count=np.zeros((len(w),1))
            for step in (1,-1):
                np.add.at(ring,b.ravel(),w[np.roll(b,step,axis=1).ravel()])
                np.add.at(count,b.ravel(),1)
            w=.64*w+.36*ring/count
        # Smooth only broad patches on the forearms; preserve nails, knuckles and pads.
        t=tri(b);n=normals(v,t);d=v-hand
        longitudinal=d@axis;sideways=unit(np.cross(axis,[0,0,1]))*sign
        palm=unit(np.cross(a.J['index_01_'+side]-hand,a.J['pinky_01_'+side]-hand))*-sign
        pad=np.clip((n@palm+.3)*.84,0,1)*smooth((longitudinal+.032)/.088)
        color=[180,118,84] if a.neri else [140,83,56]
        color=color+pad[:,None]*[33,40,36]
        nail=0
        for digit in ['index','middle','ring','pinky','thumb']:
            name=digit+'_03_'+side
            tip=a.J[name];direction=unit(tip-a.J[digit+'_02_'+side])
            x=(v-tip)@direction
            dorsal=-palm if digit!='thumb' else np.array([-.12,-sign*.8,.5])
            plate=smooth((x-.004)/.005)*smooth((n@dorsal-.22)/.42)*w[:,a.names.index(name)]
            nail=nail+plate
            pad+=g(x,.012,.008)*smooth((n@palm-.15)/.6)*w[:,a.names.index(name)]*.31
        color+=nail[:,None]*[38,42,37]+a.rng.normal(0,1.8,(len(v),1))
        color+=g(longitudinal,.092,.012)[:,None]*pad[:,None]*[15,16,10]
        uv=asuv('hide',.5+d@sideways*3.1,.5+longitudinal*1.94)
        add(a,v,t,w,color*1.09,0,.54-.17*nail,uv)


def expression(a,v,w):
    # Reconstruct the local aperture at each horizontal station from the
    # original lid rims. Each lid rotates about an offset ball centre. Fade
    # toward each canthus and along the fold, not across the whole socket.
    for sign,side in [(-1,'l'),(1,'r')]:
        x,y,z=((v-a.J['eye_'+side])*1000).T;y=y*sign
        def edge(indices):
            rim=(a.v[indices]-a.J['eye_r'])*1000
            return np.interp(y,rim[:,1],rim[:,2])
        upper=edge([63,60,57,54,1,0,6,9,12,15,18,21])
        lower=edge([69,72,53,50,47,44,41,36,33,30,27,24,21])
        gate=smooth((x-5)/6)*smooth((16-abs(y))/3.5)
        open_width=np.clip((upper-lower)*.108+.12,0,1)*gate
        up=smooth((z-(upper+lower)*.5+.8)/1.6)
        u=up*open_width*smooth((upper+10-z)/8)
        l=(1-up)*open_width*smooth((z-lower+8)/6.7)
        b=smooth((x-4)/8)*smooth((30-abs(y))/12)*smooth((16-abs(z-20))/11)*(1-u-l)
        w=w*(1-u-l-b)[:,None]+u[:,None]*a.one('lid_upper_'+side)+l[:,None]*a.one('lid_lower_'+side)+b[:,None]*a.one('brow_'+side)
    return w


def eyes(a):
    # Cornea axes point along +X. The bulge is subtly raised over the limbal ring.
    for side,sign in [('r',1),('l',-1)]:
        name='eye_'+side;center=a.J[name]
        radius=.01535 if a.neri else .01625
        phi=np.linspace(-pi/2,pi/2,19)[:,None];t=loop(32)[None,:]
        x=sin(phi)+0*t;y=cos(phi)*cos(t);z=cos(phi)*sin(t)
        b=np.stack((x,y,z),axis=-1)*radius
        b[...,0]+=.00059*smooth((x-.907)/.093)
        uv=asuv('eye',.5+(.0002*sign+b[...,1])/.036,.5-b[...,2]/.036)
        grid(a,center+b,name,[255]*3,5,.155,None,uv=uv)
        # Graduated upper lash roots follow the actual upper lid loop.
        ring=a.v[[63,60,57,54,1,0,6,9,12,15,18]].copy();ring[:,1]=sign*abs(ring[:,1])
        lash=path(ring,32)
        binding=expression(a,lash,a.one('head'))
        thread(a,lash+[.00026,0,0],.00041*np.sin(np.linspace(.03,3.10,32))**.45,binding,[40,26,23],1,.5,n=5)
        for k,r in enumerate(lash[3:-1]):
            h=(.0017 if not a.neri else .00235)*a.rng.uniform(.65,1.14)
            offset=np.array([h,sign*h*(k/30+.09),h*.57])
            thread(a,[r,r+offset*.54-[0,0,.00048],r+offset],[.00019,.00013,.00003],binding[k+3],[43,26,22],1,.55,n=3)


def brows(a,v,t):
    _,ey,ez=a.eye
    for sign in (-1,1):
        def brow(s,h):
            rise=(.0037 if not a.neri and sign<0 else .0003)*sin(pi*s)
            k=.0165+.006*sin(3.43*s-.1)-.003*s+rise
            width=(.0036 if a.neri else .0042)*sin(.12+s*2.99)**.53*(1.22-.61*s)
            y=(.011+s*(.043 if a.neri else .049))*sign
            z=k+width*h
            yz=np.stack(np.broadcast_arrays(y,z),-1)
            x=cast(v,t,yz,np.array([0,0,ez]))
            if x.min()<0:raise ValueError('brow off skin')
            return np.concatenate([x[...,None],yz],-1)+[.00056,0,ez]
        s=np.linspace(0,1,24)[None,:];h=np.linspace(-1,1,5)[:,None]
        b=brow(s,h);b[...,0]+=.00082*(1-h*h)
        tone=[54,32,24] if a.neri else [65,47,38]
        w=expression(a,b.reshape(-1,3),a.one('head')).reshape(*b.shape[:2],-1)
        grid(a,b,w,tone,1,.69,'hair',flip=sign<0)
        t0=a.rng.uniform(.02,.91,72);h0=a.rng.uniform(-1.22,.5,72)
        start=brow(t0,h0);end=brow(t0+.071,h0+.77)
        for l,r in zip(start,end):
            mid=(l+r)*.5+[.00181,0,.00038]
            color=[156,142,127] if not a.neri and a.rng.random()<.14 else [37,26,21]
            line=np.array([l,mid,r]);weights=expression(a,line,a.one('head'))
            thread(a,line,[.00013,.00017,.000032],weights,color,1,.62,n=3)


def portrait(a):
    q=np.array(a.faces['body'])[:,::-1]
    ex,ey,ez=a.eye
    # A small one-sided lift to the orbital ridge, and a less symmetric mouth.
    x,y,z=a.v.T;d=abs(y);b=d-ey;h=z-ez
    m=smooth((x-ex+.01)/.016)
    z+=m*(.00085 if a.neri else -.00165)*g(y,.022,.013)*g(h,-.068,.011)
    z+=m*(.00055 if a.neri else .0023)*g(y,-.038,.023)*g(h,.018,.012)
    if not a.neri:z+=m*.00138*g(b,0,.014)*g(h,.001,.004)
    x+=m*g(h,-.037,.018)*g(d,.044,.019)*(.0016 if a.neri else .0037)
    x-=m*g(d,.02+(-h-.045)*.43,.0025)*g(h,-.063,.019)*(.0007 if a.neri else .00165)
    center=a.v[q].mean(1)
    cut=(center[:,2]>ez-(.162 if a.neri else .151))&(abs(center[:,1])<.103)
    v,b,w=compact(a.v,q[cut],a.weights)
    v,b,w=refine(v,b,w,roundness=.78)
    t=tri(b);x,y,z=v.T;d=abs(y);h=z-ez
    # Tuck the clipped base of the neck beneath the facing. End the shoulder
    # flares in the fabric instead of allowing an open rim to show through.
    ease=smooth((-h-.107)/.036)
    collar=np.sqrt(((x+.015)/(.051 if a.neri else .066))**2+(y/(.047 if a.neri else .06))**2)
    sc=1-ease*(1-1/np.maximum(collar,1))-.19*ease
    x[:]=(x+.015)*sc-.015;y*=sc
    # Keep eyeballs and face together during a turn. Fade onto neck below jaw.
    rigid=smooth((h+.121)/.042)[:,None]
    w=w*(1-rigid)+a.one('head')*rigid
    w*=1-(a.one('upperarm_l')+a.one('upperarm_r'))
    w/=w.sum(1,keepdims=True)
    w=expression(a,v,w)
    # Front projection in physical coordinates. Interior of the closed lip seam
    # and nose have their own pigment, not a directional shade.
    center=v[t].mean(1);front=(center[:,0]>ex-.026)&(center[:,2]>ez-.107)
    lipz=-.067 if a.neri else -.070
    red=g(h,lipz+.003*(d*1000)**2*.001,.008)*smooth((.032-d)/.015)
    lip=red*smooth((ex+.031-x)/.008)
    nose=g(h,-.046,.005)*g(d,.010,.008)*smooth((ex+.031-x)/.006)
    ear=g(d,.079,.011)*g(h,-.018,.032)
    lid=g(h,-.001,.008)*g(d,ey,.017)*smooth((ex+.016-x)/.005)
    tint=255-lip[:,None]*[124,145,128]-nose[:,None]*[149,161,150]-ear[:,None]*[2,20,19]-lid[:,None]*[94,119,111]
    gloss=.53-.105*red-.13*g(h,-.035,.028)*g(d,0,.022)-.07*g(h,.045,.045)
    uv=asuv('skin',.5+y/.21,(.126-h)/.292)
    keep=center[:,2]<ez+.077
    # A darker, smoother wet inner lip, behind the dry vermilion. The mouth
    # stays closed; no teeth, detached tongue or expression texture is used.
    cx,cy,cz=center.T
    oral=(((cz-ez-lipz)/.0058)**2+(cy/.019)**2<1)&(cx>ex+.016)&(cx<ex+.0285-9*cy**2)
    add(a,v,t[front&keep&~oral],w,tint,0,gloss,uv)
    add(a,v,t[oral],w,tint*[.92,.74,.72],6,.36,uv)
    # A portrait projection tracked through to the nape streaks at grazing
    # angles. Use the isotropic fleck tile on the three secondary charts,
    # reserving its far-right inset for the unpatterned trim swatch.
    rear=t[~front&keep&~oral]
    u0,u1,u2=v[rear].transpose(1,0,2)
    chart=abs(np.cross(u1-u0,u2-u0)).argmax(1)
    base=np.array([178,112,78] if a.neri else [137,81,55])
    weather=g(d,.053,.016)*g(h,-.075,.028) if not a.neri else np.zeros(len(x))
    shade=(base-weather[:,None]*[12,6,0])*tint/232
    for k,(u,vv) in enumerate([(.411+y*4,(.088-h)*3.61),(.39+x*3.23,(.088-h)*3.61),(.39+x*3.23,.5-y*4.9)]):
        add(a,v,rear[chart==k],w,shade,0,gloss,asuv('thread',u,vv))
    eyes(a);brows(a,v,t)
    hair(a,v,t)


def hair(a,v,t):
    # In angular sections measured from just above the ears, cut the temples
    # higher than the nape, pick out a small widow's peak and asymmetric part.
    center=np.array([.008 if a.neri else .009,0,a.eye[2]+.024])
    def scalp(s,u):
        low=np.interp(abs(s),[0,.21,.53,.80,1.05,1.23,1.41,1.65,1.9,2.1,2.5,pi],
                      [.39,.422,.36,.25,.125,-.15,-.305,-.10,-.18,-.49,-.91,-1.03] if a.neri else
                      [.33,.38,.27,.15,-.01,-.30,-.46,-.08,-.16,-.49,-.83,-.93])
        low+=.032*sin(s*7)+.016*sin(s*13)
        h=low+(pi/2-low)*u
        return np.stack(np.broadcast_arrays(cos(h)*cos(s),cos(h)*sin(s),sin(h)),axis=-1)
    s=loop(100)[None,:];u=np.linspace(0,1,26)[:,None];ray=scalp(s,u)
    depth=cast(v,t,ray,center)
    if depth.max()>.18:raise ValueError('open scalp')
    rng=a.rng
    lift=(.010 if a.neri else .0087)*smooth(u*7)+.0018
    if a.neri:
        ridges=sin(39*s+5*u+sin(11*s))*.0014+sin(15*s-3*u)*.0019
        lift=lift+ridges*(1-u)*smooth(u*7)+.008*sin(pi*u)*g(s,.37,1.1)
        color=[41,26,21]+(ridges[...,None]*2450+rng.normal(0,5,(*depth.shape,1)))
    else:
        lift=lift+(.0017*sin(31*s+80*u)+rng.normal(0,.00115,depth.shape))*smooth(u*12)*(1-u**6)
        color=[67,56,49]+rng.normal(0,14,(*depth.shape,1))+g(abs(s),1.43,.48)[...,None]*(1-u[...,None])*56
    head=center+ray*(depth+lift)[...,None]
    head[:,-1]=head[:,0];color[:,-1]=color[:,0]
    grid(a,head,'head',color,1,.76,'hair')
    grid(a,np.stack((center+ray[0]*(depth[0]-.003)[:,None],head[0])),'head',color[0],1,.73,'hair')
    if not a.neri:
        # Tangential ellipses spiral from root to tip; go lighter at temples.
        for i in range(370):
            row=int(23*(1-np.sqrt(rng.uniform(.001,1))));col=int(rng.integers(100))
            r=head[row,col];normal=ray[row,col];U=unit(np.cross(normal,[0,0,1]));V=np.cross(normal,U)
            phase=rng.uniform(-pi,pi);arc=phase+np.linspace(0,rng.uniform(3.1,4.7),7)
            tangent=(.0032*cos(arc))[:,None]*U+(.0027*sin(arc))[:,None]*V
            strand=r+tangent+np.array([-.003,-.0003,.0009,.0015,.0009,-.0003,-.003])[:,None]*normal
            strand[0]=r-.0016*normal
            grey=rng.random()<(.32+.45*g(abs(s[0,col]),1.4,.53))
            c=np.array([121,115,106] if grey else [56,47,41])*rng.uniform(.84,1.18)
            thread(a,strand,[.00042,.00091,.00104,.0011,.00085,.00051,.00011],'head',c,1,.74,3)
    else:wrap(a,head,v,t,center)


def wrap(a,head,v,t,center):
    # Folded bias-cut head cloth and pulled-back twist; leave the ear lobes exposed.
    from scipy.ndimage import gaussian_filter,maximum_filter
    # Measure both skin and rooted hair at the same angular samples. A convex
    # bridge over each temple prevents clipping by strands below the wrap.
    n=80;s=loop(n)[None,:];u=np.linspace(0,1,14)[:,None]
    h=.048+.395*u+.204*cos(s)+.036*sin(2*s+.53*u)+.033*sin(s+.7)*u
    ray=np.stack([cos(h)*cos(s),cos(h)*sin(s),sin(h)],2)
    radius=cast(v,t,ray,center)
    idx=np.arange(head.size//3).reshape(head.shape[:2]);q=tri(np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],2).reshape(-1,4))
    fur=cast(head.reshape(-1,3),q,ray,center);fur[fur>.17]=0
    radius=np.maximum(radius,fur)
    band=maximum_filter(radius[:,:-1],size=(3,3),mode=('nearest','wrap'))
    band=gaussian_filter(band,(1.06,1.42),mode=('nearest','wrap'))
    band=np.maximum(np.c_[band,band[:,0]],radius+.0009)
    wave=.0016*sin(u*5*pi+sin(2*s+.7))+.00077*sin(12*pi*u+s)
    p=center+ray*(band+.0042+wave+.0024*g(s,-1.31,.44)*(1-u))[...,None]
    o=[221,148,62];grid(a,p,'head',o,2,.77,'cloth')
    # Turn both exposed edges inwards. Front and back retain independent
    # shaping; a single horizontal torus would slice across the temples.
    for j in (0,-1):
        inner=center+ray[j]*(band[j]+.0018+.0022*g(s[0],-1.31,.44)*(j==0))[:,None]
        grid(a,np.stack((inner,p[j])),'head',[161,93,37],2,.77,'cloth',flip=j!=0)
    for j in (0,1,-1):thread(a,p[j],.0018 if j else .0026,'head',[176,96,39] if j==1 else [244,181,96],2,.65,5,True)
    tie=center+[-.098,0,.036]
    sphere(a,tie,[.037,.031,.034],'head',[41,25,19],1,.65,22,12)
    # Loop the tied hair back on itself through the binding.
    for i in range(10):
        b=i*pi*.2
        strand=path([tie+[.022,.021*sin(b),.022*cos(b)],tie+[-.022,.023*sin(b),.016*cos(b)],
                     tie+[-.044,.034*sin(b),.025*cos(b)-.031],tie+[-.033,.022*sin(b),.022*cos(b)-.063],tie+[-.014,0,-.043]],14)
        thread(a,strand,np.linspace(.013,.008,14),'head',[46+7*sin(b*4),28,22],1,.6,7,tile='hair')
    for j in range(3):
        ring=loop(24);thread(a,tie+np.stack([ring*0-.016+j*.004,.034*sin(ring),.031*cos(ring)-.006],1),.0032,'head',[184,109,48],2,.6,6,True)
    arc=np.linspace(0,1,25)
    ringlet=center+np.stack([.043+.006*sin(arc*10),.071+.011*arc+.005*cos(arc*10),.025-.081*arc],1)
    thread(a,ringlet,np.linspace(.0044,.00041,25),'head',[154,73,35],1,.49,7,tile='hair')
    thread(a,ringlet+[.0017,.00186,0],np.linspace(.0017,.00024,25),'head',[191,100,51],1,.5,5)
