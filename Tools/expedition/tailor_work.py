"""Hand-drafted sectional patterns, joined trouser fork, leather and rope work."""
import numpy as np
from numpy import pi,sin,cos,exp
from scipy.interpolate import PchipInterpolator
from tailor_mesh import grid,thread,unit,sphere,loop


BRASS=[187,117,63]
SALT=[231,206,149]
HIDE=[95,55,34]
CORD=[178,138,84]
INDIGO=[59,76,108]


def xyz(*args):return np.stack(np.broadcast_arrays(*args),axis=-1)


def g(x,c,w):return exp(-((x-c)/w)**2)


def fade(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)


def mix(w1,w2,t):
    t=np.asarray(t)[...,None]
    return w1*(1-t)+w2*t


def blouse(a,p):
    h=p[...,2];y=p[...,1];z=a.J['pelvis'][2];top=a.J['upperarm_r'][2]
    w=mix(a.one('pelvis'),a.one('spine_01'),fade(h,z-.008,z+.105))
    w=mix(w,a.one('spine_02'),fade(h,z+.066,z+.191))
    w=mix(w,a.one('spine_03'),fade(h,z+.15,z+.237))
    for side,sign in [('r',1),('l',-1)]:
        width=a.J['upperarm_r'][1]
        w=mix(w,a.one('clavicle_'+side),.57*fade(y*sign,width*.29,width)*fade(h,top-.153,top+.018))
    return w


def hem(a,p,w,c,r=.002,closed=True,n=5,surface=2):
    thread(a,p,r,w,c,surface,.59,n,closed)


def shoe(a,side,sign):
    # Last curves: leather narrows at the arch, springs clear at the toe; welt
    # carried all round. The instep and twin quarter bands use the same last.
    ankle=a.J['foot_'+side];y=ankle[1];k=.903 if a.neri else 1
    t=loop(32)[None,:];ct=cos(t);st=sin(t)
    width=.059*k;length=.146*k
    z=np.array([0,0,.005,.015,.022,.023,.027,.039,.049,.059,.069,.083,.101,.128,.145,.164,.174,.185,.193,.196])[:,None]
    span=np.array([0,.963,1,1,.985,1.012,.975,.957,.916,.835,.75,.638,.535,.428,.408,.415,.439,.427,.43,.165])[:,None]
    depth=np.array([0,.95,.99,.995,.98,1.026,.96,.969,.95,.915,.885,.856,.805,.788,.808,.879,.917,.905,.91,.40])[:,None]
    dx=-.046*fade(z,.035,.15)
    x=dx+length*span*np.sign(ct)*abs(ct)**.78
    dy=width*depth*np.sign(st)*abs(st)**.84*(.945+.115*ct+.10*cos(3*t-.25*sign))
    h=z+.013*fade(x,.08,.15)*fade(z,.072,.005)+.012*fade(z,.06,.12)*fade(z,.19,.139)*cos(t)
    p=xyz(x,y+dy,h)
    w=mix(a.one('foot_'+side),a.one('ball_'+side),fade(x,.037,.103))
    sole=[116,76,49] if not a.neri else [159,119,74]
    color=np.array([57,40,32] if not a.neri else [86,62,39])
    grid(a,p[:5],w[:5],color,7 if a.neri else 3,.74,'hide')
    grid(a,p[4:7],w[4:7],sole,7 if a.neri else 3,.64,'thread')
    upper=[98,59,39] if not a.neri else [123,77,49]
    scuff=g(x,.115,.033)*g(h,.033,.024)
    grid(a,p[6:],w[6:],(upper+scuff[...,None]*[47,40,31])[6:],3,.48,'hide')
    for i in [3,6,16,18]:hem(a,p[i],w[i],CORD if a.neri or i==6 else [61,36,22],.0026,n=4,surface=7 if a.neri else 3)
    if a.neri:
        for i in range(2):
            twist=loop(105);f=.0021*sin(twist*36+i*pi)
            line=np.stack([np.interp(twist,t[0],x[2]),np.interp(twist,t[0],y+dy[2]),np.interp(twist,t[0],h[2])+.005+f],1)
            hem(a,line,mix(a.one('foot_'+side),a.one('ball_'+side),fade(line[:,0],.037,.103)),[198,153,95] if i else CORD,.0025,n=4,surface=7)
    # Double instep binding over the quarters, brass stud turned outwards.
    for j in (0,1):
        band=p[12+j*2:14+j*2].copy();band[...,0]+=.003*cos(t);band[...,1]+=.003*sin(t)
        grid(a,band,w[12+j*2:14+j*2],HIDE if j else [135,79,45],3,.57,'hide')
        sphere(a,band[0,16+sign*5],[.005,.005,.006],'foot_'+side,BRASS,4,.34,9,5)


