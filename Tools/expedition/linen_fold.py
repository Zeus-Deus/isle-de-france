"""A doubled cloth, from the crown of the stick to each of two unequal hems."""
import numpy as np
from assets import mesh
from hardware import Kit
from linen_iron import ORIGIN, rod

# Atlas rectangles, in pixels, from the top of the bend down to the selvedge.
CHARTS = ((32,32,1060,1380), (1136,32,2016,1380),
          (32,1460,582,2016), (658,1460,1208,2016))
INDIGO = (50,68,99)
ROSE = (173,111,111)
FLAX = (152,127,99)
SWATCH = ((1410,1620), (1630,1620), (1850,1620))
FIELD = ('ffffff',.0,.0,.0)


def join(t):
    return .499+.0034*np.sin(11*t)+.0017*np.sin(34*t+.2)+.00085*np.sin(93*t)


def darn(u,t):
    # Signed edge distance. A scrap cut across the old grain, turned under.
    a = u-.288+.055*(t-.62)+.0015*np.sin(t*94.)
    b = t-.62-.042*(u-.288)+.0018*np.sin(u*83.)
    return np.maximum(abs(a)-.079,abs(b)-.048)


def stitches():
    """Holes from the old basting survive under the new, rising row."""
    for i in range(16):
        u = .063+.0071*i
        t = .934+.0013*np.sin(i*1.1)
        yield (-1 if 5 <= i <= 12 else 0), (u,t), (u+.0056,t-.0055)
        if i in (0,1,2,4,14,15):
            yield 0,(u,t-.0056),(u+.0057,t)
        if 6 <= i <= 13:
            # On either end the new thread goes back through the old holes.
            h = t-.001 if i in (6,13) else t-.0033-.0029*np.sin((i-6)*.46)
            yield 1,(u-.001,h-.0064),(u+.0059,h+.001)
            if i in (6,7,10,12,13):
                yield 1,(u,h+.001),(u+.0056,h-.0062)


def shape(u, t, angle, side, towel, outer):
    """Thickness follows the bend, not world Y. The short and long leaves
    open out from a common straight bearing, not two intersecting curtains.
    """
    sin, cos, exp = np.sin, np.cos, np.exp
    height, r = (-2.645,.014) if towel else (-1.52,.016)
    front = side > 0
    # Keep the seam on a mesh column through the puckers. Leave the borders fixed.
    if not towel:
        u = u + (join(t)-join(0))*exp(-((u-.5)/.14)**2)
    loose = (1.-exp(-t*7))*(.54+.46*t)
    selvedge = exp(-((1-t)/.028)**2)+exp(-(np.minimum(u,1-u)/.019)**2)
    thick = .00135+.00097*selvedge
    if towel:
        x = .197+.305*u + t*(.018*side+.009*sin(7*u+6*t))
        drop = (.337 if front else .393)+.022*sin(4*u-.5)+.028*side*(u-.5)
        drop += .009*sin(19*u+t*4)+.003*cos(56*u-3*t)
        billow = .019+.014*sin(13*u+2*t+side)+.006*cos(29*u-5*t)
        billow += .012*t*cos(7*u+side) + .008*exp(-((t-.97)/.03)**2)
        thick += .0004
    else:
        # Tension is greatest over the pole. Farther down the bias drifts,
        # one corner turns back and two pleats run out before the lower fold.
        edge = exp(-((1.-u)/.083)**2)
        x = .161 + .710*u + t*(.006*side+.008*sin(6*u+4*t+side))
        # A selvedge pulled in by its old fold and an outward curl on the
        # reverse. Lose the ruler-straight edge without tugging the mark.
        corner = np.clip(1.-u/.064,0,1)**2
        if front:
            x += corner*t*(.011+.008*sin(12*t+side))
        x -= .016*edge*t**4 + edge*t*(.011+.008*cos(11*t))
        drop = (.843 if front else .932) + .047*sin(np.pi*u)+.033*side*(u-.5)
        drop += .012*sin(13*u+.8*side)+.007*cos(32*u-3*t+side)
        drop += .002*sin(94*u+side)-.049*edge*t**4
        q = u+.021*sin(6*t+u*5)+.015*t*side
        pleats = .019*sin(21*q+side)+.010*cos(38*q-2*t)+.004*sin(73*u+3*t)
        pleats += .016*sin(11*u-2*t+side)+.006*sin(14*t+6*u)*sin(9*u+2*t)
        # A long trough rolls down from a pinch at the pole; finer stress
        # creases fork away from it and die out before the turned hem.
        track = u-.61+.21*t-.069*t*t
        fan = (.010*exp(-((track-.049)/.037)**2)-.009*exp(-(track/.045)**2))
        fan += .006*sin(105*track)*exp(-((track+.07)/.14)**2)*(1-t)**2
        pleats *= 1.-.56*exp(-((u-.39)/.153)**2)
        billow = .033 + pleats + edge*.021*t**3 + fan
        if front:
            # A flat thumb's breadth above the first corner where the owner
            # took out the stitches. The patch draws up the cloth farther in.
            flat = np.clip((.265-u)/.105,0,1)*np.clip((t-.61)/.25,0,1)
            billow += flat*(.026+.047*u+.005*sin(9*t)-billow)
            m = darn(u,t)
            billow += .0035*sin(m*162)*exp(-abs(m)*48)
            thick += .0013*np.clip(.5-m*97,0.,1.)
        thick += .00167*exp(-((u-join(t))/.009)**2)
        billow += .006*exp(-((t-.973)/.024)**2) + .002*sin(52*t+25*u)
    radius = r+.00018*sin(angle)**2 + (thick if outer else 0.)
    y = side*(radius*sin(angle)+loose*billow)
    z = height+radius*cos(angle)-drop*t
    return np.stack((x,y,z),axis=-1),u


