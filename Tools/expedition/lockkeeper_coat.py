"""Short paraffin coat, rail wear, offset fastening, and mended stand collar."""
import numpy as np
from numpy import pi, cos, sin
from scipy.interpolate import PchipInterpolator
from tailor_mesh import loop, grid, unit, sphere, thread, path
from tailor_work import blouse, fade, g, hem, mix, xyz


GREEN = np.array([84,100,86])
EDGE = [144,137,100]
ROSE = [199,139,133]
COPPER = [180,108,58]


def jacket(a):
    # The worn skirt goes over the hips, not down to the knees. Taper it
    # into back pleats and a ribbed welt, gathered under the shoulder blade.
    sections = np.array([[.91,-.037,.169,.217],[.961,-.034,.168,.212],
                         [1.01,-.029,.166,.208],[1.092,-.018,.154,.181],
                         [1.166,-.017,.143,.175],[1.27,-.026,.144,.186],
                         [1.34,-.024,.144,.201],[1.409,-.027,.129,.207],
                         [1.447,-.029,.102,.183],[1.481,-.023,.082,.119],
                         [1.511,-.018,.039,.037]])
    t = loop(64)[None,:]
    h = np.linspace(.923,1.51,45)[:,None]
    dx,depth,width = np.moveaxis(PchipInterpolator(sections[:,0],sections[:,1:])(h),-1,0)
    z = h+(.013*sin(3*t-.7)+.008*sin(t*5)+.011*cos(t))*fade(h,1.059,.923)
    z += .009*sin(2*t+.45)*g(h,1.31,.11)
    pressure = g(h,1.066,.066)*g(t,.45,.67)
    darts = g(abs(t),2.415,.047)*fade(h,1.104,1.352)*fade(h,1.46,1.41)
    grain = (.0037*sin(10*t+h*6)+.0023*sin(16*t-h*10)+.0016*cos(21*t+11*h))
    ripples = .0052*cos(h*48+sin(4*t+2*h)*2+3*t)+.0021*sin(h*93+4*t)
    dr = ((grain+ripples)*(.38+.83*g(h,1.118,.126))+.006*sin(98*h+4*t)*pressure
          -.008*darts)*fade(h,1.48,1.386)
    p = xyz(dx+(depth+dr)*cos(t),(width+dr)*sin(t),z)
    normal = xyz(cos(t),sin(t),t*0)
    w = blouse(a,p)
    low = fade(h,1.155,1.12)
    surface = GREEN+low[...,None]*[-17,-3,-9]+dr[...,None]*1190
    surface += pressure[...,None]*[47,34,22]+darts[...,None]*[-12,-11,-6]
    surface += fade(h,1.346,1.414)[...,None]*[34,11,0]
    surface += (g(t,-1.45,.84)*g(h,1.23,.218))[...,None]*[9,11,7]
    # Joined shell; colour break at old replaced waist panel. A second
    # strip turns the cut edge back, then stops inside the seat.
    grid(a,p,w,surface,2,.49+.097*pressure-.085*low,'wax')
    inside = p[:5]-.005*normal
    grid(a,inside,w[:5],surface[:5]*.65,2,.71,'cloth',flip=True)
    grid(a,np.stack([inside[0],p[0]]),w[0],GREEN*.8,2,.66,'cloth')
    for i in [0,2,16,35]:
        hem(a,p[i],w[i],EDGE if i in (0,35) else [47,63,51],.0021,n=4)
    # The overlap curves off the centre of the breast, above the old hem.
    rows = np.arange(2,42)
    track = 32+4.4*fade(h[rows,0],1.194,1.47)
    j = track.astype(int)[:,None]+np.arange(-1,2)
    sel = (rows[:,None],j)
    next_sel = (rows[:,None],j+1)
    alpha = track[:,None]%1
    fly = mix(p[sel],p[next_sel],alpha)
    fly += mix(normal[0,j],normal[0,j+1],alpha)*np.array([.0012,.0058,.004])[:,None]
    fw = mix(w[sel],w[next_sel],alpha)
    grid(a,fly,fw,[68,74,60],2,.58,'wax')
    for k in (0,2):
        hem(a,fly[:,k],fw[:,k],[128,129,94],.00145,False,4)
    for i in [4,15,25,34]:
        at = fly[i,1]+[.002,0,0]
        sphere(a,at,[.0034,.009,.009],fw[i,1],[63,45,32],3,.56,10,6)
        sphere(a,at+[.003,0,0],[.003,.0056,.0056],fw[i,1],
               COPPER if i==34 else [77,112,101] if i==15 else [155,118,78],4,.32,9,5)
    # One low offset pocket has sagged around its contents. A wedge of
    # darker canvas sewn into the other side reinforces the rail rub.
    for i,j,far in [(6,19,False),(19,35,True)]:
        roi = np.s_[i:i+10,j:j+8]
        field = p[roi]
        binding = w[roi]
        r = np.linspace(0,1,10)[:,None]
        f = np.linspace(0,1,8)[None,:]
        bulge = sin(f*pi)**.65*r**.6
        out = field+normal[:,j:j+8]*(.0017+(.006 if far else .014)*bulge)[...,None]
        cloth = [69,91,74] if far else [95,103,74]
        grid(a,out,binding,cloth,2,.54,'wax')
        for k in (0,-1):
            hem(a,out[:,k],binding[:,k],EDGE,.00124,False,4)
            hem(a,out[k],binding[k],EDGE,.00123,False,4)
        mouth = out[-1]
        hem(a,mouth,binding[-1],[56,49,36],.0035,False,6,3)
        for col in [0,-1]:
            sphere(a,mouth[col]+[.001,0,0],[.0038]*3,binding[-1,col],COPPER,4,.37,8,4)
    # A broken draw-loop stitched back on with the same thread as the
    # collar. A little horn toggle passes through its bottom; loose tail.
    loc = p[16,24]
    axis = normal[0,24]
    along = np.cross([0,0,1],axis)
    def cord(x,y,z):
        return loc + x*axis + y*along + np.array([0,0,z])
    line = path([cord(.001,-.012,0),cord(.014,-.011,-.014),cord(.035,-.009,-.044),
                 cord(.038,.004,-.055),cord(.034,.012,-.037),cord(.017,.010,-.014),
                 cord(.002,.011,.002)],26)
    thread(a,line,.0032,w[16,24],[165,125,83],7,.68,6,tile='thread')
    pin = np.array([cord(.036-.003*cos(f*91),f,-.048+f*.23) for f in np.linspace(-.036,.036,10)])
    thread(a,pin,np.array([.001,.005,.006,.005,.004,.004,.005,.006,.005,.001]),
           w[16,24],[116,73,43],3,.42,8,tile='hide')
    for i in range(4):
        thread(a,[cord(.015+.001*i,-.013,-.009-.002*i),cord(.023+.001*i,0,-.01-.002*i),
                  cord(.018+.001*i,.013,-.011-.002*i)],.00145,w[16,24],ROSE,2,.69,4)
    # Short ends of worn-off threads. Start under, not above, the fold.
    for _ in range(49):
        row = a.rng.integers(8,15)
        col = a.rng.integers(34,43)
        start = p[row,col]
        axis = normal[0,col]
        d = a.rng.uniform(.003,.014)
        tail = [start-.001*axis,start+.002*axis+[0,.002,-d*.4],start+.003*axis+[0,-.002,-d]]
        thread(a,tail,[.00072,.00049,.00012],w[row,col],[152,135,105],2,.75,3)


