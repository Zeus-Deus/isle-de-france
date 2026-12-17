"""Bark skin, root fans, storm scars and scaffold architecture in metres."""
from random import Random
from math import cos, sin, tau
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import CubicHermiteSpline

Z = np.array([0.,0.,1.])
WEST = np.array([0.,-1.,0.])


def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-14)


def polar(a):
    return np.array([cos(a),sin(a),0.])


def sample(knots, segments):
    x = np.array(knots,float)
    t = np.r_[0.,np.linalg.norm(np.diff(x[:,:3],axis=0),axis=-1).cumsum()]
    spline = CubicHermiteSpline(t,x,np.gradient(x,t,axis=0))
    return spline(np.linspace(0,t[-1],segments+1))


def at(line, t):
    f = t*(len(line)-1)
    i = min(len(line)-2,int(f))
    return line[i]+(line[i+1]-line[i])*(f-i)


class Mesh:
    def __init__(self):
        self.parts = []
        self.count = 0

    def add(self, p, uv, c, t, n=None, seam=0):
        p = p.reshape(-1,3)
        t = np.reshape(t,(-1,3))
        if n is None:
            a,b,d = p[t].transpose(1,0,2)
            normals = unit(np.cross(b-a,d-a))
            n = np.zeros_like(p)
            for i in range(3):
                np.add.at(n,t[:,i],normals)
            if seam:
                n[::seam] += n[seam-1::seam]
                n[seam-1::seam] = n[::seam]
        self.parts.append((p,unit(n.reshape(-1,3)),uv.reshape(-1,2),c.reshape(-1,4),t+self.count))
        self.count += len(p)

    def save(self, out, stem):
        p,n,uv,c,t = [np.vstack(x).astype('i4' if i==4 else 'f4') for i,x in enumerate(zip(*self.parts))]
        # A pinched root saddle or the fold of a two-sided spray can exceed 90°.
        # Split those shading wedges; retain the topological winding, not a local flip.
        a,b,d = p[t].transpose(1,0,2)
        face = unit(np.cross(b-a,d-a))
        sharp = (face*n[t].mean(axis=1)).sum(axis=1) < .02
        if np.any(sharp):
            corners = t[sharp].ravel()
            t[sharp] = np.arange(len(corners)).reshape(-1,3)+len(p)
            p,uv,c = [np.vstack((x,x[corners])) for x in (p,uv,c)]
            n = np.vstack((n,np.repeat(face[sharp],3,axis=0)))
        print(stem,len(t),'triangles',p.min(0).round(2),p.max(0).round(2))
        np.savez(out/f'SM_Filao{stem}.npz',p=p,n=n,uv=uv,c=c.clip(0,1),t=t)


def faces(rows,cols):
    i = np.arange((rows-1)*cols).reshape(-1,cols)[:,:-1].ravel()
    return np.stack((i,i+1,i+cols,i+cols,i+1,i+cols+1),axis=1).reshape(-1,3)


def frames(x):
    # Parallel transport: keep grain stable around a crooked bole, even through a knee.
    v = unit(np.gradient(x,axis=0))
    right = np.eye(3)[np.argmin(abs(v[0]))]
    rr = []
    for t in v:
        right = right - t*(t@right)
        right = right / np.linalg.norm(right)
        rr.append(right)
    return np.array(rr), np.cross(v,rr), v