def leaf(k,side,towel):
    nx,ny = (30,17) if towel else (84,38)
    # Six angular intervals match one quarter of a 24-sided drying stick.
    arc = np.linspace(0,np.pi/2,7)
    drops = np.r_[np.linspace(0,.94,ny-2),.973,.991,1.]
    u,t = np.meshgrid(np.linspace(0,1,nx+1),np.r_[np.zeros(6),drops],indexing='ij')
    ang = np.broadcast_to(np.r_[arc,np.full(ny,np.pi/2)],u.shape)
    rectangle = CHARTS[2*int(towel)+int(side<0)]
    left,top,right,bottom = rectangle
    bend = 36 if towel else 39
    row = top+ang*(2/np.pi)*bend + (bottom-top-bend)*t
    tri = mesh.grid(*t.shape)
    skins = []
    for outer in (True,False):
        p,s = shape(u,t,ang,side,towel,outer)
        skins.append(p)
        uv = np.stack((left+(right-left)*s,row),-1)/2048
        k.add(p,tri if outer==(side>0) else tri[:,::-1],FIELD,uv)
    # Duplicate the rim vertices to split both the hem normal and the UVs.
    # Traverse the free boundary in surface order; leave the top welded.
    def edge(p):
        return np.concatenate((p[-1,:-1],p[::-1,-1],p[0,-2::-1]))
    rim = np.stack([edge(p) for p in skins],1)
    chart = np.stack(np.meshgrid(np.linspace(.67,.96,len(rim)),[.939,.945],indexing='ij'),-1)
    # The side seam turns a hard corner where it meets the rolled bottom.
    for band in (slice(0,ny+7),slice(ny+6,ny+nx+7),slice(ny+nx+6,None)):
        cut = mesh.grid(len(rim[band]),2)
        k.add(rim[band].copy(),cut if side<0 else cut[:,::-1],FIELD,chart[band])
    if not towel and side>0:
        return skins[0][:,6:], s[:,6:], drops


def anchor(face,uv):
    """Barycentric attachment on the very triangles which will be exported."""
    p,s,t = face
    u,v = uv
    j = np.searchsorted(t,v)-1
    i = np.searchsorted(s[:,j],u)-1
    for a,b,c in (((i,j),(i+1,j),(i+1,j+1)),((i,j),(i+1,j+1),(i,j+1))):
        abc = [a,b,c]
        mat = np.array([[s[r],t[r[1]],1.] for r in abc])
        weights = np.linalg.solve(mat.T,[u,v,1.])
        if min(weights)>=-1.e-7:
            return weights @ np.array([p[r] for r in abc])
    raise ValueError(uv)


def sewing(k,face):
    def yarn(path,r,colour,steps):
        rod(k,path,r,FIELD,6,steps)
        for _,_,uv,*_ in k.parts[-3:]:
            uv[:] = (np.array(SWATCH[colour]) + uv*36.)/2048
    for ink,a,b in stitches():
        if ink<0:
            continue
        start,end = anchor(face,a),anchor(face,b)
        height = .001 if ink==1 else .00076
        yarn([start-[0,.00046,0],(start+end)/2+[0,height,0],end-[0,.00046,0]],
             .00079 if ink==1 else .00071,ink,3)
    # Where the first cross came out, a frayed blue leg remains caught.
    blue = [(.097,.927,-.00039),(.098,.933,.0012),(.095,.94,.0017),
            (.096,.948,.0021)]
    yarn([anchor(face,(u,t))+[0,h,0] for u,t,h in blue],.00049,0,4)
    # The last three long zigzags come away into a small hanging loop.
    tail = [(.223,.667,0.),(.228,.662,.0011),(.233,.669,.0002),
            (.238,.664,.0013),(.243,.668,.0002),(.249,.672,.005),
            (.252,.681,.009),(.249,.691,.011),(.241,.698,.010),
            (.238,.695,.008),(.239,.691,.007),(.243,.69,.006)]
    yarn([anchor(face,(u,t))+[0,h,0] for u,t,h in tail],.00069,2,5)


def build(lib):
    cloth = Kit()
    face = leaf(cloth,1,False)
    leaf(cloth,-1,False)
    leaf(cloth,1,True)
    leaf(cloth,-1,True)
    sewing(cloth,face)
    for p,*_ in cloth.parts:
        p += ORIGIN
    cloth.write(lib,'SM_FreightLinen','M_WardLinen')