def trousers(a):
    fork=a.J['thigh_r'][2]-.086;z1=a.J['pelvis'][2]+.116
    width=.187 if a.neri else .211;depth=.141 if a.neri else .16
    cloth=[96,83,70] if a.neri else [68,83,85]
    for side,sign in [('r',1),('l',-1)]:
        shoe(a,side,sign)
        thigh=a.J['thigh_'+side];knee=a.J['calf_'+side];ankle=a.J['foot_'+side]
        f=np.linspace(0,1,33)[None,:];t=f*pi*2-pi*.20
        z=np.r_[[.177,.189,.196,.201,.209,.220,.231],np.linspace(.243,fork,26)][:,None]
        center=PchipInterpolator([ankle[2],knee[2],thigh[2]],np.array([ankle,knee,thigh]))(z)
        r=PchipInterpolator([.154,.18,.202,.24,.29,.35,.40,knee[2],.6,.69,fork],[.041,.046,.069,.067,.078,.082,.078,.074,.089,.096,.101])(z)
        r=r*(.92 if a.neri else 1)
        wr=g(z,.22,.07)+g(z,knee[2]-.025,.083)*(.85-.37*cos(t))+.32
        wrinkles=.0041*wr*sin((z-.024*sin(t*2+z*13))*102+sign*3)+.002*wr*cos(z*150+sin(t*3)*1.8)
        r=r+wrinkles+.0039*sin(7*t+z*9)+.0026*sin(t*12-z*7)
        # A tucked section follows the leather shaft. Only begin the folds
        # above the welt so peaks cannot emerge through the boot or studs.
        free=fade(z,.196,.246)
        center=ankle+free[...,None]*(center-ankle)
        tucked=.035 if not a.neri else .031
        r=tucked+(r-tucked)*fade(z,.196,.222)
        x=center[...,0]+r*cos(t)*1.1;y=center[...,1]+sign*r*sin(t)
        h=z+.008*sin(3*t+z*17)*fade(z,fork,.63)*free
        w=mix(a.one('calf_'+side),a.one('thigh_'+side),fade(z,knee[2]-.078,knee[2]+.078))
        w=mix(w,a.one('foot_'+side),fade(z,.305,.196))
        # Fork: the inboard seven edges run along the common centre seam.
        half=np.clip(f*32/24,0,1)*pi
        X=np.where(f<=.75,cos(half),8*(f-.75)-1)*depth-.034
        Y=sign*width*sin(half);Y[:,24:]=0
        blend=fade(z,fork-.142,fork)
        p=xyz(x+(X-x)*blend,y+(Y-y)*blend,h)
        w=mix(w,a.one('pelvis'),blend[...,0,None]*fade(abs(p[...,1]),.101,.022)*.73)
        for j in (0,-1):p[:,j]=p[:,0]
        grid(a,p,w,cloth+wrinkles[...,None]*1080,2,.77,'cloth',flip=sign<0)
        hem(a,p[:,11],w[:,11],[103,98,78],.0018,False,n=4)
        # Waist block continues the outer three quarters of each fork section.
        z=np.linspace(fork,z1,9)[:,None];b=fade(z,fork,z1)
        upper=xyz((X[:,:25]+.034)*(1-.18*b)-.034,Y[:,:25]*(1-.12*b),z)
        weights=mix(w[-1,:25][None],a.one('pelvis'),fade(z,fork,fork+.126))
        grid(a,upper,weights,cloth,2,.73,'cloth',flip=sign<0)


