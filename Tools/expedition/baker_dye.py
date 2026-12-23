"""Fired clay and flour. Padded sRGB charts; linear modulation by WRK1 colour."""
import numpy as np
from numpy import sin, cos
from PIL import Image, PngImagePlugin
from tailor_mesh import TILES, swatch
from tailor_paint import g, layers, iris
from tailor_work import fade
from baker_face import fold, smile


def face(a,rng,x,y):
    n = len(x)
    u = (x-512)*210/992
    h = 126-(y-16)*292/992
    d = abs(u)
    b = d-a.eye[1]*1000
    pore = layers(rng,n,2)
    bloom = layers(rng,n,19)
    soft = layers(rng,n,7)
    grain = layers(rng,n,1)
    noise = 1.9*grain+2.1*pore+1.9*soft+1.8*bloom+2.1*layers(rng,n,64)
    c = np.array([154,94,67],'f')+noise[...,None]
    def tint(k,col):
        c[:] += k[...,None]*np.asarray(col,'f')
    # Thin skin by the eye, warm lids and cheeks. Keep lights out of the
    # texture: the worker material supplies separate roughness and glints.
    tint(g(d,43,21)*g(h,-31,17),[17,1,1])
    tint(g(d,0,21)*g(h,-38,12),[14,-2,2])
    tint(g(d,0,8)*g(h,-19,18),[7,6,6])
    tint(g(h,-43,4)*g(d,13,5),[-28,-24,-17])
    tint(g(b,0,19)*g(h,1,12),[-18,-20,-12])
    tint(g(b,0,16)*g(h,-11,5),[-9,-5,2])
    tint(g(h,-2,3.8)*g(b,-12,4),[13,-4,4])
    tint(g(h,-48,21)*g(d,72,17),[10,-1,2])
    for i in range(3):
        line = 28+6*i+.0018*d*d+1.4*sin(u*.108+i*.61)+.28*soft
        tint(g(h,line,.53)*g(d,0,31),[-17,-13,-10])
        tint(g(h,line+.76,.45)*g(d,0,32),[7,5,4])
        crow = -3-i*1.7+(b-13)*(.53-.54*i)+.24*soft+.06*bloom
        tint(g(h,crow,.54)*g(b,22,7),[-28,-19,-12])
        tint(g(h,crow-.76,.44)*g(b,22,7),[11,7,5])
    for i in range(2):
        crease = -12-i*3.1+.016*(b-2)**2+.13*soft+.63*sin(u*.19)
        tint(g(h,crease,.51)*g(b,1,14),[-16,-11,-7])
        tint(g(h,crease-1,.53)*g(b,1,14),[8,5,3])
    line = fold(h)+.43*soft+.18*bloom
    tint(g(d,line,1.31)*g(h,-58,15),[-25,-19,-14])
    tint(g(d,line+2,1.08)*g(h,-59,16),[12,7,5])
    tint(g(d,line+5,.67)*g(h,-65,11),[-14,-9,-6])
    lip = h+65-smile(u)
    mouth = fade(d,31,17)*fade(abs(lip),10.2-.15*d,5-.07*d)
    tint(mouth,[3,-21,-4])
    tint(g(lip,-5,3)*mouth,[14,7,6])
    tint(g(lip,0,.89)*fade(d,30,17),[-23,-16,-13])
    tint(mouth*sin(u*4+.47*soft),[6,4,4])
    tint(g(h,-80,2.1)*g(d,0,16),[-16,-12,-8])
    # A broken scatter, particularly along her left cheekbone. Give the
    # larger sunspots uneven borders and a warmer rim, not identical dots.
    for i in range(310):
        cx = rng.normal(-39,12) if i<98 else rng.uniform(-67,67)
        cy = rng.normal(-23,6) if i<150 else rng.uniform(-78,54)
        if abs(cx)>67 or abs(cy)<8 or abs(cx)<14 or abs(cx)<32 and cy<-39:
            continue
        j,k = round(16+(126-cy)*992/292),round(512+cx*992/210)
        area = np.s_[j-18:j+19,k-18:k+19]
        rad = rng.uniform(.26,1.48) if i<98 else rng.uniform(.18,1.13)
        if i%24==0:
            rad = 2.2
        r = np.hypot(u[area]-cx,(h[area]-cy)*1.17)+.14*pore[area]
        c[area] -= g(r,0,rad)[...,None]*rng.uniform(9,30)*[1,.74,.56]
        c[area] += g(r,rad,.2)[...,None]*[3,1,0]
    return c


def darn(c,x,y,cx,cy,w,h,angle,thread):
    # Interrupted warp, alternating rows of replacement yarn and a ladder
    # of broad stitches gripping sound fabric beyond the worn patch.
    k,j = round(cx),round(cy)
    pad = int(np.hypot(w,h)+21)
    area = np.s_[j-pad:j+pad+1,k-pad:k+pad+1]
    dx,dy = x[area]-cx,y[area]-cy
    u = dx*cos(angle)+dy*sin(angle)+1.4*sin(.17*dy)
    v = dy*cos(angle)-dx*sin(angle)+1.1*cos(.13*dx)
    field = c[area]
    margin = np.maximum(abs(u)-w,abs(v)-h)
    selvage = g(margin,0,2)
    bars = (g(abs(u),w,7)*g((v+3)%11,5,1.9)+g(abs(v),h,7)*g(u%11,5,1.9))
    patch = fade(margin,1,-1)
    basket = sin(u*1.22)*cos(v*1.22)+.42*cos((u-v)*.58)
    field += patch[...,None]*(np.array(thread)-[218,201,171]+basket[...,None]*19)
    field -= selvage[...,None]*[63,60,55]
    field += bars[...,None]*[62,58,51]
    field -= (g(v,.22*u,2.4)*g(u,0,w*.71)*g(u%7,3,2))[...,None]*[64,59,46]


