"""Read back the court, its supports, pull and complete swept wheel in survey metres.
Usage: check_wind_court.py ART GLASS_ART ROUTE. Both libraries may contain other work.
"""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'expedition')]
from assets import load
from check_hearth_fit import parts, support, within, distances, radii, sees, linked


NAMES = ('SM_WindBed', 'SM_WindRack', 'SM_PeelTray', 'SM_Rind', 'SM_WindSail')
DOCK = np.array([74.66, -14.73, 1.385])
AXIS = np.array([74.985, -14.01, 2.214])
PULL = .38


def read_art(root):
    missing = [k for k in NAMES if not (root/(k+'.bin')).is_file()]
    assert not missing, ('missing drying court meshes', missing)
    manifest = json.loads((root/'manifest.json').read_text())['meshes']
    groups = []
    total = 0
    for name in NAMES:
        mat = 'M_Spillway' if name == NAMES[0] else 'M_SurveyMetal'
        want = dict(name=name, file=name+'.bin', mat=mat, collision=False, nanite=False)
        assert [m for m in manifest if m['name'] == name] == [want], name
        v, t = load(root/want['file'])
        assert 0 < len(t) < 49000 and np.array_equal(np.unique(t), np.arange(len(v)))
        a, b, c = v[t, :3].astype(float).transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        cos = (cross[:, None]*v[t, 3:6]).sum(2)/np.linalg.norm(cross, axis=1)[:, None]
        assert cos.min() > .2, ('corner normal', name, cos.min())
        total += len(t)
        if mat == 'M_Spillway':
            assert np.isin(np.round(v[:, 17]*10), [1, 3, 5, 7]).all()
        else:
            assert .23 < v[:, 17].min() and v[:, 17].max() < .9
            assert np.ptp(v[:, 14]) > .12
        print(name, end=' ')
        groups.append(parts(v, t))
    assert total < 92000
    print('total', total)
    return groups


def room(glass):
    expected = {'SM_Row'+k+str(i) for k in ('Flags', 'North', 'South', 'Soffit') for i in range(1, 5)}
    rows = [m for m in json.loads((glass/'manifest.json').read_text())['meshes']
            if m['name'].startswith('SM_Row')]
    assert expected <= {m['name'] for m in rows}
    solids, flags = [], []
    for m in rows:
        v, t = load(glass/m['file'])
        assert np.isfinite(v).all() and t.max() < len(v)
        f = v[t, :3].astype(float)
        (flags if m['name'].startswith('SM_RowFlags') else solids).append(f)
    return np.concatenate(solids), np.concatenate(flags)


def clearance(f, walls, route):
    lo, hi = f.min((0, 1)), f.max((0, 1))
    print('envelope including swept rotor and withdrawal', lo.round(5), hi.round(5))
    # Reject even triangle bounds near the archwork. The rotor box encloses
    # the whole cylinder; movement of a loaded tray is linear on X only.
    danger = within(walls, lo-.1, hi+.1)
    assert not len(danger), ('close masonry', danger[:2])
    boxes = np.array([line.split()[1:] for line in route.read_text().splitlines()
                      if line.startswith('area ')], float)
    assert len(boxes) >= 19 and (boxes[:, 0] < boxes[:, 1]).all() and (boxes[:, 2] < boxes[:, 3]).all()
    gaps = np.maximum.reduce((boxes[:, 0]-hi[0], lo[0]-boxes[:, 1], boxes[:, 2]-hi[1], lo[1]-boxes[:, 3]))
    assert gaps.min() > .42, boxes[gaps.argmin()]
    print(len(boxes), 'Strips, minimum XY box gap', round(gaps.min(), 6))


def air(bed):
    # Independent mouths, a separating web, unblocked upward flues and
    # clay between them. Rays start inside the plenum, not at the top face.
    for s in (-1, 1):
        y = -14.73+s*.56
        for z in (.514, .52, .526):
            assert sees(bed, [75.12, y, z], np.array([74.44, y, z])), ('mouth', s, z)
        for i in range(6):
            for j in range(8):
                p = np.array([74.44+(i-2.5)*.134, -14.73+s*(.14+j*.12), .545])
                for dx, dy in ((0, 0), (.014, 0), (0, -.014)):
                    a = p+[dx, dy, 0]
                    assert sees(bed, a, a+[0, 0, .30]), ('blind perforation', a)
                assert not sees(bed, p+[.048, 0, 0], p+[.048, 0, .30]), 'no bridge'
    for x in (74.18, 74.44, 74.70):
        for h in (.48, .59, .68):
            assert not sees(bed, [x, -14.89, h], np.array([x, -14.57, h])), 'missing partition'
    print('two inlets; 96 clear perforations with intervening clay')


