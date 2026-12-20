"""The outer invert, double wet chamber and two interchangeable moving parts.

Metres. The bottom of a slide and the spindle of a crank are their local origins.
"""
import numpy as np
from numpy import sin, cos, exp, pi

from assets import Assets, mesh


# Linear stone body colours; the last coordinate selects the surface response.
BASALT = (.066, .068, .061, .1)
GRAIN = (.112, .098, .079, .3)
DRESS = (.164, .145, .112, .3)
FOOT = (.108, .107, .087, .3)
THROAT = (.057, .055, .045, .3)
OXIDE = (.225, .079, .043, .5)
CLAY = (.31, .105, .048, .5)
BISQUE = (.46, .344, .209, .7)
SLIP = (.505, .411, .274, .7)
SAND = (.314, .254, .162, .9)


def _skin(counts):
    """Six mutually stitched grids; no interior lattice retained."""
    ids = np.arange(np.prod(counts)).reshape(counts)
    faces = []
    for i in range(3):
        plane = ids.transpose(i, (i + 1) % 3, (i + 2) % 3)
        q = mesh.grid(*plane.shape[1:])
        faces.extend([plane[0].ravel()[q[:, ::-1]], plane[-1].ravel()[q]])
    ids, inv = np.unique(np.vstack(faces).ravel(), return_inverse=True)
    return np.array(np.unravel_index(ids, counts)).T, inv.reshape(-1, 3)


class _Quarry:
    def __init__(self, seed):
        self.gen = np.random.default_rng(seed)
        self.u = self.gen.uniform
        self.parts = []

    def lay(self, points, faces, body, light=1., tint=None, smooth=.78):
        p = np.asarray(points, np.float32)
        c = np.tile(np.array(body, np.float32), (len(p), 1))
        c[:, :3] *= np.asarray(light).reshape(-1, 1)
        if tint is not None:
            c[:, :3] *= tint
        self.parts.append((p, faces, c, smooth))

    def finish(self, lib, name):
        p, t, c, soft = zip(*self.parts)
        offset = np.cumsum([0] + [len(q) for q in p])
        count = np.diff(offset)
        soft = np.repeat(soft, count).astype(np.float32)
        centres = np.stack([(q.max(0)+q.min(0))*.5 for q in p])
        t = np.vstack([v + i for v, i in zip(t, offset)])
        p, c = np.vstack(p), np.vstack(c)
        if name in ('SM_Invert', 'SM_Threshold'):
            _patina(p, c)
        a, b, d = p[t].transpose(1, 0, 2)
        fn = mesh.unit(np.cross(b - a, d - a))
        # Angle-weighted normals keep a broad face flat even beside a tiny bevel.
        influence = np.linalg.norm(np.cross(b - a, d - a),axis=1)**.32
        acc = np.zeros_like(p)
        for i in range(3):
            v = p[t[:, i]]
            e = mesh.unit(p[t[:, i - 1]] - v)
            f = mesh.unit(p[t[:, (i + 1) % 3]] - v)
            w = np.arccos(np.clip(np.sum(e * f, axis=1), -1, 1))
            np.add.at(acc, t[:, i], (w*influence)[:, None] * fn)
        norm = mesh.unit(acc)
        # Signed major-plane patches in metres, with a split on hard fractures.
        axis = np.argmax(abs(fn), axis=1)
        flip = fn[np.arange(len(t)), axis] < 0
        chart = axis + 3 * flip
        facing = np.einsum('ijk,ik->ij', norm[t], fn)
        sharp = (facing < .48) | (soft[t] < .42)
        key = 6 * t + chart[:, None]
        key[sharp] = 6 * len(p) + np.arange(sharp.sum())
        _, pick, triangles = np.unique(key.ravel(), return_index=True, return_inverse=True)
        ids, face = t.ravel()[pick], pick // 3
        n = norm[ids].copy()
        cut = sharp.ravel()[pick]
        n[cut] = mesh.unit(fn[face[cut]] + .23 * n[cut])
        q = p[ids]
        # Centre each stone's charts separately so even the finest score keeps
        # both banks when the UV stream is stored at half precision.
        local = q - np.repeat(centres, count, axis=0)[ids]
        rows = np.arange(len(q))
        uv = np.column_stack((local[rows, (axis[face] + 1) % 3],
                              local[rows, (axis[face] + 2) % 3]))
        uv[flip[face], 1] *= -1
        lib.add(name, 'M_Spillway', q, triangles.reshape(-1, 3), uv=uv, c=c[ids], n=n,
                nanite=False, collision=False)

    def stone(self, x, y, z, body=DRESS, radius=.055, cuts=(2, 2, 2), wear=.6,
              shape=None, tone=1., knots=None):
        """Water-rounded arris. Cuts count only the spans between the arrises."""
        lo, hi = np.array([x, y, z]).T
        h = (hi - lo) * .5
        r = min(.7 * min(h), radius)
        axes = [np.r_[-a, np.linspace(r-a, a-r, k+1), a] for a, k in zip(h, cuts)]
        if knots:
            for i, stops in knots.items():
                axes[i] = np.unique(np.r_[axes[i], stops])
        ijk, t = _skin([len(axis) for axis in axes])
        q = np.column_stack([axis[k] for axis, k in zip(axes, ijk.T)])
        core = np.clip(q, r-h, h-r)
        radial = mesh.unit(q-core)
        p = core + r * radial + (lo+hi)*.5
        a, b, d = p.T
        phase = self.u(-pi, pi)
        field = .46*sin(a*4+b*2-d*5+phase) + .27*cos(9*a-7*b+11*d) + .27*sin(25*b+13*a+26*d)
        corner = (np.count_nonzero(abs(radial) > .3, axis=1) > 1).astype(float)
        chip = self.gen.random(len(p)) ** 9 * corner
        depth = r * wear * (.042 + .085*(1-field) + .49*chip)
        p -= radial * depth[:, None]
        oxide = np.maximum(0., -field-.35)
        light = (tone*self.u(.85, 1.09) * (1 + wear*(.19*field-.33*chip)) *
                 (1 + corner*(.06 + .13*wear)))
        if shape:
            shape(p, light, q/h)
        tint = 1 + np.outer(oxide*wear, [.28, -.02, -.21])
        self.lay(p, t, body, light, tint)

    def turned(self, centre, axis, profile, body, count=16, polish=0., oval=1.):
        """Station, radius and local burnish along a lathe axis."""
        s, r, value = np.array(profile).T
        angle = np.arange(count)*2*pi/count
        u = r[:, None]*cos(angle)
        v = r[:, None]*sin(angle)*oval
        p = np.column_stack((np.repeat(s, count), u.ravel(), v.ravel()))
        p = np.vstack([p, [s[0], 0, 0], [s[-1], 0, 0]])
        p = np.roll(p, axis, axis=1) + centre
        rings = np.arange(len(s)*count).reshape(-1, count)
        a, b = rings[:-1].ravel(), np.roll(rings[:-1], -1, axis=1).ravel()
        t = np.vstack((np.c_[a,b,b+count], np.c_[a,b+count,a+count],
                       np.c_[np.full(count,len(p)-2),np.roll(rings[0],-1),rings[0]],
                       np.c_[np.full(count,len(p)-1),rings[-1],np.roll(rings[-1],-1)]))
        light = value[:,None]*(1 + polish*np.maximum(0,cos(angle)) + .025*cos(angle*3))
        self.lay(p, t, body, np.r_[light.ravel(), value[0], value[-1]])


