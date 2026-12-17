"""Le Morne, west escarpment. Metres, X north Y east; see CREDITS.md."""

import hashlib
from pathlib import Path

import numpy as np
import rasterio
import requests
from scipy import ndimage as ndi

# WGS84 local tangent approximation at the west shore. GLO-30 is point sampled.
LAT, LON = -20.453727, 57.31208
NORTH, EAST = 110710.0, 104344.0
DEM_URL = (
    "https://copernicus-dem-30m.s3.amazonaws.com/"
    "Copernicus_DSM_COG_10_S21_00_E057_00_DEM/"
    "Copernicus_DSM_COG_10_S21_00_E057_00_DEM.tif"
)


def source(cache, name, url, sha):
    p = cache / name
    if not p.exists():
        r = requests.get(url, timeout=90)
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest() != sha:
            raise ValueError(f"Unexpected download: {url}")
        p.write_bytes(r.content)
    if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Source changed: {name}")
    return p


def load_dem(cache):
    path = source(
        cache,
        "S21E057.tif",
        DEM_URL,
        "02179c32e8e6384d5d9536eecd9370dc0b42272a1cf0767686dae25369ed8cdc",
    )
    with rasterio.open(path) as src:
        # Crop before spline filtering. Rasterio transforms use pixel corners.
        win = rasterio.windows.from_bounds(57.26, -20.58, 57.45, -20.32, src.transform)
        win = win.round_offsets().round_lengths()
        tx = src.window_transform(win)
        coeffs = ndi.spline_filter(src.read(1, window=win))

    def sample(x, y):
        c = (LON + y / EAST - tx.c) / tx.a
        r = (LAT + x / NORTH - tx.f) / tx.e
        return ndi.map_coordinates(coeffs, [r - 0.5, c - 0.5], order=3, prefilter=False)

    return sample


def ramp(a, b, x):
    f = np.clip((x - a) / (b - a), 0.0, 1.0)
    return f * f * (3.0 - 2.0 * f)


def layout(dem):
    """One connected triangulation across all detail bands, including the coast."""
    from scipy.spatial import Delaunay

    rng = np.random.default_rng(413)
    parcels = []
    previous = None
    for a, b, c, d, step in [
        (-245, 565, 567, 1095, 1.17),
        (-565, 795, 322, 1430, 3.2),
        (-1710, 2190, 205, 2900, 13.0),
        (-7700, 11100, 205, 11400, 34.0),
    ]:
        x, y = np.mgrid[a:b:step, c:d:step]
        if previous is not None:
            lo, hi, left, right = previous
            keep = (
                (x < lo - step * 0.39)
                | (x > hi + step * 0.39)
                | (y < left - step * 0.39)
                | (y > right + step * 0.39)
            )
            x, y = x[keep], y[keep]
        xy = np.column_stack((x.ravel(), y.ravel()))
        xy += rng.uniform(-0.255, 0.255, xy.shape) * step
        parcels.append(xy)
        previous = a, b, c, d
    xy = np.vstack(parcels)
    x, y = xy.T
    z = dem(x, y)
    # Drown the DSM's building/strand artifacts; feather into the parent's coast.
    r = np.hypot(x, y)
    z -= 1.75 + 2.25 * ramp(6, 25, z)
    z += 26 * ramp(320, 530, z) * ramp(2700, 2150, r)
    fade = ramp(245, 490, y) * ramp(11100, 9700, x) * ramp(11400, 10100, y)
    z = fade * (z + 8) - 8
    # Keep one continuous drowned rim, but no horizontal ocean sheet.
    t = Delaunay(xy).simplices
    t = t[(z[t].max(axis=1) > 0) & (np.ptp(x[t], axis=1) < 85) & (np.ptp(y[t], axis=1) < 85)]
    regional = r[t].mean(axis=1) > 2600
    return np.column_stack((xy, z)), t, regional


def noise(a, b, sx, sy, seed, order=1):
    """Unit-ish value noise. Rotate the domain to avoid an axis-aligned lattice."""
    u, v = a / sx, b / sy
    theta = (seed * 2.39) % 6.28
    c, s = np.cos(theta), np.sin(theta)
    tile = np.random.default_rng(seed).standard_normal((256, 256))
    return ndi.map_coordinates(
        tile, [c * u + s * v, c * v - s * u], order=order, mode="grid-wrap"
    ) * (1.45 if order == 1 else 1.13)