def draw(scene):
    # The upper collector is common; only the lower chambers are divided.
    # Keep a bundle of clear paths to the wheel, excluding the moving leaves.
    offsets = np.vstack((np.zeros(3), np.eye(3)*.005, -np.eye(3)*.005))
    for s in (-1, 1):
        y, u = -14.73+.56*s, -14.73+.14*s
        path = np.array([[75.15, y, .52], [74.373, y, .52], [74.373, u, .52],
                         [74.373, u, 2.32], [74.373, -14.01, 2.32], [75.15, -14.01, 2.32]])
        for a, b in zip(path, path[1:]):
            for d in offsets:
                assert sees(scene, a+d, b+d), ('blind draught', a, b, d)
    for x in (-.105, -.045, .045, .105):
        for y in (-.106, .111):
            p = DOCK+[x, y, -.09]
            assert sees(scene, p, p+[0, 0, .33]), 'blocked weave'
    print('both mouths through common hood; open weave under fruit')


def footing(bed, ground):
    depths = []
    for x in (74.08, 74.44, 74.79):
        for y in (-15.62, -15.08, -14.37, -13.89):
            q = np.array([x, y, .311])
            base = distances(bed, q, q+[0, 0, 1]).min()
            assert abs(base) < .00001
            flag = distances(ground, q, q+[0, 0, 1]).max()
            depths.append(flag-base)
    assert 0 < min(depths) and max(depths) < .01
    print('pedestal bedding mm', np.round([min(depths)*1000, max(depths)*1000], 3))


def wheel(turn, still):
    # Outer radius bounds the complete triangle by convexity. On the fixed
    # side use true projected triangle minima (including edge interiors).
    # Check every pair with overlapping axial spans, plus a small buffer.
    inner = radii(still)
    outer = np.linalg.norm(turn[:, :, 1:], axis=2).max(1)
    a, b = turn[:, :, 0].min(1), turn[:, :, 0].max(1)
    x, y = still[:, :, 0].min(1), still[:, :, 0].max(1)
    candidates = (y >= a.min()-.001) & (x <= b.max()+.001) & (inner < outer.max()+.02)
    gaps = []
    for i in np.flatnonzero(candidates):
        test = (b >= x[i]-.001) & (a <= y[i]+.001)
        if test.any():
            gaps.append((inner[i]-outer[test].max(), i))
    gap, face = min(gaps)
    assert gap > .0008, ('rotor foul', gap, still[face])
    for slot in (-.094, -.072):
        shaft = outer[(a <= slot) & (b >= slot)].max()
        bore = inner[(x <= slot) & (y >= slot)].min()
        assert .009 < shaft < .011 and .011 < bore < .013, (shaft, bore)
    assert outer[a < -.116].max() > .015, 'no retaining button'
    radius = outer.max()
    assert .19 < radius < .222
    print('360-degree axial slab bound, radial reserve mm', round(gap*1000, 3))
    return AXIS+np.array([[a.min(), -radius, -radius], [b.max(), radius, radius]])


def release(still, tray, peel):
    cargo = np.concatenate((tray, peel))
    lo, hi = cargo.min((0, 1)), cargo.max((0, 1))
    local = still-DOCK
    assert abs(lo[2]+.029) < .00001 and abs(peel[:, :, 2].min()) < .00001
    assert hi[0] < .294 and hi[2] < .194 and hi[2] > .095
    assert lo[1] > -.313 and hi[1] < .313
    obstacle = within(local, lo+[-.002, -.003, .00001], hi+[PULL, .003, .006])
    assert not len(obstacle), ('blocked extraction', obstacle[:2])
    assert not len(within(local, lo+[PULL, 0, -.05], hi+[PULL, 0, .23])), 'cannot lift clear'
    assert not len(within(tray, peel.min((0, 1))+[0, 0, .000001], peel.max((0, 1)))), 'peel intersects sides'
    # The free hand approaches the wrapped grip from above and the front.
    assert not len(within(local, [.207, -.092, -.026], [.41+PULL, .092, .167]))
    assert not len(within(tray, [.204, -.088, -.026], [.248, .088, .108]))
    assert not len(within(tray, [.285, -.088, -.026], [.39, .088, .108]))
    for y in (-.06, 0, .06):
        p = np.array([.265, y, .032])
        x = distances(tray, p, p+[1, 0, 0])
        assert .009 < x.max() < .016
    for s in (-1, 1):
        for x in np.linspace(-.15, .12, 9):
            for y in s*np.array([.277, .283, .289]):
                q = np.array([x, y, -.029])
                hit = distances(local, q, q+[0, 0, 1])
                assert abs(hit[hit < .02].max()) < .00001
                assert abs(distances(tray, q, q+[0, 0, 1]).min()) < .00001
    print('both runner seats; clear pull', PULL, 'then lift .23')
    return cargo+DOCK+[PULL, 0, 0]