def _crank(q):
    # The spindle runs into a buried valve. The bell at the lower end of the
    # fork overbalances the short upper end. Keep fingers clear of the web.
    q.turned((0,0,0), 2, [(-.164,.025,.5),(-.132,.033,.53),(-.125,.033,.81),
              (-.122,.031,.59),(-.119,.031,.78),(-.115,.032,.91),(-.079,.032,1.),
              (-.038,.033,1.05),(.026,.032,1.),(.087,.031,.95),(.113,.032,.86),
              (.116,.031,.65),(.119,.031,.57),(.122,.033,.78),(.130,.033,.57),(.16,.027,.51)],
             SLIP, 24, .21)
    p, _, c, _ = q.parts[-1]
    x,y,z = p.T
    soot = np.maximum(0,(abs(z)-.082)/.082)
    c[:,:3] *= 1 + np.outer(soot*(.6+.4*sin(153*y+66*x)), [-.2,-.37,-.5])
    for s in (-1,1):
        z = s*.166
        q.turned((0,0,z), 0, [(-.048,.023,.82),(-.04,.034,.95),(-.022,.036,1.),
                  (.012,.036,.86),(.038,.032,.8),(.09,.029,.9),(.16,.033,.78),(.18,.034,.51),
                  (.183,.034,.82),(.185,.036,.87),(.192,.036,.57),
                  (.218,.036,.66),(.248,.032,.52)], DRESS, 18)
        q.turned((0,0,z), 0, [(-.054,.012,1.),(-.051,.019,1.),(-.046,.02,.69),
                  (-.04,.018,.5)], OXIDE)
        q.turned((0,0,z), 0, [(.041,.032,.72),(.044,.035,1.),(.057,.035,.9),
                  (.061,.031,.66)], CLAY)
    q.turned((.239,0,0), 2, [(-.262,.021,.7),(-.243,.024,.96),(-.223,.023,1.),
              (-.199,.021,.81),(-.176,.020,.71),(-.129,.021,.71),(-.06,.021,.58),
              (0.,.022,.55),(.12,.021,.58),(.174,.022,.73),(.197,.019,.84)],
             FOOT, 16, oval=1.36)
    q.turned((.239,0,-.222), 0, [(-.036,.022,.7),(-.028,.036,.93),(-.017,.041,1.),
              (.01,.04,.73),(.019,.032,.59)], CLAY, 18)
    q.turned((0,0,0), 0, [(.212,.021,.8),(.217,.031,.93),(.23,.034,.7),
              (.263,.033,.66),(.289,.031,.54)], OXIDE, 18)