def erode(p, drainage=None):
    """Sculpt transverse to a tilted chart to allow overhangs without tearing."""
    result = p.copy()
    x, y, z = result.T
    x0 = x - 105
    # The crown, scree apron and forest: local and regional low-amplitude erosion.
    # Restore the long bench on the south spur before breaking out the rock.
    apron = ramp(-533, -326, x0) * ramp(-152, -249, x0)
    z += (
        apron
        * ramp(18, 115, z)
        * ramp(1560, 968, y)
        * (45 + 6 * noise(x, y, 78, 94, 15) + 17 * ramp(-305, -225, x0))
    )
    z += (
        ramp(4, 45, z)
        * (1.0 - 0.78 * ramp(470, 555, z))
        * (
            noise(x, y, 52, 60, 106) * 2.8
            + noise(x, y, 23, 21, 31) * 1.5
            + noise(x, y, 8, 7, 92) * 0.88
            + noise(x, y, 3, 3, 33) * 0.43
        )
    )
    # W edge. Basalt columns follow sets of gently converging/leaning joints.
    use = (x0 > -395) & (x0 < 545) & (y < 1205) & (z > 42)
    u, h, q = x0[use], z[use], y[use]
    w = ramp(-395, -190, u) * ramp(545, 355, u) * ramp(1205, 975, q) * ramp(42, 160, h)
    v = q + 0.80 * h
    joint = (
        u
        + 0.063 * (h - 350)
        + noise(u, h, 138, 130, 88, 3) * 5.5
        + 1.35 * noise(u, h, 27, 64, 23, 3)
        + 0.42 * noise(u, h, 9, 23, 71)
    )
    strata = h + 0.09 * u + 3.2 * noise(u, v, 74, 95, 16) + noise(u, v, 20, 19, 66) * 1.2
    # Roll the lower apron inward, then push the rim outward to give a scarp
    # instead of the broad Gaussian rollover in the 30 m satellite observations.
    d = np.interp(
        h,
        [50, 120, 222, 273, 335, 385, 421, 475, 525, 560],
        [0, -6, -28, -36, -25, -4, 6, -5, -8, 0],
    )
    # Stepped north wall, broken cornice and split south bastion. Different
    # fracture lengths and feet avoid an extruded constant cross-section.
    for center, width, foot, head, amount, lean in [
        (391, 74, 157, 414, 32, 0.08),
        (352, 22, 222, 476, 10, 0.06),
        (313, 24, 201, 489, -22, 0.126),
        (271, 51, 193, 489, 17, 0.03),
        (209, 51, 168, 470, -13, 0.04),
        (161, 31, 220, 421, 19, -0.015),
        (105, 62, 233, 433, 24, -0.04),
        (52, 19, 114, 440, -20, -0.11),
        (13, 24, 176, 372, 16, -0.11),
        (-34, 29, 270, 515, -19, 0.02),
        (-82, 28, 155, 400, 14, 0.01),
        (-117, 49, 135, 463, 22, 0.074),
        (-143, 12, 270, 467, -19, 0.07),
        (-163, 18, 125, 430, 33, 0.057),
        (-209, 27, 116, 430, 20, 0.02),
        (-232, 63, 93, 323, 14, 0.055),
    ]:
        lateral = abs(joint - center - lean * (h - 310)) / width
        d += (
            amount
            * np.maximum(0, 1 - lateral**1.45)
            * ramp(foot - 70, foot + 38, h)
            * ramp(head + 20, head - 15, h)
        )
    # Save the broad shape before adding damage. A long cooling joint must
    # terminate where it meets a resistant block rather than fluting the whole
    # exposed wall. The low-frequency residual still varies across the scarp.
    core=d.copy()
    # Coarse longitudinal buttresses; narrow seams where cooling joints meet.
    spine = noise(joint, v, 36, 260, 184)
    fine = noise(joint, v, 14, 140, 110)
    pores = noise(joint, v, 5.4, 47, 51)
    # Keep narrow fractures on the raking sides of a few large buttresses.
    # At the crest the resistant cap forms a broader shoulder, not a row of fins.
    partition = noise(u, v, 94, 103, 148, 3)
    fluting = (.42 + .61 * ramp(-.94,1.34,partition)) * (1.-.56*ramp(393,492,h))
    d += fluting * (
        np.clip(spine, -1.7, 1.35) * 6.6
        + np.clip(fine, -1.9, 1.25) * 3.33
        - np.maximum(0, 1 - abs(fine) * 4.7) * 3.4
        + pores * 1.41
        + 0.59 * noise(joint, v, 2.4, 17, 149)
    )
    # Discontinuous shelves and cross-joints. Erosion is most pronounced in
    # the middle of the escarpment, less so under the tiny summit thickets.
    d += (
        noise(u, strata, 34, 8, 98) * .88
        + noise(u, strata, 15, 3.8, 53) * 0.58
        + noise(u, v, 5, 6, 40) * 0.93
        + noise(u, v, 1.7, 2.5, 102) * 0.53
    )
    # The recessed amphitheatre erodes differently to its buttresses; break
    # continuous joints with broad, less fluted blocks of resistant cap rock.
    strength = ramp(-1.6, 0.9, noise(u, v, 83, 103, 114, 3))
    relief = ramp(-32, -86, u) * ramp(-225, -157, u) * ramp(282, 408, h)
    d *= (1 - 0.315 * strength) * (1 - 0.36 * relief)
    d += 3.8 * noise(u, v, 26, 34, 120) * strength - 17 * relief
    # Brecciated contact bands and column flats. A sharp fracture in one
    # block runs into unbroken material in the next, rather than a curtain
    # of perfectly parallel extrusions.
    lean = joint - 0.13 * strata + 0.012 * q
    joint_set = np.abs(noise(lean, v, 16, 104, 75))
    arris = np.clip(joint_set * 3.1 - 1.0, -1.0, 1.0)
    cut = ramp(0.42, -0.07, joint_set) * ramp(-1.0, 1.0, noise(u, v, 38, 77, 183))
    boulder = np.minimum(noise(joint, v, 8.5, 31, 96), noise(lean, v, 17, 17, 131))
    d += (.39+.52*fluting)*(2.25*arris - 6.9*cut + 2.3*np.clip(boulder,-1.7,.90))
    # The DEM cannot resolve separate lava benches. Carve broken flow units
    # on the inclined chart: the lower contact is steep, with a much longer
    # ramp back into the cliff above. Gaps follow rockfall scars and gullies.
    widths = 1. + .18*noise(u,v,49,115,416,3)
    zone = ramp(118,205,h)*ramp(526,412,h)
    # Flows terminate at deep, oblique cooling joints. Fault offset persists
    # through successive levels of the same block, not across the whole wall.
    fracture = noise(joint,v,47,190,278,3)
    block_offset = 5.3*np.tanh(fracture*1.52)
    gutter = ramp(.32,.048,np.abs(fracture))*ramp(-1.22,.93,partition)
    dip = .04*u + 3.5*noise(u,v,91,129,871,3) + .89*noise(u,v,19,23,691,3) + block_offset
    shelves = np.zeros_like(u)
    for datum, thickness, reach, seed in [
        (153,26,8.5,605), (196,37,8.7,715), (249,20,7.6,718),
        (274,14,4.7,215), (307,34,11.3,219), (357,31,9.3,247),
        (401,21,6.6,221), (435,29,8.1,444), (469,13,3.8,182)]:
        # Not a continuous contour around the whole hill: units pinch out.
        end = noise(u,v,46,124,seed,3)
        edge = 2.88*noise(joint,v,61,73,seed+830,3)
        az = (h + dip - datum + edge + 1.35*end) / (thickness*np.clip(widths,.68,1.29))
        crown = ramp(-.20,.043,az) * ramp(1.13,.13,az)
        hollow = ramp(-.88,-.39,az) * ramp(-.051,-.23,az)
        shelves += (.053+.965*ramp(-.78,.85,end))*reach*(crown-.38*hollow)
    ledges=zone * (1.-.32*ramp(-.8,1.1,partition))
    d += ledges*((1.-.86*gutter)*.947*shelves + .88*noise(u,strata+block_offset,23,5.5,170)-6.71*gutter)
    d += zone*(5.8*noise(joint,v,77,68,775,3)-2.9*ramp(.68,1.62,partition))
    # Independent angular blocks on the western wall. Intersections of tilted
    # fracture planes give long quiet faces and abrupt shelves at the flanks.
    # Use the same inclined chart as the rest of the geometry: no separate
    # floating solids, gaps, or projection of the site photographs.
    planes=np.zeros_like(d);preserved=np.zeros_like(d)
    along=u+.034*(h-338)+1.9*noise(u,v,32,63,192,3)
    strata0=h+.052*u+2.9*noise(u,v,74,55,367,3)
    for cx,cz,sx,sz,lean,tilt,depth in [
        (-175,291,67,90,-.09,.24,16),(-94,357,71,79,.14,-.27,-16),
        (-30,435,86,57,-.3,.16,13),(-21,258,64,78,.18,.23,11),
        (67,354,73,109,-.13,-.41,23),(145,414,82,60,.32,.28,-13),
        (157,273,102,77,.49,-.13,18),(242,357,63,83,-.4,.07,21),
        (312,403,69,67,.12,-.2,-17),(377,298,114,106,-.12,.13,24),
        (384,421,48,61,-.3,.17,16)]:
        xx=(along-cx+lean*(strata0-cz))/sx
        zz=(strata0-cz+tilt*(along-cx))/sz
        clipped=np.maximum.reduce([xx,-.87*xx,zz,-zz,.67*xx-.78*zz,-.84*xx+.55*zz])
        cap=ramp(.61,.36,clipped)
        face=np.clip(1.91*(1.-clipped),0.,1.02+.27*xx-.18*zz)
        planes+=depth*face
        preserved=np.maximum(preserved,cap)
    mask=preserved*ramp(135,226,h)*ramp(495,391,h)
    # Keep scars in the scree underneath a block and on its ragged edges.
    # Very fine spall remains on the slabs but the longitudinal furrows stop.
    base=.83*core*(1.-.315*strength)*(1.-.36*relief)-17*relief
    base+=.76*noise(u,v,7,9,404)+.32*noise(u,v,3,3,481)
    d+=.91*mask*(base-d)+.56*planes
    d *= w * ramp(555, 458, h)
    y[use] -= 0.80 * d
    z[use] += d
    # Widen high shoulders modestly and give the north headwall a steeper edge.
    x[use] += (
        ramp(130, 382, h)
        * ramp(1205, 1010, q)
        * (
            ramp(90, 340, u) * ramp(544, 409, u) * 31
            - ramp(-43, -130, u) * ramp(-395, -206, u) * 28
        )
    )
    # Harden the north cornice and preserve the true summit. This monotone
    # vertical profile flattens the crown above massive basalt escarpments.
    rise = ramp(135, 313, x - 105) * ramp(687, 460, x) * ramp(1390, 1100, y)
    z += rise * np.interp(z, [0, 160, 301, 399, 461, 522, 560], [0, 0, 20, 50, 37, 8, 0])
    # Shear in depth at constant elevation, steepening the bare structural
    # wall while preserving the thickness of the summit and the talus toe.
    y += (
        ramp(-246, -75, x)
        * ramp(632, 449, x)
        * ramp(1225, 917, y)
        * np.interp(z, [0, 100, 196, 280, 407, 472, 530], [0, 2, 29.69, 12.63, -31, -14.8, 0])
    )
    # The central prow is separated from its flanking slabs by recessed
    # fracture sets. Construct them on the existing wall, preserving the
    # DEM summit, apron and all elevation samples. The depth change is a
    # one-to-one shear: shared mesh edges remain connected at the split.
    western = (x > -248) & (x < 578) & (y < 1195) & (z > 117) & (z < 528)
    a,b,c = x[western], y[western], z[western]
    envelope = ramp(-248,-78,a)*ramp(578,411,a)*ramp(1195,971,b)
    fracture = noise(a,c,32,55,381,3)*1.69 + noise(a,c,9,21,713)*.61
    cleft = np.zeros_like(a)
    # centre, half-width, depth, toe and cap, lean over one metre rise
    for centre, half, depth, toe, roof, pitch in [
        (-51,18,14,207,380,.19),(-14,12,16,226,389,-.13),
        (48,26,24,202,458,.19),(102,17,17,279,438,-.29),
        (147,26,33,209,424,.095),(182,12,15,243,373,-.21),
        (241,22,22,167,447,.115),(279,34,13,214,397,-.13),
        (350,26,26,236,415,-.16),(410,22,22,211,376,.18)]:
        along=a-centre-pitch*(c-317)+fracture
        transverse=c+.131*along+noise(a,c,25,37,centre+870)*2.8
        reach=ramp(toe-27,toe+38,transverse)*ramp(roof+31,roof-23,transverse)
        offset=along/half
        fault=np.maximum(0.,1.-abs(offset)*(.82+.21*np.sign(offset)))
        flank=ramp(.57,.98,offset)*ramp(1.95,1.24,offset)
        cleft+=depth*reach*(fault**1.13-.355*flank)
    # A branch of the north-facing drain steps across successive flows.
    # The roof of each resistant flow survives the undercut as a short
    # spur. One full-height trench here used to make an implausibly empty
    # slot. Keep breakouts tied to strata, rather than to the vista.
    chasm = a - 182. + .21 * (c - 317.) + fracture
    pillar = ramp(24., 3., abs(chasm - 3.)) * ramp(209., 262., c) * ramp(377., 331., c)
    ledges = np.zeros_like(c)
    bench_z = c + .105 * chasm + noise(a,c,15,28,983)*1.45
    for top, run, height, recess in [(250., 8., 14., -4.), (273., 12., 22., 3.),
                                     (292., 10., 12., -1.), (312., 16., 21., 5.),
                                     (343., 14., 18., 2.)]:
        step = ramp(top-height, top-height*.37, bench_z)*ramp(top+3.,top-1.6,bench_z)
        ledges += step * run * ramp(22., 6., abs(chasm-recess))
    cleft = cleft*(1.-.41*pillar) - pillar*(.82*ledges + 1.26*noise(a,c,6,9,593))
    shear=envelope*cleft*ramp(117,194,c)*ramp(528,433,c)
    # Preserve DEM heights. Ease the high prow back into the crown and
    # let its two shoulders project, retaining the broken lower bastion.
    # The smooth depth limit protects the mass behind the scarp.
    rim = ramp(361,437,c)*ramp(528,488,c)*ramp(1187,931,b)
    prow = ramp(116,187,a)*ramp(254,207,a)
    north = ramp(219,274,a)*ramp(392,337,a)
    south = ramp(56,96,a)*ramp(142,105,a)
    shelf = rim*(29.5*prow - 23.*north - 2.*south)
    shear += shelf*(1.-ramp(6.,35.,np.maximum(shear,0.))*.81)
    y[western]+=shear
    if drainage is not None:
        # Weathering registration: water retention follows the cut, while
        # erosion and iron exposure peak at its arris. Not baked illumination.
        drainage[western,0]=ramp(1.3,19.,shear)
        drainage[western,1]=ramp(-.55,-6.8,shear)
    return result