def fruit_contacts(peel, tray):
    faces = []
    assert len(peel) >= 12
    for curl in peel:
        patch = curl[(abs(curl[:, :, 2]) < 1.e-7).all(1)]
        assert len(patch), 'point contact under curl'
        a, b, c = patch.transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b-a, c-a), axis=1)*.5
        points = patch.mean(1)
        land = np.array([abs(distances(tray, q, q+[0, 0, 1]).max(initial=-1)) < .00001
                         for q in points])
        assert area[land].sum() > .00003, ('poor bedding', points)
        item = np.ascontiguousarray(curl), curl.min(1), curl.max(1)
        assert not any(linked(*item, *prev, .000001) for prev in faces), ('tangled', points)
        faces.append(item)
    print(len(faces), 'separate ribbons with pressure patches on cane')


def sight(still, tray, fruit, sail):
    # Match the surveyed witnesses back to actual front-facing face centres.
    spots = []
    for f, target in ((tray+DOCK, [74.93831144, -14.60933333, 1.41878586]),
                      (fruit+DOCK, [74.78573731, -14.74080114, 1.43168712]),
                      (sail+AXIS, [74.97782833, -13.95946728, 2.30462332])):
        tri = f[np.linalg.norm(f.mean(1)-target, axis=1).argmin()]
        assert np.linalg.norm(tri.mean(0)-target) < 1.e-6
        assert np.cross(tri[1]-tri[0], tri[2]-tri[0])[0] > 0
        spots.append(tri.mean(0))
    clip, peel, tip = spots
    eyes = [[75.76, -14.73, 1.94], [77.12, -14.73, 1.94],
            [79.60, -12.91, 1.94], [79.05, -13.24, 1.94]]
    lamp = np.array([75.9, -14.51, 1.94])
    assert not len(within(still, lamp-.12, lamp+.12))
    for angle in range(0, 360, 30):
        rot = Rotation.from_euler('x', angle, degrees=True).as_matrix().T
        scene = np.concatenate((still, sail@rot+AXIS))
        for eye in [*eyes, lamp]:
            assert sees(scene, eye, (tip-AXIS)@rot+AXIS), ('hidden blade', eye, angle)
            if angle == 0:
                assert sees(scene, eye, clip) and sees(scene, eye, peel), ('hidden load', eye)
    print('visible clip, peel and 12 blade phases from work, aisle, threshold and lamp')


def check(root, glass, route):
    bed, rack, tray, peel, sail = read_art(root)
    walls, flags = room(glass)
    ground = within(flags, [73.67, -16.12, .30], [75.26, -13.35, .33])
    assert len(ground) and ground[:, :, 2].max() <= .32001
    support(bed+rack, ground)
    support(tray)
    support(sail)
    support([g+DOCK for g in tray], np.concatenate(rack))
    support(peel, np.concatenate(tray))
    fruit_contacts(peel, np.concatenate(tray))
    fixed = np.concatenate(bed+rack)
    footing(np.concatenate(bed), ground)
    air(np.concatenate(bed))
    removed = release(fixed, np.concatenate(tray), np.concatenate(peel))
    docked = np.concatenate([fixed, np.concatenate(tray+peel)+DOCK])
    bounds = wheel(np.concatenate(sail), np.concatenate([docked, removed, walls])-AXIS)
    points = np.vstack([docked.reshape(-1, 3), bounds])
    assert (points.min(0) >= [73.67, -16.12, .30]).all()
    assert (points.max(0) <= [75.26, -13.35, 2.88]).all()
    clearance(np.vstack([points, removed.reshape(-1, 3)]).reshape(-1, 1, 3), walls, route)
    scene = within(np.concatenate((docked, walls, flags)), [73.5, -16.3, .3], [81., -11., 3.])
    draw(scene)
    sight(scene, np.concatenate(tray), np.concatenate(peel), np.concatenate(sail))


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