def _socket(q, cx):
    # A true rubbed score, not lettering or strips pasted across the plate.
    # Five shallow cuts end directly under the one replaced facing.
    x, y, z = cx-1.32, -2., -1.54
    marks = np.array([-.115,-.071,-.034,.021,.081] if cx < 15 else [-.086,.072])
    rows = (marks[:,None]+np.array([-.011,-.004,.0005,.005,.009])).ravel()
    def score(p, light, uvw):
        a,b,d = (p-[x,y,z]).T
        front = np.maximum(0,-uvw[:,0])
        p[:,1] -= .046*uvw[:,1]*uvw[:,2]**4
        for i, line in enumerate(marks):
            along = np.clip((b-.035-.055*sin(i*4))*8,0,1)*front
            if cx > 15:
                along *= .33*exp(-((b-.127)/.097)**2)
            r = abs(d-line)
            p[:,2] += along*(.027*b*cos(i*3) + .0021*sin(33*b+i))*np.clip(1-r/.017,0,1)
            p[:,0] += (.007+.002*sin(44*b+2*i))*along*np.clip(1-r/.007,0,1)
            light *= 1 + along*(1.16*exp(-((d-line-.009)/.003)**2)-.94*exp(-(r/.0058)**2))
        light *= .67+.28*(1-uvw[:,2]**4)+.14*sin(16*b+d*3)+.085*cos(42*d+b*9)
    q.stone((x+.266,x+.40),(-2.282,-1.643),(-1.91,-1.17),THROAT,.035,(1,17,4),
            0.,score,knots={2:rows})
    # Socket collar, pivots, and the four unequal stone keys retaining the bed.
    q.turned((x,y,z),0,[(.262,.043,.6),(.264,.055,1.),(.268,.064,.82),(.28,.064,.57)],FOOT,32)
    for dy,dz in ((-.155,.248),(-.161,-.24),(.22,.247),(.242,-.222)):
        q.turned((x,y+dy,z+dz),0,[(.251,.016,.8),(.254,.022,.94),(.261,.024,.72),
                  (.267,.029,.61),(.28,.029,.44)],GRAIN,10)
    # Annular wear, sunk into the seat; the moving fork sweeps over this field.
    for side in (-1,1):
        for k,r in enumerate((.165,.175,.183)):
            theta = np.linspace(-.61+.036*k+.07*side,.42+.095*k-.05*side,29)
            burnish = .55+.24*cos(21*theta+k*3)+.21*sin(32*theta+side)
            w = .001+.0018*burnish
            rad = r + np.stack([-w, -.21*w, w, np.zeros_like(w)])
            a = .267 + np.stack([0*w, -.005*burnish, -.002*burnish, 2*w])
            b,d = rad*sin(theta)*side,rad*cos(theta)*side
            p = np.stack([a,b,d],axis=2).reshape(-1,3)+[x,y,z]
            ids = np.arange(len(p)).reshape(4,-1)
            t = np.vstack([np.r_[ids,ids[:1]].ravel()[mesh.grid(5,len(theta))],
                           ids[[[2,1,0],[3,2,0]],0], ids[[[0,1,2],[0,2,3]],-1]])
            if np.sum(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])*p[t[:,0]]) < 0:
                t = t[:,::-1]
            q.lay(p,t,FOOT,np.outer([.36,.91,.61,.45],.55+.65*burnish).ravel())


def _patina(p, c):
    """Coarse stains across courses, not another horizontal waterline."""
    x, y, z = p.T
    rough = c[:,3] < .4
    bank = np.clip((abs(y)-1.4)*1.6, 0, 1)
    thread = sin(11*y+1.4*z+4*x)+.44*sin(17*x+2*z+y)+.27*sin(32*y+z)
    salts = np.maximum(0,(thread-.55))*bank*rough
    iron = np.maximum(0,-thread-.43)*bank*rough
    arch = np.minimum(abs(x-11),abs(x-21))
    seat = exp(-((arch-.29)/.20)**2)*exp(-((abs(y)-1.53)/.15)**2)
    toe = exp(-((z+2.99-.21*sin(x*.93+2*y))/.34)**2)*bank*rough
    c[:,:3] *= (1 + np.outer(salts, [.09,.17,.13])
                + np.outer(iron, [.098,-.059,-.157])
                - np.outer(toe, [.28,.21,.23]))
    c[:,:3] *= (1 + seat*.22)[:,None]
    # Plum and ochre over the hard arrises exposed on the pressure side.
    bleed = exp(-((x-10)/.21)**2-((y+1.89)/.56)**2-((z+2.036)/.38)**2)
    c[:,:3] *= 1 + np.outer(bleed*rough, [.18,-.045,-.126])


