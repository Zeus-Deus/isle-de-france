"""The rind is for steaming with the morning dough; the flesh is for now."""
import numpy as np
from assets import mesh
from hardware import srgb
from hearth_stock import (X, Y, Z, OAK, DARK, HONEY, SCALE, COPPER, SOLDER,
                          BLACK, SLIP, CLAY, plank, face, bend, rod, turned, band, stain)


PITH = ('ffdf8a', .51, .0, .28)
GOLD = ('f7b347', .47, .0, .32)
RIND = ('da7728', .43, .0, .42)
FLESH = ('ed9042', .34, .0, .22)
DOUGH = ('eac492', .78, .0, .39)
LINEN = ('c8b692', .87, .0, .97)


def ribbon(k, path, width, twist, blush):
    # Off-white freshly scraped pith on one face, thin amber skin on the
    # other. Give the edges actual thickness so they can be seen end-on.
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.cross(tangent, Y)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    across = np.cross(normal, tangent)*np.cos(twist[:, None])+normal*np.sin(twist[:, None])
    normal = np.cross(tangent, across)
    sides = np.array([-1., -.72, .57, 1.])
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    center = path[:, None, :] + (width[:, None]*sides)[:, :, None]*across[:, None, :]
    cup = (.00028+.0015*(abs(twist) > .3))[:, None]*sides**2
    age = np.clip(abs(twist)*1.4, 0, 1)
    center += across[:, None, :]*(.0022*age[:, None]*np.sin(183*length[:, None]+sides*3)*sides**2)[:, :, None]
    cup += .0013*age[:, None]*np.sin(133*length[:, None]+sides*2+blush)*sides**2
    top = center + normal[:, None, :]*(cup+.0017)[:, :, None]
    bottom = center + normal[:, None, :]*(cup-.0017)[:, :, None]
    t = mesh.grid(len(path), 4)
    uv = np.stack(np.meshgrid(sides*.09, length*2.7), -1)
    light = (.94+.062*np.sin(47*length+blush))[:, None]
    k.add(top, t, PITH, uv, light*[.89, 1.02, .99, .87])
    _, _, _, _, c = k.parts[-1]
    dry = .5+.5*np.cos(length*57+blush)
    c[:, :3] += ((dry[:, None]*[.67, .18, .04, .46]).reshape(-1, 1)
                 * (srgb('e79a3d')-c[:, :3]))
    bruise = np.exp(-((length-.067-.018*blush)/.010)**2)
    c[:, :3] *= (1.-bruise[:, None]*[.24, .67, .0, .0]).reshape(-1, 1)
    k.add(bottom, t[:, ::-1], GOLD, uv, light*[.65, .88, 1., .73])
    for i in (0, -1):
        edge = np.stack((top[:, i], bottom[:, i]), 1)
        strip = mesh.grid(len(path), 2)
        k.add(edge, strip if i else strip[:, ::-1], RIND, uv[:, :2], light*[1.17, .81])
        cut = np.stack((top[i], bottom[i]), 1)
        strip = mesh.grid(4, 2)
        k.add(cut, strip[:, ::-1] if i else strip, GOLD, uv[:2].transpose(1, 0, 2))


def hang(k, x, y, z, drop, seed):
    # Integrate the bend at the free end. Cut lengths vary; some still
    # hang nearly straight while others have begun turning back up.
    rng = np.random.default_rng(seed)
    phase = rng.uniform(-2, 2)
    half = rng.uniform(.014, .022)
    r = .01535
    sections = []
    for side in (-1, 1):
        q = np.linspace(0, 1, 22 if side < 0 else 13)
        curled = side < 0 and seed % 4 != 0
        amount = rng.uniform(2.2, 4.65) if curled else rng.uniform(.32, 1.7)
        length = drop if side < 0 else drop*rng.uniform(.49, .85)
        theta = .12*np.sin(q*7+phase)*q + amount*np.clip((q-.58)/.42, 0, 1)**1.37
        if side > 0:
            theta *= .54
        dx = side*np.sin(theta)*length/(len(q)-1)
        dz = -np.cos(theta)*length/(len(q)-1)
        splay = (.020 if side < 0 else .004)*np.minimum(q*2.7, 1.)
        xx = x+side*(r+splay)+np.cumsum(dx)
        yy = y+.009*q*np.sin(q*5+phase)
        zz = z+np.cumsum(dz)
        twist = (rng.uniform(.68, 1.63)*np.sin(q*5.2+phase)*np.sin(q*np.pi))
        width = half*(1.+.12*q*np.cos(q*13+seed)-.59*q**12)
        sections.append(np.column_stack([xx, yy, zz, width, twist]))
    a = np.linspace(-np.pi/2, np.pi/2, 11)
    loop = np.column_stack((x+r*np.sin(a), a*0+y, z+r*np.cos(a), a*0+half, a*0))
    strip = np.vstack([sections[0][::-1], loop, sections[1]])
    ribbon(k, strip[:, :3], strip[:, 3], strip[:, 4], phase)


