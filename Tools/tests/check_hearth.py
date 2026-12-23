"""Check the two seats against exported freight and architecture, in metres.
Usage: check_hearth.py HEARTH [NEIGHBOURS ...]. Pass the output of hearth.py
first, followed by the libraries containing the sling, stone and ironwork.
"""
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'expedition'))
from assets import load
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_hearth_fit import parts, seats, support, sweep, within, sees, distances
from scipy.spatial.transform import Rotation


NAMES = ('SM_FilterCradle', 'SM_FilterHearth', 'SM_FilterFan')
UPPER = np.array([105.68, .12, 1.34])
LOWER = np.array([106., -8.86, -2.50])
PIVOT = np.array([106.023, -8.19, -2.445])


def draught(f):
    # The open bell, low elbow, chamber behind the vanes and return behind
    # the drying fruit form one continuous air path. Check a narrow bundle
    # of rays, not just sight of a black face recessed behind the rim.
    route = np.array([[.01, 0, .04], [.01, 0, -.301], [.01, .315, -.301],
                      [.287, .315, -.301], [.287, .63, -.301], [.367, .63, -.301],
                      [.367, .63, .131], [.602, .63, .131], [.602, -.756, .131],
                      [.371, -.756, .131]])
    for a, b in zip(route, route[1:]):
        for offset in np.vstack((np.zeros(3), np.eye(3)*.005, -np.eye(3)*.005)):
            d = distances(f, a+offset, b+offset)
            assert not ((d >= 0) & (d <= 1)).any(), ('blind duct', a, b, d[(d>=0) & (d<=1)])


def blade(fan, scene):
    mark = np.array([-.01839241, .01074946, .14016126])
    index = np.linalg.norm(fan.mean(1)-mark, axis=1).argmin()
    point = fan[index].mean(0)
    assert np.linalg.norm(point-mark) < .000001
    eyes = [[105.23, -8.16, -1.90], [104.55, -8.98, -1.90], [104.78, -7.42, -1.90]]
    for angle in (0, 33):
        matrix = Rotation.from_euler('x', angle, degrees=True).as_matrix().T
        target = point @ matrix+PIVOT
        all_faces = np.concatenate((fan @ matrix+PIVOT, scene))
        a, b, c = fan[index] @ matrix+PIVOT
        for eye in eyes:
            assert np.dot(np.cross(b-a, c-a), eye-target) > 0 and sees(all_faces, eye, target), (eye, angle)
        print('visible blade', angle, 'degrees', target.round(7))


def check(root, *neighbours):
    assets = {}
    for key in ('FilterSling', 'ClayDisc', 'MeasureStreet', 'Headworks', 'Undercroft',
                'FreightFrame', 'FreightDryer', 'FreightLinen', 'FreightHorse',
                'FreightPost', 'Clockwork', 'SlingDock'):
        file = 'SM_' + key + '.bin'
        paths = [d / file for d in (root, *neighbours) if (d / file).is_file()]
        assert paths, ('missing neighbour', file)
        v, t = load(paths[0])
        assert np.isfinite(v).all() and t.max() < len(v)
        assets[key] = v[:, :3].astype(float)[t]
    missing = [k for k in NAMES if not (root / (k + '.bin')).is_file()]
    assert not missing, ('no service seats or independent rotor for the existing sling', missing)
    manifest = json.loads((root / 'manifest.json').read_text())
    assert {p.stem for p in root.glob('*.bin')} == set(NAMES)
    assert len(manifest['meshes']) == len(NAMES)
    groups = {}
    for k in NAMES:
        expected = dict(name=k, file=k+'.bin', mat='M_SurveyMetal', nanite=False, collision=False)
        assert expected in manifest['meshes'], k
        v, t = load(root / expected['file'])
        assert 0 < len(t) < 55000 and t.max() < len(v) and np.unique(t).size == len(v)
        assets[k] = v[:, :3].astype(float)[t]
        groups[k] = parts(v, t)
    assert sum(len(assets[k]) for k in NAMES) < 85000
    old = np.concatenate([v for k, v in assets.items() if k not in (*NAMES, 'FilterSling', 'ClayDisc')])
    upper, lower, fan = NAMES
    for key, base, stone, lo, hi in (
        (upper, UPPER, 'Headworks', [105.54, -.57, 1.012], [106.10, .79, 1.98]),
        (lower, LOWER, 'Undercroft', [105.815, -10.19, -3.535], [107.67, -7.82, -1.16])):
        body = assets[key]
        f = body if key == upper else np.concatenate((body, assets[fan]+PIVOT))
        assert (f.min((0, 1)) >= lo).all() and (f.max((0, 1)) <= hi).all(), (key, f.min((0, 1)), f.max((0, 1)))
        ground = within(assets[stone], lo, hi)
        nearby = within(old, base+[-1.2, -1.4, -1.04], base+[1.7, 1.1, 1.4])
        seats(f, ground, nearby, base, assets['FilterSling'], assets['ClayDisc'], key == upper)
        support(groups[key], ground)
    # Look for pale edges on both courses of the rack and on the board.
    v, t = load(root / (lower+'.bin'))
    p = v[:, :3]-LOWER
    r, g, b = v[:, 14:17].T
    peel = (r > .62) & (g > .33) & (b < .40) & (g > 1.65*b) & (p[:, 1] < -.40)
    for lo, hi, count in ((.42, .81, 900), (.11, .42, 600), (-.14, .09, 160)):
        fruit = p[peel & (p[:, 2] > lo) & (p[:, 2] < hi)]
        assert len(fruit) >= count and np.ptp(fruit[:, 1]) > .31, ('missing fruit', lo, len(fruit))
    # The orange cross-sections are visible from the path, not just above
    # the cutting board. Require flesh and rind next to the curled peel.
    slices = p[(p[:, 0] < .24) & (p[:, 2] > .43) & (p[:, 1] < -.40) &
               (r > .62) & (g < .31) & (b < .11)]
    assert len(slices) > 160, 'no exposed citrus among the high ribbons'
    for z in (.661, .527):
        wheel = slices[(abs(slices[:, 1]+.663) < .056) & (abs(slices[:, 2]-z) < .056)]
        assert len(wheel) > 75 and np.ptp(wheel[:, 1]) > .08, 'missing cut face'
    # Two tall cups and a much smaller one, on the warm shelf above the fan.
    for y, high in ((.496, .108), (.665, .070), (.836, .112)):
        cup = p[(abs(p[:, 1]-y) < .069) & (p[:, 2] > .342)]
        assert len(cup) > 160 and abs(cup[:, 2].max()-.341-high) < .006, ('cup', y)
    cargo = np.concatenate((assets['FilterSling'], assets['ClayDisc']+[0, 0, .022]))
    blade(assets[fan], np.concatenate((assets[lower], cargo+LOWER, old)))
    draught(assets[lower]-LOWER)
    support(groups[fan])
    sweep(assets[fan], np.concatenate((assets[lower], cargo+LOWER, old))-PIVOT)
    print('Both landings, lift, continuous revolution and loaded sight lines passed.')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