class Tree:
    def __init__(self, seed, far=False):
        self.rng = Random(seed)
        self.far = far
        self.native = False
        self.bark = Mesh()
        self.strokes = []
        self.leaf = Mesh()
        self.height = np.asarray(Image.open(Path(__file__).with_name('bark_brown_02_diff_2k.jpg'))
                                 .convert('L').resize((256,256)),float)

    def limb(self, line, sides, kind='limb'):
        # Refine the ragged tips without consuming extra draws from the
        # random stream that determines the rest of the tree and its crown.
        control_count = sides
        splintered = self.native and kind == 'snag' and not self.far
        if splintered:
            sides *= 3
        if self.native and kind == 'root' and not self.far:
            # A tip at -11.5 cm can still lie well above a downhill dune.
            # Roll only the distal wood down into the berm. Keep the exposed
            # knees, buttress shoulders and the collar at the trunk intact.
            line = line.copy()
            turn = np.clip((np.linspace(0.,1.,len(line))-.73)/.27,0.,1.)
            line[:,2] -= .342*turn**2*(1.68-.68*turn)
        if kind != 'limb':
            self.strokes.append((len(self.bark.parts),line,sides,kind))
        u = self.rng.uniform
        x = line[:,:3]
        r = line[:,3:4]
        right,front,axis = frames(x)
        length = np.r_[0,np.linalg.norm(np.diff(x,axis=0),axis=1).cumsum()][:,None]
        a = np.linspace(0,tau,sides+1)[None,:]
        base_phase = u(0,tau)
        phase = a + base_phase + .115*length + .067*np.sin(length*2.7)
        thick = kind in ('bole','fork','root','snag')
        # First harmonics make the cross section organic; high frequencies cut weathered flutes.
        relief = .053*np.sin(phase*3+length*.27)+.052*np.cos(phase*2-1.6)
        if thick:
            relief += .044*np.cos(phase*7+length)+.032*np.sin(phase*11+np.sin(length*2))
        if kind == 'bole':
            relief += (.195*np.cos(phase*6+.15)+.061*np.sin(phase*9))*np.exp(-length*1.7)
        if kind == 'root':
            relief += .12*np.cos(a*2+1.1)
        radial = np.cos(a)[:,:,None]*right[:,None]+np.sin(a)[:,:,None]*front[:,None]
        # Separate islands, integer repeats around hero trunk. Relative grain narrows on thin wood.
        scale = max(np.clip(r[0,0]*3.85,.22,1.04),np.diff(length[:,0]).max())
        around = max(1,round(tau*r[0,0]/scale)) if thick else min(1,tau*r[0,0]/scale)
        U = u(0,1)+around*a/tau+.03*np.sin(1.7*length+base_phase)
        V = u(0,1)-length/scale+.018*np.cos(3*a+length)
        uv = np.stack((U,V),axis=2)
        if sides>=20:
            grey = self.height[(V*256).astype(int)%256,(U*256).astype(int)%256]
            relief += ((grey-87)/140).clip(-.48,.35)*.095
        p = x[:,None]+radial*(r*(1+relief))[:,:,None]
        # Variation, baked occlusion, wood maturation, and flex.
        c = np.ones((*p.shape[:2],4))
        z = p[:,:,2]
        c[:,:,0] = u(.33,.71)+.13*np.cos(length*2.8+phase*2)+relief*.6
        c[:,:,1] = (.88+relief*.58)*(.7+.30*np.clip(z*3,0,1))
        c[:,:,1] *= (1-.28*np.exp(-length/max(.022,r[0,0])))
        c[:,:,2] = .45+.20*np.sin(phase*3-length*1.75)+u(-.22,.19)
        c[:,:,3] = np.clip((z-2)/18,0,.61)*np.clip(1.-3*r,0,1)
        self.bark.add(p,uv,c,faces(len(x),sides+1),seam=sides+1)

        if kind == 'snag':
            # Broken, hollowed stub: ragged cambium edge, bevel and recessed dark heart.
            wobble = np.array([u(-.165,.2) for _ in range(control_count)])
            if splintered:
                phi = a[0,:-1]+base_phase
                wobble = np.interp(np.arange(sides)/3.,np.arange(control_count),wobble,period=control_count)
                wobble += .18*np.sin(phi*2.0+.92)+.079*np.sin(phi*11.0+1.6)+.041*np.sin(23.*phi)
            broken = length[-1,0] > 2.98*r[-1,0] and not self.far
            if broken:
                # Tear into wedges at the long breaks, retaining a narrower weathered lip.
                az = int(np.argmax(wobble))
                wobble += .18*(1+np.cos(a[0,:-1]+base_phase))
                if splintered:
                    # Several stepped tear fronts. Narrow crests and checks
                    # run down the grain rather than around a round lip.
                    for j,peak in ((-7,.54),(0,1.14),(4,.43),(18,.86),(27,.78),(42,.31)):
                        wobble[(az+j+np.arange(-2,3))%sides] += peak*np.array([.13,.37,1.,.51,.19])
                else:
                    wobble[(az+np.array([-2,0,1,6,9,10]))%sides] += [.37,1.14,.36,.25,.68,.31]
            wobble = np.r_[wobble,wobble[0]]
            edge = p[-1]-x[-1]
            closed = not broken and base_phase>3.1
            throat = .34 if closed else .69
            rings = [(1.,0.,0.,.86),(1.05,.14,.21,.97),(.97,.22,.93,.97),
                     (.83,.265,1.,.91),(throat,.14,.51,.57),(throat*.77,-.34,.3,.28),
                     (throat*.38,-.72,.05,.13)]
            points,colours,coords = [],[],[]
            for j,(radius,dz,weight,shade) in enumerate(rings):
                shape=radius
                if splintered and j>0:
                    # The tear extends into the recess: missing wedges cut
                    # away the weathered ring and distort its interior.
                    theta=a[0]+base_phase
                    split=np.maximum(0.,np.cos(theta*5.+.41*np.sin(3.*theta)))**12
                    shape=(radius*(1.+min(.25,j*.044)*np.sin(3.*theta)-split*min(.32,.058*j)))[:,None]
                    if j>=4:
                        weight=max(.24,weight)
                        dz-=.041
                ring = x[-1]+edge*shape+axis[-1]*r[-1]*(dz+wobble*weight)[:,None]
                ring += front[-1]*r[-1]*(1-radius)*.16*np.cos(base_phase)
                colour = c[-1].copy()
                colour[:,0] = (.72 if j in (2,3) else .36)+.18*np.sin(4*a[0]+base_phase)
                colour[:,1] = shade
                colour[:,2] = .95 if j>1 else .66
                if splintered and j>0:
                    exposed=np.clip(.5+.44*wobble-.39*split,0.,1.)
                    colour[:,0]=np.clip(colour[:,0]*.78+.41*exposed-.25*split,0.,1.)
                    colour[:,1]*=.83+.19*exposed-.37*split
                    if j>1:colour[:,2]=.943+.057*exposed
                colours.append(colour)
                points.append(ring)
                coords.append(uv[-1]-np.array([.0,j*.06]))
            self.bark.add(np.array(points),np.array(coords),np.array(colours),faces(len(points),sides+1),seam=sides+1)
            self.cap(points[-1],colours[-1],axis[-1])
        elif sides>=6 and (kind != 'root' or (self.native and sides<10)):
            self.cap(p[-1],c[-1],axis[-1])
            if kind=='root':
                # The proximal ring of a small lateral is usually hidden
                # in a larger root. Close it in reverse winding as well:
                # erosion may expose the underside of that junction.
                self.cap(p[0,::-1],c[0,::-1],-axis[0])
        return line

    def cap(self, rim, c, normal):
        sides = len(rim)-1
        a = np.arange(sides)*tau/sides
        p = np.vstack((rim[:-1],rim[:-1].mean(axis=0)))
        uv = np.vstack((np.stack((np.cos(a),np.sin(a)),axis=1)*.08,[0,0]))+.5
        t = np.stack((np.arange(sides),(np.arange(sides)+1)%sides,np.full(sides,sides)),axis=1)
        self.bark.add(p,uv,c,t,np.tile(normal,(len(p),1)))

    def roots(self, bole):
        u = self.rng.uniform
        count = 7 if self.far else 11
        r = bole[1,3]
        phase = u(0,tau)
        for i in range(count):
            a = i*tau/count+phase+u(-.15,.15)
            f,g = polar(a),polar(a+tau/4)
            extent = u(1.22,2.77) if i%3 else u(2.26,3.10)
            w = r*u(.27,.53)
            knee = u(.045,.31) if i%3==0 else u(0,.115)
            bend = u(-.33,.33)
            start = at(bole,u(.060,.089))
            line = [(*start[:3],w*1.18)]
            for x,y,z,q in [(.29,.0,.39,1.10),(.45,bend*.32,.23,.96),(.64,bend,.08,.72),
                            (.86,bend*.96,.07+knee,.64),(1.02,bend*.8,.06+knee*.72,.57),
                            (1.20,bend-.08,.055,.48),(1.54,bend*1.3,-.015,.35),(1.92,bend+.05,-.195,.19)]:
                line.append((*(f*(x*(1+max(0,x-.4)*.68*(extent/1.92-1)))+g*y+Z*z),q*w))
            path = self.limb(sample(line,9 if self.far else 22),6 if self.far else 12,'root')
            if self.far: continue
            for j in range(self.rng.randint(2,5)):
                base = at(path,u(.45,.81))
                if np.linalg.norm(base[:2]) < .66:
                    base = at(path,.63)
                d = polar(a+u(.29,1.26)*(-1)**j)
                l = u(.34,1.36)
                q = base[3]*u(.38,.79)
                offset = base[:3]-Z*base[2]
                ramp = [(*base[:3],q),(*(offset+d*l*.33+Z*u(.014,.134)),q*.8),
                        (*(offset+d*l*.73+f*u(-.1,.22)+Z*u(-.04,.065)),q*.48),
                        (*(offset+d*l-Z*.115),q*.18)]
                self.limb(sample(ramp,8),7,'root')

    def scars(self, bole):
        u = self.rng.uniform
        for i,h in enumerate([.118,.155,.238,.314,.392,.46,.54,.67]):
            if self.far and i%2: continue
            origin = at(bole,h)
            f = polar(i*2.38+u(-.51,.51))
            r = origin[3]*u(.22,.48)
            distance = origin[3]+r*(u(.16,.42) if i%3 else u(1.9,3.5))
            tangent = f+Z*u(.06,.68)
            base = origin[:3]
            ridge = polar(i*2.38+1.3)*r*(.46 if i%3==0 else .19)
            path = [(*(base+tangent*origin[3]*.51-Z*r*.4),r*1.79),
                    (*(base+tangent*distance*.78+ridge),r*1.34),
                    (*(base+tangent*distance+Z*r*.24+ridge*.49),r*.9)]
            self.limb(sample(path,3 if self.far else 6),6 if self.far else 21,'snag')

    def scaffold(self, design):
        knots, forks = design
        # Dense rings and cross-section resolution are reserved for the eye-level bole.
        low = sample(knots[:8],10 if self.far else 68)
        high = sample(knots[7:],12 if self.far else 33)
        self.limb(np.vstack((low[:-1],high)),12 if self.far else 56,'bole')
        bole = sample(knots,100)
        self.roots(bole)
        self.scars(bole)
        axes = [bole]
        for i,(start,controls) in enumerate(forks):
            base = at(bole,start)
            path = [(*base[:3],controls[0][3]*1.3),*controls]
            axis = self.limb(sample(path,9 if self.far else 24), 6 if self.far else (19 if i<2 else 12),'fork')
            axes.append(axis)
        return axes


