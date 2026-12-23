"""The lifebuoy by the boarding ladder.

From the water the ladder is grey on grey. This is what a working boat would
carry there, it is orange, and it stands clear of the rail, turned half
forward: the beach looks at the bow, a swimmer at the side, and both see a ring. Launch frame, metres; +X forward, port is -Y.
"""
import numpy as np

import launch
from launch import CAST, STEEL, X, Y, Z, Yard

FOAM = ('df5a1d', .58, .0, .34)
TAPE = ('d9dcd2', .34, .10, .22)
LINE = ('c9bd98', .84, .0, .93)
AT = np.array([.64, -.985, 1.175])    # centre of the ring, its foot above the waist rail
OUT = np.array([np.sqrt(.5), -np.sqrt(.5), 0.])   # the way it faces
ALONG = np.cross(Z, OUT)
R, WIRE = .245, .054                  # to the middle of the foam, and its half thickness
HOOK = .085


def arc(k, a, b, wire, col, seg, ends=False):
    """Part of the ring, a little flattened like moulded foam."""
    u, v = np.meshgrid(np.linspace(a, b, seg+1), np.linspace(0, 2*np.pi, 23), indexing='ij')
    s = np.full_like(u, wire)
    if ends:
        s[[0, -1]] = WIRE-.002
    r = R+s*np.cos(v)
    p = AT+r[..., None]*(np.cos(u)[..., None]*ALONG+np.sin(u)[..., None]*Z)+(.86*s*np.sin(v))[..., None]*OUT
    k.panel(*np.moveaxis(p, 2, 0), col, uv=np.stack([u*R, v*wire], -1)*5)


def build(lib):
    k = Yard()
    arc(k, 0, 2*np.pi, WIRE, FOAM, 96)
    c, p = k.parts[-1][-1], k.parts[-1][0]
    # Years of sun on the top, weed and rubbing on the bottom.
    up = np.clip((p[:, 2]-AT[2])/R, -1, 1)
    c[:, :3] *= (1.+.05*up-.10*np.clip(-up, 0, 1)*(1+np.sin(31*p[:, 0]+9*p[:, 1])))[:, None]
    for i in range(4):
        m = np.pi*(.25+.5*i)
        arc(k, m-.17, m+.17, WIRE+.0016, TAPE, 14, True)
    # Grab line: seized at each tape, slack in between.
    for i in range(4):
        u = np.linspace(np.pi*(.25+.5*i), np.pi*(.75+.5*i), 13)
        sag = R+WIRE+.007+.020*np.sin(np.linspace(0, np.pi, 13))
        k.cord([AT+q*(np.cos(a)*ALONG+np.sin(a)*Z) for a, q in zip(u, sag)], .0052, LINE, 4, 7)
    # Two uprights through the washboard, one each side of the rail and tied to
    # it, hooked out under the top of the ring.
    ties = []
    for s in (-1, 1):
        at = AT+s*HOOK*ALONG
        foot = at-.105*OUT
        foot[2] = launch.washboard(foot[0]-launch.DATUM[0], -1)[2]
        k.shaft(foot-.004*Z, foot+.008*Z, .024, CAST, n=18)
        for q in (-1, 1):
            k.bolt(foot+q*.015*X+.008*Z, r=.0035)
        seat = AT[2]+np.sqrt((R-WIRE)**2-HOOK**2)-.010
        lift = lambda z, d: np.r_[(at+d*OUT)[:2], z]
        k.cord([lift(foot[2]+.006, -.105), lift(foot[2]+.20, -.105), lift(seat-.05, -.105), lift(seat-.008, -.087),
                lift(seat, -.02), lift(seat, .050), lift(seat+.016, .071), lift(seat+.045, .074)], .0085, STEEL, 8, 10)
        ties.append(np.r_[foot[:2], foot[2]+.172])
    k.shaft(ties[0], ties[1], .0075, STEEL, n=12)
    k.write(lib, 'SM_LadderRing')


def check(fit, shell, rack, ring):
    """Clear of the ladder hands, the rail and the gear; hanging on its hooks."""
    from scipy.spatial import cKDTree
    foam = ring[(abs(np.hypot((ring-AT)@ALONG, ring[:, 2]-AT[2])-R) < WIRE+.002) & (abs((ring-AT)@OUT) < WIRE)]
    gaps = [float(cKDTree(g).query(foam)[0].min()) for g in (fit, shell, rack)]
    hands = float(np.hypot(ring[:, 0]+.218, ring[:, 1]+1.07).min())
    print('ring to fittings, hull, rack %.3f %.3f %.3f; to the nearer ladder hand %.3f; above the gunwale %.2f to %.2f m'
          % (*gaps, hands, ring[:, 2].min(), ring[:, 2].max()))
    assert min(gaps) > .004 and hands > .30
