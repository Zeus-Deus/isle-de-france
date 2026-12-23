"""Madder twill, a many-times-let-down apron, and a folded oven cloth."""
import numpy as np
from numpy import pi, cos, sin
from scipy.interpolate import PchipInterpolator
from tailor_mesh import asuv, grid, loop, path, sphere, thread, unit
from tailor_work import blouse, fade, g, hem, mix, xyz


SIDES = [('l',-1),('r',1)]
MADDER = np.array([146,53,42])
EDGE = np.array([190,103,63])
LINEN = np.array([227,211,179])
TAPE = np.array([88,115,119])
BRASS = [181,112,59]


def shoes(a):
    start = len(a.pieces)
    # Broad forefoot and close heel. Leave the two bearing surfaces flat;
    # rocker only at the toe. Values: height, centre, depth and width in mm.
    sections = np.array([[0,10,125,54],[3,10,131,56],[12,10,132,57],
                         [18,10,131,56],[21,10,134,59],[25,10,133,59],[27,10,129,56],
                         [37,10,128,56],[45,10,124,55],[55,5,112,53],[62,-9,94,50],
                         [76,-26,79,49],[96,-36,68,46],[115,-44,58,46],[129,-46,55,47],
                         [134,-46,57,49],[145,-46,58,50],[150,-46,55,48],[148,-46,46,39],
                         [137,-46,36,32]])*.001
    z,cx,rx,ry = sections.T[:,:,None]
    t = loop(32)[None,:]
    C,S = cos(t),sin(t)
    for side,sign in SIDES:
        top = fade(z,.043,.115)
        x = cx+rx*np.sign(C)*abs(C)**(.74+.26*top)
        waist = (.15+.075*S*sign)*g(C,-.26,.34)+.11*fade(C,-.49,-1)
        dy = ry*np.sign(S)*abs(S)**(.83+.17*top)*(1-waist*(1-top))
        y = sign*(.119+.006*fade(x,-.01,.087)-.008*fade(x,.09,.143))+dy
        arch = .005*fade(x,-.071,-.036)*fade(x,.03,-.008)
        h = z+fade(z,.049,.015)*(arch+.012*fade(x,.097,.142))
        h += .012*g(z,.083,.027)*C*fade(z,.027,.059)+.005*top*sin(2*t+.45*sign)
        shoe = xyz(x,y,h)
        foot = a.one('foot_'+side)
        w = mix(foot,a.one('ball_'+side),fade(x,.032,.107)*fade(h,.107,.049))
        w = mix(w,a.one('calf_'+side),fade(h,.093,.173))
        scuff = g(x,.115,.035)*g(h,.048,.024)+.62*g(C,-1,.27)*g(z,.057,.032)
        burnish = [88,53,39]+scuff[...,None]*[52,45,34]+top[...,None]*[19,7,0]
        # Bridge directly across the last: a fan from the arch would leave
        # only a line of contact on either side of the actual bearing pads.
        tread = np.stack([np.arange(32,15,-1),np.arange(17)])
        grid(a,shoe[0,tread],w[0,tread],[56,40,33],3,.72,'hide')
        grid(a,shoe[:4],w[:4],[56,40,33],3,.72,'hide')
        grid(a,shoe[3:7],w[3:7],[141,90,54],3,.61,'hide')
        grid(a,shoe[6:16],w[6:16],burnish[6:16],3,.48,'hide')
        grid(a,shoe[15:],w[15:],[69,43,32],3,.6,'hide')
        for k in (5,17):
            hem(a,shoe[k],w[k],[172,126,76] if k==5 else [126,76,45],.0018,n=4,surface=3)
        # Cap seam, laced quarters and brass eyes, all following the
        # rise of the vamp. Offset the two crossings to show the overpass.
        hem(a,shoe[9,9:24],w[9,9:24],[168,118,77],.00145,False,4,3)
        for k in (11,12,13):
            for j in (-1,1):
                eye = shoe[k,16+j*3]+[.0015,.001*j,.001]
                sphere(a,eye,[.0034,.004,.004],w[k,16+j*3],BRASS,4,.34,8,4)
                if k<13:
                    band = mix(shoe[k,13:20],shoe[k+1,13:20],np.linspace(0,1,7)[::j])
                    lift = sin(np.linspace(0,pi,7))
                    band += xyz(.0016+lift*(.0036+.0024*j),0,.001+.002*lift)
                    thread(a,band,.00245,w[k,13:20],[145,96,59],7,.68,5)
    # Reserve the wider part of the hide chart for bare hands.
    for i in range(start,len(a.pieces)):
        p,t,w,c,s,r,uv = a.pieces[i]
        if s[0]==3 and uv[:,1].max()<.25:
            uv = uv.copy()
            uv[:,0] = .28*uv[:,0]+.72*asuv('hide',1.,0.)[0]
            a.pieces[i] = p,t,w,c,s,r,uv


