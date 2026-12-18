"""Reef slippers and unoccupied fins. Same sole origin and +X forward as
fluke. Author in millimetres, emit in metres with the ankle at (0, 0, .1).
"""
import sys
import numpy as np
from numpy import cos, sin, exp
from assets import Assets, block, mesh
import fluke as die
from fluke import xyz, ring, interp, smooth, paint, mix, unit


# Height, forepart extent, toe eccentricity, breadth correction, ball flare.
# Retain the swimming pattern above the throat; below it, ease the arch in
# on the inside and let the big toe lead the rounded edge of the cap.
_FORE = [(2.6, 148, -5, .76, .07), (4, 156, -6, .82, .11),
         (7, 165, -7, .87, .17), (11, 171, -8, .91, .21),
         (16, 175, -9, .97, .27), (24, 177, -9, 1, .34),
         (32, 173, -9, 1, .36), (40, 160, -8, 1, .32),
         (46, 148, -7, 1, .25), (53, 131, -4, 1, .16),
         (64, 110, -2, 1, .05), (75, 96, 0, 1, 0),
         (85, 82, 0, 1, 0), (96, 66, 0, 1, 0)]


def _upper(z, a, r=0):
    p = die.boot_skin(z, a, r)
    front, drift, scale, flare = interp(_FORE, np.minimum(z, 96))
    opening = smooth((96-z)/13)
    # Hold the heel pattern against the strap; extend only the forepart.
    t = np.maximum(0, cos(a))
    x, y, h = np.moveaxis(p, -1, 0)
    x = x + (front-die.boot_skin(z, 0)[..., 0])*t**1.32*opening
    ball = exp(-((x-114)/52)**2)
    recess = exp(-((x-48)/36)**2)*smooth((59-z)/37)
    inner = smooth((2-y)/22)
    y = (y-2)*(scale+flare*ball)+2
    y += (drift-2)*smooth((x-97)/76)*opening
    y += recess*(inner*8.6-2.7)
    y += (y-2)*.24*exp(-((z-2.6)/5.5)**2)*smooth((x-36)/52)
    y -= 3.2*ball*smooth((x-85)/38)*opening
    # Roll the edges of the sole up to clear the sides of the well.
    y += (1.7-y)*smooth((x-10)/40)*smooth((16-z)/15)*.27
    # Broader toe box than the truncated swim pattern, with a shallower
    # throat on the big-toe side and a bevel below the metatarsal heads.
    spread = smooth((x-103)/57)*smooth((59-z)/17)
    y += (y+5)*.235*spread + 4.1*spread*smooth((y+20)/36)
    y += 1.15*inner*exp(-((x-136)/26)**2)*smooth((62-z)/16)
    y += (2-y)*.062*exp(-((x-90)/30)**2-((z-18)/10)**2)
    y += 5.1*exp(-((z-84)/12)**2)*smooth((x-24)/28)*inner*smooth((96-z)/4)
    y += 2.4*exp(-((x-121)/24)**2-((z-24)/7)**2)*inner
    x -= 1.8*smooth((-x-27)/28)*smooth((35-z)/20)
    return np.where((z >= 96)[..., None], p, xyz(x, y, h))


