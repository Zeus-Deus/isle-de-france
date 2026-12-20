"""CPU check: python check_carrier_skin.py SK_Neri.bin frames.raw (NumPy, SciPy).

Pass frames.raw to the standalone check_carrier_step executable to write poses.
Units: metres, seconds, degrees. No interpolation or assumption of frame state.
"""
import json
import struct
import sys

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.sparse import csr_matrix


NAMES = ("Root", "pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r",
         "foot_l", "foot_r", "ball_l", "ball_r")
FLOOR = .32
PARENTS = (0, 1, 1, 2, 3, 4, 5, 6, 7)


def read_worker(path):
    with open(path, "rb") as stream:
        magic, count, faces, joints = struct.unpack("<4sIII", stream.read(16))
        assert magic == b"WRK1" and joints == 61
        bones = np.fromfile(stream, "S32,<i4,3<f4", joints)
        vertices = np.fromfile(stream, "3<f4,3<f4,2<f4,3<f4,<f4,<u4,4u1,4u1", count)
        tri = np.fromfile(stream, "<u4", faces * 3).reshape(-1, 3)
        assert not stream.read(1) and len(vertices) == count and tri.max() < count
    names = list(bones["f0"].astype(str))
    order = [names.index(k) for k in NAMES]
    assert list(bones["f1"][order]) == [-1] + [order[k] for k in PARENTS]
    # No upper-body channels in this test. Descendants inherit their parent.
    links = []
    for i, parent in enumerate(bones["f1"]):
        assert parent < i
        links.append(order.index(i) if i in order else links[parent])
    p = vertices["f0"].astype(float)
    j, w = vertices["f6"], vertices["f7"]
    assert np.all(w.sum(1) == 255) and j.max() < joints
    assert len(np.unique(p, axis=0)) == len(np.unique(np.c_[p, j, w], axis=0))
    # Sparse linear blend skinning operator on stacked 3x4 world transforms.
    cols = np.asarray(links)[j, None] * 4 + np.arange(4)
    vals = np.c_[p, np.ones(count)][:, None, :] * (w[:, :, None] / 255.)
    skin = csr_matrix((vals.ravel(), cols.ravel(), np.arange(count+1) * 16),
                      shape=(count, 4*len(order)))
    skin.eliminate_zeros()
    return bones["f2"][order].astype(float), p, skin, vertices, tri