def trousers(a):
    # Cut a common gusset from the inner quarter of two rust-black legs.
    z = np.r_[.127,.145,.154,.162,.179,.191,np.linspace(.209,.808,33)][:,None]
    width = PchipInterpolator([.127,.145,.162,.191,.23,.33,.41,.48,.56,.67,.808],
                              [.03,.032,.054,.064,.061,.079,.077,.071,.082,.093,.10])(z)
    u = np.linspace(0,1,25)[None,:]
    arc = np.minimum(u*4/3,1)*pi
    t = 2*pi*u-pi/4
    join = fade(z,.675,.808)
    free = fade(z,.145,.175)
    for side,sign in SIDES:
        bend = g(z,.464,.078)*(.71-.41*cos(t))+.64*g(z,.194,.047)+.20
        bunch = .0054*sin(82*z+1.4*cos(3*t)+sign*1.72)+.0027*cos(115*z+4*t)
        dr = (bunch*bend+.0033*cos(6*t+9*z)+.0023*sin(10*t-14*z))*free
        r = width+dr
        x = -.046+.033*fade(z,.15,.47)-.019*fade(z,.47,.81)+1.10*r*cos(t)
        y = sign*(.119-.011*fade(z,.19,.81)+r*sin(t))
        h = z+.008*cos(3*t+z*13)*free*(1-join)
        X = -.032+.141*np.where(u<.75,cos(arc),8*u-7)
        Y = sign*.202*sin(arc)
        Y[:,18:] = 0
        p = mix(xyz(x,y,h),xyz(X,Y,z),join)
        p[:,-1] = p[:,0]
        w = mix(a.one('calf_'+side),a.one('thigh_'+side),fade(z,.40,.56))
        w = mix(w,a.one('pelvis'),join*fade(abs(p[...,1]),.127,.012)*.74)
        color = [77,66,63]+dr[...,None]*1260+(g(z,.48,.09)*g(t,0,.61))[...,None]*[21,21,17]
        grid(a,p,w,color,2,.77,'cloth',flip=sign<0)
        hem(a,p[:,9],w[:,9],[114,92,76],.0016,False,4)
        hem(a,p[4],w[4],[62,50,43],.0023,n=4)
        s = np.linspace(0,1,10)[:,None]
        seat = xyz(-.032+(X[:,:19]+.032)*(1-.18*s*s),Y[:,:19]*(1-.12*s),.808+.188*s)
        upper = mix(w[-1,:19],a.one('pelvis'),fade(s,0,.64))
        grid(a,seat,upper,[71,60,54],2,.77,'cloth',flip=sign<0)