def sleeve(a,side,sign):
    J=a.J;S=J['upperarm_'+side];E=J['lowerarm_'+side];W=J['hand_'+side]
    ab=unit(E-S);bc=unit(W-E);L=np.linalg.norm(E-S);k=.855 if a.neri else 1
    s=np.r_[[-.077,-.063,-.042,-.028,-.010],np.linspace(.009,L+.048,18),L+np.array([.055,.061,.068,.075,.081,.087,.096,.103,.106,.1065])][:,None]
    f=fade(s,L-.18,L+.092)
    # Rounded elbow centreline and parallel section frames through the bent arm.
    B=S+s*ab;B+=np.maximum(0,(s-L+.074))**2/.296*(bc-ab)
    B-=np.maximum(0,(s-L-.074))**2/.296*(bc-ab)
    d=unit(np.gradient(B,axis=0));u=unit(np.cross(d,[0,0,sign]));v=np.cross(d,u)
    t=loop(28)[None,:];c=cos(t);b=sin(t)
    radius=PchipInterpolator([-.077,-.065,-.03,.017,.103,L-.037,L+.012,L+.04,L+.055,L+.069,L+.08,L+.092,L+.102,L+.106,L+.1065],
                              [.006,.061,.081,.087,.072,.065,.069,.058,.068,.063,.071,.066,.059,.053,.020])(s)*k
    ridge=(sin(9*t+s*25)*.0028+sin(s*105+sin(3*t+s*12)*2)*.0046+sin(s*65+3*t)*.0029)*fade(s,-.056,.045)*fade(s,L+.069,L+.035)
    radius=radius+ridge+.0015*sin(t*5+12*s)
    p=B[:,None]+radius[...,None]*(u[:,None]*c[...,None]+v[:,None]*b[...,None])
    w=mix(a.one('upperarm_'+side),a.one('lowerarm_'+side),f)
    w=mix(w,blouse(a,p),fade(s,.116,-.098)*fade(abs(p[...,1]),abs(S[1])+.090,abs(S[1])-.092))
    dye=np.array(INDIGO if a.neri else [173,150,106]);dye=dye+ridge[...,None]*1250
    dye+=fade(s,.132,.052)[...,None]*([10,14,25] if a.neri else [54,58,66])
    cuff=[108,99,81] if not a.neri else [66,93,136]
    grid(a,p[:23],w[:23],dye[:23],2,.77,'cloth')
    grid(a,p[22:],w[22:],cuff,2,.71,'cloth')
    for j in (10,22,26,30):hem(a,p[j],w[j],SALT if j==26 else HIDE if not a.neri else [92,122,147],.0017,n=4)
    # Back-stitched repair patch over Senn's worn left shoulder, sewn on the
    # same distorted quad field as the upper sleeve rather than a floating badge.
    if not a.neri and sign<0:
        j=14
        patch=p[4:11,j-4:j+4].copy();pw=w[4:11,j-4:j+4]
        normal=unit(patch-B[4:11,None]);patch+=normal*.00225
        grid(a,patch,pw,[125,102,70],2,.78,'cloth')
        for r in (0,-1):
            hem(a,patch[r],pw[r],[228,184,111],.00115,False,n=4)
            hem(a,patch[:,r],pw[:,r],[210,178,116],.00115,False,n=4)
        for j in range(1,7):
            for i in range(1,6):
                k=np.s_[i-1:i+1,j];bar=patch[k]+.0012*normal[k];bar[0]=(bar[0]*2+bar[1])/3
                binding=pw[k].copy();binding[0]=(2*binding[0]+binding[1])/3
                thread(a,bar,.00123,binding,[241,198,120] if (i+j)%3 else [87,62,41],2,.69,4)
        # Fired blue ceramic counterweight lashed into the left roll.
        q=p[26,14]+u[26]*.005
        sphere(a,q,[.017,.014,.019],'lowerarm_'+side,[73,135,133],4,.31,14,9)
        for offset in (-.006,.006):
            theta=loop(16);line=q+offset*d[26]+.017*(u[26]*cos(theta[:,None])+v[26]*sin(theta[:,None]))
            hem(a,line,'lowerarm_'+side,CORD,.0023,n=5,surface=7)