def _slide(q):
    # One dark body closes the whole rebate. The runners and sole are replaceable;
    # the shallow crown bears on three deep cross-wales and two bowed stays.
    def channels(p, light, uvw):
        x,y,z = p.T
        face = abs(uvw[:,0])**8
        light *= .65 + .35*np.minimum(1, np.minimum(z,3.04-z)*2)
        crown = np.maximum(0,1-(y/1.53)**2) * np.maximum(0,1-((z-1.52)/1.44)**2)
        x += .017*uvw[:,0]*crown
        joint = abs(y) - 1.195
        x -= .022*uvw[:,0]*exp(-(joint/.07)**2)
        seep = (.45+.25*cos(21*y+sin(2.7*z))+.3*sin(13*y+z))
        light *= 1 + .071*sin(14*y+z*2)+.052*cos(17*z-5*y) - .29*exp(-(joint/.064)**2)
        light *= 1-.22*seep*face-.39*exp(-((z-.383+.065*sin(4*y))/.1)**2)
        for h in (.56,1.43,2.52):
            dz = z-h-.022*np.minimum(1,y*y)
            light *= 1 - .41*exp(-((dz+.085)/.075)**2)
    q.stone((-.184,.184),(-1.555,1.555),(.017,3.015),FOOT,.038,(1,32,14),.64,channels)
    for side in (-1,1):
        for i,z in enumerate((.56,1.43,2.52)):
            def web(p,light,uvw):
                b = p[:,1]
                sweep = np.minimum(.995,(b/1.295)**2)
                p[:,2] += .022*sweep + .013*uvw[:,2]*sweep
                p[:,0] += side*(.009*(1-uvw[:,2]**2)-.016*sweep)
                light *= .82+.21*uvw[:,2]-.27*exp(-((abs(b)-.93)/.09)**2)
            q.stone(tuple(sorted([side*.147,side*.226])),(-1.316,1.316),
                    (z-.061,z+.061),DRESS,.023,(1,11,1),.47,web)
            for s in (-1,1):
                # Dog keys let the worn rails come out without changing the slide.
                y = s*(.92+.065*((z-1.52)/1.4)**2)
                def key(p, light, uvw):
                    p[:,1] -= .019*s*uvw[:,2]
                    light *= .84+.11*uvw[:,2]
                q.stone(tuple(sorted((.207*side,.256*side))),(y-.078,y+.078),
                        (z-.057,z+.081),OXIDE if i==1 else GRAIN,.014,(1,1,1),.36,key)
                profile = [(.221,.022,.59),(.254,.024,.72),(.261,.021,1.05),(.267,.014,1.)]
                q.turned((0,y,z+.011),0,[(d*side,r,v) for d,r,v in profile[::side]],
                         FOOT if i==1 else OXIDE,10)
        for z in (.14,2.89):
            def strap(p, light, uvw):
                b = p[:,1]
                p[:,0] += .018*side*(1-(b/1.53)**2)
                p[:,2] += .037*np.sign(z-1.5)*(b/1.53)**2
                light *= .83+.14*uvw[:,2]-.07*sin(8*b)
            q.stone(tuple(sorted([side*.137,side*.237])),(-1.45,1.45),(z-.084,z+.084),
                    DRESS,.023,(1,12,2),.38,strap)
        # Foot keys and two slender raised stays, fading into the end bands.
        for s in (-1,1):
            y = s*.92
            def stay(p,light,uvw):
                k = ((p[:,2]-1.52)/1.4)**2
                p[:,1] += .065*s*k + .023*uvw[:,1]*k
                p[:,0] += .041*side*(1-k)*(1-.29*uvw[:,1]**2)
                light *= .94 - .25*uvw[:,1]**2
            q.stone(tuple(sorted([side*.151,side*.226])),(y-.057,y+.057),(.175,2.854),
                    GRAIN,.027,(1,2,12),.25,stay)
            for z in (.138,2.89):
                q.turned((0,s*.985,z), 0, [(a*side,r,v) for a,r,v in
                    ([(.213,.047,.45),(.244,.047,.72),(.251,.043,.91),(.257,.027,1.)][::side])],
                    OXIDE,14)
        y = 1.48*side
        q.stone((-.224,.224), (y-.084,y+.084),(.042,3.01),GRAIN,.024,(2,1,8),.35)
        for z in (.33,1.495,2.72):
            q.stone((-.235,.235), tuple(sorted([1.489*side,1.575*side])),(z-.126,z+.126),
                    OXIDE,.017,(1,1,1),0.)
    for z in (0.,2.988):
        q.stone((-.270,.270),(-1.57,1.57),(z,z+.052),THROAT,.015,(1,6,1),0.)


def _guides(q,cx):
    # Deep pocket behind both jambs and above the lintels, with an open slot
    # across the bed. The sliding assembly never goes through solid masonry.
    left = cx-1
    q.stone((cx-.338,cx+.338),(-5,5),(-3.64,-3.251),THROAT,.024,(2,9,1),0.)
    q.stone((cx-.366,cx+.366),(-4.99,4.99),(2.755,5.63),BASALT,.035,(2,4,2),0.)
    for s in (-1,1):
        q.stone((cx-.36,cx+.36),tuple(sorted([s*1.613,s*4.99])),(-3.37,2.84),THROAT,
                .021,(3,4,7),.3)
        for j in range(5):
            z = -3.198+j*.596
            q.stone((cx-.31,cx+.31),tuple(sorted([s*1.593,s*1.64])),(z,z+.588),
                    OXIDE,.012,(4,1,3),.29)
    for side in (-1,1):
        x = tuple(sorted([cx+side*.286,cx+side]))
        # Through-stones at head and sill. The bottom of the open slide is
        # six centimetres higher than the lowest point of the two lintels.
        q.stone(x,(-2.41,2.41),(-3.56,-3.2),DRESS,.033,(4,17,1),0.)
        q.stone(x,(-2.62,2.57),(-.40,.29),DRESS,.068,(3,17,4),.63)
        q.stone((x[0],x[1]),(-5,5),(.182,5.648),BASALT,.09,(1,6,4),.65)
        for s in (-1,1):
            def span(a,b):
                return tuple(sorted((s*a,s*b)))
            # Recessed backing hides the joints between dressed facings.
            q.stone((x[0]+.043,x[1]-.043),span(1.548,5),(-3.39,.33),GRAIN,.026,(1,2,2),.3,tone=.47)
            stops = [-3.26,-2.61,-1.99,-1.097,-.398]
            for i,(l,h) in enumerate(zip(stops,stops[1:])):
                width = q.u(2.42,3.04)
                for j,(a,b) in enumerate(((1.5,width),(width+.009,4.998))):
                    def beat(p, light, uvw):
                        # Flared entry cut, pecked shoulder, polish into the track.
                        face = (uvw[:,0]*side+1)*.5
                        wear = exp(-((p[:,2]+1.66)/.74)**2)
                        p[:,1] += s*(.047*face**4 + .017*wear)*(1-uvw[:,1]*s)*.5
                        light *= .91 + .12*wear - .29*abs(uvw[:,2])**7 - .19*(1-face)**5
                    q.stone(x,span(a,b),(l+.004,h-.004),DRESS if not j else GRAIN,
                            q.u(.043,.079),(3,6,4) if not j else (1,3,2),.85,beat)
            # Paired burnished runners, keyed just inside the rebate.
            for i in range(3):
                z = -3.202 + .945*i
                q.stone(tuple(sorted((cx+side*.274,cx+side*.361))),span(1.5,1.61),
                        (z,z+.941),FOOT,.014,(1,1,5),.07)
            # Inserted corner shoes leave a clean stripe either side of the slot.
            # Their faces stay clear of both the swim opening and the slide.
            for z in (-2.85,-1.847,-.882):
                coords = tuple(sorted((cx+side*.286,cx+side*.452)))
                def shoe(p, light, uvw):
                    u,v,h = uvw.T
                    p[:,0] -= side*.008*(1-h*h)
                    light *= .82-.19*h*h+.23*np.maximum(0,-v*s)**3
                    light *= .94-.26*exp(-((u*side+.61)/.29)**2)
                q.stone(coords,span(1.502,1.573),(z-.109,z+.109),OXIDE,
                        .013,(1,1,3),.19,shoe)
            if side == -1:
                _facing(q,left,s)
    if cx > 20:
        q.stone((21.76,22.10),(-4.89,4.89),(-3.59,-3.285),GRAIN,.026,(1,6,1),.23)
    _socket(q,cx)


