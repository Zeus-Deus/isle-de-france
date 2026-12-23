"""Solve Suri's grip on the installed skin and write SuriKeys.h.

usage: stallkeeper_fit.py FITTED_DIR HEADER      (offline, needs Suri.npz)
Local axes: +X towards the public, +Y her right (hall +X), +Z up from the paving.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parent))
from market_stock import GUAVA, piles

STATION = np.array([41.54, -10.415, .32])
LIP = 1.270-.32
LEDGE = (.2555, .3295)     # near and far edge of that lip, ahead of her station
RADIUS = GUAVA*.955
DIGITS = ('index', 'middle', 'pinky', 'ring', 'thumb')      # rig order


def unit(v):
    return v/np.linalg.norm(v)


def local(p):
    d = np.asarray(p)-STATION
    return np.array([-d[1], d[0], d[2]])


class Hand:
    def __init__(self, d, side):
        self.d, self.side = d, side
        self.ids = {k: i for i, k in enumerate(d['bones'])}
        J = lambda k: d['pivot'][self.ids[k+'_'+side]].astype(float)
        self.J = J
        self.wrist = J('hand')
        self.F = unit(J('middle_01')-self.wrist)
        P = unit(np.cross(J('index_01')-self.wrist, J('pinky_01')-self.wrist))*(-1 if side == 'r' else 1)
        self.P = unit(P-self.F*(P@self.F))
        lead = d['joint'][np.arange(len(d['p'])), d['weight'].argmax(1)]
        self.lead = lead
        self.hand = lead == self.ids['hand_'+side]
        self.basis = np.column_stack((self.F, self.P, np.cross(self.F, self.P)))

    def aim(self, F, P):
        F = unit(np.asarray(F, float))
        P = np.asarray(P, float)
        P = unit(P-F*(P@F))
        return R.from_matrix(np.column_stack((F, P, np.cross(F, P)))@self.basis.T)

    def digit(self, name, turns):
        """Skin points per link of one digit after three local turns."""
        piv = [self.J(f'{name}_0{k}') for k in (1, 2, 3)]
        rot = R.identity()
        at = piv[0]
        out = []
        for k in range(3):
            if k:
                at = at+rot.apply(piv[k]-piv[k-1])
            rot = rot*R.from_rotvec(turns[k], degrees=True)
            i = self.lead == self.ids[f'{name}_0{k+1}_{self.side}']
            out.append(at+rot.apply(self.d['p'][i].astype(float)-piv[k]))
        return out

    def grip(self, r):
        # The thumb's own base must clear the peel, so try several seats.
        best = None
        for ahead in np.linspace(.066, .100, 9):
            for across in np.linspace(-.022, .014, 10):
                c, keys, gaps = self.close(r, ahead, across)
                cost = np.abs(gaps).max()+np.clip(-gaps, 0, 1).sum()*3
                if best is None or cost < best[0]:
                    best = cost, c, keys, gaps
        return best[1:]

    def close(self, r, ahead, across):
        # Seat the ball where the palm meets the fingers, then close each
        # digit link by link until the skin itself arrives at the peel.
        p = self.d['p'][self.hand | (self.lead == self.ids['thumb_01_'+self.side])].astype(float)
        lo, hi = 0., .16
        side = np.cross(self.F, self.P)
        thumbward = unit(self.J('thumb_02')-self.wrist)
        side = side*np.sign(side@thumbward)
        base = self.wrist+self.F*ahead+side*across
        for _ in range(40):
            mid = .5*(lo+hi)
            near = np.linalg.norm(p-(base+self.P*mid), axis=1).min()
            lo, hi = (lo, mid) if near > r+.0004 else (mid, hi)
        c = base+self.P*hi
        keys, gaps = [], []
        for name in DIGITS:
            piv = [self.J(f'{name}_0{k}') for k in (1, 2, 3)]
            tip = piv[2]+(piv[2]-piv[1])*.8
            ends = (piv[1], piv[2], tip)
            axes = [unit(np.cross(e-a, c-a)) for a, e in zip(piv, ends)]
            rate, most = np.array([1., 1.12, .72]), np.array([78, 92, 62.])
            if name == 'thumb':
                rate, most = np.array([.75, .9, .8]), np.array([48, 58, 60.])
            angle = np.zeros(3)
            free = np.ones(3, bool)
            while free.any():
                trial = np.minimum(angle+rate*.25*free, most)
                links = self.digit(name, axes*trial[:, None])
                near = np.array([np.linalg.norm(q-c, axis=1).min() for q in links])
                if (near < r).any():
                    k = int(np.flatnonzero(near < r).max())
                    if not free[:k+1].any():
                        break
                    free[:k+1] = False
                    continue
                if np.allclose(trial, angle):
                    break
                angle = trial
            links = self.digit(name, axes*angle[:, None])
            gaps.append(min(np.linalg.norm(q-c, axis=1).min() for q in links)-r)
            keys += list(axes*angle[:, None])
        return c-self.wrist, np.array(keys), np.array(gaps)

    def points(self, keys, curl, step=5):
        pts = [self.d['p'][self.hand][::step]-self.wrist]
        for i, name in enumerate(DIGITS):
            pts += [q[::step]-self.wrist for q in self.digit(name, keys[3*i:3*i+3]*curl)]
        return np.vstack(pts)

    def approach(self, G, keys, at, others, rim, lead):
        """A hand turn that closes on one fruit without going through the rest."""
        cloud = [self.points(keys, c)-G for c in (.55, .75, 1.)]
        best = None
        for yaw in np.arange(-75, 46, 15):
            for dip in np.arange(-10, 81, 10):
                for roll in np.arange(-60, 61, 12):
                    y, a = np.radians([yaw, dip])
                    F = np.array([np.cos(y)*np.cos(a), np.sin(y)*np.cos(a), -np.sin(a)])
                    P = np.array([np.cos(y)*-np.sin(a), np.sin(y)*-np.sin(a), -np.cos(a)])
                    P = R.from_rotvec(F*np.radians(roll)).apply(P)
                    turn = self.aim(F, P)
                    worst = 0.
                    for q in cloud:
                        p = turn.apply(q)+at
                        near = np.linalg.norm(p[:, None]-others, axis=2)
                        worst = max(worst, (RADIUS-near).max())
                        e = np.hypot(*(p[:, :2]-rim[:2]).T)
                        wall = (e > .205) & (e < .242) & (p[:, 2] < rim[2])
                        if wall.any():
                            worst = max(worst, (rim[2]-p[wall, 2]).max())
                    cost = max(0, worst-.001)*60+abs(yaw-lead)/160+abs(dip-38)/170+abs(roll)/200
                    if best is None or cost < best[0]:
                        best = cost, worst, (F, P), (yaw, dip, roll)
        print('approach', best[3], 'overlap mm', round(best[1]*1000, 2))
        return best[2]

    def rest(self, turn, keys, curl, x, z):
        """Wrist height which lays the palm on the counter's turned-up lip."""
        pts = [self.d['p'][self.hand]-self.wrist]
        for i, name in enumerate(DIGITS):
            pts += [q-self.wrist for q in self.digit(name, keys[3*i:3*i+3]*curl)]
        q = turn.apply(np.vstack(pts))
        q = q[(q[:, 0]+x > .252) & (q[:, 0]+x < .340)]
        return z-q[:, 2].min()

    def drape(self, turn, across, near, step=.25):
        """Hold the edge of the counter: the palm comes to its near corner,
        then each finger folds link by link until it lies along the stone."""
        def depth(q):
            # Outside distance to the lip; it runs on past either side of her.
            e = np.stack((np.maximum(LEDGE[0]-q[:, 0], q[:, 0]-LEDGE[1]), q[:, 2]-LIP), 1)
            return np.hypot(*np.maximum(e, 0).T)+np.minimum(e.max(1), 0)
        palm = turn.apply(self.d['p'][self.hand].astype(float)-self.wrist)
        lo, hi = LIP-.14, LIP+.10
        for _ in range(40):
            mid = .5*(lo+hi)
            lo, hi = (lo, mid) if depth(palm+[near, across, mid]).min() > .0002 else (mid, hi)
        at = np.array([near, across, hi])
        keys, gaps = [], []
        for name in DIGITS:
            piv = [self.J(f'{name}_0{k}') for k in (1, 2, 3)]
            ends = (piv[1], piv[2], piv[2]+(piv[2]-piv[1])*.8)
            axes = [unit(np.cross(e-a, self.P)) for a, e in zip(piv, ends)]
            if name == 'thumb' and step < 1:
                # It goes over the near edge and hangs down her side of it.
                best = None
                for swing in range(-50, 51, 5):
                    for bend in range(-20, 61, 5):
                        for tip in (0, 8, 16, 24):
                            root = (R.from_rotvec(self.P*swing, degrees=True)*R.from_rotvec(axes[0]*bend, degrees=True)).as_rotvec(degrees=True)
                            turns = [root, axes[1]*tip, axes[2]*tip*.7]
                            q = [turn.apply(k-self.wrist)+at for k in self.digit(name, turns)]
                            near_ = np.array([depth(k).min() for k in q])
                            if near_.min() < .0002:
                                continue
                            low = q[2][:, 2].mean()-LIP
                            cost = near_[2]*2+max(0, low+.012)*3+(abs(swing)+abs(bend-10))*.00018+tip*.0001
                            if best is None or cost < best[0]:
                                best = cost, turns, near_, (swing, bend, tip, round(low*1000))
                if best:
                    print('thumb over the edge', best[3])
                    gaps.append(best[2])
                    keys += best[1]
                    continue
            place = lambda g: [turn.apply(q-self.wrist)+at for q in self.digit(name, np.array(axes)*g[:, None])]
            most = np.array([38, 30, 34.]) if name == 'thumb' else np.array([72, 46, 38.])
            angle = np.zeros(3) if name == 'thumb' else np.array([-14., 4., 3.])
            # Start clear of the stone: lift the root of the digit until it is.
            while min(depth(q).min() for q in place(angle)) < .0002 and angle[0] > -46:
                angle = angle-[1., .2, .1]
            free = np.ones(3, bool)
            while free.any():
                trial = np.minimum(angle+np.array([1., .34, .24])*step*free, most)
                k = np.array([depth(q).min() for q in place(trial)]) < .0002
                if k.any():
                    k = np.flatnonzero(k).max()+1
                    if not free[:k].any():
                        break
                    free[:k] = False
                    continue
                if np.allclose(trial, angle):
                    break
                angle = trial
            gaps.append([depth(q).min() for q in place(angle)])
            keys += list(np.array(axes)*angle[:, None])
        return at, np.array(keys), np.array(gaps)