# Vertex RGB multiplies a neutralised photo surface (mean 0.48 linear).
GAIN = 0.48
ATLAS_SIZE = 1344.0


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-10)


def mix(a, b, weight):
    return np.asarray(a) + (np.asarray(b) - a) * weight[:, None]


def surface(p, t):
    from scipy.sparse import csr_matrix

    face = unit(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]))
    # Angle-stable smoothing: avoid letting a single large triangle at a detail
    # boundary dictate shading of an adjoining fine patch.
    links = csr_matrix(
        (np.ones(t.size), (t.ravel(), np.repeat(np.arange(len(t)), 3))), shape=(len(p), len(t))
    )
    normals = unit(links @ face)
    empty = np.linalg.norm(normals, axis=1) < 0.01
    normals[empty] = [0, 0, 1]
    inv = 1.0 / np.maximum(1, np.asarray(links.sum(axis=1)) * 3)

    def smooth(a):
        return (links @ (links.T @ a)) * inv

    broad = smooth(smooth(smooth(normals)))
    crinkle = np.linalg.norm(normals - broad, axis=1)
    up = unit(0.71 * broad + 0.29 * normals)[:, 2]
    curvature = np.einsum("ij,ij->i", smooth(p) - p, normals)
    cavity = ramp(0.01, 0.47, curvature) + crinkle * 0.24
    n = unit(0.77 * normals + 0.23 * broad)
    x, y, z = p.T
    # The wall is hundreds of metres away: isolated two-metre triangles
    # should not read as polished mirrors. Blend the aspect of the attached
    # rock over the connected lava surface rather than across projected UVs.
    # Work *before* cutting North and South so the shared seam stays welded.
    # This changes the shading basis only, not the cliff or plant anchors.
    shoulder = ramp(128., 218., z) * (1.-ramp(965., 1220., y))
    joined = unit(smooth(normals) * .44 + broad * .56)
    turn = np.linalg.norm(joined - n, axis=1)
    mix_aspect = shoulder * .66 * (1. - .82 * ramp(.41, .98, turn))
    proposal = unit(n + mix_aspect[:,None]*(joined - n))
    # Preserve the sides of steep overhangs. Bound every incident corner's
    # loss by the face's own remaining margin above the chart split test.
    facing = np.einsum('ij,ij->i', face, n[t].mean(axis=1))
    tilt = np.linalg.norm(n - proposal, axis=1)
    risk = (facing < .175 + tilt[t].max(axis=1)) & (tilt[t].max(axis=1) > 0.)
    proposal[t[risk].ravel()] = n[t[risk].ravel()]
    n = np.where((shoulder > 0.)[:,None], proposal, n)
    v = y + 0.8 * z
    # West chart is dimensioned in metres, not latitude; no projected photos.
    uv = np.column_stack((x + 627, 1560 - v)) / ATLAS_SIZE
    flow = x + 0.055 * z + noise(x, v, 21, 66, 34) * 1.3
    band = z + 0.11 * x + noise(x, v, 66, 72, 211) * 4.0
    wash = noise(flow, v, 11, 101, 47)
    pores = noise(x, v, 3, 4, 236)
    relief = noise(x, v, 40, 47, 63, 3)
    basin = noise(x, v, 165, 175, 155, 3)
    grain = noise(flow, v, 2.1, 17, 51)
    joints = noise(x, band, 42, 6, 6)
    # Moist gullies and soil pockets, sun-baked basalt plates, iron staining.
    soil = 0.36 * relief + 0.31 * wash + 0.20 * joints + 0.21 * pores + 0.14 * basin
    bench = 1 - ramp(94, 205, z)
    south = ramp(-35, -238, x) * ramp(360, 165, z)
    # A moist couloir on the south bastion above the wooded spur, contrasted
    # with the dry north wall. Shelter follows the broken diagonal footwall.
    couloir = ramp(173, 6, x + 0.19 * (z - 320) + 17 * relief) * ramp(495, 348, z)
    windward = ramp(173, 355, x) * ramp(93, 201, z)
    cover = (
        up
        + 0.39 * soil
        + 0.56 * bench
        + 0.18 * south
        + 0.105 * cavity
        + 0.265 * couloir
        - 0.128 * windward
    )
    # Openings at the margins of lowland forest and along washouts. Apply
    # the same mask to vegetation colour, normal detail and crown placement.
    glade = (
        noise(x, y, 51, 60, 54, 3) + 0.29 * noise(x, y, 18, 24, 85) + 0.085 * noise(x, y, 5, 8, 122)
    )
    breaks = ramp(0.956, 1.67, glade) * ramp(209, 112, z) * ramp(7, 28, z)
    plants = ramp(0.435, 0.798, cover) * ramp(-2, 6, z) * (1.0 - 0.91 * breaks)
    lichen = ramp(0.1, 0.62, cover) * (0.64 + 0.17 * joints)
    rust = ramp(-0.94, 1.27, 0.68 * relief + 0.51 * wash + 0.33 * joints + 0.46 * basin)
    basalt = mix([0.043, 0.046, 0.054], [0.096, 0.067, 0.053], rust)
    saxicolous = mix([0.042, 0.05, 0.024], [0.114, 0.11, 0.050], ramp(-1, 1, soil + basin * 0.55))
    basalt = mix(basalt, saxicolous, lichen * 0.65)
    basalt *= np.clip(
        1 + 0.12 * grain + 0.11 * wash + 0.13 * relief + 0.14 * joints + 0.09 * pores, 0.43, 1.72
    )[:, None]
    # Irregular dark valleys, glossy deep foliage and pale crowns/grass.
    vigour = ramp(-1.32, 1.21, 0.36 * relief + 0.39 * basin + 0.51 * pores + 0.24 * grain)
    leaves = mix([0.018, 0.046, 0.023], [0.078, 0.119, 0.026], vigour)
    straw = ramp(
        0.68, 2.23, -basin * 0.4 + soil + 0.32 * pores + south * 0.22 + ramp(400, 535, z) * 0.4
    )
    leaves = mix(leaves, [0.151, 0.131, 0.042], straw * 0.74)
    basalt = mix(basalt, [0.125, 0.094, 0.049], 0.58 * breaks)
    ao = np.clip(1.0 - cavity * 0.354, 0.51, 1)
    rgb = mix(basalt, leaves, plants) * ao[:, None]
    rough = np.clip(
        0.80 + 0.109 * plants + 0.03 * rust + 0.032 * grain - 0.035 * cavity, 0.67, 0.97
    )
    return n, np.column_stack((np.clip(rgb / GAIN, 0.016, 0.78), rough)), uv, plants