def rounds(k):
    # String the last two slices through their hearts instead of paring them.
    y = -.663
    bend(k, [(.192, y, .476), (.196, y, .618), (.201, y, .747)], .0028, DARK, 8, 3)
    bend(k, [(.201, y, .746), (.199, y, .780), (.211, y, .798),
             (.229, y, .791), (.232, y, .770), (.213, y, .750)], .003, HONEY, 8, 3)
    for i, z in enumerate((.661, .527)):
        start = len(k.parts)
        origin = np.array([.193 if not i else .189, y, z])
        rod(k, origin-.005*X, origin+.005*X, .054, RIND, 28)
        rod(k, origin-.006*X, origin+.006*X, .050, PITH, 28)
        rod(k, origin-.007*X, origin+.007*X, .044, FLESH, 28)
        for j in range(9):
            a = 2*np.pi*j/9+.06*np.cos(j+i)
            direction = np.cos(a)*Y+np.sin(a)*Z
            rod(k, origin-.0069*X+.006*direction, origin-.0069*X+.045*direction, .0014, GOLD, 6)
        rod(k, origin-.008*X, origin+.008*X, .008, PITH, 10)
        k.turn(origin, (i*18-12, 0, i*13-8), start)


def air(k):
    rounds(k)
    for j, (dy, length) in enumerate(((0, .375), (.072, .440), (.145, .230), (.239, .339),
                                      (.292, .433), (.365, .249), (.526, .355), (.615, .307))):
        hang(k, .215, -1.104+dy, .782, length, 37+j)
    for j, dy in enumerate((.036, .165, .554)):
        hang(k, .450, -1.104+dy, .782, .217+.042*(j % 4), 71+j)
    for j, dy in enumerate((.037, .105, .202, .337, .467, .585)):
        hang(k, .321, -1.104+dy, .383, .191+.033*(j % 4), 115+j)


def roll(k, at, size, phase):
    # The tips have been gathered but not sealed. Pinching pulls the damp
    # dough into pleats as the fingers turn, revealing a little filling.
    start = len(k.parts)
    profile = [(0, .030), (.008, .041), (.022, .047), (.039, .046), (.050, .039),
               (.059, .028), (.065, .018), (.063, .011), (.053, .009)]
    turned(k, (0, 0, 0), Z, profile, DOUGH, 40)
    for p, _, _, _, c in k.parts[start:]:
        x, y, z = p.T
        h = z/.065
        a = np.arctan2(y, x)+phase
        pinch = np.sin(8*a+1.6*h+.23*np.cos(3*a))
        shape = (np.hypot(x, y) > .010)
        r = 1.+.042*np.sin(3*a)+.15*pinch*h**2*shape
        p[:, 0] = x*r*1.07 + h**2*.004*np.sin(phase)
        p[:, 1] = y*r*.93 + h**2*.005*np.cos(phase)
        p[:, 2] += (.002*np.sin(4*a)+.003*pinch)*h**2*shape
        c[:, :3] *= (.79+.22*h+.18*h*pinch)[:, None]
        p[:] = at + size*p
    rod(k, at+.047*size*Z, at+.060*size*Z, .012*size, FLESH, 13)


