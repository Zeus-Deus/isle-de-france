"""The fourth draught. Drying court in Glass Row, FWeir metres.

wind_court.py OUT. Bed and rack stay at survey zero. The basket and rind
share DOCK; pull them together along +X. Turn the sail about X before
translating to AXIS. Nothing here changes the walkable floor or the lights.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, mesh
from hardware import Kit
from hearth_stock import X, Y, Z, plank, face, turned, rod, band, bend, stain
import rind


DOCK = np.array([74.66, -14.73, 1.385])
AXIS = np.array([74.985, -14.01, 2.214])
BASE = np.array([74.44, -14.73, 0.])
ELM = ('835437', .62, 0., .64)
OLD = ('4c312a', .73, 0., .70)
LIGHT = ('bd8953', .54, 0., .57)
BRASS = ('dc994a', .39, .61, .32)
BRONZE = ('936039', .48, .62, .52)
BLOOM = ('4e8378', .63, .28, .63)
VERDIGRIS = ('345553', .69, .28, .71)
PITCH = ('272b29', .69, .24, .61)
# Alpha is a categorical finish in M_Spillway, not a roughness.
FIRED = ('814334', .5, 0., 0.)
EMBER = ('ad6041', .5, 0., 0.)
ASH = ('453230', .5, 0., 0.)
SKIRT = ('514640', .1, 0., 0.)
JADE = ('43746b', .7, 0., 0.)


def pierced(k, at, u, v, size, bore, depth, colour, rng, faceplate=False):
    """One fireclay through-tile: two rolled arrises and a burned bore.
    Start on the outside and return through the hole. No painted dots.
    """
    theta = np.arange(16 if faceplate else 8)*2*np.pi/(16 if faceplate else 8)
    oval = np.column_stack((np.cos(theta), np.sin(theta)))
    block = oval/np.abs(oval).max(1)[:, None]*size
    hole = oval*bore
    n = len(oval)
    if faceplate:
        hole[:, 1] += .012*np.cos(theta)**2
    rim = np.cross(u, v)
    rows = [(block, -depth, .59), (block, -.005, .92), (block*.951, 0, 1.18),
            (hole*(1.09 if faceplate else 1.23), 0, 1.), (hole, -.006, .75), (hole*.97, -depth, .37)]
    weather = rng.uniform(.86, 1.09, n)*rng.uniform(.8, 1.06)
    p = [at+points @ np.array([u, v])+h*rim for points, h, light in rows]
    for i, (_, _, gain) in enumerate(rows):
        pair = np.stack((p[i-1], p[i]))[:, np.arange(n+1) % n]
        shade = np.outer([rows[i-1][2], gain], np.r_[weather, weather[0]])
        uv = np.stack(np.meshgrid(np.linspace(0, 1, n+1), [0., .3]), -1)
        k.add(pair, mesh.grid(2, n+1)[:, ::-1], colour, uv, shade)


def bed(k):
    rng = np.random.default_rng(358)
    for s in (-1, 1):
        y = s*.56
        # Two independent castings, each with a blind back and an open throat.
        plank(k, (0, y, .35), (.995, 1.115, .078), SKIRT, .013)
        plank(k, (0, y, .406), (.951, 1.105, .055), FIRED, .009)
        plank(k, (-.44, y, .563), (.085, 1.08, .305), ASH, .007)
        for side in (-1, 1):
            edge = y+side*.519
            plank(k, (.014, edge, .565), (.932, .078, .31), FIRED, .009)
            # Leave a 2 mm joint between the two inner lips and their tiles.
            inner = side == -s
            plank(k, (0, edge, .741), (.97, .080 if inner else .090, .096), EMBER, .010)
            for i in range(3):
                # Keep the same bevel direction even on the narrower inner tiles.
                plank(k, (.467, edge, .464+.086*i), (.045, .080 if inner else .084, .081),
                      JADE, .006, axis=1)
        for i in (-1, 0, 1):
            center = y+i*.321
            pierced(k, (.458, center, .551), Y, Z, [.160, .128], [.132, .088],
                    .078, FIRED if i else EMBER, rng, True)
            if i:
                for j in range(3):
                    plank(k, (.433, center, .508+j*.053), (.061, .284, .018), ASH,
                          .005, turn=(0, 18+(i*s)*6, 0))
            else:
                for side in (-1, 1):
                    rod(k, (.43, center+side*.079, .465), (.43, center+side*.079, .66), .011, ASH)
        plank(k, (.44, y, .703), (.103, 1.09, .069), ASH, .008)
        for sign in (-1, 1):
            plank(k, (sign*.439, y, .758), (.078, .99, .064), FIRED, .007)
        plank(k, (.485, y, .734), (.033, 1.104, .03), JADE, .004)
        # Narrow ribs just under the edges support the loose fluted tiles.
        for i in range(7):
            plank(k, ((i-3)*.134, y, .708), (.024, 1.018, .046), ASH, .004)
        for i in range(6):
            for j in range(8):
                at = ((i-2.5)*.134, s*(.14+j*.12), .789)
                colour = FIRED if (i, j, s) in ((4, 3, 1), (2, 2, -1)) else ASH
                pierced(k, at, X, Y, [.0663, .0592], [.034, .032], .063, colour, rng)


def timber(k, at, size, axis, rng, hue=ELM):
    # Slit long grain around the high arrises. Streaks die out before the
    # end grain; blackening rises from the salt/damp face at the foot.
    a, b, d = np.roll(size, -axis-1)*.5
    u, v, w = np.roll(np.eye(3), -axis-1, axis=0)
    cut = .006
    rim = np.array([[-a+cut, -b], [a-cut, -b], [a, -b+cut], [a, b-cut],
                    [a-cut, b], [-a+cut, b], [-a, b-cut], [-a, -b+cut]])
    ring = at+rim @ [u, v]
    ends = []
    along = np.linspace(-d, d, 25)
    starts = len(k.parts)
    for i in range(8):
        line = ring[i-1]+np.outer(along, w)
        q = ring[i]-ring[i-1]
        value = rng.uniform(.89, 1.06) if i % 2 else rng.uniform(1.11, 1.34)
        across = np.linspace(0, 1, 7 if i % 2 else 2)
        shade = rng.uniform(.85, 1.08, (len(line), len(across)))*value
        uv = np.stack(np.meshgrid(across*np.linalg.norm(q)*9, along), -1)
        surface = line[:, None, :]+across[None, :, None]*q
        ends.append(surface[[0, -1], :-1])
        if i % 2:
            a, b = np.meshgrid(across, along)
            grain = a+.06*np.cos(5*b+i)+.022*np.sin(16*b)
            wash = np.exp(-((b+.32-.07*np.sin(9*a+i))/.17)**2)
            shade *= 1.-.11*np.sin(27*grain+i)-.44*wash
        k.add(surface, mesh.grid(len(line), len(across))[:, ::-1], hue, uv, shade)
    stain(k, starts, OLD, lambda x, y, z: .89*np.exp(-((z-.83)/.18)**2)+.55*np.exp(-((z-2.12)/.1)**2))
    for sign, border in zip((-1, 1), np.concatenate(ends, axis=1)):
        p = np.vstack((at+sign*w*d, border[::sign]))
        i = np.arange(1, len(p))
        tri = np.stack((i*0, i, np.roll(i, -1)), 1)
        k.add(p, tri, hue, (p-at) @ np.stack((u, v), 1)*6, .68)


def frame(k):
    rng = np.random.default_rng(471)
    for x in (-.37, .36):
        timber(k, (x, 0, .836), (.105, 2.29, .102), 1, rng, OLD)
        timber(k, (x, 0, 2.094), (.108, 2.322, .124), 1, rng)
        for i, y in enumerate((-1.08, -.36, .36, 1.08)):
            timber(k, (x, y, 1.468), (.078, .074, 1.274), 2, rng, OLD if i == 0 else ELM)
            for z in (.914, 2.007):
                plank(k, (x, y, z), (.086, .083, .047), VERDIGRIS, .005, axis=2)
                if x > 0:
                    rod(k, (x+.036, y, z), (x+.049, y, z), .012, BRASS, 8)
            if x > 0:
                for j in range(5):
                    z = rng.uniform(1., 1.87)
                    length = rng.uniform(.07, .235)
                    plank(k, (x+.038, y+rng.uniform(-.027, .027), z),
                          (.003, rng.uniform(.0018, .0043), length), OLD if j % 3 else LIGHT, .0005)
    # Slant louvres protect the back. A few have been taken down for air.
    for i in range(11):
        if i not in (2, 3, 7):
            plank(k, (-.421, .005, .919+i*.111), (.025, 2.19, .092),
                  ELM if i % 4 else OLD, .004, turn=(0, -23, 0))
    for y in (-1.08, -.36, .36, 1.08):
        # House the lower ties just below the top of the sill.
        for z in (.850, 2.112):
            plank(k, (0, y, z), (.817, .075, .068), OLD, .007)
        for s in (-1, 1):
            rod(k, (s*.367, y, 1.83), (s*.151, y, 2.1), .023, ELM, 8)
    for s in (-1, 1):
        for i in range(6):
            plank(k, (-.012, s*1.123, 1.01+i*.185), (.801, .021, .081),
                  LIGHT if i == 2 and s == 1 else ELM, .005, turn=(s*24, 0, 0))
    for bay, heights in ((-.72, (.983, 1.273)), (0., (1.061, 1.356, 1.804)),
                         (.72, (1.06, 1.33, 1.843))):
        for h in heights:
            for s in (-1, 1):
                y = bay+s*.302
                # Extend only the end grain 2 mm under the bronze nose;
                # keep the entire wear strip as the tray's bearing surface.
                plank(k, (-.007, y, h-.026), (.756, .084, .046), ELM, .005)
                plank(k, (.013, y-.018*s, h-.004), (.712, .037, .008), LIGHT, .002)
                # Burnished front of the runner and a square mortice peg.
                plank(k, (.366, y, h-.024), (.015, .072, .029), BRONZE, .004)
                rod(k, (.37, y, h-.024), (.378, y, h-.024), .006, BRASS, 8)
    for s in (-1, 1):
        plank(k, (.012, s*.319, 1.361), (.71, .012, .04), VERDIGRIS, .003)
        plank(k, (.007, s*.285, 1.363), (.024, .061, .038), BRONZE, .004)


def stores(k):
    # A shallow older sieve, a nearly full one and an abandoned bottom flat.
    rng = np.random.default_rng(312)
    for y, h, stop, count in ((-.72, .983, .408, 2), (.72, 1.33, .29, 4),
                              (.72, 1.843, .366, 3), (-.72, 1.273, .312, 0)):
        for s in (-1, 1):
            plank(k, (stop-.32, y+s*.285, h+.018), (.64, .04, .041), OLD, .004)
            plank(k, (stop-.32+s*.30, y, h+.026), (.033, .606, .046), ELM, .005)
        for i in range(10):
            plank(k, (stop-.066-i*.055, y, h+.028), (.049, .567, .012),
                  LIGHT if i % 4 else ELM, .002)
        for i in range(count):
            x = stop-.121-.055*(i % 2)
            rind.scroll(k, rng, (x, y-.19+.125*i, h+.034), rng.uniform(.046, .056), True)
        rod(k, (stop-.002, y-.063, h+.026), (stop-.002, y+.063, h+.026), .01, BLOOM)
    # The last cut has been hung up to free a runner. Loop it over a
    # removable dowel, with unequal tails and shrunken, curled edges.
    rod(k, (.355, -1.154, 1.907), (.355, -.315, 1.907), .015, LIGHT, 14)
    for j, v in enumerate((-.975, -.920, -.831, -.74, -.684, -.627, -.503)):
        a = np.linspace(0, np.pi, 17)
        tail = np.linspace(.05, 1, 20)
        length = rng.uniform(.212, .425)
        dx = .018+.031*tail+.016*tail**2*np.sin(tail*8+j)
        x = .355+np.r_[-dx[::-1], -.018*np.cos(a), dx]
        y = v+.009*np.r_[tail[::-1], np.zeros_like(a), -tail]*np.cos(np.arange(len(x))*.29+j)
        z = 1.907+np.r_[-(.49-length*.6)*tail[::-1], .018*np.sin(a), -length*tail]
        path = np.column_stack((x, y, z))
        out = mesh.unit(np.cross(np.gradient(path, axis=0), Y))
        wide = mesh.unit(np.cross(out, np.gradient(path, axis=0)))
        twist = np.r_[tail[::-1], np.zeros_like(a), tail][:, None]*np.sin(j+z[:, None]*14)
        wide, out = wide*np.cos(twist)+out*np.sin(twist), out*np.cos(twist)-wide*np.sin(twist)
        rind.ribbon(k, path, wide, out, .013+.003*np.cos(53*z)+.002*np.sin(j),
                    ('d18832' if j % 3 else 'ae5d21', .61, 0., .53), .0045, True)
    for y in (-1.133, -.324):
        band(k, (.355, y, 1.907), Y, .023, .01, .019, BRONZE, 12)


def mending(k):
    # A slipped paring, already dark on the hot bridge between flues.
    rind.scroll(k, np.random.default_rng(59), (.122, -.216, .789), .042, True)
    # The split jamb was fished with a piece of scrap brass. A turn of
    # wet bast keeps the repair tight. The tails are still on it.
    x, y = .36, -1.08
    plank(k, (x+.040, y, 1.39), (.013, .059, .312), BRONZE, .004, turn=(3, 0, 0))
    for z, dy in ((1.262, .013), (1.312, -.009), (1.494, -.006), (1.521, .002)):
        turned(k, (x+.042, y+dy, z), X, [(-.008, .009), (.005, .012),
                                          (.01, .010), (.012, .006)], BRASS, 8)
    for i, z in enumerate((1.343, 1.355, 1.369, 1.403, 1.415, 1.427)):
        # Bent twine follows an octagon around the square upright.
        path = np.array([[.048, -.032, .003], [.036, -.041, .002],
                         [-.031, -.041, 0], [-.042, -.031, 0], [-.042, .029, 0],
                         [-.032, .041, 0], [.031, .041, 0], [.048, .032, -.001]])
        side = mesh.unit(np.cross(np.roll(path, -1, 0)-np.roll(path, 1, 0), Z))
        a = np.arange(8)[None, :, None]*np.pi/4
        coil = path[:, None, :]+.0047*(side[:, None, :]*np.cos(a)+Z*np.sin(a))
        uv = np.stack(np.meshgrid(np.linspace(0, .3, 9), np.arange(9)*.26), -1)
        k.add(coil[np.arange(9) % 8][:, np.arange(9) % 8]+[x, y, z], mesh.grid(9, 9),
              rind.REED if i < 3 else rind.THREAD, uv)
    for sign in (-1, 1):
        bend(k, [(.409, y-.021+sign*.006, 1.405), (.431, y-.018+sign*.011, 1.362),
                 (.441, y+sign*.014, 1.302+sign*.014), (.442, y+sign*.018, 1.239+sign*.027),
                 (.44, y+sign*.035, 1.173+sign*.043)], .0053, rind.THREAD, 8, 5)
    # Old cup stains punched into the broad timber fascia by a succession
    # of small clamps. Their jaw pads are in different states of repair.
    for n, y in enumerate((-.92, -.793, -.713, -.205, .222)):
        width = .019 if n % 2 else .025
        band(k, (.415, y, 2.084), X, width, .004, .008, OLD, 14)
        if n in (1, 4):
            turned(k, (.415, y, 2.084), X, [(-.011, .012), (.012, .014),
                                           (.023, .019), (.028, .016)], BLOOM, 12)


def hood(k):
    # Swept hipped flue with a ridge slot. Each course laps the one below;
    # stagger the seams and kick out the leading edge to shed condensate.
    rng = np.random.default_rng(330)
    for side in (-1, 1):
        plank(k, (.399*side-.012, 0, 2.162), (.068, 2.394, .049), VERDIGRIS, .009)
        rod(k, (.415*side-.012, -1.203, 2.175), (.415*side-.012, 1.203, 2.175), .015, BRASS, 14)
        for i in range(4):
            x = side*(.382-i*.082)-.012
            h = 2.232+i*.132
            l = 1.196-i*.048
            edges = np.linspace(-l, l, 10-i % 2)
            edges[1:-1] += rng.uniform(-.041, .041, len(edges)-2)
            # Step the cut back on the upper course around the bell.
            jamb = .473-.004*i
            if side > 0 and i < 2:
                edges = np.r_[edges[edges < .416], jamb, .967+.004*i, edges[edges > 1.045]]
            for a, b in zip(edges, edges[1:]):
                if side > 0 and i < 2 and a == jamb:
                    continue
                col = (BLOOM, BRONZE, VERDIGRIS, BRONZE)[rng.integers(4)]
                first = len(k.parts)
                plank(k, (x, (a+b)*.5, h), (.022, b-a-.002, .179), col, .005,
                      axis=1, turn=(0, -side*31.85, 0))
                stain(k, first, VERDIGRIS, lambda x, y, z: .67*(z < h))
                # The rolled bead overhangs one end and stops short at the other.
                rod(k, (x+side*.046, a, h-.074), (x+side*.046, b-.003, h-.074),
                    .009, BRONZE if i % 2 else BRASS, 8)
        for j in range(5):
            z = 2.214+j*.101
            plank(k, (-.012, side*(1.145-.036*j), z),
                  (.832-.122*j, .021, .113), BLOOM if j % 2 else VERDIGRIS, .006,
                  turn=(side*20, 0, 0))
        plank(k, (.095*side-.012, 0, 2.713), (.051, 2.16, .055), VERDIGRIS, .007)
        for y in (-.97, -.5, .47, .98):
            rod(k, (.093*side-.012, y, 2.697), (.093*side-.012, y, 2.798), .013, BRONZE)
        # Stagger the two folded ridge ends under the brass spine.
        plank(k, (.067*side-.012, 0, 2.804), (.164, 2.272 if side > 0 else 2.28, .024), BRONZE, .005,
              turn=(0, side*15, 0))
    rod(k, (-.012, -1.144, 2.821), (-.012, 1.144, 2.821), .014, BRASS, 12)


def journal(k):
    seat = AXIS-BASE
    # Open bell over the high side, brass lip and two offset knee brackets.
    turned(k, seat, X, [(-.144, .249), (-.075, .236), (.034, .242), (.047, .239),
                        (.047, .226), (.029, .224), (-.076, .219), (-.144, .236)], VERDIGRIS, 48, True)
    for x, r in ((-.116, .248), (.036, .246)):
        band(k, seat+X*x, X, r, .01, .012, BRASS, 48)
    for s in (-1, 1):
        rod(k, seat+[-.198, s*.31, -.114], seat+[-.012, s*.224, -.067], .018, BRONZE)
        rod(k, seat+[-.19, s*.315, -.114], seat+[-.122, s*.187, .147], .013, BLOOM)
        plank(k, seat+[-.211, .241*s, .113], (.178, .019, .27), VERDIGRIS, .005)
        rod(k, seat+[-.206, .31*s, -.119], seat+[-.098, .239*s, -.038], .022, BRASS, 10)
    plank(k, seat+[-.22, 0, .246], (.198, .50, .018), VERDIGRIS, .004, turn=(0, 5, 0))
    band(k, seat-X*.083, X, .031, .019, .042, BRASS, 32)
    for angle in np.arange(3)*2*np.pi/3+.38:
        n = Y*np.cos(angle)+Z*np.sin(angle)
        rod(k, seat-.084*X+.025*n, seat-.084*X+.231*n, .009, BRONZE, 10)


def wheel(k):
    rod(k, (-.131, 0, 0), (.064, 0, 0), .010, BRONZE, 24)
    turned(k, (0., 0., 0.), X, [(-.136, .016), (-.133, .019), (-.124, .019),
                                  (-.121, .016)], BRASS)
    turned(k, (0., 0., 0.), X, [(-.044, .021), (-.021, .032), (.014, .034),
                                  (.037, .025), (.042, .016)], VERDIGRIS, 28)
    turned(k, (0., 0., 0.), X, [(.036, .022), (.049, .024), (.058, .017),
                                  (.068, .009)], BRASS, 16)
    # Delicate cambered leaves. A longer single patched tip is the witness.
    for i in range(7):
        a = .97+i*2*np.pi/7
        r = Y*np.cos(a)+Z*np.sin(a)
        t = np.cross(r, X)
        rows = []
        for f, width in ((0, .009), (.22, .022), (.55, .038), (.82, .046), (.94, .037), (1., .013)):
            center = r*(.025+(.178 if not i else .163)*f)+t*(.048*f*f)
            row = []
            for side, thickness in ((-1, -1), (0, -1), (1, -1), (1, 1), (0, 1), (-1, 1)):
                row.append(center+t*side*width+X*(side*width*(.63-f*.25)+.005*abs(side)*f+.002*thickness))
            rows.append(row)
        p = np.array(rows)
        # t cross X = -r. Reverse section order for outward normals.
        p = p[:, ::-1]
        colour = ('f7b82f', .43, .14, .31) if not i else ('88b8a2', .53, .24, .45)
        edge = ('ffe6ab', .43, .0, .29) if not i else BRASS
        for j in range(6):
            for a, b in ((0, 4), (4, 5)):
                uv = np.stack(np.meshgrid([0., .1], np.arange(a, b+1)*.2), -1)
                k.add(p[a:b+1, [j-1, j]], mesh.grid(b-a+1, 2)[:, ::-1],
                      edge if j in (0, 3) or a == 4 else colour, uv)
        for j in (0, -1):
            cap = p[j] if j else p[j, ::-1]
            for idx in ([0, 1, 4, 5], [1, 2, 3, 4]):
                face(k, cap[idx], edge, cap[idx] @ np.stack([t, X], 1)*8)


def build(lib):
    base, rack, tray, load, sail = (Kit() for _ in range(5))
    bed(base)
    frame(rack)
    stores(rack)
    mending(rack)
    hood(rack)
    journal(rack)
    wheel(sail)
    rind.basket(tray)
    rind.batch(load)
    for k in (base, rack):
        for p, *_ in k.parts:
            p += BASE
    base.write(lib, 'SM_WindBed', 'M_Spillway')
    rack.write(lib, 'SM_WindRack')
    tray.write(lib, 'SM_PeelTray')
    load.write(lib, 'SM_Rind')
    sail.write(lib, 'SM_WindSail')


if __name__ == '__main__':
    lib = Assets(Path(sys.argv[1]))
    build(lib)
    lib.commit()