def shell(a):
    # A shallow box pleat on each side opens into a real vent. Centre
    # front/back hems can follow the legs without welding across either slit.
    table = np.array([[.701,-.025,.18,.245],[.81,-.028,.171,.236],
                      [.906,-.026,.163,.228],[1.019,-.017,.152,.196],
                      [1.067,-.014,.14,.181],[1.14,-.014,.145,.19],
                      [1.231,-.007,.161,.201],[1.302,-.019,.138,.206],
                      [1.353,-.025,.115,.208],[1.387,-.021,.096,.173],
                      [1.412,-.017,.079,.119],[1.433,-.014,.042,.044]])
    h = np.r_[np.linspace(.701,1.301,37),1.318,1.336,1.353,1.367,1.381,1.394,1.406,1.416,1.425,1.433][:,None]
    dx,depth,width = np.moveaxis(PchipInterpolator(table[:,0],table[:,1:])(h),2,0)
    skirt = fade(h,.992,.716)
    vent = .128*fade(h,.905,.703)
    panels = []
    for back in (False,True):
        t = np.linspace(-pi/2,pi/2,33)[None,:]
        t = t-vent*(2*t/pi)**7
        C,S = cos(t),sin(t)
        grain = .0046*cos(11*t+4*h)+.0031*sin(17*t-3*h)+.002*cos(25*t+9*h)
        crease = .0061*sin(61*h+1.5*sin(4*t)+3*t)+.0028*cos(104*h-4*t)
        dart = g(abs(t),.788+.15*sin(10*h),.066)*g(h,1.214,.157)
        dr = (grain*(.62+skirt)+crease*(.27+.85*g(h,1.111,.087))-.008*dart)*fade(h,1.42,1.34)
        dr *= 1-.64*g(h,1.061,.05)
        x = dx+(depth+dr)*C**(1-.32*skirt)*(-1 if back else 1)
        y = (width+dr)*S
        h0 = h+.009*sin(2*t+1.1)*g(h,1.205,.09)
        h0 += skirt*(.012*cos(5*t+.71)+.011*sin(2*t)-.014*back+.035*g(abs(t),1.5,.19))
        p = xyz(x,y,h0)
        w = blouse(a,p)
        for side,sign in SIDES:
            w = mix(w,a.one('thigh_'+side),.88*fade(h,.942,.73)*fade(y*sign,-.129,.129))
        if back:
            # Snap to the side seam above the slit, before cutting details.
            mask = h[:,0]>=.905
            for j in [0,-1]:
                p[mask,j] = panels[0][0][mask,j]
                w[mask,j] = panels[0][1][mask,j]
        col = MADDER+dr[...,None]*1660+skirt[...,None]*[-22,-6,-2]-dart[...,None]*[17,8,6]
        col += fade(h,1.292,1.378)[...,None]*[15,10,6]
        grid(a,p,w,col,2,.73,'cloth',flip=back)
        hem(a,p[0],w[0],EDGE*.83,.0026,False,4)
        hem(a,p[2],w[2],[99,36,30],.00145,False,4)
        for j in (0,-1):
            hem(a,p[:15,j],w[:15,j],EDGE,.0022,False,4)
        # Turn the vent and hem edges under; return carries no extra rig.
        inside = p[:5].copy()
        inside[...,:2] *= .97
        grid(a,inside,w[:5],MADDER*.64,2,.78,'cloth',flip=not back)
        grid(a,np.stack([inside[0],p[0]]),w[0],MADDER*.76,2,.75,'cloth',flip=back)
        panels.append((p,w))
    return panels


def coat(a):
    (front,fw),(back,bw) = shell(a)
    # Rolled facing, lower in front, with an off-centre copper stud.
    angle = loop(48)[None,:]
    r = np.array([.046,.09,.096,.092,.084,.08,.079,.068,.041])[:,None]
    h = np.array([1.37,1.387,1.399,1.408,1.422,1.437,1.445,1.443,1.425])[:,None]
    radius = r+.003*cos(angle*4+28*h)+.002*sin(7*angle)
    collar = xyz(-.011+radius*cos(angle),1.04*radius*sin(angle),
                 h-.021*cos(angle)-.016*g(angle,-.31,.45)+.006*sin(2*angle))
    cw = mix(blouse(a,collar),a.one('neck_01'),.61*fade(h,1.386,1.455))
    grid(a,collar,cw,[110,39,33],2,.68,'cloth')
    hem(a,collar[6],cw[6],EDGE,.0021,n=4)
    hem(a,collar[4],cw[4],[75,30,26],.0012,n=4)
    sphere(a,collar[4,21],[.005,.008,.008],cw[4,21],BRASS,4,.38)
    # A wrap front. Keep the low stud outside the apron, then turn the
    # fastening under the bib and up the breast, clear of the bent arm.
    # Cut the cloth and its influences from the same stations on the coat.
    rows = np.arange(23,44)[:,None]
    fold = PchipInterpolator([23,26,31,35,37,40,43],[8.,8.,9.2,15.7,17.,17.3,16.])(rows)
    at = fold+np.array([-.74,0,.74])
    left = at.astype(int)
    def cut(field):
        return mix(field[rows,left],field[rows,left+1],at-left)
    seam = cut(front)+[.0025,0,0]
    sw = cut(fw)
    grid(a,seam,sw,[113,40,34],2,.66,'cloth')
    hem(a,seam[:,0],sw[:,0],EDGE,.0017,False,4)
    for i in [3,8,13,16]:
        sphere(a,seam[i,1],[.005,.008,.008],sw[i,1],BRASS,4,.38,10,6)
    hem(a,back[36],bw[36],EDGE*.79,.002,False,4)
    hem(a,back[:37,16],bw[:37,16],MADDER*.67,.0017,False,4)
    apron(a,front,fw,back,bw)