def spiral(k, at, size, phase):
    # A strip of the same fruit rolled into the dough. Push the seam down
    # into the risen surface, washing the orange colour onto one lip only.
    start = len(k.parts)
    profile = [(0., .034), (.007, .045), (.022, .047), (.035, .046)]
    for r in np.linspace(.044, .003, 16):
        profile.append((.054-.014*(r/.044)**2, r))
    turned(k, (0, 0, 0), Z, profile, DOUGH, 26)
    for p, _, _, _, c in k.parts[start:]:
        x, y, z = p.T
        a = np.arctan2(y, x)+phase
        r = np.hypot(x, y)
        seam = np.sin(a+r*354+.24*np.cos(a*2))
        depth = np.clip((z-.026)*63, 0, 1)*np.clip((r-.003)*110, 0, 1)
        valley = depth*np.exp(-4.3*(1-seam))
        p[:, 2] += (.0017*np.sin(a*3)*depth-.006*valley)
        p[:, 0] *= 1.05+.035*np.sin(3*a)
        c[:, :3] += valley[:, None]*(srgb('ba501b')-c[:, :3])
        c[:, :3] *= np.clip(.74+z*6, .75, 1.06)[:, None]
        p[:] = at + size*p


def steamer(k):
    base = np.array([.008, -1.058, -.141])
    turned(k, base, Z, [(0, .090), (.007, .111), (.017, .131), (.078, .141),
           (.084, .145), (.089, .144), (.092, .139), (.088, .135),
           (.056, .130), (.051, .119)], COPPER, 44)
    band(k, base+.024*Z, Z, .136, .008, .016, SCALE, 40)
    band(k, base+.086*Z, Z, .146, .006, .005, SOLDER, 44)
    # The cover is off. A woven insert over the steaming space.
    rod(k, base+.049*Z, base+.054*Z, .128, DARK, 36)
    for j in range(-7, 8):
        length = 2*np.sqrt(.126**2-(.016*j)**2)
        plank(k, base+[.016*j, 0, .056], (.014, length, .005), HONEY, .001)
    for x, y, r, phase in ((-.045, -.048, 1.08, .2), (.060, -.021, .94, 1.7),
                             (-.019, .064, .80, 3.)):
        bake = spiral if r > .85 else roll
        bake(k, base+[x, y, .058], r, phase)
    for s in (-1, 1):
        bend(k, [base+[x, y*s, .061] for x, y in ((-.047, .123), (-.043, .151),
                 (0, .165), (.043, .151), (.047, .123))], .0065, SCALE, 9)
        for x in (-.047, .047):
            rod(k, base+[x, s*.117, .061], base+[x, s*.136, .061], .011, COPPER, 10)
    # The family's smallest share has a loose fold still out on the board.
    roll(k, np.array([.110, -.814, -.111]), .66, 4.)


