"""Planed stock, spun shells and split-normal cut ends for the warm bench."""
import numpy as np
from assets import mesh
from hardware import basis, srgb


X, Y, Z = np.eye(3)
OAK = ('623d30', .64, .0, .68)
DARK = ('3d2924', .68, .0, .61)
HONEY = ('ac7344', .52, .0, .57)
RUB = ('d0985d', .49, .49, .36)
IRON = ('353933', .64, .42, .57)
BLACK = ('242624', .71, .21, .5)
COPPER = ('ac6240', .46, .61, .38)
SOLDER = ('aba995', .46, .61, .34)
SCALE = ('42665b', .57, .27, .61)
CLAY = ('a9482d', .71, .0, .52)
SLIP = ('e5cc98', .37, .0, .25)


def face(k, p, color, uv, light=1.):
    n = len(p)
    t = np.array([(0, j, j+1) for j in range(1, n-1)])
    k.add(p.copy(), t, color, uv, light)


def plank(k, at, size, color, bevel=.004, axis=None, turn=None):
    # Rip the long arrises at an angle; leave the crosscut ends dark.
    start = len(k.parts)
    if axis is None:
        axis = np.argmax(size)
    a, b, d = np.roll(size, -axis-1)*.5
    c = min(bevel, min(a, b)*.72)
    rim = np.array([[-a+c, -b], [a-c, -b], [a, -b+c], [a, b-c],
                    [a-c, b], [-a+c, b], [-a, b-c], [-a, -b+c]])
    u, v, w = np.roll(np.eye(3), -axis-1, axis=0)
    ring = at + rim @ [u, v]
    face(k, (ring-d*w)[::-1], color, rim[::-1]*6, .74)
    face(k, ring+d*w, color, rim*6, .8)
    q = np.roll(ring, -1, axis=0)
    p = np.stack((ring-d*w, q-d*w, q+d*w, ring+d*w), axis=1)
    t = (np.arange(8)[:, None]*4 + [0, 1, 2, 0, 2, 3]).reshape(-1, 3)
    uv = np.zeros((8, 4, 2))
    uv[:, 1:3, 0] = 8*np.linalg.norm(q-ring, axis=1)[:, None]
    uv[:, 2:, 1] = 3*d
    k.add(p, t, color, uv, np.repeat([.78, .97, .94, 1.24, 1., 1.3, .99, 1.04], 4))
    if turn is not None:
        k.turn(np.array(at), turn, start)


def turned(k, at, axis, profile, color, n=20, hollow=False):
    """Follow an axial section from foot to lip, returning inside for tubes."""
    line = np.asarray(profile, float)
    if hollow:
        line = np.vstack((line, line[0]))
    angle = np.arange(n)*2*np.pi/n
    circle = np.stack((np.cos(angle), np.sin(angle)), axis=1)
    frame = basis(axis)
    p = at + line[:, 1, None, None]*(circle @ frame[:2]) + line[:, 0, None, None]*frame[2]
    # Separate normals at each tool change, but share around the circumference.
    path = np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()]
    rings = np.repeat(np.arange(len(line)), 2)[1:-1]
    vertices = p[rings][:, np.arange(n+1) % n]
    t = mesh.grid(2, n+1)[:, ::-1]
    faces = (t + (np.arange(len(line)-1)*2*(n+1))[:, None, None]).reshape(-1, 3)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n+1), path[rings]*5), axis=-1)
    grain = np.sin(angle*5+.7) + .42*np.sin(11*angle+1.6)
    light = (1+.075*grain)[np.arange(n+1) % n]
    k.add(vertices, faces, color, uv, np.tile(light, len(rings)))
    if not hollow:
        face(k, p[0, ::-1], color, circle[::-1]*.2, .89)
        face(k, p[-1], color, circle*.2, 1.06)


def rod(k, a, b, r, color, n=10):
    delta = np.subtract(b, a)
    turned(k, a, delta, [(0, r), (np.linalg.norm(delta), r)], color, n)


def band(k, at, axis, r, wall, depth, color, n=32):
    d = depth/2
    turned(k, at, axis, [(-d, r), (d, r), (d, r-wall), (-d, r-wall)], color, n, True)


def bend(k, path, r, color, n=9, steps=3):
    k.cord(path, r, color, n=n, s=steps)
    p, _, uv, _, _ = k.parts[-1]
    uv[:, 1] *= .28
    edge = p.reshape(-1, n+1, 3)
    edge[:, -1] = edge[:, 0]
    angle = np.arange(n)*2*np.pi/n
    disk = np.stack([np.cos(angle), np.sin(angle)], axis=1)*.13
    face(k, edge[0, :n][::-1], color, disk[::-1])
    face(k, edge[-1, :n], color, disk)


def stain(k, start, color, amount):
    """Blend a second finish into a selected region in the same piece."""
    for p, _, _, aux, c in k.parts[start:]:
        a = np.clip(amount(*p.T), 0, 1)[:, None]
        c += a*(np.r_[srgb(color[0]), color[1]]-c)
        aux += a*(color[2:]-aux)
