"""Paint eight distinct hanging twigs. Coordinates here are in atlas texels."""
from random import Random
import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(1)


def spray(seed):
    rng = Random(26055+seed)
    u = rng.uniform
    canvas = np.zeros((4096,2048,4), np.uint8)
    hue = u(-4,7)

    def fold(x):
        # Compress outliers gently near the gutter instead of shearing tips off.
        if x < 128: return 128 - (128-x)/(1+(128-x)/113)
        if x > 896: return 896 + (x-896)/(1+(x-896)/113)
        return x

    def ink(p, q, width, colour, light=1.):
        c = tuple(round(v*light) for v in colour)+(255,)
        cv2.line(canvas, (int(fold(p[0])*2),int(p[1]*2)), (int(fold(q[0])*2),int(q[1]*2)),
                 c, max(1, round(width*2)-1), cv2.LINE_AA)

    def curve(p, d, fall, n, drift=0):
        # Wind gives a common bend; gravity wins as each branchlet lengthens.
        pts = [p]
        for k in range(n):
            t = (k+.5)/n
            pts.append((pts[-1][0]+((1-t)*d[0] + t*drift)/n + u(-1.6,1.6),
                        pts[-1][1]+((1-t)*d[1] + t*fall)/n + u(-1.5,1.5)))
        return pts

    def stem(pts, size):
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            t = i/(len(pts)-1)
            ink(p,q,size*(1-t)**.74+1.6,(78+19*t,60+24*t,43+6*t),u(.85,1.18))

    # Spindle is narrower at the tip, with alternate leaders and a few broken spurs.
    lean = u(-112,112)+[0,-271,318,202,-183,-56,138,-228][seed]
    tip = u(1280,1480)+[0,165,160,-252,-318,147,-35,12][seed]
    main = curve((512,18), (lean,tip*1.1), tip*.9, 42, -lean*.15)
    stem(main, u(10,17))
    bundles = []
    for i in range(1,41):
        gap = (.19,.24,.21,.16,.24,.24,.235,.22)[seed]
        if seed==5 and i<15: gap = .68
        if seed==4 and i>28: gap = .55
        if seed==6 and 13<i<24: gap = .88
        if rng.random() < gap: continue
        s = (-1)**i
        k = u(.48,1.12)*(1-.44*(i/41)**3)
        x,y = main[i]
        size = k*u(280,475)
        if seed in (1,2,7):
            size *= 1.21 if s*lean>0 else .58
        if seed in (3,4): size *= 1.23
        if seed==5: size *= 1.19
        dy = min((1810-y)*.51,k*u(175,480))
        pts = curve((x,y), (s*size, u(-80,154)), 2*dy, 11, s*u(-60,115))
        stem(pts, k*5.7)
        for j in sorted(rng.sample(range(3,12),rng.randint(3,6))):
            a = s*(1 if j%2 else -.55)
            q = pts[j]
            slant = u(.32,1.)*a
            if rng.random() < .44 and j<10:
                spur = curve(q,(slant*202,u(-55,110)), min(1910-q[1],u(122,325)), 5, s*16)
                stem(spur, 2.)
                bundles.append((spur[2],slant*.54,k))
                q = spur[-1]
            bundles.append((q,slant,k))
    for j in range(28,43):
        bundles.append((main[j],u(-1,1),1.))

    # Groups emerge in the same direction from a node. Random, uncorrelated
    # trajectories here weave an opaque centre as soon as the atlas mips.
    # Keep narrow lanes of air between the drooping, nearly parallel groups.
    drift = u(-145,145)+lean*.41
    rng.shuffle(bundles)
    for (x,y),slant,k in bundles:
        age = rng.random()
        base = u(.69,1.17) + .11*y/2000
        if rng.random() < .15: continue
        # A thin spreading tip on a newly formed tuft; longer, interleaved
        # filaments and occasionally a few dry ones on the older node.
        side = slant*u(198,476)+u(-81,81)
        drop = u(177,552)*(.73+.34*k)
        tip = drift+u(-87,87)
        phi = u(-.21,.86)
        strands = rng.randint(2,5)
        gap = u(10,36)
        for index in range(strands):
            spread = (index-.5*(strands-1))*gap
            col = (62+hue, 76+age*22, 52+age*13) if rng.random()>.054 else (123,91,54)
            tone = base*u(.73,1.31)
            w = u(1.40,2.24)*[1.,1.,1.,.96,.97,1.08,1.14,.97][seed]
            growth = u(.66,1.15)
            dx = side*(.64+.36*growth)+spread+u(-14,14)
            h = min((2010-y)*.93,drop*growth)
            vert = (phi+u(-.12,.12))*h
            path = curve((x,y),(dx,vert),2*h-vert,max(6,round(h/28)),tip+spread*.41)
            for i, (p,q) in enumerate(zip(path,path[1:])):
                t = i/(len(path)-1)
                if not 25 < q[1] < 2022: break
                width = w*(1-.75*t**3)
                ink(p,q,width,col,tone*(.89+.31*t))
                if i and i%2 == 0:
                    ink(p,(p[0]+(q[0]-p[0])*.13,p[1]+(q[1]-p[1])*.13),width+.77,col,tone*1.46)
    a = cv2.resize(canvas,(1024,2048),interpolation=cv2.INTER_AREA)
    alpha = a[:,:,3]
    # Undo premultiplication before padding with nearest strand colour for masked mips.
    rgb = a[:,:,:3].astype(np.float32)*255/np.maximum(1,alpha[:,:,None])
    keep = alpha>=98
    labels = cv2.distanceTransformWithLabels((~keep).astype(np.uint8), cv2.DIST_L2, 5,
                                              labelType=cv2.DIST_LABEL_PIXEL)[1]
    a[:,:,:3] = rgb[keep].clip(9,229).astype(np.uint8)[labels-1]
    return a


def sprays(out):
    atlas = np.vstack([np.hstack([spray(4*y+x) for x in range(4)]) for y in range(2)])
    Image.fromarray(atlas).save(out/'T_FilaoSprays.png', compress_level=2)