"""Read the isolated bread_oven.py library back in measuring hall metres.
Usage: check_bread_oven.py OUT [REPEAT_OUT]
"""
import json
from pathlib import Path
import sys

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]/'expedition'),
                str(Path(__file__).resolve().parent)]
from assets import load
from check_hearth_fit import distances, parts, sees, support, within


NAMES = ('SM_BreadOven', 'SM_OvenStock', 'SM_MarkedLoaf')
AT = np.array([98.76, -14.15, 1.26])


def underside(f, x, y):
    start = np.array([x, y, 0.])
    return min(distances(f, start, start + [0, 0, 1]))


def bread(f, v):
    p = v[:, :3].astype(float)
    width, length, height = np.ptp(p, axis=0)
    assert .205 < min(width, length) <= max(width, length) < .235
    assert .086 <= height <= .105 and p[:, 2].min() == 0
    assert v[:, 12].max() == 0 and np.ptp(v[:, 14]) > .38
    a, b, c = f.transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    weights = (normal*a).sum(1)/6
    litres = 1000*weights.sum()
    centre = np.average(f.sum(1)/4, 0, weights=weights)
    assert 1.7 < litres < 3.2 and np.linalg.norm(centre[:2]) < .01
    flat = (f[:, :, 2] == 0).all(1)
    assert (normal[flat, 2] < 0).all()
    area = -normal[flat, 2].sum()/2
    assert area > .012 and np.linalg.norm(a[flat, :2], axis=1).max() < .105
    for angle in np.linspace(0, 2*np.pi, 16, endpoint=False):
        x, y = centre[:2] + .065*np.array([np.cos(angle), np.sin(angle)])
        assert underside(f, x, y) < .0008, ('unstable foot', x, y)
    # Recesses measured from below, not inferred from vertex colour. A mirror
    # across the pin baseline preserves the pin centres but loses the burr.
    pins = np.array([[-.039, .015], [.021, -.004]])
    depths = np.array([underside(f, *xy) for xy in pins])
    assert .008 < depths[0] < .012 and .005 < depths[1] < depths[0]-.001
    for (x, y), depth in zip(pins, depths):
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            assert underside(f, x+.005*dx, y+.005*dy) > .35*depth
            assert underside(f, x+.018*dx, y+.018*dy) < .0007
        d = np.linalg.norm(p[:, :2]-[x, y], axis=1)
        floor = v[(d < .005) & (p[:, 2] < .016), 14]
        edge = v[(d > .015) & (d < .019) & (p[:, 2] < .016), 14]
        assert floor.mean() < .63*edge.mean(), ('lost toast contrast', x, y)
    axis = pins[1]-pins[0]
    for nick in ([.029, -.023], [.032, -.027]):
        delta = nick-pins[1]
        reflected = pins[1]+2*axis*(delta@axis)/(axis@axis)-delta
        assert underside(f, *nick) > .0016 and underside(f, *reflected) < .0005
    assert underside(f, 0, 0) < .0002 and underside(f, .039, .015) < .0003
    print('loaf mm', np.round(1000*np.ptp(p, axis=0), 2), 'litres', round(litres, 4),
          'centre mm', np.round(centre*1000, 2), 'flat cm²', round(area*10000, 2),
          'pin depths mm', np.round(depths*1000, 2))


def check(root):
    missing = [k for k in NAMES if not (root/(k+'.bin')).is_file()]
    assert not missing, ('no working oven, landing board or independent stamped loaf', missing)
    data = json.loads((root/'manifest.json').read_text())
    assert len(data['meshes']) == 3 and {p.stem for p in root.glob('*.bin')} == set(NAMES)
    fixed, solids = [], []
    for i, name in enumerate(NAMES):
        mat = 'M_SurveyMetal' if i else 'M_Spillway'
        assert dict(name=name, file=name+'.bin', mat=mat, nanite=False, collision=False) in data['meshes']
        v, t = load(root/(name+'.bin'))
        assert 0 < len(t) < 50000 and t.max() < len(v) and np.unique(t).size == len(v)
        pieces = parts(v, t)
        f = v[:, :3].astype(float)[t]
        if i < 2:
            fixed.append(f)
            solids.extend(pieces)
        else:
            assert len(pieces) == 1
            bread(f, v)
            loaf = f + AT
    scene = np.concatenate(fixed)
    assert len(scene)+len(loaf) < 86000
    p = scene.reshape(-1, 3)
    assert (p.min(0) >= [98.53, -16.09, .32-1.e-6]).all()
    assert (p.max(0) <= [99.62, -13.55, 3.100001]).all()
    stack = p[p[:, 2] > 2.200001, :2]
    assert ((stack >= [98.88, -15.91]) & (stack <= [99.41, -15.32])).all()
    # Conservative per-triangle extents; no sweep through a handle or lip.
    assert not len(within(scene, [97.17, -15.55, .32], [98.31, -11.28, 2.13]))
    assert not len(within(scene, [98.21, -14.46, 1.261], [98.99, -13.84, 1.74]))
    assert not len(within(scene, AT+[-.118, -.118, .00001], AT+[.118, .118, .18]))
    deck = within(scene, AT+[-.13, -.13, -.015], AT+[.13, .13, .015])
    for x in np.linspace(-.115, .115, 11):
        for y in np.linspace(-.115, .115, 11):
            at = AT+[x, y, 0]
            assert abs(max(distances(deck, at, at+[0, 0, 1]))) < 1.e-6
    for y in (-15.31, -15.115, -14.92):
        for z in (1.38, 1.51):
            assert sees(scene, [98.4, y, z], np.array([99.35, y, z])), ('blind mouth', y, z)
        assert sees(scene, [97.74, -14.98, 1.94], np.array([99.11, y, 1.40]))
    assert sees(scene, [97.74, -13.20, 1.94], AT+[0, 0, .08])
    ground = np.array([[[98., -17., .32], [102., -17., .32], [98., -10., .32]]])
    support(solids+[loaf], ground)
    print('supported to floor; lift, approach and working mouth clear;', len(scene)+len(loaf), 'triangles')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    check(root)
    if len(sys.argv) > 2:
        second = Path(sys.argv[2])
        assert {p.name: p.read_bytes() for p in root.iterdir()} == {p.name: p.read_bytes() for p in second.iterdir()}
        print('repeat byte-identical')