def solve(d):
    left, right = Hand(d, 'l'), Hand(d, 'r')
    G, grip, gap = right.grip(RADIUS)
    print('grip gaps mm', (gap*1000).round(2), 'centre', G.round(4))
    assert gap.max() < .004 and (gap < .001).sum() >= 4, gap
    a, b = piles()
    take, put = local(b[-1]), local(a[-1])
    rows = []

    def key(t, at, F, P, curl, lean):
        rows.append([t, *at, *right.aim(F, P).as_quat(), curl, *lean])
    flat = right.aim((1, .10, -.10), (0, 0, -1))
    x0 = .150
    zr = right.rest(flat, grip, .36, x0, LIP)
    home = np.array([x0, .205, zr])+flat.apply(G)
    rim = lambda x: np.r_[local((x, -10.98, 0))[:2], 1.177+.127-.32]
    down = right.approach(G, grip, take, np.array([local(p) for p in b[:-1]]), rim(41.80), 0)
    cross = right.approach(G, grip, put, np.array([local(p) for p in a[:-1]]), rim(41.28), -30)
    show = ((.40, -.86, .32), (-.42, .10, .90))
    roll = ((.52, -.78, .36), (-.86, -.28, .42))
    up = np.array([-.045, 0, .125])
    sight = np.array([.325, .050, 1.235])
    idle, reach, far = (3, 0, 0), (25, -9, 2), (21, -15, 2)

    def leg(t, src, dst, hs, hd, ls, ld):
        key(t+.00, home, (1, .10, -.10), (0, 0, -1), .36, idle)
        key(t+.40, home+[-.02, 0, .07], (.98, .06, -.14), (.05, 0, -1), .38, idle)
        key(t+.95, home+[-.02, 0, .17], (.97, .02, -.18), (.18, 0, -.98), .40, (ls[0]*.5, ls[1]*.5, 0))
        key(t+1.75, src+up, *hs, .50, ls)
        key(t+2.25, src, *hs, .70, ls)
        key(t+2.48, src, *hs, 1., ls)
        key(t+2.98, src+[-.05, 0, .13], *hs, 1., (ls[0]*.8, ls[1]*.8, 0))
        key(t+3.95, sight, *show, 1., (4, 1, 0))
        key(t+4.75, sight+[.012, -.012, .016], *roll, 1., (6, 1, 2))
        key(t+5.55, sight+[-.008, .006, .022], *show, 1., (5, 0, 2))
        key(t+6.20, sight+[.004, .000, .004], *roll, 1., (4, 0, 0))
        key(t+7.35, dst+[-.04, 0, .13], *hd, 1., (13, ld[1]*.7, 0))
        key(t+7.95, dst, *hd, 1., ld)
        key(t+8.15, dst, *hd, .70, ld)
        key(t+8.60, dst+up, *hd, .50, (12, ld[1]*.6, 0))
        key(t+9.75, home+[-.02, 0, .15], (.97, .04, -.16), (.16, 0, -.99), .40, (5, 0, 0))
        key(t+10.10, home+[-.02, 0, .06], (.98, .06, -.14), (.05, 0, -1), .38, idle)
        key(t+10.50, home, (1, .10, -.10), (0, 0, -1), .36, idle)
    leg(1.2, take, put, down, cross, reach, far)
    leg(14.6, put, take, cross, down, far, reach)
    K = np.array(rows)
    end = K[0].copy()
    end[0] = 27.6
    first = K[0].copy()
    first[0] = 0
    K = np.vstack((first, K, end))
    for i in range(1, len(K)):
        if K[i, 4:8]@K[i-1, 4:8] < 0:
            K[i, 4:8] *= -1
    best = None
    seats = [(r, n) for r in np.arange(6, 41, 8.) for n in np.arange(.150, .212, .012)]
    for step in (2., .25):
        if best:
            seats = [(best[1]+r, best[2]+n) for r in (-4, 0, 4) for n in (-.006, 0, .006)]
            best = None
        for rise, near in seats:
            a = np.radians(rise)
            lf = left.aim((np.cos(a), .16, np.sin(a)), (np.sin(a), 0, -np.cos(a)))
            at, keys, gaps = left.drape(lf, -.185, near, step)
            cost = gaps[:4].min(1).sum()*4+gaps[:4].sum()+abs(rise-18)*.0025+max(0, .0002-gaps.min())*50
            if best is None or cost < best[0]:
                best = cost, rise, near, at, keys, gaps, lf
    _, rise, near, at, keys, gaps, lf = best
    print('left hand on the edge: rise', rise, 'wrist', at.round(3), 'gaps mm by link', (gaps*1000).round(1).tolist())
    return dict(G=G, right=grip, left=keys, keys=K, take=take, put=put, rest=at, turn=lf.as_quat())