def thickets(p, t, c, plants):
    """Volumetric crowns integrated into an already wooded mountain surface.
    These represent clustered canopy lobes, not individual near-field trees.
    """
    from scipy.spatial import ConvexHull
    from scipy.spatial.transform import Rotation

    rng = np.random.default_rng(4332)
    count = 21750
    mid = p[t].mean(axis=1)
    x, y, z = mid.T
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    # Area, visibility, site suitability and canopy density, not vertex count.
    eligible = (
        (x > -740) & (x < 880) & (y < 1240) & (z > 8) & (z < 509) & (plants[t].mean(axis=1) > 0.55)
    )
    area = np.linalg.norm(f, axis=1)
    weight = (
        eligible
        * area
        * ramp(0.06, 0.41, unit(f)[:, 2])
        * ramp(1240, 805, y)
        * ramp(880, 448, abs(x))
        * (0.36 + 0.64 * ramp(305, 127, z))
    )
    index = rng.choice(len(t), count, p=weight / weight.sum())
    roots = t[index]
    bary = rng.dirichlet(np.ones(3), count)
    anchor = np.einsum("ij,ijk->ik", bary, p[roots])
    x, y, z = anchor.T
    small = np.maximum(ramp(104, 310, z), ramp(0.82, 0.19, unit(f[index])[:, 2]))
    # Interleave emergent trees, broad wind-shaped crowns, thickets and
    # saplings. Patch-scale variation keeps this from looking like a pile of
    # identically sized balls, especially across the low green apron.
    grove = ramp(-1.5, 1.3, noise(x, y, 39, 26, 201) + 0.5 * noise(x, y, 10, 9, 80))
    radius = rng.uniform(1.7, 7.15, count) * (0.68 + 0.59 * grove) * (1 - 0.69 * small)
    axes = radius[:, None] * rng.uniform(0.66, 1.35, (count, 3))
    tall = rng.random(count) < (0.07 + 0.26 * ramp(135, 15, z))
    axes[tall, :2] *= 0.66
    axes[tall, 2] *= 1.48
    axes[~tall, 2] *= rng.uniform(0.56, 1.03, (~tall).sum())
    axes = np.minimum(axes, [9.1, 9.3, 8.4])
    # Tilt each crown separately, with unequal branch tips and broken edges.
    phi = (1 + np.sqrt(5)) * 0.5
    ico = unit(
        np.array([np.roll([a, b * phi, 0], i) for i in range(3) for a in [-1, 1] for b in [-1, 1]])
    )
    hull = ConvexHull(ico)
    tri = hull.simplices.copy()
    v = ico[tri]
    flipped = np.einsum("ij,ij->i", np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), v[:, 0]) < 0
    tri[flipped] = tri[flipped, ::-1]
    corners = ico @ Rotation.random(count, random_state=rng).as_matrix()
    tips = corners * rng.uniform(0.74, 1.22, (count, 12, 1))
    tips += rng.uniform(-0.085, 0.085, tips.shape)
    local = tips * axes[:, None, :]
    center = anchor.copy()
    center[:, 2] += axes[:, 2] * rng.uniform(0.12, 0.49, count)
    center[tall, 2] += 0.12 * axes[tall, 2]
    v = center[:, None, :] + local
    n = unit(tips / axes[:, None, :])
    # Sample from the fine canopy texture strip with independent patch offsets.
    u = rng.uniform(0.017, 0.094, count)[:, None] + local[:, :, 0] / ATLAS_SIZE
    v0 = (
        rng.uniform(0.03, 0.97, count)[:, None]
        - (0.71 * local[:, :, 1] + local[:, :, 2]) / ATLAS_SIZE
    )
    colour = mix([0.015, 0.043, 0.018], [0.064, 0.126, 0.024], rng.beta(1.7, 1.6, count))
    pockets = ramp(-0.6, 1.9, noise(x, y, 29, 25, 97) + 0.33 * noise(x, y, 9, 13, 121))
    colour = mix(colour, [0.118, 0.144, 0.024], 0.72 * pockets)
    palms = ramp(0.29, 1.5, noise(x, y, 71, 57, 51))
    colour = mix(colour, [0.019, 0.063, 0.029], 0.74 * palms)
    colour = 0.74 * colour / GAIN + 0.26 * c[roots, :3].mean(axis=1)
    value = (0.70 + 0.57 * ramp(-0.81, 0.94, n[:, :, 2])) * rng.uniform(0.70, 1.23, n.shape[:2])
    rgba = np.empty((count, 12, 4))
    rgba[:, :, :3] = colour[:, None, :] * value[:, :, None]
    rgba[:, :, 3] = rng.uniform(0.84, 0.96, n.shape[:2])
    return {
        "p": v.reshape(-1, 3),
        "t": (tri + np.arange(count)[:, None, None] * 12).reshape(-1, 3),
        "n": n.reshape(-1, 3),
        "uv": np.stack((u, v0), axis=-1).reshape(-1, 2),
        "c": rgba.reshape(-1, 4),
    }