# Controls (x, y, z, radius); fork positions are arc fractions along the bole.
A = ([(-.02,.04,-.29,.57),(.0,0,.16,.454),(.07,-.126,.57,.379),(.154,-.307,1.08,.334),
      (.126,-.61,1.55,.336),(.018,-.93,2.20,.322),(-.07,-1.34,2.95,.323),(-.32,-1.64,3.62,.259),
      (-.40,-1.78,4.52,.243),(-.29,-2.16,5.37,.198),(-.34,-2.7,6.21,.154),(-.22,-2.92,7.24,.131),
      (-.44,-3.22,8.35,.107),(-.81,-3.76,9.23,.072),(-.75,-4.06,10.36,.044),(-.98,-4.38,11.31,.012)],
     [(.28,[(.45,-1.97,3.53,.192),(.96,-2.94,3.9,.155),(1.14,-3.69,4.09,.129),
            (1.25,-4.71,4.22,.099),(1.59,-5.62,4.65,.069),(1.5,-6.47,5.04,.041),(1.22,-7.16,5.37,.009)]),
      (.367,[(-1.07,-1.83,4.79,.168),(-1.69,-1.86,5.38,.149),(-2.01,-2.16,6.53,.11),
             (-2.67,-2.42,7.44,.084),(-3.48,-2.37,8.02,.048),(-3.99,-2.86,8.96,.012)]),
      (.465,[(.48,-2.41,5.77,.139),(1.02,-2.43,6.70,.117),(1.97,-2.41,7.49,.085),
             (2.18,-2.78,8.13,.061),(2.44,-2.98,9.48,.032),(2.7,-3.52,10.10,.011)]),
      (.54,[(-.86,-3.51,6.64,.106),(-1.17,-4.37,7.02,.086),(-1.29,-5.2,7.79,.056),
            (-1.78,-5.55,8.76,.032),(-2.0,-6.3,9.07,.009)]),
      (.428,[(-.52,-1.26,5.47,.112),(-.81,-.65,5.83,.087),(-.77,.12,6.46,.050),(-.61,.64,7.33,.012)])])


