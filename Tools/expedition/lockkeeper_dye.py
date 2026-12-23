"""One padded sRGB dye atlas; shader reads the lower left as paraffin."""
import numpy as np
from numpy import sin, cos, exp
from PIL import Image, PngImagePlugin
from tailor_paint import g, layers, iris
from tailor_mesh import TILES


def complexion(rng,x,y):
    n = len(x)
    u = (x-512)*210/992
    h = 126-(y-16)*292/992
    d = abs(u)
    b = d-30
    clouds = layers(rng,n,33)
    small = layers(rng,n,6)
    pores = layers(rng,n,2)
    dust = layers(rng,n,1)
    base = clouds*2.7+layers(rng,n,98)*2.1+small*2.3+pores*2.1+dust*2.7
    c = base[...,None]+np.array([168,112,83],dtype='f')
    def tint(k,col):
        c[:] += k[...,None]*np.array(col,dtype='f')
    # Wind, capillaries and the old mark across the brow. No cast shadow.
    tint(g(d,43,21)*g(h,-32,19),[14,-1,0])
    tint(g(d,0,20)*g(h,-43,12),[11,-4,2])
    tint(g(d,0,9)*g(h,-20,17),[6,6,6])
    tint(g(d,12,4)*g(h,-48,5),[-22,-17,-9])
    tint(g(b,0,20)*g(h,0,13),[-22,-19,-10])
    tint(g(b,4,16)*g(h,-13,6),[-7,-6,3])
    tint(g(b,-12,4)*g(h,-2,5),[9,-3,1])
    tint(g(h,-49,21)*g(d,74,14),[9,-5,-1])
    mark = h-(47-.0024*d*d+1.9*sin(u*.057)+.42*small+.7*clouds)
    tint(g(mark,0,4.7)*g(d,0,55)*(.94+.05*clouds+.04*small),[20,21,18])
    tint(g(mark,1,.97)*g(u,28,21),[17,17,14])
    tint(g(mark,-1.7,.58)*g(u,31,20),[-13,-11,-7])
    for i in range(3):
        crease = 24+6.6*i+.0019*d*d+.7*sin(u*.17+i)+.32*small+.58*clouds
        tint(g(h,crease,.56)*g(d,0,36),[-23,-17,-12])
        tint(g(h,crease+.86,.47)*g(d,0,36),[9,7,5])
        crow = -5-i*1.3+(b-14)*(.53-i*.58+.08*sin(u*.07))+.23*small+.32*clouds
        tint(g(h,crow,.48)*g(b,24,7),[-27,-20,-14])
        bag = -10-3.1*i+.018*(b-2)**2+.1*b+.19*small
        tint(g(h,bag,.43)*g(b,2,13),[-22,-15,-9])
        tint(g(h,bag-.85,.46)*g(b,3,13),[8,6,3])
    tint(g(d,5.4+sin(h/4)+.24*small,.66)*g(h,20,8),[-24,-16,-8])
    fold = 17-(h+47)*.44-.003*(h+47)**2+.32*small
    tint(g(d,fold,1.14)*g(h,-67,17),[-26,-18,-12])
    tint(g(d,fold+1.7,1.0)*g(h,-67,15),[11,7,6])
    mouth = g(d,0,23)*exp(-((h+72-.004*d*d)/8)**4)
    tint(mouth,[3,-19,-2])
    tint(mouth*sin(u*4+.26*small),[6,4,3])
    beard = (g(h,-100,20)*(1-mouth)+g(d,51,14)*g(h,-72,23)+g(h,-60,5)*g(d,0,20))
    tint(beard,[-19,-10,-2])
    tint(np.maximum(-pores-1,0)*beard,[-26,-18,-15])
    tint(np.maximum(pores-1,0)*beard,[22,22,21])
    # Local spots with broken, desaturated edges and a few fine whiskers.
    for _ in range(530):
        j,k = rng.integers(210,830,2)
        if abs(h[j,k])<6 or abs(u[j,k])<8:
            continue
        area = np.s_[j-12:j+13,k-12:k+13]
        rad = rng.uniform(.14,1.49)
        c[area] -= (g(u[area],u[j,k],rad)*g(h[area]+.14*pores[area],h[j,k],rad*.71)
                    *rng.uniform(6,31))[...,None]*[1,.76,.58]
    return c


def atlas(a,out):
    rng = np.random.default_rng(10887)
    img = np.empty((2048,2048,3),'u1')
    for tile,(left,top,width,_) in TILES.items():
        if tile=='ivory':
            continue
        n = width+32
        y,x = np.mgrid[:n,:n].astype('f')
        cloud = layers(rng,n,45)
        fleck = layers(rng,n,5)
        fine = layers(rng,n,2)
        grain = layers(rng,n,1)
        slub = layers(rng,n,75,3)
        weave = sin(2.1*x)*cos(y*2.25)+sin((x+y)*1.6)
        if tile=='skin':
            c = complexion(rng,x,y)
        elif tile=='eye':
            r = np.hypot(x-256,y-256)*.075
            warm = iris(a,x,y,rng)
            c = warm*(1-.18*np.clip((r-5)/2,0,1))[...,None]
            c += (g(r,4.66,1.05)*(.78+.15*fine))[...,None]*[2,27,34]
        elif tile=='hair':
            strand = layers(rng,n,51,2)*13+sin(x*1.57+sin(y*.08)+cloud)*12
            c = (231+strand+slub*7+grain*7+fine*8)[...,None]*[1,1,.996]
        elif tile=='thread':
            c = (232+grain*4+fleck*2+cloud*2+fine*3)[...,None]*[1,1,1]
            c[-104:,-104:] = 255
        elif tile=='hide':
            scratches = g(sin(x*.07+y*.16+cloud)+.12*fleck,0,.065)*np.maximum(0,cloud)
            c = (226+fine*5+grain*4+cloud*6+fleck*3+12*scratches)[...,None]*[1,.988,.98]
        elif tile=='cloth':
            wool = weave*7+slub*4+layers(rng,n,2,23)*4+grain*5
            c = (230+wool+cloud*6+fleck*2)[...,None]*[1,.991,.985]
        else:
            # Abrade where the front leans on the guard. Match the main
            # jacket's UV fractions; tide marks darken below the working line.
            rise = y/n+.016*cloud+.009*fleck+.002*grain
            wear = g(x,577,116)*g(y,741+cloud*10,74)
            stock = (230+cloud*6+fleck*4+grain*4+slub*3+weave*4+fine*4
                     -np.clip((rise-.66)*76,0,28)+g(rise,.89,.008)*21)
            stock += wear*(8+10*layers(rng,n,2,28)+grain*5)
            for i in range(660):
                j,k = rng.integers(17,n-17,2)
                sl = np.s_[j-16:j+17,k-16:k+17]
                offset = np.hypot((x[sl]-k)*rng.uniform(.83,1.6),y[sl]-j)
                r = rng.uniform(1,9)
                stock[sl] += (g(offset,r,.94)*17-(offset<r)*rng.uniform(8,39))*(.36+j/n)
            for seam in (46,219,631,962):
                stock += g(y,seam,4)*(-26)+g(y,seam,1.5)*(x%11<7)*66
            c = stock[...,None]*[1,.994,.969]
        img[top-16:top+n-16,left-16:left+n-16] = np.clip(c,0,255).astype('u1')
    meta = PngImagePlugin.PngInfo()
    meta.add(b'sRGB',b'\x00')
    Image.fromarray(img).save(out/'T_Oren.png',pnginfo=meta,compress_level=6)