def _shoe(m):
    z = np.r_[2.6,3,4,5,7,9,10,12,14,16,19,22,25,28,31,33,34,35,37,40,43,46,
              49,51,52,53,55,
              np.arange(58,141,2),144,147,149,150,151][:, None]
    a = ring(72)
    # Grade the cut on the last rather than painting a stepped line over
    # fixed stations. A short rolled lip catches the light on the cap.
    toe = exp(-((cos(a-.13)-1)/.32)**2)
    heel = exp(-((cos(a)+1)/.48)**2)
    rim = 24+18*toe+31*heel+2*sin(3*a)
    fall = np.minimum((z-14)/20, (74-z)/40)
    h = z + np.maximum(0, fall)*(rim-34)
    binding = smooth((cos(a)-.26)/.36)
    roll = 1.22*exp(-((z-33)/1.44)**2)
    roll = roll + .81*exp(-((z-52)/1.61)**2)*binding
    p = _upper(h, a, roll)
    x, y, _ = np.moveaxis(p, -1, 0)
    cap = mix(paint(die.RUBBER), paint(die.HARD), .84*toe)
    c = mix(cap, paint(die.FOAM), smooth(z-34))
    c = mix(c, paint(die.BLACK), smooth((15-z)/2))
    c = mix(c, paint(die.SLATE), smooth((2-abs(z-10))/1.4)*.65)
    c = mix(c, paint(die.GRAPHITE), .62*exp(-((z-33)/.86)**2))
    c = mix(c, paint(die.BLACK), exp(-((z-52)/1.37)**2)*binding)
    # Salt blooms on the foxing, and sand scours the rubber on the big toe.
    salt = .43+.21*sin(x*.32-y*.13)+.18*cos(z*.45+8*a)+.17*cos(y*.36+x*.12)
    scour = .11*smooth((x-136)/34)*smooth((33-z)/8)
    scour += .036*exp(-((z-17)/4)**2)+.052*heel*exp(-((h-39)/17)**2)
    c = mix(c, paint(die.BUFF), salt**2*scour)
    c[..., 3] -= (.083+.08*salt)*smooth((91-h)/34)
    m.loft(p, c, .97+.052*cos(a*8+z*.073))
    # A flat-locked join across the vamp. Recess every needle hole and
    # finish the outside end with two passes of waxed repair thread.
    seam = int(np.flatnonzero(z[:, 0] == 52)[0])
    for i in range(-12, 12):
        indices = np.array([i, i+1])
        band = p[seam, indices]
        step = p[seam+1, indices]-p[seam-1, indices]
        normal = unit(np.cross(p[seam, indices+1]-p[seam, indices-1], step))
        u = np.array([.13,.23,.77,.87])
        path = mix(*band, u) + mix(*normal, u)*np.array([-.52,.03,.03,-.52])[:, None]
        path += (-1)**i*(u[:, None]-.5)*mix(*unit(step), u)*.57
        thread = die.GUM if i in (6, 7) else ('687371', .56, 0, .75)
        m.sweep(path, .37, .35, thread, axis=(0,0,1), n=6)
    for side in (-1, 1):
        h = np.linspace(27,123,49)
        angle = side*(1.64+.53*cos((h-24)*.039))
        path = _upper(h, angle, .25-2.7*(1-smooth(np.minimum(h-27,123-h)/7)))
        blend = smooth((h-62)/25)
        m.sweep(path, 1.25+.4*blend, .92+.08*blend, die.BLACK, axis=(0,side,0), n=10)
        for j in range(4,44,2):
            q = _upper(h[j:j+2], angle[j:j+2], 1.1)
            m.sweep(q, .39, .39, die.SLATE, axis=(0,side,0), n=6)
    # Interrupted herringbone, with a smoother flex zone under the arch.
    for x0 in np.arange(-46,144,8):
        w, centre = interp([(-46,18,2), (-25,27,2), (0,27,2), (38,16,6),
                            (63,17,4), (104,24,0), (123,21,-1), (138,15,-4)], x0)
        for side in (-1, 1):
            v = np.linspace(0,1,6)
            q = xyz(x0-8*v+3*v**3, centre+side*(1.4+w*v), 2.15)
            grip = die.HARD if x0 < 75 else die.RUBBER
            if x0 in (-30, -22, 98, 106) and side == 1:
                grip = die.GUM
            m.sweep(q, 2.72-.96*v**8, 2.15, grip, n=8, power=.54)