def flour(rng,x,y,cloud,fleck,grain,weave):
    # The chart runs from bib to skirt. Bleached by many hot washes at
    # the top; darker old turned hems and a broken blue woven border below.
    n = len(x)
    stain = g(x,661,165)*g(y,549,113)+.7*g(x,189,76)*g(y,694,117)
    base = 5*cloud+4*fleck+5*grain+weave+4*layers(rng,n,92,3)+3*layers(rng,n,2,37)
    c = np.array([217,199,168],'f')+base[...,None]
    c -= fade(y+cloud*18,718,1002)[...,None]*[18,21,23]
    c -= (stain*(1+.4*cloud+.23*fleck))[...,None]*[25,32,31]
    for edge in [x,1024-x,1024-y,y]:
        c -= g(edge,33,3)[...,None]*[30,30,29]
        c += (g(edge,33,1.55)*((x+y)%13<8))[...,None]*[58,51,46]
    for centre,width in [(935,10),(951,3),(919,2),(75,3),(86,2)]:
        c -= g(y+grain*.64,centre,width)[...,None]*[109,74,45]
    for values in [(268,672,55,43,-.24,[184,165,135]),(732,809,75,39,.14,[202,173,134]),
                   (684,237,33,46,.31,[193,174,155]),(175,792,29,25,-.11,[167,154,127]),
                   (602,713,24,33,.6,[182,159,128]),(462,859,19,49,-.06,[191,165,127]),
                   (355,167,42,18,-.21,[197,184,158]),(844,583,28,21,-.07,[165,158,143])]:
        darn(c,x,y,*values)
    # Wiped fingers and a dragged heel-of-hand print break up the diffuse
    # leaning mark left by the edge of the board. Mix dry powder in linear.
    dx = x-745+.72*(y-510)+cloud*4+fleck*2
    dy = y-503-.43*(x-720)+cloud*7
    wipe = .44*g(dx,2,97)*g(dy,-6,39)
    for i in range(4):
        wipe += g(dx,(i-1.6)*39,16)*g(dy,90-10*i,66)*(.52+.28*cloud)
    dust = .46*g(y,473+cloud*14+sin(x*.01)*24,55)*g(x,411,307)
    dust += .36*g(x,317,67)*g(y,282,111)+.42*g(x,244,77)*g(y,532,83)
    dust = (dust+wipe)*(.86+.38*fleck+.22*grain+.21*cloud)
    dust += np.maximum(0,grain-2.05)*g(y,495,222)*1.2
    alpha = np.clip(dust,0,.96)[...,None]
    return swatch(np.clip(c,0,255))*(1-alpha)+swatch([254,250,235])*alpha


def atlas(a,out):
    rng = np.random.default_rng(515107)
    image = np.empty((2048,2048,3),'u1')
    for name,(left,top,width,_) in TILES.items():
        if name=='ivory':
            continue
        n = width+32
        y,x = np.mgrid[:n,:n].astype('f')
        cloud,fleck,grain = [layers(rng,n,k) for k in (47,5,1)]
        weave = 6*sin(x*2.15+.09*cloud)*cos(y*2.38)+5*sin((x+y)*1.69)
        if name=='skin':
            c = face(a,rng,x,y)
        elif name=='eye':
            r = np.hypot(x-256,y-256)*.075
            c = iris(a,x,y,rng)
            c *= 1-.105*fade(r,5.6,8.3)[...,None]
            c -= g(r,4.2,1.49)[...,None]*[13,22,9]
        elif name=='wax':
            linear = flour(rng,x,y,cloud,fleck,grain,weave)
            c = 255*np.where(linear<.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
        elif name=='cloth':
            slub = layers(rng,n,81,3)*5+layers(rng,n,2,26)*3
            c = (234+cloud*6+weave+slub+grain*6+fleck*3)[...,None]*[1,.99,.982]
        elif name=='hair':
            stripe = 12*sin(1.43*x+1.8*sin(.097*y)+cloud)+15*layers(rng,n,49,2)
            c = (230+stripe+grain*6)[...,None]*[1,1,.993]
        elif name=='hide':
            c = (231+cloud*4+grain*5+fleck*3+layers(rng,n,2)*4)[...,None]*[1,.993,.983]
            u = ((x-16)/480-.33)*1000/3.84
            v = (.687-(y-16)/480)*1000/3.35
            for dx,dy in [(32,123),(32,146),(-5,132),(-7,158),(-29,123),
                          (-36,147),(-49,108),(-55,122),(42,51),(59,80)]:
                line = dy+.022*(u-dx)**2+.36*fleck+.39*sin(u*.66)
                crease = g(v,line,.68)+.58*g(v,line-2.6,.59)
                c -= (crease*g(u,dx,7))[...,None]*[27,28,21]
            rub = g(x,431,48)*(9*grain+8*fleck+12*cloud)
            c += rub[...,None]
        else:
            c = (233+grain*4+fleck*3+cloud*2)[...,None]*[1,1,1]
            c[-104:,-104:] = 255
        image[top-16:top+n-16,left-16:left+n-16] = np.clip(c,0,255).astype('u1')
    meta = PngImagePlugin.PngInfo()
    meta.add(b'sRGB',b'\x00')
    Image.fromarray(image).save(out/'T_Iri.png',pnginfo=meta,compress_level=6)
