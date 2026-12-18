"""Vary the established woodland below the shoulder; write placement only.

Arguments: new output directory, dressed field, survey bed, crown library.
The spit, path margin and takeoff collar are not part of this planting.
"""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.spatial import cKDTree

from assets import load
from grove import Field
from traverse import Thread


def habitat(field, xy, h, normal, rock):
    # Relief in a small neighbourhood, subtracting out the slope itself.
    # A saddle with stone showing gets a low skirt; hollows can carry taller wood.
    # Even the low dunes cast a rain shadow; they have much less relief
    # than the inland ridges. Use opposed pairs so a missing edge of the
    # survey never turns into a false ridge.
    offsets = np.array([[34., 5.], [21., 27.], [-5., 34.], [-27., 21.]])
    shifts = np.vstack((offsets, -offsets))
    pads = (xy[:, None, :] + shifts).reshape(-1, 2)
    around = field.surface(pads)[0].reshape(len(xy), 8)
    curve = .5*(around[:, :4] + around[:, 4:]) - h[:, None]
    curve[~np.isfinite(curve)] = 0.
    hollow = np.tanh(curve.mean(1) / (.38 + .027*h))
    joints = rock.query(xy, k=5)[0]
    bare = np.exp(-(joints[:, 0] / 6.)**2) * np.exp(-(joints[:, -1] / 15.)**2)
    lee = np.clip(.48 + .42*hollow + .14*normal[:, 0] - .29*bare, .04, .94)
    return lee, bare