def apron(a,front,fw,back,bw):
    # Sample the actual coat and its weights together. The top tapers to
    # a bib. Loose flutes come from the waist gathers, not from leg bones.
    idx = np.arange(2,35)
    h = idx[:,None]
    u = np.linspace(-1,1,29)[None,:]
    span = 10.1-4.3*fade(h,20,29)+.5*sin(3*h/32)
    station = 16+span*u+.39*sin(h*.13)
    j = station.astype(int)
    def cut(field):
        return mix(field[h,j],field[h,j+1],station-j)
    p,w = cut(front),cut(fw)
    tuck = fade(h,20,7)*(.009*cos(15*u+h*.09)+.004*sin(26*u-h*.12))
    pull = g(h,30,4)*(.003*sin(9*u+.34*h)+.0017*cos(16*u-.4*h))
    gap = .008+.009*fade(h,20,7)+.009*g(h,1,6)+.003*g(h,31,5)
    p += xyz(gap+tuck+pull,(.005-.003*g(h,21,4))*u,.008*sin(4*u-.5)*fade(h,13,2))
    uv = asuv('wax',(u+1)*.5,1-(h-2)/32)
    grid(a,p,w,[255,255,255],2,.79,None,uv=uv)
    for j in [0,-1]:
        hem(a,p[:,j],w[:,j],LINEN,.00215,False,4)
        hem(a,p[j],w[j],LINEN,.00248,False,4)
    # Cut the shoulder strips at a fixed width in metres, not in angular
    # stations. As the yoke narrows the tape must pass *outside* the collar.
    for side,sign in SIDES:
        def tape(field,start,dx):
            rows = np.arange(start,44)[:,None]
            center = sign*(.091+.023*fade(rows,36,43))-.005*fade(rows,39,33)*fade(rows,25,31)
            yy = center+np.linspace(-.014,.014,3)
            strips = []
            for row,ys in zip(field[start:44],yy):
                strips.append(xyz(np.interp(ys,row[:,1],row[:,0]),ys,np.interp(ys,row[:,1],row[:,2])))
            strips = np.array(strips)
            clearance = .0047-.0019*fade(rows,39,43)
            if dx<0:
                clearance -= .007*fade(rows,23,21)
            strips[...,0] += dx*clearance
            strips[...,2] += .0031*fade(rows,37,43)
            return strips
        left = tape(front,33,1)
        right = tape(back,21,-1)
        bridge = path([left[-1,1],[-.016,.115*sign,1.417],right[-1,1]],7)[1:-1]
        shoulder = bridge[:,None]+xyz(0,np.linspace(-.014,.014,3),-sign*np.linspace(-.004,.004,3))
        strap = np.vstack([left,shoulder,right[::-1]])
        binding = blouse(a,strap)
        grid(a,strap,binding,LINEN,2,.75,'cloth')
        for i in [0,-1]:
            hem(a,strap[:,i],binding[:,i],[172,137,100],.00152,False,4)
        stud = p[-2,14+sign*11]
        sphere(a,stud-[.003,0,0],[.009,.008,.008],w[-2,14+sign*11],BRASS,4,.33,10,6)
    # Waist tie: two selvedges, a flattened knot and unequal loose ends.
    sash = np.concatenate([front[20:24],back[20:24,-2::-1]],1).copy()
    sash[...,:2] *= 1.022
    sash[...,0] += .015*fade(sash[...,0],-.018,.046)-.008*fade(sash[...,0],0,-.08)
    sash[...,2] += .003*sin(7*np.linspace(0,2*pi,65)+.55*np.arange(4)[:,None])
    tw = np.concatenate([fw[20:24],bw[20:24,-2::-1]],1)
    grid(a,sash,tw,[206,182,144],2,.77,'cloth')
    for i in [0,-1]:
        hem(a,sash[i],tw[i],TAPE,.00185,n=4)
    at = sash[1,46]-[.014,0,0]
    sphere(a,at,[.017,.031,.021],tw[1,46],LINEN*.85,2,.76)
    for sign in (-1,1):
        t = np.linspace(-1,1,10)[:,None]
        u = np.linspace(-1,1,5)[None,:]
        wrap = at+xyz(-.021+.019*t*t+.004*u*u+.002*sign*t,
                      sign*(.009+.009*t)+.010*u,.023*t-.005*u*sign)
        grid(a,wrap,tw[1,46],LINEN,2,.74,'cloth',flip=True)
        hem(a,wrap[:,0],tw[1,46],[180,154,124],.00145,False,4)
    for sign in [-1,1]:
        s = np.linspace(0,1,20)[:,None]
        u = np.linspace(-1,1,5)[None,:]
        tail = at+xyz(-.009-.028*sin(s*2.7)+.004*cos(5*u+6*s)-.019*s,
                      sign*(.078*s+.013*sin(5*s))+.017*u,-s*(.169+.036*sign)+.008*u*s)
        bind = blouse(a,tail)
        grid(a,tail,bind,LINEN,2,.74,'cloth')
        grid(a,tail+[.001,0,0],bind,LINEN*.85,2,.74,'cloth',flip=True)
        hem(a,tail[-2],bind[-2],TAPE,.002,False,4)