def body(a):
    # A continuous bias-cut jacket under separate load-bearing gear. Work in a
    # measured vertical coordinate so both figures keep their shoulder landmarks.
    top=a.J['upperarm_r'][2];waist=a.J['pelvis'][2]+.112;end=a.eye[2]-.118
    a.waist=waist
    if a.neri:
        profile=[[waist-.35,-.032,.177,.239],[waist-.21,-.032,.164,.216],[waist-.085,-.034,.149,.190],
                 [waist,-.035,.119,.149],[waist+.07,-.029,.123,.155],[top-.133,-.019,.136,.176],
                 [top-.035,-.026,.102,.193],[top+.012,-.025,.087,.192],[top+.056,-.021,.067,.129],[end,-.018,.044,.036]]
    else:
        profile=[[waist-.212,-.034,.184,.236],[waist-.13,-.032,.177,.224],[waist-.052,-.026,.167,.217],
                 [waist,-.027,.149,.190],[waist+.07,-.028,.157,.194],[top-.131,-.036,.159,.217],
                 [top-.02,-.029,.131,.224],[top+.026,-.036,.115,.218],[top+.060,-.031,.083,.165],[end,-.018,.050,.054]]
    curve=PchipInterpolator([row[0] for row in profile],np.array(profile)[:,1:])
    def fit(z,t,lift=0):
        dx,depth,width=np.moveaxis(curve(np.clip(z,profile[0][0],end)),-1,0)
        energy=(1-.81*fade(z,top-.095,top+.03))*(.48+g(z,waist+.065,.096)+g(z,waist-.092,.065))
        fold=.0042*sin(t*9+z*10)+.0022*sin(17*t-z*18)+.0043*cos(5*t+z*41+sin(t*3)*1.5)
        dr=lift+fold*energy
        return xyz(dx+(depth+dr)*cos(t),(width+dr)*sin(t),z)
    a.fit=fit
    t=loop(56)[None,:];z=np.linspace(profile[0][0],end,40)[:,None]+0*t
    if a.neri:
        z+=fade(z,waist-.145,waist-.35)*(.007*sin(4*t)+.126*g(abs(t),pi/2,.112))
    else:z+=fade(z,waist,waist-.212)*(.013*sin(3*t+.57)+.008*sin(7*t))
    p=fit(z,t);w=skirt(a,p)
    color=([56,74,112] if a.neri else [144,124,89])+fade(z,top-.104,top-.055)[...,None]*([11,12,24] if a.neri else [76,72,62])
    grid(a,p,w,color,2,.74,'cloth')
    # Fold the lower edge back under itself. Only a short facing is needed;
    # there is no underlying body or second full garment in this area.
    outer=p[:7].copy();outer[...,0]-=.004*cos(t);outer[...,1]-=.004*sin(t)
    grid(a,outer,w[:7],color[:7]*.66,2,.79,'cloth',flip=True)
    grid(a,np.stack((outer[0],p[0])),w[0],color[0]*.78,2,.77,'thread')
    for j in (0,1,32,-1):hem(a,p[j],w[j],CORD if not a.neri else [94,124,154],.002 if j>0 else .003,n=4)
    for side,sign in [('r',1),('l',-1)]:sleeve(a,side,sign)
    # The high collar is sewn shut against the neck; several overlapping folds
    # slope to the left on Senn. Neri has a small bound facing instead.
    scarf(a)
    belt(a)
    if a.neri:carrier(a)
    else:apron(a)


def scarf(a):
    t=loop(48)[None,:];z0=a.eye[2]
    if not a.neri:
        r=np.array([.089,.135,.133,.119,.128,.118,.123,.115,.105,.093,.076,.065,.048])[:,None]
        h=np.array([-.164,-.161,-.15,-.147,-.137,-.132,-.121,-.118,-.109,-.101,-.096,-.097,-.106])[:,None]
        hh=h-.026*cos(t)+.008*sin(2*t+1)+.007*sin(t+44*h)+.003*cos(t*4+h*56)-.034*fade(cos(t),.27,.91)
        p=xyz(-.014+r*cos(t),r*sin(t)*1.05,z0+hh)
        color=[39,60,79]+xyz(6,7,9)*cos(h*298)[...,None]
    else:
        r=np.array([.065,.085,.081,.069,.051,.041])[:,None]
        h=np.array([-.167,-.154,-.148,-.139,-.132,-.137])[:,None]
        p=xyz(-.015+r*cos(t),r*sin(t)*1.13,z0+h-.013*cos(t)+.004*sin(3*t))
        color=[67,86,120]
    w=mix(blouse(a,p),a.one('neck_01'),.52*fade(p[...,2],z0-.168,z0-.09))
    grid(a,p,w,color,2,.78,'cloth')
    hem(a,p[-3],w[-3],CORD if a.neri else [85,116,132],.0025,n=5)
    if not a.neri:
        for j in [1,4,6]:hem(a,p[j],w[j],[47,73,98],.0032,n=4)