def collar(a):
    # A broken, folded seal, higher at the nape, the right side repaired
    # with a faded rose-coloured piece of another garment and long bars.
    t = loop(64)[None,:]
    r = np.array([.045,.090,.098,.095,.092,.084,.085,.081,.078,.073,.064,.043])[:,None]
    h = np.array([1.442,1.456,1.473,1.478,1.486,1.496,1.507,1.519,1.521,1.518,1.512,1.498])[:,None]
    wav = .003*sin(4*t+40*h)+.003*cos(2*t-.64)+.0016*sin(8*t)
    drop = -.025*cos(t)-.018*g(t,.27,.54)+.008*sin(2*t+.7)
    p = xyz(-.012+(r+wav)*cos(t),(r+wav)*1.045*sin(t),h+drop)
    w = mix(blouse(a,p),a.one('neck_01'),.63*fade(p[...,2],1.447,1.527))
    col = [84,70,55]+g(h,1.496,.019)[...,None]*[36,29,25]+wav[...,None]*1760
    grid(a,p,w,col,2,.65,'cloth')
    for k in [3,8]:
        hem(a,p[k],w[k],[150,119,92],.0022,n=4)
    patch = p[2:10,34:42].copy()
    ww = w[2:10,34:42]
    direction = unit(np.cross(np.gradient(patch,axis=1),np.gradient(patch,axis=0)))
    patch += direction*.0027
    # A strip cut from a work apron. Keep the dye deep in the fold and
    # bleach just the exposed return, not a skin-coloured square at his jaw.
    faded = fade(patch[...,2],1.427,1.49)
    madder = [102,51,48]+faded[...,None]*[28,22,17]
    grid(a,patch,ww,madder,2,.74,'cloth')
    for j in (0,-1):
        hem(a,patch[j],ww[j],[90,55,47],.0016,False,4)
        hem(a,patch[:,j],ww[:,j],[118,71,55],.0017,False,4)
    for i in range(1,7):
        for j in range(7):
            points = patch[i,j:j+2]+.0012*direction[i,j:j+2]
            points[0] = points[0]*.78+points[1]*.22
            tone = [166,102,88] if (i+j)%3 else [103,62,54]
            thread(a,points,.00097,ww[i,j:j+2],tone,2,.77,4)
    for j in [1,3,6]:
        thread(a,patch[:,j]+direction[:,j]*.002,.0008,ww[:,j],[184,138,91],2,.7,4)