def plant(out, source, bed, crown, landmark=None):
    q = json.loads((source / 'placement.json').read_text())
    stands = q['stands']
    groups = {(g['folder'], g['mesh']): g for g in stands
              if g['folder'] in ('Spur', 'Ravine') and g['mesh'].startswith('SM_Islet')}
    blocks = np.vstack([g['poses'] for g in stands
                        if g['folder'] == 'Ravine' and g['mesh'].startswith('SM_Skarn')])
    rock = cKDTree(blocks[:, :2] * .01)
    field = Field(bed)
    path = Thread().kd
    rng = np.random.default_rng(50197)
    bounds = {}
    for name in sorted({m for _, m in groups}):
        v, _ = load(crown / (name + '.bin'))
        bounds[name] = np.linalg.norm(v[:, :3].astype(float), axis=1).max(), v[:, 2].max()

    def clear(folder, name, xy, z, scale):
        x, y = xy.T
        radius, top = bounds[name]
        rad = radius * scale.max(1)
        dx, dy = x + 154.54, y - 796.41
        along = -.1834*dx - .983*dy
        side = .983*dx - .1834*dy
        # Keep a generous upper corridor, including space for a banking wing.
        ok = (y > 103.) & (y < 778.) & (x > -703.) & (x < 636.)
        ok &= (np.hypot(dx, dy) > rad + 36.) & (path.query(xy)[0] > rad + 14.)
        ok &= (abs(side) > rad + 14.) | (z + rad < 247.6 - .177*along - 21.)
        ok &= (y <= 700.) | (abs(dx + .17*dy) > rad + 14.)
        if folder == 'Spur':
            ok &= (y < 652.) | (abs(dx) > 47.)
            ok &= path.query(xy)[0] > 23.
        return ok & (rad < 21.) & (scale[:, 2]*top < 17.5)

    # Uneven regeneration around a subset of old trees. Gather the younger
    # wood in their lee, opening larger breaks between neighbouring stands.
    roots = np.vstack([g['poses'] for g in groups.values()])[:, :2]*.01
    original_tree = cKDTree(roots)
    # Reserve both the old roots and the new seats. A failed transfer must
    # never force its neighbour to move as well.
    reserved = {}

    def available(point):
        x, y = np.floor(point/2.).astype(int)
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                for other in reserved.get((i, j), ()):
                    if np.linalg.norm(point-other) < 1.8:
                        return False
        reserved.setdefault((x, y), []).append(point.copy())
        return True

    centres = roots[rng.choice(len(roots), len(roots)//12, replace=False)]
    nuclei = cKDTree(centres)
    reach = rng.uniform(10., 32., len(centres))
    axis = rng.uniform(-np.pi, np.pi, len(centres))
    # Suppressed shoots, spreading fans and old emergent forks favour
    # different exposures, with mixed ages at boundaries.
    recruits = []
    for (folder, name), group in groups.items():
        poses = np.asarray(group['poses'])
        xyz = poses[:, :3] * .01
        original = xyz[:, :2]
        dist, k = nuclei.query(original)
        toward = centres[k] - original
        across = toward[:, 0]*np.cos(axis[k]) + toward[:, 1]*np.sin(axis[k])
        link = np.clip((reach[k] - np.hypot(dist, across)) / 6., 0., 1.)
        pull = np.minimum(0.54*link, np.minimum(8., np.maximum(0., dist-3.))/np.maximum(dist, .1))
        xy = original + toward*pull[:, None]
        near = original_tree.query(xy, k=2)
        for i in np.flatnonzero(pull > 0.):
            # The closest old root can be this very tree.
            indices = near[1][i]
            other = np.any(roots[indices] != original[i], axis=1)
            if np.any(near[0][i][other] < 1.8) or not available(xy[i]):
                xy[i] = original[i]
        h, normal = field.surface(xy)
        rejected = (~np.isfinite(h)) | (normal[:, 2] < .66) | (h < (55. if folder == 'Ravine' else 5.))
        xy[rejected] = original[rejected]
        h[rejected], normal[rejected] = field.surface(xy[rejected])
        if not np.isfinite(h).all():
            raise ValueError('Missing survey under woodland')
        lee, bare = habitat(field, xy, h, normal, rock)
        grade = np.maximum(0., 1. - normal[:, 2])
        direction = np.degrees(np.arctan2(normal[:, 1] + .06, normal[:, 0] + .11))
        n = len(poses)
        age = rng.random(n)
        # On the flats, a storm cuts farther into a sparse margin than a
        # mature stand. Read the existing woodland at two neighbourhood
        # sizes, leaving the basalt garden to its own shorter succession.
        close, far = original_tree.query(xy, k=[14, 30])[0].T
        edge = np.clip((.37*close + .63*far - 33.25) / 5.85, 0., 1.)
        edge *= np.clip((90.-h)/48., 0., 1.)
        exposed = np.clip((.36 - lee)/.28, 0., 1.)
        young = age < 0.157 + .31*bare + .08*link + .12*exposed + .22*edge
        tall = (age > .88 - .37*lee) & ~young
        size = np.sqrt(poses[:, 6] * poses[:, 7])
        # Keep low wind-clipped stands spreading sideways into the
        # gaps. Reducing every axis together makes a bare belt of sand.
        size *= 1.095 + .08*(lee-.5) - .10*exposed - 0.372*edge
        spread = size * np.where(young, 0.692, np.where(tall, .92, 1.26))
        spread *= 1. + 0.081*np.clip((h-62.)/70.,0.,1.)
        # Across the lee flat, crowns stand in the wind shadow of the ridge.
        shelter = np.clip((xy[:, 0]-175.)/144., 0., 1.) * np.clip((76.-h)/44., 0., 1.)
        spread *= 1. + 0.095*shelter
        stretch = rng.uniform(.86, 1.42, n)
        width = np.clip(spread*stretch, .27, 1.93)
        breadth = np.clip(spread/stretch, .24, 1.73)
        vertical = np.where(young, .59, np.where(tall, 1.55, .97))
        rise = size * vertical * (.81 + .42*lee) * rng.uniform(.75, 1.24, n)
        rise = np.clip(rise, .21, min(1.87, 16.8/bounds[name][1]))
        scale = np.c_[width, breadth, rise]
        yaw = direction + np.where(tall, 0., 77.) + rng.normal(0., 66., n)
        # A little fall with the slope, without laying whole trunks sideways.
        a = np.radians(yaw - direction)
        tilt = np.minimum(10., 28.*np.sqrt(grade))
        pitch = -tilt*np.cos(a) + rng.uniform(-3., 3., n)
        roll = -tilt*np.sin(a) + rng.uniform(-3., 3., n)
        z = h - .47*rise - grade*spread - .065
        ok = clear(folder, name, xy, z, scale)
        ok &= clear(folder, name, original, xyz[:, 2], poses[:, 6:])
        ok &= h>6.32
        updated = np.c_[100*xy, 100*z, yaw, pitch, roll, scale].round(5)
        poses[ok] = updated[ok]
        group['poses'] = poses.tolist()
        for i in np.flatnonzero(ok & ~young & (bare < .17) & (size > .76) & (link > .2) & (lee > .42) & (edge < .33)):
            recruits.append((folder, name, xy[i], size[i], yaw[i], lee[i]))

    # Secondary growth catches against the sheltered ends of the old fans.
    # Use short irregular fingers of low brush, not another sheet of cover.
    established = cKDTree(np.vstack([g['poses'] for g in groups.values()])[:, :2]*.01)
    sprouts = []
    for i in rng.permutation(len(recruits)):
        folder, parent, xy, size, yaw, lee = recruits[i]
        az = np.radians(yaw + rng.choice([-1., 1.])*rng.uniform(34., 108.))
        tip = xy + np.array([np.cos(az), np.sin(az)]) * size * rng.uniform(5.1, 8.3)
        for j in range(1 + int(rng.random() < lee)):
            point = tip + j*rng.normal(0., 3.2, 2)
            name = 'SM_Islet' + str(rng.choice([0, 2, 5] if folder == 'Ravine' else [0, 2, 3]))
            if name == parent:
                continue
            size0 = size * rng.uniform(.36, .72)
            sprouts.append((folder, name, point, yaw + rng.normal(0., 57.), size0))
    pts = np.asarray([s[2] for s in sprouts])
    h, normal = field.surface(pts)
    near = established.query(pts)[0]
    gap = rock.query(pts)[0]
    planted = []
    for i, (folder, name, point, yaw, size) in enumerate(sprouts):
        if not np.isfinite(h[i]) or h[i] < 5. or normal[i, 2] < .74 or near[i] < 3.4 or gap[i] < 4.:
            continue
        if folder == 'Ravine' and h[i] < 55.:
            continue
        scale = size * np.array([1.21, rng.uniform(.63, 1.), rng.uniform(.58, .98)])
        z = h[i] - .53*size - .12
        if not clear(folder, name, point[None], z, scale[None])[0]:
            continue
        if planted and np.linalg.norm(np.asarray(planted) - point, axis=1).min() < 3.:
            continue
        pose = np.r_[100*point, 100*z, yaw, 0., 0., scale].round(5).tolist()
        groups[folder, name]['poses'].append(pose)
        planted.append(point)
        if len(planted) == 305:
            break
    if landmark is not None:
        split = json.loads((landmark / 'placement.json').read_text())
        assert not split['solids'] and not any(g['folder']=='Windbreak' for g in stands)
        stands.extend(split['stands'])
        q['clearing'].extend(split['clearing'])
    out.mkdir(exist_ok=False, parents=True)
    (out / 'placement.json').write_text(json.dumps(q, separators=(',', ':'), allow_nan=False))
    if landmark is not None:
        from pack import layout
        layout(out, bed, [out])


if __name__ == '__main__':
    plant(*map(Path, sys.argv[1:]))