def _facing(q, x, s):
    # A mortised tongue brings the liner out to the plane of the mechanism.
    y = tuple(sorted((s*1.508,s*1.711)))
    q.stone((x-.043,x+.124),y,(-3.19,-.432),FOOT,.022,(2,3,14),.25,tone=.7)
    for i in range(9):
        z = -3.181+i*.30
        new = i==5 and s<0 and x<15
        if i==6 and s<0 and x<15:
            # One triangular remnant above the new insert; the seat is exposed.
            def sherd(p, light, uvw):
                p[:,2] += (.077+.045*uvw[:,1]+.013*sin(14*uvw[:,1]))*(1-uvw[:,2])
                light *= 1+.27*uvw[:,2]+.32*np.maximum(0,-uvw[:,2])**4
            q.stone((x-.052,x-.014),y,(z,z+.292),OXIDE,.009,(1,8,2),.4,sherd)
            continue
        def polish(p, light, uvw):
            lip = np.maximum(0,uvw[:,2])**5
            along = uvw[:,1]
            nick = exp(-((along-.43*sin(i*9))/.19)**2)*lip
            p[:,0] -= .007*lip+.0015*cos(along*5)-.004*nick
            p[:,2] -= .009*nick + .0035*lip*along**2
            light *= .74+.26*lip+.08*sin(4*along+i)-.30*nick-.12*along**6
            if new:
                light *= 1.08-.18*exp(-((uvw[:,2]+.75)/.22)**2)+.18*lip
                p[:,0] += .0032*(along**2-.4) * uvw[:,2]**2
        if new:
            q.stone((x-.052,x-.018),y,(z+.004,z+.289),FOOT,.005,(1,3,2),.14,tone=.7)
            # Two dissimilar keyed buttons set through the heel of the patch.
            for b,d in ((-.049,.039),(.047,.036)):
                q.turned((x,-1.61+b,z+d),0,[(-.084,.008,.88),(-.081,.013,1.08),
                         (-.078,.014,.61),(-.076,.016,.49),(-.057,.015,.52)],OXIDE,14)
        face=x-(.075 if new else .052)
        q.stone((face,face+.038),y,(z,z+.292),BISQUE if new else CLAY,.008,(1,6 if new else 3,3),.26,polish)


def _chip(q,centre,scale,body,sides=7,lean=.16,tone=1.):
    """Split material along an inclined bed, leaving a broad, asymmetric table."""
    theta = (np.arange(sides)+q.u(-.18,.18,sides))*2*pi/sides+q.u(0,1.3)
    width = q.u(.76,1.13,sides)
    x, y = width*cos(theta),width*sin(theta)
    fault = q.u(-.24,.24,sides)
    tip = q.u(-.32,.32)
    layers, light = [], []
    for z,b,t in ((-.94,.72,.56),(-.49,1.,.72),(.49,.96,.91),(.92,.68,1.14)):
        f = q.u(.87,1.075,sides)*b
        layers.append(np.c_[x*f+z*lean,y*f+z*tip,z+fault+.12*x])
        light.extend(t*q.u(.75,1.08,sides))
    p = np.vstack([*layers,[lean,tip,.98],[-lean,-tip,-1.]])*scale+centre
    a = np.arange(sides*3)
    b = a + 1 - (a%sides==sides-1)*sides
    edge = a[:sides]; last = edge+3*sides
    t = np.vstack((np.c_[a,b,b+sides], np.c_[a,b+sides,a+sides],
                   np.c_[last,np.roll(last,-1),np.full(sides,len(p)-2)],
                   np.c_[np.roll(edge,-1),edge,np.full(sides,len(p)-1)]))
    q.lay(p,t,body,tone*np.r_[light,1.08,.56],smooth=.3)