def header(s, d):
    ids = {k: i for i, k in enumerate(d['bones'])}
    piv = d['pivot'].astype(float)
    row = lambda v: '{'+','.join(f'{x:.6g}' for x in v)+'}'
    table = lambda n, w, a: (f'    inline static constexpr double {n}[][{w}]={{\n'
                             + ''.join('        '+row(v)+',\n' for v in a)+'    };\n')
    links = [('Hips', 'pelvis', None), ('Spine1', 'spine_01', 'pelvis'), ('Spine2', 'spine_02', 'spine_01'),
             ('Spine3', 'spine_03', 'spine_02'), ('Collar', 'clavicle_r', 'spine_03'), ('Joint', 'upperarm_r', 'clavicle_r'),
             ('Upper', 'lowerarm_r', 'upperarm_r'), ('Lower', 'hand_r', 'lowerarm_r'), ('Hip', 'thigh_r', 'pelvis'),
             ('Thigh', 'calf_r', 'thigh_r'), ('Calf', 'foot_r', 'calf_r')]
    text = """#pragma once

namespace Lemuria
{
// Suri's measured grip and blocking, written by stallkeeper_fit.py from her
// fitted skin and the two fruit baskets. Local metres: +X to the public, +Y
// her right, +Z up from the paving. Rotation vectors in degrees, quaternions
// XYZW. Links are for the right side; the left mirrors Y.
struct FSuriKeys
{
"""
    text += f'    static constexpr double Station[]={row(STATION)};\n'
    text += f'    static constexpr double Take[]={row(s["take"])},Put[]={row(s["put"])};\n'
    text += f'    static constexpr double Palm[]={row(s["G"])};\n'
    text += f'    static constexpr double Rest[]={row(s["rest"])},RestTurn[]={row(s["turn"])};\n'
    text += f'    static constexpr double Ankle[]={row(piv[ids["foot_r"]])};\n'
    for n, a, b in links:
        text += f'    static constexpr double {n}[]={row(piv[ids[a]]-(piv[ids[b]] if b else 0))};\n'
    text += '    // Seconds; the ball under the palm; hand turn; closure; lean, turn, side bend.\n'
    text += table('Work', 12, s['keys'])+table('Right', 3, s['right'])+table('Left', 3, s['left'])
    return text+'};\n}\n'


if __name__ == '__main__':
    with np.load(Path(sys.argv[1])/'Suri.npz') as z:
        d = {k: z[k] for k in z.files}
    s = solve(d)
    print('take', s['take'].round(3), 'put', s['put'].round(3))
    Path(sys.argv[2]).write_text(header(s, d), encoding='ascii')
