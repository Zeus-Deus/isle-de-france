"""Night freight. Local +X is away from the carrier, +Z is up, in metres.
The dock is one stationary mesh in survey space. Usage: sling.py OUTPUT.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets
from hardware import Kit, srgb


# Dipped cord, lampblack wood, tin-bronze runners, fired red body with a
# broken ivory slip. The light edge is glaze, not a luminous signal.
WAX = ('72432a', .63, 0., .53)
LINE = ('d1a569', .72, 0., .43)
WOOD = ('472e24', .7, 0., .74)
COPPER = ('ba7549', .44, .68, .18)
BRASS = ('b39156', .4, .71, .17)
PATINA = ('37544f', .63, .28, .4)
INK = ('252b27', .71, .03, .4)
CLAY = ('bc5834', .75, .0, .66)
SLIP = ('e4bf87', .42, .0, .31)
UP = (0, 0, 1)


def wheel(g, center, profile, colors, n=64):
    g.lathe(center, UP, profile, CLAY, n)
    p, _, uv, aux, c = g.parts[-1]
    for i, col in enumerate(colors):
        rows = slice(i*(n+1), (i+1)*(n+1))
        c[rows, :3] = srgb(col[0])
        c[rows, 3] = col[1]
        aux[rows] = col[2:]
    # Drag lines from the wheel, and the uneven edge of the dip.
    a = uv[:, 0]/.32
    c[:, :3] *= (1+.045*np.cos(5*a+2)+.032*np.cos(13*a+p[:, 2]*380))[:, None]


def filter_disc(lib):
    g = Kit()
    # Flat foot directly over the previous piece's broad rim; the sieve
    # sits lower. A russet reveal between the slip bands counts the stack.
    wheel(g, (0, 0, 0), [
        (.013, .00001), (.013, .078), (.009, .086), (.001, .088), (0, .090),
        (0, .096), (.002, .098), (.011, .098), (.014, .101), (.015, .104),
        (.018, .106), (.022, .106), (.024, .104), (.036, .107), (.038, .109),
        (.043, .109), (.046, .105), (.046, .088), (.044, .085), (.033, .082),
        (.029, .078), (.029, .00001)],
        [WOOD]*3 + [CLAY]*5 + [WAX, CLAY, SLIP, SLIP, CLAY, CLAY, SLIP, SLIP,
                            SLIP, SLIP, CLAY, CLAY, SLIP, LINE], 84)
    # Dark porous plugs with rolled lips; not through-holes in the cake.
    for ring, count in enumerate((1, 7, 14, 21, 28)):
        for a in 2*np.pi*(np.arange(count)+.37*ring)/count:
            x, y = ring*.017*np.array([np.cos(a), np.sin(a)])
            wheel(g, (x, y, .0286), [(0, .0062), (.0017, .0057), (.0019, .0049),
                  (.0007, .0039), (.0007, .00001)], [LINE, SLIP, WAX, INK, INK], 10)
    for a in range(0, 360, 60):
        x, y = .097*np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        # Paint into the crown, never a raised stud in the contact face.
        for p, _, _, _, c in g.parts[:1]:
            c[(np.hypot(p[:, 0]-x, p[:, 1]-y) < .013) & (p[:, 2] > .045), :3] = srgb('40756b')
    g.write(lib, 'SM_ClayDisc')


def sling(lib):
    g = Kit()
    wheel(g, (0, 0, 0), [(0, .00001), (0, .108), (.003, .115), (.011, .119),
          (.026, .121), (.033, .119), (.034, .113), (.03, .111), (.022, .11), (.022, .00001)],
          [WOOD, WOOD, WAX, WAX, PATINA, LINE, LINE, WAX, WAX, WAX])
    for sign in (-1, 1):
        y = sign*.186
        g.box((0, sign*.155, .012), (.069, .104, .022), .007, WOOD)
        g.box((0, sign*.154, .021), (.036, .089, .009), .003, PATINA)
        start = len(g.parts)
        g.shaft((0, y, .017), (0, y, .033), .022, BRASS)
        # Paired waxed posts. Keep the bindings below the little finger;
        # a mushroom above the thumb catches a wet grip.
        wheel(g, (0, y, 0), [(.027, .016), (.035, .01728), (.042, .01728), (.057, .01728),
              (.074, .01728), (.092, .01728), (.109, .01728), (.125, .01728), (.128, .01728),
              (.1301, .018), (.1301, .0235), (.133, .024), (.139, .022), (.142, .017), (.142, .00001)],
              [WOOD, WAX, WAX, WOOD, WAX, WOOD, WAX, WOOD, WAX, WAX, BRASS, BRASS,
               PATINA, PATINA, PATINA], 32)
        g.shaft((0, y, .140), (0, y, .145), .006, COPPER, n=12)
        g.turn(np.array([0, y, .094]), (0, 14, 0), start)
        for x in (-.023, .023):
            g.shaft((x, sign*.135, .019), (x, sign*.135, .026), .004, BRASS, n=10)
        for x in (-.014, -.007, 0, .007, .014):
            g.cord([(x, sign*v, z) for v, z in ((.119, .014), (.121, .026), (.13, .028),
                    (.141, .028), (.148, .025), (.15, .014))], .0024, LINE, n=7, s=3)
    g.write(lib, 'SM_FilterSling')


def docks(lib):
    g = Kit()
    for y, trim in ((-3.12, PATINA), (5.98, COPPER)):
        def piece(x, dy, z, w, d, h, color, r=.005):
            g.box((x, y+dy, z), (w, d, h), r, color, N=2)
        # Raking knees at the stone edge carry two polished runners out
        # over the old lip. Both transfer mouths face the staff passage.
        well = y > 0.
        if not well:
            piece(106.199, 0, 1.0765, .374, .51, .037, WOOD)
            piece(106.163, 0, 1.295, .308, .49, .038, WOOD)
        piece(106.468 if well else 106.454, 0, 1.294, .29 if well else .318, .233, .04, WOOD)
        for s in (-1, 1):
            if well:
                # The last pair of runners stays on the descending tray.
                # Carry the hood on the jambs outside the posts instead.
                piece(106.465, s*.071, 1.319, .288, .039, .014, BRASS, .003)
                piece(106.205, s*.263, 1.069, .462, .049, .029, WOOD)
                piece(106.173, s*.252, 1.189, .301, .027, .245, trim)
                piece(106.393, s*.167, 1.178, .038, .197, .202, PATINA)
                g.shaft((106.392, y+s*.184, 1.098), (106.561, y+s*.093, 1.284), .017, PATINA, n=12)
            else:
                piece(106.185, s*.201, 1.182, .312, .043, .193, trim)
                piece(106.310, s*.071, 1.319, .598, .039, .014, BRASS, .003)
                g.shaft((106.33, y+s*.18, 1.098), (106.561, y+s*.093, 1.284), .018, PATINA, n=12)
            piece(106.164, s*.236, 1.407, .298, .022, .193, trim)
            piece(106.305, s*.238, 1.407, .021, .03, .203, BRASS)
            for i in range(3):
                piece(106.07+.092*i, s*.248, 1.411, .022, .009, .149, WOOD, .003)
        piece(106.025, 0, 1.405, .022, .486, .196, INK)
        piece(106.163, 0, 1.508, .317, .518, .023, trim)
        piece(106.314, 0, 1.507, .023, .519, .028, BRASS)
        # Bent hoops and a small recessed sunburst on the public face.
        for dy in (-.20, .20):
            piece(106.164, dy, 1.52, .33, .021, .009, WAX, .003)
            piece(106.004, dy, 1.406, .013, .021, .23, WAX, .003)
            for h in (1.34, 1.475):
                g.shaft((105.993, y+dy, h), (106.01, y+dy, h), .006, BRASS, n=10)
        g.shaft((106.002, y, 1.409), (106.021, y, 1.409), .074, trim, n=28)
        for a in np.arange(12)*np.pi/6:
            off = np.array([0, np.cos(a), np.sin(a)])
            base = np.array([106.002, y, 1.409])
            g.shaft(base+.027*off, base+.061*off, .003, LINE, n=7)
        g.shaft((105.996, y, 1.409), (106.008, y, 1.409), .018, BRASS, n=16)
    g.write(lib, 'SM_SlingDock')


def build(lib):
    sling(lib)
    filter_disc(lib)
    docks(lib)


if __name__ == '__main__':
    lib = Assets(Path(sys.argv[1]))
    build(lib)
    lib.commit()
