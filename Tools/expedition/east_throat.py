"""The cold end of the sieve line. A clay crook, a sliding comb and a cuff.

Station and comb are in survey metres. The cuff hangs from a pin between
brass eyes. Rotate it about local Y and place at FWindRig::Pivot.
"""
import numpy as np
from assets import mesh
from hearth_stock import X, Y, Z, OAK, RUB, IRON, SCALE, CLAY, BLACK, COPPER, SLIP
from hearth_stock import plank, turned, band, rod, stain, face


LANE = -14.73
GLAZE = ('5b8d80', .32, .03, .31)
BRASS = ('bc8f50', .42, .62, .37)
SHIRT = ('e7d8b8', .78, 0., .98)
THREAD = ('ca6465', .76, 0., .94)
SELVEDGE = ('57948d', .68, 0., .97)


def shoe(k, sign):
    # The oak insert can be knocked out from the side. Don't weld it into
    # the rail: the old copper stop behind it is the fixed bearing.
    y = LANE+sign*.217
    plank(k, (82.915, y, 3.034), (.064, .041, .058), OAK, .005, axis=0)
    plank(k, (82.919, y+sign*.020, 3.036), (.053, .007, .049), RUB, .003)
    rod(k, (82.939, y-sign*.023, 3.043), (82.939, y+sign*.027, 3.043), .0049, BRASS)
    # A narrow copper return runs out of the recessed end of the track.
    rod(k, (83.012, y, 2.981), (83.227, y, 3.043), .011, COPPER)
    rod(k, (83.071, y, 2.996), (83.227, y, 2.943), .008, SCALE)


def crook(k):
    # The soffit and the outer wall complete the elbow. Both cheeks bury
    # into the ashlar. The slots remain clear all the way up the throat.
    plank(k, (83.440, LANE, 2.55), (.293, .874, .043), CLAY, .008)
    plank(k, (83.316, LANE, 3.057), (.066, .853, .452), CLAY, .008)
    for sign in (-1, 1):
        y = LANE+sign*.417
        plank(k, (83.432, y, 2.916), (.303, .064, .738), CLAY, .012)
        plank(k, (83.254, y, 2.908), (.112, .067, .736), IRON, .006)
        for i in range(5):
            shade = GLAZE if (i, sign) != (1, -1) else SLIP
            plank(k, (83.189, y, 2.619+.139*i), (.042, .088, .135), shade, .007, axis=2)
            if i % 2 == 0:
                turned(k, (83.177, y, 2.62+.139*i), -X,
                       [(-.02, .006), (.007, .007), (.012, .015), (.016, .012)], BRASS, 8)
        # A replaceable pair of channel lips faces a matching pair on
        # the comb; just the end stiles bear, never the glazing on the slats.
        for x in (83.235, 83.276):
            plank(k, (x, LANE+sign*.380, 2.744), (.020, .034, .382), SCALE, .002)
        shoe(k, sign)
    for i, z in enumerate((2.55, 2.65, 2.754, 2.858)):
        h = .043 if not i else .056
        plank(k, (83.218, LANE, z), (.043, .828, h), GLAZE if i else COPPER, .006)
        plank(k, (83.196, LANE, z+.007), (.008, .771, .009), SLIP, .002)
    # The collar repeats the stepped profile of the housing above the fan.
    for i in range(4):
        z = 2.949+.081*i
        plank(k, (83.252, LANE, z), (.092, .844, .077), SCALE if i == 3 else OAK, .009)
        for sign in (-1, 1):
            rod(k, (83.199, LANE+sign*.302, z), (83.221, LANE+sign*.302, z), .009, BRASS, 7)
    plank(k, (83.257, LANE, 3.242), (.149, .936, .055), SCALE, .009)
    for sign in (-1, 1):
        # Ears flank the strip. A trunnion at the loose cuff lives in the
        # bore, not on the front of a painted fan.
        y = LANE+sign*.048
        plank(k, (83.194, y, 2.763), (.05, .011, .034), BRASS, .003)
        rod(k, (83.175, y, 2.766), (83.175, y, 2.787), .0052, BRASS)
        band(k, (83.175, y, 2.795), Y, .012, .007, .0118, BRASS, 20)
    stain(k, 0, BLACK, lambda x, y, z: np.clip((x-83.317)*2.1, 0., .51))