def wood(out):
    tree = Tree(2937)
    tree.scaffold(A)
    tree.bark.save(out, 'ABark')

# B: a surviving tall leader with a narrow, lofty canopy and an old north-side split.
B = ([(.0,.0,-.31,.52),(-.035,-.01,.22,.441),(-.08,-.13,.77,.369),(-.065,-.20,1.43,.335),
      (.025,-.29,1.94,.317),(.163,-.46,2.52,.304),(.248,-.58,3.55,.283),(.29,-.92,4.59,.281),
      (.23,-1.23,5.51,.238),(.41,-1.29,6.52,.207),(.29,-1.64,7.44,.187),(.18,-2.14,8.48,.154),
      (.38,-2.38,9.33,.139),(.51,-2.62,10.48,.123),(.81,-2.93,11.31,.106),(.72,-3.04,12.12,.081),
      (.88,-3.28,13.07,.062),(.91,-3.55,14.18,.042),(1.17,-3.93,15.08,.009)],
     [(.302,[(-.36,-1.18,5.15,.188),(-.89,-1.43,5.94,.152),(-1.26,-1.71,7.07,.127),
             (-1.88,-1.82,7.91,.094),(-2.21,-1.88,9.06,.072),(-2.49,-2.2,10.63,.045),(-2.62,-2.86,11.45,.009)]),
      (.421,[(.88,-1.52,6.94,.146),(1.54,-1.69,7.5,.105),(2.14,-1.76,8.61,.081),
             (2.79,-2.06,9.73,.060),(3.31,-2.62,10.69,.035),(3.38,-2.97,11.33,.009)]),
      (.562,[(.24,-3.05,9.08,.124),(.12,-3.73,9.6,.09),(.22,-4.47,10.58,.054),
             (.38,-5.15,11.22,.034),(.06,-5.59,12.51,.01)]),
      (.669,[(.17,-2.14,10.92,.088),(-.46,-1.77,11.72,.071),(-1.27,-1.55,12.51,.04),(-1.83,-1.68,13.84,.01)])])