def _chamber(q):
    # The bank hides a blind service bed. Its left return steps back where a
    # wrist needs to pass the counterweight of the second crank.
    q.stone((11.88,20.11),(-4.99,4.99),(-.352,5.641),BASALT,.064,(4,4,3),.4,tone=.62)
    q.stone((11.93,20.06),(-4.98,4.98),(-3.66,-3.246),THROAT,.035,(5,4,1),.2)
    for i,(l,h) in enumerate(zip((11.97,13.07,14.67,16.96,18.19),(13.07,14.67,16.96,18.19,20.04))):
        def soot(p, light, uvw):
            x,y,z = p.T
            light *= .81 - .38*abs(uvw[:,0])**6 - .23*(abs(y)/2.3)**2
            z += .023*(1-uvw[:,0]**2)*(.6+.4*sin(7*y+x))
        q.stone((l,h-.008),(-2.31,2.38),(-.4,.046),GRAIN,.037,(4,8,1),.64,soot)
    for s in (-1,1):
        def span(a,b):
            return tuple(sorted((s*a,s*b)))
        q.stone((11.94,20.06),span(2.42,5),(-3.4,.092),BASALT,.035,(5,2,3),.45,tone=.61)
        for j,(z,Z) in enumerate(((-3.24,-1.92),(-1.91,-1.127),(-1.121,-.365))):
            n = 3 + (j+s+1)%3
            cuts = np.linspace(11.944,20.032,n+1)
            cuts[1:-1] += q.u(-.22,.22,n-1)
            for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
                def weather(p, light, uvw):
                    x,y,h = p.T
                    seep = sin(14*x+h*2)+.55*cos(38*x+h)
                    light *= .82-.19*abs(uvw[:,2])**5+.05*seep-.08*cos(x*3)
                    if s<0:
                        y -= .24*np.clip((x-18.86)*1.8,0,1)
                q.stone((a+.004,b-.004),span(2.15,2.61),(z,Z),DRESS if j==1 else GRAIN,
                        q.u(.041,.077),(8,1,4),.84,weather)
        # Void between the backs and the wet lip is a shallow blind gutter.
        breaks = (11.98,13.71,15.46,17.92,20.03) if s<0 else (11.98,14.17,16.2,18.61,20.03)
        for i,(a,b) in enumerate(zip(breaks,breaks[1:])):
            def undercut(p, light, uvw):
                x,y,z = p.T
                light *= .78+.22*uvw[:,2]-.16*abs(uvw[:,0])**6
                y += s*.048*exp(-((z+2.56)/.17)**2)
            q.stone((a+.005,b-.005),span(1.688,2.016),(-3.28,-2.18),DRESS,.052,
                    (7,2,5),.95,undercut)
            q.stone((a,b),span(1.964,2.47),(-3.31,-2.438),FOOT,.037,(4,1,2),.55,tone=.65)
        for i in range(13):
            a = 12.104+.6*i
            if (s,i) in ((1,4),(1,5),(-1,10)):
                # Ruptured cheek. Keep a little fired body in the tongue,
                # and the thicker heel where the next liner bedded against it.
                def stump(p, light, uvw):
                    u = (p[:,0]-a-.296)/.296
                    v = (s*p[:,1]-1.6985)/.0205
                    h = (p[:,2]+2.325)/.145
                    breakage = .061+.032*sin(u*3.2+i)+.015*sin(u*14)+.006*v
                    p[:,2] -= (1+h)*breakage
                    light *= .66+.31*np.maximum(0,h)**3
                q.stone((a,a+.592),span(1.678,1.719),(-2.47,-2.18),OXIDE,
                        .009,(10,1,2),.49,stump)
                continue
            def crown(p, light, uvw):
                u,v,h = uvw.T
                lip = np.maximum(0,h)**4
                light *= .75 + .27*lip - .18*u**6+.07*cos(9*u+i) - .12*exp(-((u-.39)/.26)**2)
                p[:,1] -= s*.008*lip
                p[:,2] -= .004*(1-u*u) + .008*lip*np.maximum(0,sin(u*6+i))**3
            q.stone((a,a+.592),span(1.677,1.715),(-2.47,-2.18),CLAY if i%5 else OXIDE,
                    .009,(4,1,2),.45,crown)
        # Two staggered rows with recessed joint beds. No debris on the sill.
        cuts = np.linspace(12.,20.,6 if s==1 else 5)
        for a,b in zip(cuts,cuts[1:]):
            q.stone((a+.005,b-.005),span(.004,1.81),(-3.436,-3.20),FOOT,.041,
                    (4,4,1),.66,tone=1.14)
        for k in range(42):
            x = q.u(12.12,19.92)
            y = s*q.u(1.22,1.701)
            w = q.u(.018,.18)*(.39+.61*(abs(y)-1.2)/.5)
            _chip(q,(x,y,-3.206),(w,.63*w,.69*w+.013),GRAIN if k%4 else SAND,5)
        # Interrupted ribbons of sediment on the lee side; blind at both ends.
        for a,b in ((12.068,14.16),(14.99,17.41),(18.12,19.92)):
            def eddy(p, light, uvw):
                x,y,z = p.T
                u,v,h = uvw.T
                sand = .09*(.64+.16*sin(7*x+s)+.10*sin(22*x-y*3)+.09*cos(32*x))
                z += sand*(1+v*s)*.5*np.maximum(0,h)*(1-u**6)
                y += s*(.08*sin(x*4.3+s)+.04*sin(x*17)+.088*u**4)
                light *= .64+.15*sin(x*10+s)+.1*u-.17*v*s
            q.stone((a,b),span(1.245,1.79),(-3.35,-3.193),SAND,.028,(19,3,1),.68,eddy)
        for k in range(3):
            x = (18.35 if s<0 else 14.76) + k*.102
            def shard(p, light, uvw):
                u,v,h = uvw.T
                p[:,2] += .025*u + .01*v*v-.006*v
                p[:,0] += .027*v
                light *= .78+.21*abs(v)**4
            q.stone((x,x+.095),span(2.018,2.14),(-2.502,-2.414+k*.009),OXIDE,
                    .009,(2,2,1),.61,shard)