def belt(a):
    t=loop(48)[None,:];r=np.array([0,.012,.014,.013,.012,.013,.011,0])[:,None]
    z=a.waist+np.array([-.031,-.032,-.028,-.013,.018,.024,.027,.026])[:,None]+.01*sin(t-.37)
    p=a.fit(z,t,r);w=blouse(a,p)
    grid(a,p,w,[101,58,37],3,.55,'hide')
    for j in (2,-3):hem(a,p[j],w[j],[166,107,62],.0015,n=4,surface=3)


def strap(a,zs,theta,width,ink,lift=.016):
    t=theta[:,None]+np.linspace(-width,width,5)[None,:]
    z=zs[:,None]
    if a.neri:
        lift=.008+.014*g(z,a.waist,.056)+.012*g(sin(t),0,.19)+.011*fade(z,a.waist-.028,a.waist-.095)
    else:lift=lift-.003+.0038*fade(z,a.waist+.28,a.waist+.338)
    p=a.fit(z,t,lift)
    w=blouse(a,p);grid(a,p,w,ink,3,.54,'hide')
    facing=p-xyz(.0032*cos(t),.0032*sin(t),0)
    grid(a,facing,w,np.array(ink)*.75,3,.66,'hide',flip=True)
    for j in (0,-1):
        grid(a,np.stack((facing[:,j],p[:,j]),axis=1),w[:,j,None],np.array(ink)*.86,3,.61,'hide',flip=j!=0)
    for j in [0,-1]:hem(a,p[:,j],w[:,j],[171,117,70],.00165,False,n=4,surface=3)
    return p,w


def apron(a):
    start=a.waist-.37;top=a.waist+.259
    for sign in (-1,1):
        z=np.linspace(top-.027,a.J['upperarm_r'][2]+.067,11)
        theta=sign*np.linspace(.43,.88,len(z))
        p,w=strap(a,z,theta,.107,[118,68,38],.010)
        rear,v=strap(a,np.linspace(a.waist,z[-1],18),sign*np.linspace(2.46,pi-.88,18),.107,[113,66,36],.010)
        arc=np.linspace(0,1,9)[:,None,None]
        bridge=p[-1]*(1-arc)+rear[-1,::-1]*arc
        bridge[...,2]+=.021*sin(pi*arc[...,0])
        grid(a,bridge,blouse(a,bridge),[115,66,36],3,.55,'hide')
    t=np.linspace(-1,1,29)[None,:];z=np.linspace(start,top,33)[:,None]
    f=fade(z,a.waist+.008,a.waist+.151)
    theta=t*(1.16-.62*f)
    rise=.014*sin(t*5+.42)*fade(z,a.waist-.05,start)
    z=z+rise-.013*cos(t*2.7)*fade(z,top-.07,top)
    fold=(.022+.005*cos(4*t+z*17)+.005*sin(14*t+z*7))*(1-.41*f)
    p=a.fit(z,theta,fold)
    below=fade(z,a.waist-.08,start)
    p[...,0]+=below*(.031+.009*sin(t*11+z*3));p[...,1]*=1+.082*below
    w=skirt(a,p)
    wet=fade(z,a.waist+.107,start)+.22*g(t,-.28,.42)*g(z,a.waist-.03,.27)
    color=[204,129,54]-wet[...,None]*[46,34,19]
    grid(a,p,w,color,2,.58-wet*.23,'wax')
    for j in [0,-1]:
        hem(a,p[j],w[j],[144,80,31],.0034,False,n=5)
        hem(a,p[:,j],w[:,j],[126,70,30],.0026,False,n=5)
    for j in [3,-4]:
        q=p[-2,j];sphere(a,q+[.003,0,0],[.006,.010,.010],w[-2,j],BRASS,4,.27,12,7)
    # Offset slip pocket and reinforcing lip. Water-polished wax darkens inside.
    pocket=p[9:17,14:25].copy();pw=w[9:17,14:25]
    pocket[...,0]+=.009+.009*sin(np.linspace(0,pi,11))
    grid(a,pocket,pw,[159,90,35],2,.49,'wax')
    # Return the mouth pocket to the underlying apron along the sides and
    # bottom. Keep the top genuinely open and the facing inside the lip.
    welt=np.vstack((p[16:8:-1,14],p[9,15:24],p[9:17,24]))
    lip=np.vstack((pocket[::-1,0],pocket[0,1:-1],pocket[:,-1]))
    weights=np.vstack((pw[::-1,0],pw[0,1:-1],pw[:,-1]))
    grid(a,np.stack((welt+[.0007,0,0],lip)),weights,[138,76,32],2,.54,'wax')
    hem(a,pocket[-1],pw[-1],[104,59,31],.0042,False,n=6,surface=3)
    for j in [0,-1]:hem(a,pocket[:,j],pw[:,j],CORD,.0016,False,n=4)