def sleeves(a,mitt=True):
    for side,sign in SIDES:
        S,E,W = [a.J[k+'_'+side] for k in ('upperarm','lowerarm','hand')]
        arm,fore = unit(E-S),unit(W-E)
        L = np.linalg.norm(E-S)
        # Arc-length sections. Upper cap buries inside the yoke. Round the
        # elbow bend over a palm width before transporting the section frame.
        s = np.r_[-.074,-.068,-.055,-.032,-.01,np.linspace(.008,L+.061,27)][:,None]
        bend = np.maximum(0,s-L+.068)**2/.272
        line = S+arm*s+bend*(fore-arm)
        t = loop(28)[None,:]
        def frame(d):
            u = unit(np.cross(d,[0,0,sign]))
            v = np.cross(d,u)
            return u[:,None]*cos(t)[...,None]+v[:,None]*sin(t)[...,None]
        radial = frame(unit(np.gradient(line,axis=0)))
        r = PchipInterpolator([-.074,-.068,-.055,-.032,-.01,.056,.139,.227,L,L+.038,L+.061],
                              [.008,.029,.048,.061,.071,.075,.069,.062,.058,.048,.044])(s)
        pleat = .0032*sin(8*t-11*s)+.005*sin(83*s+1.42*cos(3*t+7*s))+.002*sin(119*s+4*t)
        pleat *= fade(s,-.045,.079)*(.32+.79*g(s,L,.084))*fade(s,L+.051,L+.015)
        # Take up the cloth inside the elbow just before the bend. The
        # return of the left fold otherwise catches it on a blocking gesture.
        pleat -= .009*g(s,L-.075,.052)*g(t,-.14,.72)
        p = line[:,None]+radial*(r+pleat)[...,None]
        upper,lower = a.one('upperarm_'+side),a.one('lowerarm_'+side)
        w = mix(upper,lower,fade(s,L-.107,L+.086))
        w = mix(w,blouse(a,p),fade(s,.114,-.088)*fade(abs(p[...,1]),.283,.115))
        dust = (.38+.49*g(t,.47,1.8))*g(s,L+.029,.083)
        c = MADDER+pleat[...,None]*1540+dust[...,None]*[39,37,32]
        grid(a,p,w,c,2,.71,'cloth')
        hem(a,p[10],w[10],EDGE*.83,.0018,n=4)
        hem(a,p[10:,3],w[10:,3],MADDER*.69,.00185,False,4)
        # Distances back from wrist. The thick left cloth is doubled along
        # an oblique fold. The shorter right cuff turns outside in two rolls.
        if sign<0 and mitt:
            rows = [(216,36),(206,64),(193,70),(184,67),(175,63),(166,64),
                    (145,62),(129,59),(127,65),(120,65),(108,62),(102,59),
                    (83,57),(68,53),(57,55),(49,54),(44,50),(45,42),(54,15)]
            marks = {3:TAPE,4:TAPE,8:LINEN,10:TAPE,14:TAPE,16:LINEN}
        else:
            rows = [(205,34),(190,59),(172,58),(170,64),(164,65),(154,63),
                    (145,59),(139,55),(138,59),(132,61),(119,59),(110,55),
                    (104,51),(102,46),(108,18)]
            marks = {3:EDGE,6:MADDER*.6,9:EDGE,12:MADDER*.72}
        back,r = np.array(rows).T[:,:,None]*.001
        skew = .014*cos(t+.9)*g(back,.13,.05)+.003*sin(3*t+48*back)
        ripple = .0028*sin(7*t+31*back)+.0018*sin(4*t-26*back)
        q = W-(back+skew)[...,None]*fore+(r+ripple)[...,None]*frame(fore[None])
        bind = mix(upper,lower,fade(np.linalg.norm(W-E)-back-skew,-.107,.086))
        if sign<0 and mitt:
            soot = g(back,.088,.034)*g(t,-.12,1.12)
            color = LINEN+[-6,-9,-11]+ripple[...,None]*1800-soot[...,None]*[44,54,49]
            color[3] = TAPE
            color[15] = TAPE+[19,20,16]
        else:
            color = MADDER+[21,6,6]+ripple[...,None]*1800
            color += g(t,.34,1.2)[...,None]*[17,19,17]
        grid(a,q,bind,color,2,.77,'cloth')
        for k,tone in marks.items():
            hem(a,q[k],bind[k],tone,.00183,n=4)