def _breach(q):
    # Broken, dipping beds. A low lip on the ocean side gives way to a high
    # pocket above the gate. Wall and vault fracture independently of the pour.
    def vault(p, light, uvw):
        x,y,z = p.T
        ridge = abs(sin(1.85*x-.65*y+.42*sin(2*y)))
        tooth = .16 + .41*ridge + .31*abs(sin(3.2*y+x)) + .152*cos(6*x-y)
        z -= np.maximum(0,-uvw[:,2])*(.26*tooth + .92*(y/5)**2)
        light *= .73 + .33*ridge - .14*abs(uvw[:,1])
    q.stone((-3,10.22),(-4.998,4.998),(5.586,5.645),BASALT,.014,(34,24,1),.6,vault)
    for s in (-1,1):
        def ridge(p, light, uvw):
            x,y,z = p.T
            k = .50+.30*sin(1.3*x+.6*z+s)+.15*cos(3.4*x-.77*z)
            crest = .5+.5*cos(5.3*x+z*1.63)
            light *= .56+.49*k+.23*crest
            y -= s*np.maximum(0,-s*uvw[:,1])*(.62*k + .34*crest+.19*sin(z*3+x))
        q.stone((-3,10.123),tuple(sorted((s*4.035,s*5))),(-3.66,5.636),BASALT,
                .097,(39,1,26),.8,ridge)
        # Widen and deepen the fracture towards the wall. Split the largest
        # overhanging joints into daughters along their naturally weak edge.
        start = len(q.parts)
        for i in range(9):
            a = -2.13+i*1.4+q.u(-.19,.19)
            for j in range(4):
                h = -2.65+j*2.15+q.u(-.29,.29)
                b = 3.71+.38*cos(a*1.3+s)+.19*sin(j*3.2)
                lean = q.u(-.32,-.12)
                centre = (a,b*s,h)
                size = (q.u(.74,1.24),q.u(.60,1.12),q.u(1.27,1.85))
                _chip(q,centre,size,BASALT,8,lean)
                for k in range(2):
                    _chip(q,(a+q.u(-.58,.58),s*(b-.48),h+q.u(-.94,.94)),
                          (q.u(.28,.65),.37,q.u(.55,.93)),BASALT,6,lean)
        # Closely spaced fans spall along faults at the foot of the cut.
        for a,h in ((.6,-1.6),(5.14,1.46),(7.7,-2.16)):
            y = s*(3.28+.28*cos(a*1.54+s))
            for k in range(10):
                _chip(q,(a+k*.079,y+s*q.u(-.18,.24),h+q.u(-.48,.46)),
                      (q.u(.13,.25),q.u(.45,.7),q.u(.41,.9)),BASALT,6,-.39)
        # Fold the side envelope into the buttress, never across its opening.
        def tuck(v, low, high):
            width = np.ptp(v)
            scale = min(1., (high-low)/width)
            centre = (v.max()+v.min())*.5
            extent = .5*width*scale
            return np.clip(centre, low+extent, high-extent)+(v-centre)*scale
        for p,t,c,soft in q.parts[start:]:
            x,y,z = p.T
            x[:] = tuck(x,-2.99,10.22)
            a,h = x.mean(),z.mean()
            recess = (.46*cos(a*1.11+s+.37*h)+.16*sin(h*2.7+.44*a)
                      + .28*sin(a*.72+s*2.13)+.085*h*abs(h/4.))
            y[:] = s*tuck(abs(y)+recess,2.85-.036*(x.min()+3),4.973)
            grain = .5+.5*cos(z*11.3+x*4+sin(y*4))
            c[:,:3] *= np.stack((.83+.39*grain,.91+.18*grain,.96+.075*grain),axis=1)
            z[:] = tuck(z,-3.76,5.61)


def _scarp(q):
    # The thrust block was keyed into a natural break. Leave a ravelled tongue
    # over its right cheek and a smaller wedge slumped onto the left footing.
    for side in (-1,1):
        start = len(q.parts)
        for i in range(7):
            y = 2.71+.12*sin(2*i+side)+.17*side
            z = -2.96 + .934*i
            _chip(q,(9.91,side*y,z),(.63,.59,.878),BASALT,8,-.25)
            for k in range(4):
                _chip(q,(9.81,side*(y+q.u(-.47,.07)),z+q.u(-.46,.46)),
                      (q.u(.31,.53),q.u(.14,.28),q.u(.3,.74)),BASALT,6,-.27)
        for p,t,c,soft in q.parts[start:]:
            a,b,z = p.T
            a[:] = 9.91+.58*np.tanh((a-9.91)/.635)
            edge = 2.381 if side<0 else 2.053
            b[:] = side*(edge+.20+np.maximum(0,abs(b)-edge-.2)*.82
                         + np.minimum(0,abs(b)-edge-.2)*.18)
            z[:] = np.maximum(-3.19,z)+np.minimum(0,z+3.19)*.36
            c[:,:3] *= (.78+.31*np.maximum(0,sin(14*z+6*a)))[:,None]
        # Detached flakes compacted into ferrous seams below the lintel.
        for a,b,h in ((9.998,1.986,-2.611),(10.01,2.184,-1.099),(9.996,1.952,-1.997)):
            for k in range(13):
                w = q.u(.029,.095)
                _chip(q,(a,side*(b+q.u(-.15,.22)),h+q.u(-.019,.021)),
                      (.064,w,w*.43),BASALT if k%5 else GRAIN,5,.18,.81)
    # The top of the cut is oblique to the bed. The worked lintel stays exposed.
    start = len(q.parts)
    for i in range(12):
        y = -2.54+.465*i
        z = .91-.19*y+.18*cos(3*y)
        _chip(q,(9.99,y,z),(.804,.658,.862),BASALT,8,-.33)
        for k in range(5):
            _chip(q,(9.77,y+q.u(-.28,.28),z+q.u(-.55,.29)),
                  (q.u(.35,.54),q.u(.1,.38),q.u(.25,.61)),BASALT,6,-.41)
    for p,t,c,soft in q.parts[start:]:
        a,b,z = p.T
        a[:] = 9.48+.92*np.tanh((a-9.48)/.944)
        z[:] = np.maximum(.11,z)+np.minimum(0,z-.11)*.19
        c[:,:3] *= (.74+.46*np.maximum(0,sin(11*z+5*b)))[:,None]