def gate(k):
    # Down: covers the slots. Up: the three leaves disappear behind the
    # fired spacers. The end guides travel with the comb.
    for sign in (-1, 1):
        plank(k, (83.2555, LANE+sign*.373, 2.702), (.021, .020, .301), RUB, .0015)
    for i, z in enumerate((2.598, 2.702, 2.806)):
        plank(k, (83.255, LANE, z), (.012, .747, .055), IRON, .002)
        plank(k, (83.249, LANE, z-.0065), (.006, .722, .014), BRASS if i != 1 else COPPER, .002)
        for j in range(5):
            rod(k, (83.246, LANE+.147*(j-2), z+.014),
                (83.252, LANE+.147*(j-2), z+.014), .0043, RUB, 8)


def tell(k):
    # A strip torn down the grain and folded over the pin, with a row of
    # old coloured stitches. Work on one continuous two-sided solid so the
    # fold, patch, thin edge and fraying underside all share the same shadow.
    rod(k, (0, -.057, 0), (0, .057, 0), .005, BRASS, 20)
    for s in (-1, 1):
        turned(k, (0, s*.054, 0), Y*s, [(0., .0075), (.002, .009), (.005, .006)], RUB, 12)
    n = 49
    i = np.arange(n)
    t = i/(n-1)
    y = .007*np.sin(6.7*t)*t
    z = -.003-.218*t
    width = .035-.007*t+.0014*np.sin(i*1.72)*t
    x = .004*np.sin(12*t)*t-.006*t
    cross = np.array([[-1, -.86], [0, -1.], [1, -.89], [1.32, .0],
                      [1, 1.], [0, .93], [-1, .80], [-1.23, .0]])
    b = cross[:, 1]
    u = b[None, :]
    turn = (.27*np.sin(t*7.8)*t)[:, None]
    fold = (.0015+.0027*np.exp(-((t-.027)*39)**2))[:, None]
    arc = fold*cross[:, 0]+.0035*u**2+.002*np.sin(5.1*u+19*t[:, None])*t[:, None]
    side = width[:, None]*u
    p = np.stack((x[:, None]+arc*np.cos(turn)-side*np.sin(turn),
                  y[:, None]+arc*np.sin(turn)+side*np.cos(turn),
                  z[:, None]+t[:, None]**10*(.008*u+.004*np.sin(9*u))), axis=-1)
    # Cut to a clean star-shaped cap. Each row owns its pigment, never
    # float a decal in front of such a small moving silhouette.
    for end in (0,-1):
        p[end, :, 0] = x[end]+fold[end]*cross[:, 0]-side[end]*np.sin(turn[end])
        p[end, :, 2] = z[end]+(.008*b if end else 0.)
    # Sections wind counterclockwise in XY and sweep downward.
    for j in range(8):
        q = p[:, [j, (j+1) % 8]]
        uv = np.stack(np.meshgrid([0., .37 if j in (2,3,6,7) else .045], t*2.35), axis=-1)
        col = SHIRT if j not in (0,4) else SELVEDGE
        k.add(q, mesh.grid(n, 2), col, uv, np.repeat(.93+.057*np.sin(t*23+j), 2))
        dye = k.parts[-1][-1].reshape(n, 2, 4)
        dye[(i == 39) | (i == 41), :, :3] *= [.96, .18, .24]
        if j in (2,3,6,7):
            dye[(i >= 21) & (i < 29), :, :3] *= [.65, .71, .58]
    for end, order in ((0, np.arange(8)), (-1, np.arange(7, -1, -1))):
        face(k, p[end, order], SHIRT, cross[order]*.11)
    for j in range(7):
        a, b = p[21+j, 7], p[22+j, 7]
        rod(k, a+[.0002, -.004, 0.], b+[.0002, .004, .0005], .0012, THREAD, 7)