def world(samples, pivots):
    local = samples[:, 9:].reshape(-1, 9, 3)
    yaw = np.zeros((len(samples), 1, 3))
    yaw[:, 0, 2] = samples[:, 6]
    r = Rotation.from_rotvec(np.concatenate((yaw, local), axis=1).reshape(-1, 3),
                             degrees=True).as_matrix().reshape(-1, 10, 3, 3)
    q = np.empty((len(r), 10, 3))
    q[:, 0] = samples[:, 3:6]
    for i, parent in enumerate(PARENTS, 1):
        r[:, i] = r[:, parent] @ r[:, i]
        d = pivots[i] - pivots[parent]
        q[:, i] = q[:, parent] + r[:, parent] @ d
        assert np.allclose(np.linalg.norm(q[:, i]-q[:, parent], axis=1),
                           np.linalg.norm(d), atol=1e-10, rtol=0.)
    offsets = q - np.einsum("tjik,jk->tji", r, pivots)
    affine = np.concatenate((r, offsets[..., None]), axis=3)
    return q, r, affine.transpose(1, 3, 0, 2).reshape(40, -1)


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def patch_checks(points, bottom, bind, pitch, planted, cuts, report):
    z = points[:, :, 2] - FLOOR
    assert bottom.min() > -.002
    report["plant_height"] = max(report["plant_height"], abs(bottom[planted]).max())
    flat = abs(pitch) < 1.e-7
    heel = (bind[:, 0] < -.126) & (bind[:, 2] < .00001)
    toe = (abs(bind[:, 0]-.096887) < .00001) & (bind[:, 2] < .002)
    assert heel.any() and toe.any()
    for start, stop in cuts:
        for a, b in runs(planted[start:stop]) + start:
            # Use the same mid-stance flat reference for the entire contact.
            k = a + np.flatnonzero(flat[a:b])[0]
            # Track whichever pieces of the curved sole are actually in
            # contact, as well as fixed heel and toe witnesses below.
            touching = z[a:b] <= bottom[a:b, None] + .00005
            assert touching.any(1).all()
            delta = points[a:b, :, :2] - points[k, :, :2]
            drift = np.linalg.norm(delta[touching], axis=1).max()
            report["contact_drift"] = max(report["contact_drift"], drift)
            for name, mask, ids in (("heel", pitch < -1.e-7, heel),
                                    ("flat", flat, bind[:, 2] < .00001),
                                    ("toe", pitch > 1.e-7, toe)):
                rows = mask[a:b]
                if not rows.any():
                    continue
                xy = points[a:b][rows][:, ids, :2] - points[k, ids, :2]
                report[name+"_drift"] = max(report[name+"_drift"], np.linalg.norm(xy, axis=2).max())
                report[name+"_height"] = max(report[name+"_height"], abs(z[a:b][rows][:, ids]).max())
        lane_lifts = []
        for a, b in runs(~planted[start:stop]) + start:
            peak = bottom[a:b].max()
            lane_lifts.append(peak)
            report["min_step_lift"] = min(report["min_step_lift"], peak)
            report["max_step_lift"] = max(report["max_step_lift"], peak)
            assert bottom[(a+b)//2] > .010
        if stop-start > 2000:
            assert np.ptp(lane_lifts[2:-2]) > .002, "vary lift with stride length"


def check(samples, worker):
    pivots, p, skin, _, _ = worker
    assert np.isfinite(samples).all() and np.isin(samples[:, 8], [1., 2., 3.]).all()
    cuts = []
    for hz in (15, 24, 30, 40, 60, 90, 120, 165):
        for back in (0, 1):
            (cut,) = runs((samples[:, 0] == hz) & (samples[:, 1] == back))
            a, b = cut
            assert a == (cuts[-1][1] if cuts else 0)
            assert np.array_equal(samples[a:b-1, 2], np.arange(b-a-1)/hz)
            assert samples[b-1, 2] == samples[-1, 2] > samples[b-2, 2]
            assert len(runs(samples[a:b, 8] != 3)) == 25
            cuts.append(cut)
    assert cuts[-1][1] == len(samples)
    q, r, transforms = world(samples, pivots)
    right = r[:, 0, :, 1]
    report = dict(plant_height=0., contact_drift=0., min_step_lift=1., max_step_lift=0.)
    # At toe-off, pressure has already shifted toward the supporting leg.
    transfer = np.einsum("ti,ti->t", q[:, 1]-.5*(q[:, 6]+q[:, 7]), right)
    off = np.flatnonzero((samples[:-1, 8] == 3) & (samples[1:, 8] != 3)) + 1
    assert len(off) == 25*len(cuts)
    signs = np.where(samples[off, 8] == 2, 1., -1.)
    report["min_load_shift"] = (transfer[off]*signs).min()
    assert report["min_load_shift"] > .005
    line = np.einsum("ti,ti->t", q[:, 7]-q[:, 6], r[:, 0, :, 0])
    for a, b in cuts:
        straight = np.abs(samples[a:b, 6]-(270. if samples[a, 1] else 90.)) < 1.
        assert np.corrcoef(line[a:b][straight], samples[a:b, 7][straight])[0, 1] > .95
    # Compare the bright lower piping in the fitted smock across the gait.
    vertices = worker[3]
    hem = (vertices["f5"] == 2) & (vertices["f3"][:, 2] > .3) & (p[:, 2] < .780)
    left = p[hem, 1] < 0.
    assert left.any() and not left.all()
    z = skin[hem] @ transforms[:, 2::3]
    report["hem_span"] = np.ptp(z, axis=0).max()
    report["hem_asymmetry"] = abs(z[left].mean(0)-z[~left].mean(0)).max()
    assert report["hem_span"] < .14 and report["hem_asymmetry"] < .025
    for name in ("flat", "heel", "toe"):
        report[name+"_drift"] = report[name+"_height"] = 0.
    for i in (4, 6):
        gap = np.einsum("ti,ti->t", q[:, i+1]-q[:, i], right)
        report[NAMES[i][:-2]+"_signed_gap"] = gap.min()
        assert gap.min() > .025
    # Distance along the ankle line is a lower bound on sole separation.
    axis = q[:, 7, :2]-q[:, 6, :2]
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    edges = []
    for side in range(2):
        planted = (samples[:, 8].astype(int) & (1 << side)) != 0
        pitch = -r[:, 6+side, 2, 0]
        assert pitch.min() < -.10 and pitch.max() > .20
        ids = np.where((p[:, 2] < .03) & ((p[:, 1] > 0) == side))[0]
        # Only the upturned toe can contact above the flat/heel band.
        # Still compute the true minimum below from every sole vertex.
        low = (p[ids, 2] < .002) | ((p[ids, 0] > .09) & (p[ids, 2] < .012))
        patch = np.empty((len(samples), low.sum(), 3))
        edge = np.empty(len(samples))
        bottom = np.empty(len(samples))
        soles = skin[ids]
        for a in range(0, len(samples), 128):
            b = min(a+128, len(samples))
            xyz = (soles @ transforms[:, a*3:b*3]).reshape(len(ids), -1, 3).transpose(1, 0, 2)
            patch[a:b] = xyz[:, low]
            # Include every sole vertex for the actual lowest point, even when
            # the curved front edge becomes the contact during push-off.
            projection = np.einsum("tni,ti->tn", xyz[:, :, :2], axis[a:b])
            edge[a:b] = projection.min(1) if side else projection.max(1)
            bottom[a:b] = xyz[:, :, 2].min(1) - FLOOR
        patch_checks(patch, bottom, p[ids[low]], pitch, planted, cuts, report)
        for start, stop in cuts:
            if samples[start, 0] == 165:
                speed = np.linalg.norm(np.gradient(q[start:stop, 6+side], axis=0), axis=1)*165.
                fast = ~planted[start:stop] & (speed > 1.)
                assert bottom[start:stop][fast].min() > .001
        edges.append(edge)
    report["sole_separation"] = (edges[1]-edges[0]).min()
    print(json.dumps(dict(samples=len(samples), metres=report), indent=2))
    assert report["sole_separation"] > .012
    assert .018 < report["min_step_lift"] <= report["max_step_lift"] < .08
    assert all(v <= .002 for k, v in report.items() if k.endswith(("_height", "_drift")))


if __name__ == "__main__":
    check(np.fromfile(sys.argv[2], "=f8").reshape(-1, 36), read_worker(sys.argv[1]))