def _spit(x,y):
    # Longshore transport interrupted twice by the broken flags. Short transverse
    # ripples disappear in the lee of the stones and in the scoured return.
    drift = y + .42*sin(1.48*x) - .18*cos(.57*x)
    plume = exp(-((x-8.19)/2.19)**2-(drift/1.09)**2)
    eddy = exp(-((x-5.3)/1.93)**2-((y-1.07)/1.39)**2)
    wash = exp(-((x-9.62)/.79)**2-((y-.17+(x-9.32)*.37)/.34)**2)
    lines = 16.7*x-2.8*y+1.31*sin(3.1*y+2.03*x)+.59*cos(1.57*x-8*y)
    wakes = (1-eddy)*(.51+.25*sin(2.17*x-.74*y)+.24*cos(1.84*y-x))
    pocket = exp(-((x-2.15)/1.83)**2-((y+1.52)/.67)**2)
    z = (-3.118 + .347*plume + .175*eddy - .158*wash + .037*sin(2.74*x+2.36*y)
         + .063*sin(1.46*x-1.67*y) + .018*cos(5.44*x+2.35*y)
         + (.014+.023*plume)*wakes*(sin(lines)+.21*sin(lines*2))+.18*pocket)
    end = np.clip((x-9.09)*1.27,0,1)
    return z*(1-end)+end*(-3.215+.008*sin(6*y))


def _wash(q):
    # Back the end of the sill and bury a little of the entrance under the sand.
    q.stone((-.76,10.19),(-4.945,4.945),(-3.77,-3.33),BASALT,.04,(4,4,1),.3)
    # A continuous drape crosses the broken paving. The bottom is a closed skirt
    # on a coarse rim, not a second high-density copy of the sand surface.
    nx, ny = 137,69
    x,y = np.meshgrid(np.linspace(-3,10.066,nx),np.linspace(-4.36,4.34,ny),indexing='ij')
    x[1:-1] += q.u(-.014,.014,x[1:-1].shape)
    y[:,1:-1] += q.u(-.019,.019,y[:,1:-1].shape)
    z = _spit(x,y)
    light = (.81 + .18*sin(2*x-y)*cos(3*x+1.37*y) -.31*(y/4.4)**2
             + .046*sin(16.1*x-1.7*y)+q.u(-.09,.09,z.shape))
    surface = np.stack((x,y,z),axis=-1).reshape(-1,3)
    ids = np.arange(nx*ny).reshape(nx,ny)
    rim = np.r_[ids[:-1,0],ids[-1,:-1],ids[:0:-1,-1],ids[0,:0:-1]]
    base = surface[rim].copy()
    base[:,2] = -3.72
    p = np.vstack([surface,base,[3.5,0,-3.72]])
    a = nx*ny+np.arange(len(rim))
    b = np.roll(a,-1)
    t = np.vstack([mesh.grid(nx,ny),np.c_[a,b,rim],np.c_[rim,b,np.roll(rim,-1)],
                   np.c_[b,a,np.full(len(a),len(p)-1)]])
    q.lay(p,t,SAND,np.r_[light.ravel(),np.full(len(rim)+1,.39)])
    for i in range(8):
        x = -2.055 + i*1.50
        for s in (-1,1):
            if (i,s) in ((0,-1),(2,1),(4,-1),(6,-1)):
                continue
            y = s*.957
            crown = q.u(-3.095,-2.945)
            tilt = q.u(-.12,.075)
            def fracture(p, light, uvw):
                u = (p[:,0]-x-.728)/.728
                v = (p[:,1]-y)/.882
                h = uvw[:,2]
                p[:,2] += tilt*u-.038*v
                p[:,1] += .067*u + .048*sin(i*10)*v
                p[:,0] -= np.maximum(0,(v*s+.73*u-.83))**2*.227
                p[:,1] -= s*.211*np.maximum(0,v*s-.79*u-.852)**2
                p[:,2] -= .055*exp(-((u-.38*sin(i*3.1))/.29)**2)*v*v
                light *= .84+.19*h-.26*abs(u*v)**3
            q.stone((x,x+1.456),(y-.882,y+.882),(-3.535,crown),DRESS,.083,
                    (7,6,2),1.,fracture)
    for s in (-1,1):
        for i in range(72):
            if i%7==0:
                root = q.u(-2.07,9.1)
                bank = q.u(2.08,3.11)
            x = root + q.u(-.42,.42)
            y = s*(bank + q.u(-.25,.25))
            h = _spit(x,y)
            w = q.u(.072,.24)*(1+.96*(abs(y)-1.81))
            _chip(q,(x,y,h-.051),(w,.79*w,.66*w),BASALT if i%5 else GRAIN,6)
        for i in range(87):
            x = q.u(-2.56,9.78)
            y = s*q.u(.16,2.24)
            h = _spit(x,y)
            w = q.u(.024,.079)
            _chip(q,(x,y,h-.009),(w,.67*w,.58*w),SAND if i%4 else GRAIN,5)


def toggle(lib,name):
    # Every pressure handle has the same bearing and finger clearance.
    q = _Quarry(1707)
    _crank(q)
    q.finish(lib, name)


def build(lib):
    walls = _Quarry(6179)
    for cx in (11.,21.):
        _guides(walls,cx)
    _chamber(walls)
    _breach(walls)
    _scarp(walls)
    walls.finish(lib, 'SM_Invert')
    for name, sculpt, seed in [('SM_Threshold',_wash,1833),('SM_Sluice',_slide,753)]:
        q = _Quarry(seed)
        sculpt(q)
        q.finish(lib, name)
    toggle(lib,'SM_Toggle')


if __name__ == '__main__':
    import sys
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