def skirt(a,p):
    w=blouse(a,p)
    t=fade(p[...,2],a.J['pelvis'][2]+.022,a.J['pelvis'][2]-.272)
    return mix(w,mix(a.one('thigh_l'),a.one('thigh_r'),fade(p[...,1],-.09,.09)),t)


def carrier(a):
    high=a.J['upperarm_r'][2]+.073;low=a.waist-.116
    z=np.linspace(low,high,39);s=(z-low)/(high-low)
    theta=PchipInterpolator([0,.21,.6,.77,.94,1],[1.39,1.02,.16,-.33,-.77,-1.24])(s)
    p,w=strap(a,z,theta,.123,[151,83,42],.022)
    r,v=strap(a,z,pi-theta,.126,[119,66,40],.022)
    arc=np.linspace(0,1,9)[:,None,None]
    bridge=p[-1]*(1-arc)+r[-1,::-1]*arc;bridge[...,2]+=.013*sin(pi*arc[...,0])
    grid(a,bridge,blouse(a,bridge),HIDE,3,.53,'hide')
    for j in [11,12,30,31]:
        hem(a,p[j]+[.003,0,0],w[j],BRASS,.0035,False,n=6,surface=4)
    # Spare coiled cord held at the strap end by an overhand loop, not a held prop.
    c=p[1,2]+[.012,.041,-.055];t=loop(34)
    # Feed the two load paths through a turned leather keeper over the coil.
    hook=c+np.array([-.002,.024,.094])
    f=np.linspace(0,1,7)[:,None,None]
    ends=hook+np.linspace(.019,-.019,5)[:,None]*np.array([0.,1.,0.])
    for source,tail in [(p,ends),(r,ends[::-1])]:
        tongue=(1-f)*source[0]+f*tail
        tongue[...,2]+=.014*sin(pi*f[...,0])
        grid(a,tongue,blouse(a,tongue),[140,81,39],3,.57,'hide',flip=True)
    sphere(a,hook+[0,0,.002],[.009,.008,.009],blouse(a,hook),BRASS,4,.34,10,6)
    for j in range(5):
        line=c+xyz((.063+j*.002)*sin(t+.08*j),.006*sin(2*t)+.008*j,-(.092+.003*j)*cos(t))
        thread(a,line,.0057,blouse(a,line),CORD if j%2 else [205,162,94],7,.67,6,True,'thread')
    for j in range(3):
        line=c+xyz(.017*sin(t),.016+.032*cos(t),.082+.007*j)
        hem(a,line,blouse(a,line),[96,56,31],.0041,n=4,surface=3)
    # Narrow bound placket.
    q=np.linspace(a.waist+.04,high-.027,22);t=np.linspace(-.073,.073,4)[None,:]
    p=a.fit(q[:,None],t,.006);w=blouse(a,p)
    grid(a,p,w,[47,57,79],2,.72,'thread')
    for i in (0,-1):hem(a,p[:,i],w[:,i],[153,131,97],.0015,False,n=4)
    for i in range(1,22,4):sphere(a,p[i,1]+[.003,0,0],[.005,.007,.007],w[i,1],BRASS,4,.32,9,5)