def _empty(m):
    # Reuse the exterior tooling and all hardware. Replace the first closed
    # loft with a return down the mouth into a recessed, blind toe well.
    die.pocket(m)
    outer, _, dye, _ = m.parts[0]
    outside = outer[:-2].reshape(-1, 72, 3)
    a = ring(72)
    u = np.r_[0,1,3,6,9,14,np.arange(20,180,7),181,185,188][:, None]
    liner = die.skin(u, a, -2.35)
    # Flatten the underfoot portion of the well for the heel-to-toe tread.
    # The curved exterior and return lip are pressed with the same tool.
    lip = die.skin(np.array([[-.55]]), a, -.84)
    for layer, floor in ((liner, -.92), (lip, -2.4), (outside, -4.1)):
        x, y, z = np.moveaxis(layer, -1, 0)
        under = smooth((12-z)/7)*smooth((196-x)/25)
        z += under*(floor-z)*smooth((36-abs(y-1))/9)
    wall = np.concatenate((liner[::-1], lip, outside))
    col = mix(paint(die.RUBBER), paint(die.SLATE), .37+.11*cos(u*.14+sin(a)*2))
    col = mix(col, paint(die.GRAPHITE), .73*smooth((11-liner[..., 2])/6))
    c = np.concatenate((col[::-1], np.broadcast_to(paint(die.BLACK),(1,72,6)),
                        dye[:-2].reshape(-1,72,6)))
    well = die.Mould()
    well.loft(wall, c)
    m.parts[0] = well.parts[0]
    delta = well.n-len(outer)
    for i, (p, t, ink, uv) in enumerate(m.parts[1:], 1):
        m.parts[i] = p, t+delta, ink, uv
    m.n += delta
    # Recess the upper face of the blade under the tread. Retain the outer
    # rails and the underside, as well as the entire perforated web.
    index = len(m.parts)
    die.blade(m)
    p, _, _, uv = m.parts[index]
    x, y, z = p.T
    half = 43-12*smooth((x-177)/35)
    seat = smooth((220-x)/5)*smooth((half-abs(y-1))/12)
    z -= np.maximum(z+1.6, 0)*seat
    uv[:] = xyz(x+.34*z, y+.78*z)/105
    # The buried rail flanges and pin tails formerly passed behind the
    # closed pocket face. Shorten on the inside, never the outer profile.
    for side, part in zip((-1, 1), (index+1, index+3)):
        x, y, z = m.parts[part][0].T
        rail = y[:-2].reshape(-1, 24)
        edge = rail.mean(1, keepdims=True)
        fade = smooth((170-x[:-2].reshape(-1, 24).mean(1, keepdims=True))/28)
        rail += .71*(edge-rail)*fade*(side*rail < side*edge)
        y[-2:] = rail[[0,-1]].mean(1)
        m.parts[part][3][:, 1] = (y+.78*z)/105
    start = len(m.parts)
    die.harness(m)
    for p, _, _, uv in m.parts[start:]:
        x, y, z = p.T
        if x.min() > 55 and x.max() < 91 and abs(y-2).min() < 46:
            y += np.sign(y-2)*np.maximum(0, 49-abs(y-2))
            uv[:, 1] = (y+.78*z)/105


def build(lib):
    # Let the original dies handle winding, salt and the survey shader.
    class Pair:
        def __init__(self, base):
            self.base = base

        def add(self, name, material, p, t, **kwargs):
            suffix = 'Left' if name.endswith('Left') else ''
            # Acute ends of a few scuffs turn farther than a right angle
            # across a single bevel. Keep the normal in the visible cone.
            a, b, c = p[t].transpose(1, 0, 2)
            normals = kwargs['n']
            face = unit(np.cross(b-a, c-a))
            scale = np.maximum(0, .012-(face[:, None]*normals[t]).sum(-1))
            i, j = np.nonzero(scale)
            np.add.at(normals, t[i,j], face[i]*scale[i,j,None])
            kwargs['n'] = unit(normals)
            lib.add(self.base+suffix, material, p, t, **kwargs)

    shoe = die.Mould()
    _shoe(shoe)
    shoe.emit(Pair('SM_DiverBoot'), False)
    shoe.emit(Pair('SM_DiverBoot'), True)
    fin = die.Mould()
    _empty(fin)
    fin.emit(Pair('SM_LooseFin'), False)
    die.mend(fin)
    fin.emit(Pair('SM_LooseFin'), True)


if __name__ == '__main__':
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