def board(k):
    # Plane marks and knife cuts along one arris. Cut into the board instead
    # of laying dark polygons on the surface.
    marks = [-.803, -.784, -.683, -.677, -.624, -.517, -.485]
    line = np.sort(np.r_[np.linspace(-.865, -.380, 24),
                         (np.array(marks)[:, None]+[-.002, 0., .002]).ravel()])
    wound = np.isin(line, marks)
    depth = (.0015+.001*np.sin(74*line))*wound
    # Along Y: the ring goes from the heel over the near lip, down the back.
    outline = [(-.137, -.141), (-.145, -.136), (-.145, -.117), (-.140, -.111),
               (-.075, -.111), (.164, -.111), (.173, -.119), (.173, -.134),
               (.166, -.141), (-.137, -.141)]
    p = np.zeros((len(line), len(outline), 3))
    p[:, :, 1] = line[:, None]
    p[:, :, [0, 2]] = np.array(outline)
    p[:, 2:4, 0] += depth[:, None]
    p[:, 3:5, 2] -= depth[:, None]*[1., .42]
    density = .91+.08*np.sin(line*191.)+.04*np.cos(line*72.)
    for j in range(len(outline)-1):
        face_uv = np.stack(np.meshgrid([0., .32], line*2.2), -1)
        light = density[:, None]*[.95, 1.13]
        if j in (2, 3, 4):
            light[wound] *= .45
        if j == 4:
            # Flour left where the little bun was folded. Two fingers drew
            # the last of the filling together on the way back to the pan.
            q = np.linspace(0, 1, 23)
            field = p[:, j:j+1]*(1-q[None, :, None])+p[:, j+1:j+2]*q[None, :, None]
            x, y = field[:, :, :2].transpose(2, 0, 1)
            flour = np.exp(-((x-.091)/.078)**2-((y+.799)/.053)**2)
            for i in (.055, .074):
                flour *= 1.-.91*np.exp(-((x-i-.021*np.sin(y*31))/.008)**2)
            uv = np.stack(np.meshgrid(q, line*2.2), -1)
            tint = light[:, :1]*(1-q)+light[:, 1:]*q
            k.add(field, mesh.grid(*x.shape)[:, ::-1], HONEY, uv, tint)
            c = k.parts[-1][-1]
            dust = flour*(.43+.13*np.cos(x*213+y*331))
            c[:, :3] += dust.reshape(-1, 1)*(srgb('f6e1ba')-c[:, :3])
        else:
            k.add(p[:, j:j+2].copy(), mesh.grid(len(line), 2)[:, ::-1], HONEY, face_uv, light)
    # End grain: include every cut along the top using a central fan.
    for j in (0, -1):
        end = np.vstack((p[j, :4], field[j], p[j, 6:-1], [.015, line[j], -.126]))
        count = len(end)-1
        t = np.array([(count, i, (i+1) % count) for i in range(count)])
        k.add(end, t if j else t[:, ::-1], OAK, end[:, [0, 2]]*4)


def fruit(k, at, whole=False):
    start = len(k.parts)
    crown = [(.079, .062), (.097, .054), (.116, .027), (.114, .012)] if whole else [(.058, .063)]
    turned(k, at, Z, [(0, .021), (.011, .043), (.032, .057), (.052, .063)]+crown, RIND, 32)
    for p, _, _, _, c in k.parts[start:]:
        x, y, z = (p-at).T
        a = np.arctan2(y, x)
        p[:, :2] += np.stack([x, y], -1)*(.037*np.sin(5*a+8*z))[:, None]
        c[:, :3] *= (.87+.29*np.cos(a+1.6)+.092*np.sin(a*7-z*38))[:, None]
    if whole:
        # A first turn of rind has come away from the crown.
        stain(k, start, PITH, lambda x, y, z: (z-at[2]-.083)*58+.48*np.cos(62*y+31*x))
        rod(k, at+.104*Z, at+[.007, -.002, .123], .0028, DARK, 8)
        band(k, at+.113*Z, Z, .016, .009, .004, ('66622f', .65, .0, .42), 12)
        return
    # Pale pith between the orange peel and wet lobes. Cream pips sit in
    # a bruised centre, high enough to catch a glancing reflection.
    rod(k, at+.057*Z, at+.059*Z, .059, PITH, 36)
    rod(k, at+.058*Z, at+.060*Z, .050, FLESH, 36)
    for j in range(9):
        a = j*2*np.pi/9+.08*np.sin(j)
        u = np.cos(a)*X+np.sin(a)*Y
        rod(k, at+.0597*Z, at+.0597*Z+.051*u, .0014, PITH, 6)
        if j in (0, 2, 3, 5, 8):
            turned(k, at+.060*Z+.016*u, u, [(-.006, .001), (0, .003), (.004, .001)], SLIP, 8)
    rod(k, at+.059*Z, at+.061*Z, .010, PITH, 14)