# C: storm-pruned low crown, sweeping hard seaward before the elbow.
C = ([(0,.02,-.26,.48),(-.02,0,.24,.397),(-.18,-.21,.65,.346),(-.36,-.52,1.04,.302),
      (-.46,-.89,1.55,.287),(-.49,-1.24,2.03,.267),(-.68,-1.84,2.69,.268),(-.95,-2.38,3.33,.19),
      (-1.06,-2.9,3.99,.171),(-1.49,-3.25,4.76,.132),(-1.72,-3.71,5.79,.124),(-1.88,-3.78,6.5,.096),
      (-2.32,-3.96,7.35,.067),(-2.75,-4.37,8.1,.037),(-2.86,-4.61,8.96,.008)],
     [(.312,[(-.08,-2.32,3.26,.158),(.65,-2.82,3.97,.145),(1.32,-2.98,4.57,.108),
             (1.84,-3.02,5.33,.089),(2.12,-3.34,6.47,.051),(2.57,-3.59,7.54,.01)]),
      (.43,[(-1.12,-3.82,4.1,.128),(-.87,-4.62,4.52,.102),(-.69,-5.59,5.02,.083),
            (-.52,-6.14,5.60,.045),(.10,-6.74,5.94,.01)]),
      (.515,[(-2.14,-3.02,5.19,.095),(-2.68,-2.42,5.61,.071),(-3.33,-2.06,6.33,.053),(-3.74,-2.04,7.28,.01)]),
      (.609,[(-1.16,-3.41,6.03,.093),(-.69,-3.08,6.96,.063),(-.22,-2.7,7.85,.042),(.14,-2.9,8.94,.009)])])

# D: sinuous survivor; stripped inland face, with a large co-dominant stem on +X.
D = ([(0,0,-.32,.527),(.015,-.09,.17,.431),(.17,-.28,.61,.364),(.29,-.38,1.1,.324),
      (.43,-.44,1.81,.303),(.45,-.66,2.58,.308),(.64,-1.04,3.46,.279),(.75,-1.56,4.47,.248),
      (.82,-2.09,5.01,.206),(.71,-2.49,5.99,.169),(.23,-2.69,7.26,.137),(.04,-3.31,8.42,.121),
      (-.22,-3.54,9.65,.103),(-.16,-3.86,10.78,.082),(-.33,-4.37,11.75,.065),(-.51,-4.67,12.65,.04),(-.83,-4.97,13.32,.01)],
     [(.261,[(1.36,-1.16,4.03,.183),(1.99,-1.28,4.72,.144),(2.63,-1.67,5.95,.115),
             (3.06,-2.16,6.87,.096),(3.41,-2.68,7.66,.08),(3.47,-3.4,8.68,.041),(3.18,-3.82,9.81,.009)]),
      (.39,[(.024,-2.52,6.02,.134),(-.88,-2.53,6.52,.107),(-1.57,-2.86,7.55,.078),
            (-2.29,-3.25,8.11,.052),(-2.63,-3.54,9.36,.018),(-2.86,-3.75,9.89,.01)]),
      (.495,[(.19,-3.57,7.68,.113),(-.08,-4.38,8.14,.085),(.08,-5.16,8.46,.061),
             (.29,-5.91,9.3,.039),(.55,-6.39,10.43,.009)]),
      (.637,[(.51,-3.61,9.64,.089),(1.08,-3.83,10.48,.077),(1.44,-4.06,11.52,.051),(1.46,-4.44,12.33,.009)])])