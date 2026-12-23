"""One proved round, in millimetres until the last step. No separate decals."""
import numpy as np
from numpy import exp, sin, cos, pi
from scipy.spatial import Delaunay, cKDTree
from assets import mesh
from hardware import srgb


def mix(a, b, t):
    return a + np.clip(t, 0, 1)[:, None]*(b-a)


def bow(t):
    # The narrow cast web also shows on the old photograph. Both points
    # are off the diameter so that turning the copy over changes the fit.
    return -39+36*t+24*t*t, 15-104*t+85*t*t


def impression(x, y, fleck, bent=True):
    # The foot, the photograph and the physical press share a single die.
    # Find the nearest point on its bow, not the height at the same X.
    t = np.clip((x+39)/60, 0, 1)
    for _ in range(5):
        u, v = bow(t)
        dx, dy = 36+48*t, 170*t-104
        t = np.clip(t+((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy), 0, 1)
    u, v = bow(t)
    web = np.hypot(x-u+.23*fleck, y-v-.17*fleck)/(3.54-.38*t)
    a = np.hypot((x+39+.34*fleck)/13.6, (y-15+.22*fleck)/12.1)
    b = np.hypot((x-21+.39*fleck)/9.3, (y+4+.20*(x-21))/10.8)
    t = np.clip(((x-24)*12-(y+16)*16)/400, 0, 1)
    burr = np.hypot(x-24-12*t+.42*fleck+.64*sin(7*t), y+16+16*t)/(3.85-1.42*t)
    dent = np.maximum(9.7*exp(-2.2*a**3) + 6.7*exp(-1.85*b**3), 2.71*exp(-web**2.6))
    if bent:
        dent += 3.2*exp(-burr**2)
    return dent, np.minimum(np.minimum(a,b),web*.78), burr


def press(x, y, fleck, rng):
    # The second pin, shortened and re-driven towards the middle, still has
    # a torn edge on one side. The entire impression retreats INTO the dough.
    dent, edge, burr = impression(x, y, fleck)
    r = np.hypot(x, y)
    grit = rng.random(len(x))
    ground = np.maximum(0, .22*fleck+.22*sin(.37*x-.19*y)-.23)
    ground *= np.clip((r-67)/9, 0, 1)
    toast = .51+.18*fleck+.12*cos(.09*y-.05*x)+.3*grit-.38*exp(-((r-77)/6)**2)
    pigment = mix(srgb('82411f'), srgb('cf8c4c'), toast)
    pigment = mix(pigment, srgb('622f17'), (grit-.88)*6)
    pigment = mix(pigment, srgb('eac58c'), (.29+.17*fleck)*exp(-((edge-1.10)/.24)**2))
    pigment = mix(pigment, srgb('56270f'), np.minimum(1, dent*.30+.10*exp(-burr**2)))
    return np.maximum(0, dent+ground-.025), pigment


def spring(x, y, h, fleck, rng):
    # The lame ran just under the skin. A dark thin ear lifts on only one
    # bank; the expanding crumb splits again in short transverse fibres.
    s, v = .8*x+.6*y, -.6*x+.8*y
    run = np.clip(1-((s+7)/77)**2, 0, 1)**.72
    cut = v-12+.004*(s+2)**2+.6*fleck+.23*sin(.37*s)
    w = 1.4+run*(9.4+2.3*sin(.11*s)+.64*fleck)
    p = cut/w
    tear = exp(-1.53*p**4)*run
    ear = exp(-((cut-w)/3.4)**2)*run
    salt = rng.normal(0, 1, len(h))
    fibre = sin(.55*s+.27*v+1.4*sin(.26*s)+.62*fleck)
    lift = run*exp(-((cut-w-3)/11)**2)*3.4 + (4.8+.27*salt)*ear
    lift += (-4.2+.49*fibre+.29*salt)*tear
    heat = .21+.57*np.clip((h-48)/42, 0, 1)+.17*fleck+.055*salt+.18*sin(.07*v-.034*s)
    crust = mix(srgb('e8b778'), srgb('9b451c'), heat)
    crust = mix(crust, srgb('60220d'), .66*exp(-((h-8)/7)**2)+.115*salt+.32*exp(-((h-84)/11)**2))
    # Scraps of bench flour stretch into arcs as the skin expands.
    line = np.hypot(x+6, y-3)+1.2*fleck
    flour = .18+.29*sin(.073*x+.45*fleck)*cos(.09*y)+.20*fleck+.145*salt
    flour += .12*np.maximum(0, cos(.72*line+.15*fleck))**3
    flour *= np.clip((h-38)/29, 0, 1)*np.clip((abs(cut)-w)/12, 0, 1)
    crust = mix(crust, srgb('f4dfba'), (flour-.24)*1.23)
    crust = mix(crust, srgb('6c260e'), ear*1.52)
    crumb = mix(srgb('ad6335'), srgb('f6d69d'), .57+.19*fibre+.19*salt)
    crust = mix(crust, crumb, 1.34*tear)
    pits = np.zeros_like(h)
    for along, across, size in ((-53, 2, 1.7), (-41, -1, 2.4), (-38, 2, 1.0),
                                (-12, 4, 1.9), (0, -6, 1.6), (19, 3, 3.),
                                (23, 0, 1.2), (36, 1, 1.4), (47, -1, 1.7)):
        pits += exp(-((s-along+.4*fleck)/size)**2-((cut-across)/(.79*size))**2)
    pit = np.maximum(0, -salt-1.62)
    crust = mix(crust, srgb('53230d'), pit*.69+pits*1.6)
    return lift+(.35*fleck+.13*salt-.33*pit-2.25*pits)*np.clip(h/12, 0, 1), crust


def refine(rows, faces, rng):
    # Redistribute samples along the open score. Keep the border strictly
    # convex so Delaunay returns exactly the original ring at the stitch.
    r, a, h, course = np.concatenate(rows).T
    start = np.flatnonzero((r < 94) & (h > 60))[0]
    r[course == course[start]] = r[start]
    xy = np.column_stack((r[start:]*cos(a[start:]), r[start:]*sin(a[start:])))
    s, v = np.meshgrid(np.arange(-81, 72, 1.22), np.arange(-12, 17, 1.26))
    s += rng.uniform(-.32, .32, s.shape)
    v += 9-.004*(s+2)**2+rng.uniform(-.32, .32, s.shape)
    fine = np.column_stack(((.8*s-.6*v).ravel(), (.6*s+.8*v).ravel()))
    fine = fine[(np.linalg.norm(fine, axis=1) < 90) & (cKDTree(xy).query(fine)[0] > .76)]
    extra = np.linalg.norm(fine, axis=1)
    x, y = fine.T
    t = Delaunay(np.vstack((xy, fine))).simplices + start
    old = np.array(faces)
    triangles = np.vstack((old[old.min(1) < start], t))
    return (np.r_[r, extra], np.r_[a, np.arctan2(y, x)],
            np.r_[h, 34+59*np.sqrt(1-(extra/110)**2)], np.r_[course, np.full(len(x), len(rows))], triangles)


def join(inner, outer):
    # Zipper between two circular courses. Avoid a dense point at the pole.
    a, b = len(inner), len(outer)
    i = j = 0
    while i < a or j < b:
        u, v = inner[i % a], outer[j % b]
        if (j+1)*a <= (i+1)*b:
            j += 1
            yield u, v, outer[j % b]
        else:
            i += 1
            if a > 1:
                yield u, v, inner[i % a]


def bake(lib):
    rng = np.random.default_rng(2163)
    # Cross-section from the centre of the base to the centre of the crown.
    profile = [(0., 0., 1)]
    for r in np.linspace(1.6, 82, 50):
        profile.append((r, 0., min(168, round(3*r)+3)))
    sole = len(profile)
    profile += [(r, h, 168) for r, h in ((85, .27), (88, 1.04), (91, 2.45),
                (93, 4.1), (94, 6), (97, 7.5), (99, 10), (100, 12.6), (103, 16),
                (105, 19.5), (107, 24), (108, 28), (108.5, 32), (108.4, 36),
                (107.9, 40), (107, 44), (105.8, 48), (104, 52), (101.8, 56))]
    for r in np.linspace(99, 1.5, 65):
        profile.append((r, 34+59*np.sqrt(1-(r/110)**2), min(168, round(3.35*r)+3)))
    profile.append((0., 93., 1))
    faces, rows, prev = [], [], None
    offset = 0
    for i, (radius, z, count) in enumerate(profile):
        row = np.arange(count)+offset
        angle = np.arange(count)*(2*pi/count)
        jitter = rng.uniform(-.17, .17, count) if count > 1 else 0.
        angle += jitter*2*pi/count
        rows.append(np.column_stack((radius+.58*jitter, angle, np.full(count, z), np.full(count, i))))
        if prev is not None:
            if i <= sole:
                faces.extend((u, w, v) for u, v, w in join(prev, row))
            else:
                faces.extend(join(row, prev))
        offset += count
        prev = row
    r, a, h, course, t = refine(rows, faces, rng)
    bottom = course < sole
    # Uneven tension from turning under the heel. Do not bend the press bed.
    outside = np.clip((r-72)/22, 0, 1)
    r += outside*(3.52*sin(3*a+.32)+1.7*cos(7*a+.02*h)+.66*sin(13*a+.1*h))
    r += outside*exp(-((h-6)/5)**2)*(1.26*sin(9*a)+.66*cos(24*a))
    x, y = 1.023*r*cos(a), .982*r*sin(a)
    x += .034*h
    y -= .022*h
    fleck = .51*sin(.23*x+.92*sin(.31*y)+.11*h)+.39*cos(.16*y-.29*x+.08*h)+.37*sin(.54*x+.35*y-.16*h)
    h += np.clip(h/18, 0, 1)*(1.64*sin(.047*x+.55*sin(.04*y))+1.05*cos(.079*y+.019*x)+1.8*sin(.031*y))
    pigment = np.empty((len(x), 3))
    h[bottom], pigment[bottom] = press(x[bottom], y[bottom], fleck[bottom], rng)
    rise, pigment[~bottom] = spring(x[~bottom], y[~bottom], h[~bottom], fleck[~bottom], rng)
    h[~bottom] += rise
    p = np.column_stack((x, y, h))*.001
    # Keep one normal across chart boundaries; project each face on its
    # largest plane so neither the rolled foot nor steep score collapses UVs.
    u, v, w = p[t].transpose(1, 0, 2)
    face = mesh.unit(np.cross(v-u, w-u))
    normal = mesh.unit(mesh.accum(len(p), t, face))
    axis = np.argmax(abs(face), 1)
    chart = axis+3*(face[np.arange(len(t)), axis] < 0)
    keys, remap = np.unique((t*6+chart[:, None]).ravel(), return_inverse=True)
    ids, side = divmod(keys, 6)
    # Split the rare acute pore edge rather than let its adjacent ridge
    # drag the shading normal below the surface.
    triangles = remap.reshape(-1, 3)
    local = normal[ids]
    abrupt = (face[:, None]*local[triangles]).sum(2) < .18
    if abrupt.any():
        split = triangles[abrupt]
        triangles[abrupt] = len(ids)+np.arange(len(split))
        used = np.unique(triangles)
        triangles = np.searchsorted(used, triangles)
        ids = np.r_[ids, ids[split]][used]
        side = np.r_[side, side[split]][used]
        local = np.vstack((local, face[np.nonzero(abrupt)[0]]))[used]
    uv = np.take_along_axis(p[ids], (side[:, None]+[1, 2]) % 3, 1)*3.7
    uv[:, 0] *= np.where(side >= 3, -1, 1)
    color = np.column_stack((pigment, .68+.085*fleck))
    finish = np.column_stack((np.zeros(len(p)), .54+.10*fleck))
    lib.add('SM_MarkedLoaf', 'M_SurveyMetal', p[ids], triangles,
            uv=uv, uv1=finish[ids], c=color[ids], n=local)