def paring(k):
    board(k)
    fruit(k, np.array([.049, -.669, -.112]))
    fruit(k, np.array([.063, -.505, -.112]), True)
    # A thin curl on the cut edge; the tail disappears into its own shadow.
    q = np.linspace(0, 1, 52)
    a = q*10.4
    r = .053-.042*q
    p = np.stack([-.045+r*np.cos(a), -.779+r*np.sin(a), -.101+q*0], axis=1)
    around = np.stack([np.cos(a), np.sin(a), q*0], axis=1)
    low = p-.011*Z
    high = p+(.017+.005*np.sin(3*a))[:, None]*Z
    offset = .002*around
    ring = np.stack((low+offset, high+offset, high-offset, low-offset, low+offset), 1)
    uv = np.stack(np.meshgrid([0., .13], a*.2), -1)
    strip = mesh.grid(len(a), 2)
    for j, color in enumerate((RIND, GOLD, PITH, GOLD)):
        k.add(ring[:, j:j+2].copy(), strip, color, uv)
    for j in (0, -1):
        end = ring[j, :4] if not j else ring[j, 3::-1]
        face(k, end, GOLD, np.array([[0, 0], [0, .17], [.024, .17], [.024, 0]]))
    # A riveted knife left at a slight angle to the scores.
    start = len(k.parts)
    plank(k, (-.098, -.498, -.102), (.033, .144, .019), DARK, .008)
    for y in (-.449, -.536):
        rod(k, (-.098, y, -.109), (-.098, y, -.092), .0045, SOLDER, 12)
    plank(k, (-.098, -.559, -.102), (.034, .017, .0195), COPPER, .004)
    # Narrow forged blade, rounded belly and bright cut bevel.
    blade = np.array([[-.118, -.559], [-.118, -.702], [-.107, -.694],
                      [-.092, -.675], [-.082, -.642], [-.082, -.559]])
    tip = np.column_stack((blade, np.full(len(blade), -.107)))
    face(k, tip[::-1], SCALE, blade[::-1]*6)
    face(k, tip+.004*Z, SOLDER, blade*6)
    for i in range(len(tip)):
        a, b = tip[i-1], tip[i]
        face(k, np.array([a, b, b+.004*Z, a+.004*Z]), SOLDER if i else BLACK,
             np.array([[0, 0], [1, 0], [1, .2], [0, .2]]))
    k.turn(np.array([-.098, -.559, -.102]), (1.55, 0, 6), start)


def cups(k):
    # The cup that needs two hands sits between two worn ones. Its second
    # ear has been replaced in a different clay.
    for i, (x, y, height, angle) in enumerate(((.282, .496, .108, 27),
                                              (.224, .665, .070, -7),
                                              (.363, .836, .112, -21))):
        start = len(k.parts)
        origin = np.array([x, y, .341])
        color = CLAY if i == 1 else ('447369', .41, .0, .39)
        size = height/.11
        profile = [(0, .032), (.006, .034), (.012, .032), (.018, .039), (.043, .048),
                   (.080, .050), (.100, .049), (.106, .052), (.110, .050), (.110, .045),
                   (.106, .044), (.080, .043), (.049, .042), (.021, .034), (.016, .025)]
        turned(k, origin, Z, np.array(profile)*size, color, 28)
        stain(k, start, SLIP, lambda a, b, z: (z-.341-size*.090+.004*np.cos(b*99))*85/size)
        band(k, origin+size*.078*Z, Z, size*.051, size*.003, .004, SLIP, 28)
        for s in ((-1, 1) if i == 1 else (-1,) if i == 0 else (1,)):
            path = [(0, s*r, z) for r, z in ((.043, .090), (.072, .091), (.085, .066),
                                              (.071, .044), (.043, .032))]
            bend(k, origin+np.array(path)*size, size*.008, SLIP if s > 0 and i == 1 else color, 10)
        k.turn(origin, (0, 0, angle), start)