def sleeves(a):
    for side,sign in [('r',1),('l',-1)]:
        S,E,W = [a.J[k+'_'+side] for k in ('upperarm','lowerarm','hand')]
        arm, fore = unit(E-S),unit(W-E)
        L = np.linalg.norm(E-S)
        s = np.r_[-.074,-.068,-.05,-.027,-.004,np.linspace(.011,L+.15,29),
                  L+np.array([.166,.177,.183,.192,.201,.210,.213,.215,.210])][:,None]
        # Smooth the elbow centreline before transporting the section frame.
        join = (np.maximum(0,s-L+.081)**2-np.maximum(0,s-L-.081)**2)/.324
        B = S+s*arm+join*(fore-arm)
        d = unit(np.gradient(B,axis=0))
        u = unit(np.cross(d,[0,0,sign]))
        v = np.cross(d,u)
        t = loop(32)[None,:]
        radial = u[:,None]*cos(t)[...,None]+v[:,None]*sin(t)[...,None]
        radius = PchipInterpolator([-.074,-.068,-.05,-.027,.004,.082,.19,L,L+.049,L+.13,L+.166],
                                   [.009,.041,.055,.064,.069,.070,.061,.061,.061,.049,.043])(s[:-8])
        radius = np.r_[radius,np.array([.046,.048,.047,.047,.046,.043,.039,.015])[:,None]]
        pleat = (sin(7*t+14*s)*.0032+sin(97*s+2*sin(3*t-7*s))*.0046+.002*cos(153*s+4*t))
        pleat *= fade(s,-.043,.068)*fade(s,L+.18,L+.127)*(.31+.91*g(s,L,.09))
        pleat += .0032*g(t,1.14*sign,.92)*g(s,L-.065,.094)*sin(114*s+6*t)
        p = B[:,None]+radial*(radius+pleat)[...,None]
        w = mix(a.one('upperarm_'+side),a.one('lowerarm_'+side),fade(s,L-.139,L+.103))
        w = mix(w,blouse(a,p),fade(s,.114,-.093)*fade(abs(p[...,1]),.273,.106))
        wear = g(s,L+.075,.073)*(.59+.47*sign*sin(t))
        tone = GREEN+pleat[...,None]*1630+wear[...,None]*[40,25,11]
        tone += fade(s,.139,-.016)[...,None]*[35,14,1]
        if sign<0:
            tone += fade(s,L+.121,L-.07)[...,None]*[16,13,9]
        grid(a,p[:36],w[:36],tone[:36],2,.53,'wax')
        grid(a,p[35:],w[35:],[83,60,45],3,.54,'hide')
        for i in (11,35,40):
            hem(a,p[i],w[i],[110,111,85] if i==11 else [140,98,68],.0017,n=4)
        # Replaced panels at the elbow, a slightly longer one on the load arm.
        sel = np.s_[19:32 if sign>0 else 29,3:14]
        pad = p[sel]+.0026*radial[sel]
        binding = w[sel]
        grid(a,pad,binding,[108,84,59] if sign>0 else [79,83,60],3,.54,'hide')
        for i in (0,-1):
            hem(a,pad[:,i],binding[:,i],EDGE,.00148,False,4)
            hem(a,pad[i],binding[i],EDGE,.00148,False,4)
        sphere(a,p[38,18],[.006]*3,w[38,18],COPPER,4,.37,9,6)