ROCK_URL = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/rock_face/"


def atlas(cache, uv, plants):
    """A west-chart detail map: neutral rock albedo, vines and canopy clumps.

    This is not a render or colour projection of the site. Rock is synthesised
    from CC0 Rock Face. Use the same UV0 on the diffuse and DirectX normal.
    """
    import cv2
    from PIL import Image

    cv2.setNumThreads(2)

    def photograph(kind, sha):
        name = f"rock_face_{kind}_2k.jpg"
        path = source(cache, name, ROCK_URL + name, sha)
        with Image.open(path) as im:
            return np.asarray(im.convert("RGB"), np.float32) / 255.0

    albedo = photograph("diff", "b989c832327538a9e546cca359417acb9a657d041f300407e8398daaf743f5bc")
    albedo /= albedo.mean((0, 1))
    bump = photograph("nor_dx", "618d15ffd8df8ff7720ec38898f252aa942dbe1bf1adfbf392e1b78dcffae116")
    bump = 2 * bump[:, :, :2] - 1

    def mip(img, k):
        return cv2.resize(img, (k, k), interpolation=cv2.INTER_AREA)

    cliff, relief = mip(albedo, 560), mip(bump, 560)
    detail, fine = mip(albedo, 260), mip(bump, 260)
    # Normalized splat avoids density bias across the irregular mesh. The
    # narrow left strip doubles as all-over fine leaf detail for crown lobes.
    inside = ((uv >= 0) & (uv < 1)).all(axis=1)

    def splat(wt):
        pts = (uv[inside] * 512).astype(int)
        grid = np.zeros((512, 512), dtype=np.float32)
        np.add.at(grid, (pts[:, 1], pts[:, 0]), wt[inside])
        return cv2.GaussianBlur(grid, (0, 0), 1.75)

    shade = (splat(plants) + 0.026) / (splat(np.ones_like(plants)) + 0.034)
    shade[:, :54] = 1.0
    shade[:, 54:63] = np.maximum(shade[:, 54:63], np.linspace(1.0, 0.0, 9))
    size = 4096
    colour = np.empty((size, size, 3), np.uint8)
    normal = np.empty_like(colour)
    random_tile = np.random.default_rng(4130).standard_normal((512, 512), dtype=np.float32)

    def sample(arr, x, y):
        return cv2.remap(
            arr, x.astype("f"), y.astype("f"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP
        )

    for i in range(0, size, 256):
        y, x = np.mgrid[i - 1 : i + 257, 0:size].astype("f")

        def grain(fx, fy, seed, x=x, y=y):
            return sample(random_tile, x * fx / size + seed * 3, y * fy / size + seed * 57) * 1.48

        warp_x = grain(27, 15, 8) * 14 + grain(106, 72, 31) * 3 + grain(431, 213, 3) * 0.65
        warp_y = grain(22, 31, 9) * 18 + grain(88, 102, 4) * 4
        # Two incommensurate wraps and a low-frequency domain warp. Input V
        # follows the V of the scan so the DirectX Y convention survives.
        mx, my = (x + warp_x) * 11 / size, (y + warp_y) * 7 / size
        sx, sy = (x + warp_x * 0.35) * 23 / size, (y + warp_y * 0.30) * 17 / size

        def composite(a, b, mx=mx, my=my, sx=sx, sy=sy):
            return (
                sample(a, mx * len(a), my * len(a)) * 0.67
                + sample(b, sx * len(b), sy * len(b)) * 0.33
            )

        stone = composite(cliff, detail)
        streak = grain(344, 31, 77)
        salt = grain(1413, 1172, 81)
        bract = grain(551, 658, 13)
        twig = grain(1917, 1783, 7)
        tuft = grain(222, 198, 16)
        foliage = 0.39 * bract + 0.32 * twig + 0.29 * tuft
        creeper = ramp(
            0.25, 0.78, sample(shade, x / 8 - 0.5, y / 8 - 0.5) + 0.095 * streak + 0.12 * foliage
        )
        # Patchy warm mineral blooms, dark runoff and narrow traces of moss.
        patina = 1.0 + (0.05 * streak + 0.048 * salt)[:, :, None]
        stone = np.clip(1.0 + 1.52 * (stone - 1.0), 0.32, 1.39) * patina
        sprig = np.clip(0.99 + 0.278 * foliage, 0.32, 1.39)[:, :, None]
        green = np.array([0.99, 1.0, 0.959], dtype="f") + bract[:, :, None] * np.array(
            [0.029, 0.006, -0.028], dtype="f"
        )
        rgb = stone * (1.0 - creeper[:, :, None]) + sprig * green * creeper[:, :, None]
        rgb = np.clip(rgb * GAIN ** (1 / 2.2), 0.12, 0.972)
        colour[i : i + 256] = np.rint(255 * rgb[1:-1]).astype("u1")
        # Leaf normal is derived in image coordinates (tangent Y down).
        dy, dx = np.gradient(foliage)
        leaves = -0.67 * np.stack((dx, dy), axis=2)
        rock = 1.14 * composite(relief, fine)
        xy = leaves * creeper[:, :, None] + rock * (1.0 - creeper[:, :, None])
        normals = unit(np.dstack((xy, np.ones(x.shape, np.float32))))
        normal[i : i + 256] = np.rint((normals[1:-1] + 1) * 127.5).astype("u1")
    return colour, normal


def write_mesh(out, name, p, t, n, c, uv, drainage=None):
    """Split sharply folded normals and give edge-on slivers a local UV chart."""
    idx, tri = np.unique(t.ravel(), return_inverse=True)
    t = tri.reshape(-1, 3)
    p, n, c, uv = (np.ascontiguousarray(a[idx], np.float32) for a in (p, n, c, uv))
    weather=drainage[idx] if drainage is not None else None
    f = unit(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]))
    hard = np.einsum("ij,ij->i", f, n[t].mean(axis=1)) < 0.17
    a, b = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    sliver = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) < 8.0e-9
    split = hard | sliver
    if split.any():
        extra = t[split]
        new = np.arange(len(p), len(p) + extra.size).reshape(-1, 3)
        t[split] = new
        # No duplicated interior vertices are passed to the importer.
        p, n, c, uv = (np.vstack([v, v[extra.ravel()]]) for v in (p, n, c, uv))
        if weather is not None:weather=np.vstack([weather,weather[extra.ravel()]])
        n[new[hard[split]]] = f[hard, None, :]
        edges = new[sliver[split]]
        direction = unit(p[edges[:, 1]] - p[edges[:, 0]])
        binormal = np.cross(direction, f[sliver])
        offset = p[edges] - p[edges].mean(axis=1, keepdims=True)
        frame = np.stack((direction, binormal), axis=-1)
        uv[edges] = uv[edges].mean(axis=1, keepdims=True) + (offset @ frame) / ATLAS_SIZE
        used, tri = np.unique(t.ravel(), return_inverse=True)
        t = tri.reshape(-1, 3)
        p, n, c, uv = (a[used] for a in (p, n, c, uv))
        if weather is not None:weather=weather[used]
    attrs={'uv1':weather.astype(np.float32)} if weather is not None else {}
    np.savez(out / (name + ".npz"), p=p, t=t.astype(np.int32), n=n, c=c, uv=uv, **attrs)
    print(name, len(p), "vertices", len(t), "triangles")


def generate(out, cache):
    from PIL import Image

    out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    p, t, far = layout(load_dem(cache))
    drainage=np.zeros((len(p),2),np.float32)
    p = erode(p,drainage)
    n, c, uv, plants = surface(p, t)
    cut = p[:, 0][t].mean(axis=1)
    north = cut > np.median(cut[~far])
    for name, subset in [
        ("SM_BrabantNorth", north & ~far),
        ("SM_BrabantSouth", ~north & ~far),
        ("SM_BlackRiverRanges", far),
    ]:
        write_mesh(out, name, p, t[subset], n, c, uv, drainage if name.startswith('SM_Brabant') else None)
    write_mesh(out, "SM_BrabantCanopy", **thickets(p, t, c, plants))
    for suffix, image in zip(("D", "N"), atlas(cache, uv, plants)):
        Image.fromarray(image).save(out / f"T_Brabant_{suffix}.png", compress_level=3)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, help="Source downloads; defaults to parent of --out")
    args = parser.parse_args()
    generate(args.out, args.cache or args.out.resolve().parent)