def towel(k):
    # A striped wiping cloth hangs double over a peg bar. Model the fold,
    # the dark narrow selvedges and the difference in length between tails.
    x, y, z = -.144, -.778, -.238
    rod(k, (x, y-.158, z), (x, y+.158, z), .010, HONEY, 14)
    for s in (-1, 1):
        rod(k, (x-.012, y+.143*s, z), (-.102, y+.143*s, z), .011, SCALE, 12)
    a = np.linspace(-np.pi/2, np.pi/2, 10)
    u = np.linspace(-1., 1., 21)
    line = np.vstack((np.column_stack((a*0-.012, np.linspace(-.285, -.017, 10))),
                      np.column_stack((.012*np.sin(a), .012*np.cos(a))),
                      np.column_stack((a*0+.012, np.linspace(-.017, -.147, 10)))))
    xx, zz = line.T
    fold = np.maximum(0, -zz/.285)[:, None]
    path = np.empty((len(xx), len(u), 3))
    path[:, :, 0] = x+xx[:, None]+fold*(.013*np.sin(10*u+fold)+.007*np.cos(5*u))
    path[:, :, 1] = y+.112*u+.019*fold+.012*u*fold
    path[:, :, 2] = z+zz[:, None]+fold*(.010*np.sin(7*u)-.015*u)
    normal = np.cross(np.gradient(path, axis=0), np.gradient(path, axis=1))
    normal /= np.linalg.norm(normal, axis=-1)[:, :, None]
    outside, inside = path+.0027*normal, path-.0027*normal
    uv = np.stack(np.meshgrid(u*.58, np.linspace(0, 2.2, len(xx))), -1)
    tri = mesh.grid(len(xx), len(u))
    light = (.91+.1*np.cos(10*u+fold))
    for side, faces in ((outside, tri), (inside, tri[:, ::-1])):
        k.add(side, faces, LINEN, uv, light)
        c = k.parts[-1][-1].reshape(len(xx), len(u), 4)
        c[:, [1, 3, 17, 19], :3] = srgb('60817a')
        c[[1, 3, -2], :, :3] *= [.82, .44, .29]
    for i in (0, -1):
        strip = mesh.grid(len(xx), 2)
        k.add(np.stack((outside[:, i], inside[:, i]), 1), strip if i else strip[:, ::-1], LINEN, uv[:, :2])
        strip = mesh.grid(len(u), 2)
        k.add(np.stack((outside[i], inside[i]), 1), strip[:, ::-1] if i else strip,
              LINEN, uv[:2].transpose(1, 0, 2))


def stores(k):
    # Mixing bowl and the small covered jar of salt on the airing shelf.
    origin = np.array([.062, -.996, -.744])
    turned(k, origin, Z, [(0, .061), (.013, .063), (.033, .096), (.069, .124),
           (.122, .138), (.134, .143), (.143, .140), (.143, .130),
           (.118, .126), (.074, .114), (.044, .093), (.020, .054)], CLAY, 32)
    band(k, origin+.133*Z, Z, .145, .006, .009, SLIP)
    band(k, origin+.112*Z, Z, .138, .008, .004, SLIP)
    rod(k, origin+.025*Z, origin+.060*Z, .105, DOUGH, 32)
    origin = np.array([.019, -.553, -.744])
    turned(k, origin, Z, [(0, .053), (.008, .059), (.044, .073), (.116, .072),
           (.149, .048), (.160, .048), (.164, .053)], SCALE, 24)
    turned(k, origin, Z, [(.162, .045), (.167, .058), (.176, .055), (.185, .015),
           (.192, .012), (.20, .018), (.205, .016)], OAK, 24)
    band(k, origin+.156*Z, Z, .052, .006, .009, HONEY, 24)
    # A stained stirring paddle hanging by a string loop on the end hook.
    rod(k, (-.149, -1.087, -.223), (-.098, -1.087, -.223), .007, SCALE, 10)
    rod(k, (-.151, -1.087, -.223), (-.151, -1.087, -.208), .006, SCALE, 10)
    bend(k, [(-.14, -1.087+dy, z) for dy, z in ((-.005, -.274), (-.013, -.231),
             (-.007, -.216), (.007, -.216), (.013, -.231), (.005, -.274))], .0029, DARK, 8)
    turned(k, (-.14, -1.087, -.266), -Z, [(0, .009), (.014, .012),
           (.095, .008), (.206, .012), (.231, .015)], HONEY, 14)
    start = len(k.parts)
    turned(k, (-.14, -1.087, -.475), -Z, [(0, .014), (.027, .028),
           (.054, .036), (.081, .033), (.106, .020), (.109, .008)], OAK, 16)
    for p, _, _, _, c in k.parts[start:]:
        p[:, 0] = -.14+.38*(p[:, 0]+.14)
        c[:, :3] *= np.clip(1.37+10*(p[:, 2:3]+.50), .51, 1.17)
    towel(k)
    cups(k)
