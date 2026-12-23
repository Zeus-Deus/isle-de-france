"""A freight cradle, the family drying bench and its draught wheel.

Usage: hearth.py OUT. Both landings use survey metres. The wheel is local:
rotate about +X, then translate by FAN_AXIS. The sling stays upright.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, mesh
from hardware import Kit
import hearth_food
from hearth_stock import (X, Y, Z, OAK, DARK, HONEY, RUB, IRON, BLACK, COPPER,
                          SOLDER, SCALE, CLAY, SLIP, face, plank, turned, rod,
                          band, bend, stain)


CRADLE = np.array([105.68, .12, 1.34])
SOCKET = np.array([106., -8.86, -2.50])
FAN_AXIS = np.array([106.023, -8.19, -2.445])


def slide(k, y):
    # Bronze runners polished along the travel, dark beside the wet end.
    x = np.linspace(-.130, .168, 29)
    rim = np.array([[-.015, -.014], [.015, -.014], [.018, -.011], [.018, -.003],
                    [.015, 0], [-.015, 0], [-.018, -.003], [-.018, -.011]])
    ring = np.empty((len(x), len(rim), 3))
    ring[:, :, 0] = x[:, None]
    ring[:, :, 1:] = rim+[y, 0]
    for i in range(len(rim)):
        side = ring[:, [i-1, i]]
        uv = np.stack(np.meshgrid([0., .14], x*4), -1)
        wiped = np.exp(-((x+.012)/.096)**4)
        tint = (.55+.52*wiped+.10*np.sin(134*x+3*i))[:, None]
        k.add(side, mesh.grid(len(x), 2)[:, ::-1], RUB, uv, tint*[.84, 1.09])
        k.parts[-1][-1][:, 3] -= np.repeat(.14*wiped, 2)
    face(k, ring[0, ::-1], COPPER, rim[::-1]*6)
    face(k, ring[-1], COPPER, rim*6)


def seat(k):
    # The basket bridges two slides. Neither end catches the outboard
    # handles. Slip buttons stay below the bearing face.
    for x in (-.107, .146):
        plank(k, (x, 0, -.034), (.052, .53, .040), DARK, .006)
        for s in (-1, 1):
            plank(k, (x, s*.189, -.015), (.044, .116, .012), SCALE, .004)
            for i, y in enumerate((.157, .190, .223)):
                color = CLAY if i == 0 else SLIP
                rod(k, (x, y*s, -.016), (x, y*s, -.007), .012 if i == 1 else .008, color, 14)
            rod(k, (x, s*.115, -.019), (x, s*.115, -.011), .005, COPPER)
    for s in (-1, 1):
        y = s*.074
        slide(k, y)
        plank(k, (.017, s*.247, -.038), (.29, .029, .034), OAK)
        # Dark water line at the bearing; a narrow streak survives at the heel.
        plank(k, (.019, y+s*.018, -.008), (.265, .004, .008), COPPER, .001)


def shelf(k):
    seat(k)
    # Two wedged stools with an open knee, fixed to the stone through the feet.
    for s in (-1, 1):
        y = s*.188
        plank(k, (.070, y, -.266), (.343, .081, .038), DARK, .008)
        plank(k, (.108, y, -.145), (.072, .052, .22), OAK, .009, turn=(0, 9, 0))
        plank(k, (-.020, y, -.151), (.047, .047, .253), OAK, .006, turn=(0, -38, 0))
        plank(k, (.016, y, -.064), (.300, .062, .034), HONEY, .005)
        for x in (-.063, .199):
            rod(k, (x, y, -.294), (x, y, -.237), .010, IRON, 12)
            rod(k, (x, y, -.250), (x, y, -.240), .018, SCALE, 14)
        for x, z in ((-.085, -.070), (.114, -.064), (.064, -.228)):
            rod(k, (x, y, z), (x, y+s*.035, z), .009, COPPER, 12)
        # Reused copper binding on the split knee; one end is silvered.
        if s == 1:
            for i in (-1, 0, 1):
                plank(k, (-.023+.008*i, y, -.148-.010*i), (.051, .054, .009),
                      SOLDER if i == 1 else COPPER, .002, axis=2, turn=(0, -38, 0))
    plank(k, (.082, 0, -.218), (.040, .475, .043), DARK)
    # A shallow catch pan on the stretcher, with a folded rim. Let the
    # light show through the shelf from either end.
    start = len(k.parts)
    turned(k, (.042, 0, -.198), Z, [(0, .079), (.007, .09), (.052, .126),
           (.056, .130), (.061, .128), (.061, .121), (.014, .085), (.011, .077)], COPPER, 36)
    stain(k, start, SCALE, lambda x, y, z: .40+.26*np.sin(63*y)+.26*np.cos(82*x+32*z))
    band(k, (.042, 0, -.146), Z, .129, .006, .006, SCALE)


def wheel(k):
    # Each slat has a cupped section with a diminishing pitch towards the
    # end grain. They are let into a single turned boss.
    rod(k, (-.108, 0, 0), (.178, 0, 0), .0105, SOLDER, 24)
    turned(k, (0, 0, 0), X, [(-.043, .021), (-.039, .035), (-.025, .048),
           (.023, .048), (.033, .035), (.036, .021)], DARK, 36)
    band(k, (-.029, 0, 0), X, .047, .008, .005, COPPER)
    rod(k, (-.115, 0, 0), (-.101, 0, 0), .015, COPPER, 6)
    for j in range(6):
        start = len(k.parts)
        r = np.array([.037, .058, .078, .116, .151, .176, .190, .196, .198])
        width = np.array([.012, .015, .024, .037, .046, .044, .035, .024, .010])
        phase = np.linspace(0, 2*np.pi, 17)
        q = np.sin(phase)[None, :]
        reach = (r[:, None]-.037)/.161
        thick = (.007-.003*reach)*np.cos(phase) + (.002+.005*reach)*q*q
        chord = width[:, None]*q
        twist = .89-.47*reach
        xx = thick*np.cos(twist) + chord*np.sin(twist)
        zz = thick*np.sin(twist) - chord*np.cos(twist) - .023*reach**2
        p = np.stack((xx, np.broadcast_to(r[:, None], xx.shape), zz), -1)
        p[:, -1] = p[:, 0]
        uv = np.stack(np.meshgrid(phase*.11, r*2.7), -1)
        light = .81+.17*reach+.12*np.cos(phase*5+reach*.9)+.09*q
        color = HONEY if j != 4 else ('c69666', .57, 0., .52)
        k.add(p, mesh.grid(*xx.shape)[:, ::-1], color, uv, light)
        for end in (0, -1):
            cap = p[end, :-1].copy()
            # Triangulate across the hollow, not from a single corner.
            order = [(4, 5, 3), (11, 12, 13)]
            for i in range(5, 11):
                order.extend(((i, i+1, 23-i), (i, 23-i, 24-i)))
            t = np.asarray(order) % 16
            k.add(cap, t if end else t[:, ::-1], color, cap[:, [0, 2]]*9, .71)
        k.turn(np.zeros(3), (60*j+18, 0, 0), start)
    # Belt pulley, flanged on both sides, keyed to the same spindle.
    turned(k, (0, 0, 0), X, [(.123, .024), (.128, .069), (.132, .073),
           (.135, .073), (.136, .068), (.159, .068), (.16, .073),
           (.164, .073), (.168, .069), (.173, .022)], OAK, 36)


def guard(k):
    seat_x = -.077
    # Hollow oil bushes, with a little room for the spindle at both ends.
    for x in (seat_x, .086):
        turned(k, (x, 0, 0), X, [(-.021, .026), (-.014, .036), (.014, .036),
               (.021, .026), (.021, .014), (-.021, .014)], SCALE, 24, True)
        band(k, (x-.012, 0, 0), X, .037, .006, .006, COPPER, 24)
    for j, r in enumerate((.070, .113, .154, .193, .223)):
        band(k, (seat_x, 0, 0), X, r, .004 if j != 4 else .009, .009,
             IRON if j != 4 else SCALE, 44)
    band(k, (0, 0, 0), X, .222, .008, .154, SCALE, 44)
    band(k, (.080, 0, 0), X, .227, .012, .018, COPPER, 44)
    for j in range(6):
        a = (j+.5)*np.pi/3
        up = np.cos(a)*Y + np.sin(a)*Z
        for x in (seat_x, .086):
            rod(k, x*X+.029*up, x*X+.219*up, .004 if x < 0 else .008, IRON, 8)
        if abs(up[1]) > .4:
            rod(k, .070*X+.22*up, .23*X+.22*up, .014, IRON)
        rod(k, -.088*X+.218*up, -.070*X+.218*up, .007, SOLDER, 8)
    # The flat drive disappears into the lower casing.
    for s in (-1, 1):
        plank(k, (.1475, s*.0725, -.194), (.017, .005, .388), DARK, .001)
    # A half-wrap, tangent to the two straight runs.
    theta = np.linspace(0, np.pi, 25)
    p = np.array([[[x, r*np.cos(a), r*np.sin(a)] for x, r in
                   [(.139, .070), (.156, .070), (.156, .075), (.139, .075), (.139, .070)]]
                  for a in theta])
    uv = np.stack(np.meshgrid(np.linspace(0, 1, 5), theta*.4), -1)
    for j in range(4):
        k.add(p[:, j:j+2], mesh.grid(25, 2)[:, ::-1], DARK, uv[:, j:j+2])
    for j in (0, -1):
        cap = p[j, :4] if j else p[j, 3::-1]
        face(k, cap, DARK, cap[:, :2]*6)


def heater(k):
    # A screen, not a solid face behind the wheel. Space for a draught up
    # through the register, then forward between the copper returns.
    for s in (-1, 1):
        y = .67+s*.235
        plank(k, (.34, y, .039), (.324, .055, .534), IRON, .009)
        plank(k, (.34, y, -.689), (.324, .055, .562), IRON, .009)
        plank(k, (.467, y, -.312), (.060, .055, .228), IRON, .006)
        plank(k, (.045, y, -.55), (.064, .052, .926), SCALE, .008)
        plank(k, (.211, y, -.993), (.489, .09, .065), BLACK, .012)
        plank(k, (.235, y, -.214), (.452, .053, .046), IRON)
        rod(k, (.043, y, -.234), (.043, y, .067), .014, COPPER)
        rod(k, (.043, y, .055), (.043, .67+s*.210, .055), .016, IRON)
        for z in (-.95, -.224, .263):
            rod(k, (.162, y, z), (.192, y, z), .009, SOLDER, 8)
    plank(k, (.345, .67, .309), (.361, .557, .041), DARK, .009)
    plank(k, (.335, .67, .335), (.353, .55, .013), HONEY)
    plank(k, (.486, .67, -.098), (.028, .461, .333), BLACK)
    plank(k, (.486, .67, .255), (.028, .461, .095), BLACK)
    for y in (.478, .862):
        plank(k, (.486, y, .138), (.028, .101, .152), BLACK)
    for z in (-.150, .253):
        rod(k, (.317, .435, z), (.317, .91, z), .031, COPPER, 16)
    for i in range(7):
        y = .476+.065*i
        rod(k, (.317, y, -.15), (.317, y, .25), .017, COPPER, 12)
        for z in (-.118, .225):
            band(k, (.317, y, z), Z, .023, .009, .024, SCALE, 12)
    plank(k, (.171, .67, -.509), (.107, .442, .367), IRON, .009)
    for i in range(6):
        plank(k, (.111, .67, -.62+i*.046), (.021, .302, .027),
              SCALE if i != 2 else OAK, .004, turn=(0, 22, 0))
    start = len(k.parts)
    guard(k)
    for p, *_ in k.parts[start:]:
        p += FAN_AXIS-SOCKET


def duct(k):
    # Bell and rectangular open trough. The old sling has a closed foot;
    # let the flared rim breathe sideways under it, above the copper lip.
    start = len(k.parts)
    turned(k, (0, 0, 0), Z, [(-.244, .085), (-.209, .085), (-.163, .067),
           (-.092, .066), (-.051, .082), (-.031, .082), (-.024, .076),
           (-.024, .064), (-.040, .061), (-.158, .058), (-.220, .073),
           (-.244, .073)], COPPER, 40, True)
    stain(k, start, SCALE, lambda x, y, z: .31+.23*np.sin(106*x+53*y)+.17*np.cos(79*y-58*z))
    band(k, (0, 0, -.087), Z, .074, .013, .018, SCALE)
    band(k, (0, 0, -.037), Z, .085, .006, .008, SOLDER)
    for s in (-1, 1):
        y = s*.191
        plank(k, (.044, y, -.07), (.352, .048, .050), DARK, .007)
        plank(k, (.146, y, -.135), (.052, .046, .121), SCALE)
        rod(k, (-.110, y, -.077), (.132, y, -.168), .014, IRON)
        rod(k, (-.129, y, -.069), (-.137, y, -.069), .008, COPPER)
    # Side cheeks and bottom stop short of the hot flues. Leave a square
    # throat around the round inlet, and an open return under the header.
    plank(k, (.003, .079, -.415), (.207, .39, .027), IRON)
    for s in (-1, 1):
        plank(k, (.003+s*.095, .079, -.32), (.018, .39, .190), SCALE)
    plank(k, (.003, -.107, -.32), (.199, .018, .19), SCALE)
    plank(k, (.003, .168, -.231), (.199, .176, .018), COPPER)
    # The elbow runs back to the heater, past the belt and under the coil.
    for z in (-.413, -.232):
        plank(k, (.135, .316, z), (.46, .163, .02), IRON)
    plank(k, (.229, .243, -.327), (.262, .018, .18), SCALE)
    plank(k, (-.085, .315, -.327), (.023, .15, .18), SCALE)
    plank(k, (.057, .388, -.327), (.30, .019, .18), SCALE)
    plank(k, (.318, .623, -.411), (.175, .488, .022), IRON)
    plank(k, (.384, .309, -.327), (.075, .155, .182), SCALE)
    for x in (.236, .401):
        plank(k, (x, .629, -.320), (.018, .506, .189), SCALE)
    plank(k, (.318, .865, -.320), (.175, .022, .191), SCALE)


def prop(k):
    # The weight of the bell goes straight down into a wedged foot.
    # Carry the two service cheeks back to it with a pair of flared knees.
    plank(k, (.018, .035, -.997), (.297, .131, .060), DARK, .012)
    plank(k, (.018, .035, -.962), (.126, .105, .062), SCALE, .009)
    plank(k, (.018, .035, -.698), (.081, .085, .514), OAK, .009)
    plank(k, (.018, .060, -.444), (.200, .321, .046), DARK, .007)
    for s in (-1, 1):
        rod(k, (.018, .035+s*.024, -.597), (.018, .035+s*.127, -.450), .021, HONEY)
        rod(k, (.018+s*.092, .035, -1.009), (.018+s*.092, .035, -.959), .012, IRON)
        rod(k, (.137, s*.191, -.094), (.041, .042+s*.145, -.458), .016, IRON, 12)
    # Staples bridging a split across the face. The lower one has gone in
    # at an angle and one ear is almost completely buried in the timber.
    for i in range(3):
        z = -.811+.041*i
        a, b = (-.026, .011, z), (-.025, .059, z+.010-i*.005)
        rod(k, a, b, .0031, COPPER, 8)
        for tip in (a, b):
            rod(k, tip-.002*X, tip+.014*X, .0035, COPPER, 8)
    bend(k, [(-.022, .040, -.696), (-.022, .033, -.77), (-.022, .035, -.861),
             (-.022, .027, -.944)], .0017, BLACK, 6, 2)


def bench(k):
    # The wet end of each leg sits in a separate iron shoe. Long bars over
    # the shoes take both the bench and the cantilevered service mouth.
    for y in (-1.190, -.408):
        plank(k, (.217, y, -.988), (.723, .086, .071), DARK, .014)
        for s in (-1, 1):
            x = .217+s*.294
            plank(k, (x, y, -.997), (.113, .095, .061), IRON, .012)
            plank(k, (x-.028*s, y, -.572), (.077, .071, .817), OAK, .009,
                  turn=(0, -4*s, 0))
            plank(k, (x-.067*s, y, -.199), (.083, .082, .082), HONEY, .007)
            rod(k, (x-.067*s, y-.048, -.212), (x-.067*s, y+.048, -.212), .011, DARK)
            rod(k, (x-.067*s, y-.020, -.257), (.219, y-.020, -.531), .019, HONEY)
        plank(k, (.216, y, -.517), (.572, .042, .059), DARK)
        plank(k, (.216, y, -.213), (.694, .059, .089), OAK)
    plank(k, (.184, -.803, -.512), (.078, .895, .060), DARK)
    for i, x in enumerate(np.linspace(-.082, .511, 4)):
        plank(k, (x, -.797, -.166), (.195, .93, .052),
              OAK if i % 2 else ('794c36', .65, .0, .70), .006)
    plank(k, (-.099, -.795, -.226), (.038, .863, .08), DARK, .006)
    for y in (-1.188, -.407):
        for z in (-.211, -.242):
            rod(k, (-.125, y, z), (-.088, y, z), .007, COPPER)
    for x in (-.032, .355):
        plank(k, (x, -.80, -.788), (.069, .856, .049), DARK)
    for y in np.linspace(-1.164, -.440, 9):
        plank(k, (.164, y, -.756), (.526, .081, .026), OAK, .003)
    # Service cheek tenoned into the board, shoulder caught by a diagonal.
    for y in (-.191, .191):
        plank(k, (.205, y, -.161), (.119, .061, .07), OAK)
    plank(k, (.229, -.039, -.179), (.055, .842, .073), DARK)
    rod(k, (.235, -.399, -.401), (.235, .107, -.181), .021, SCALE)


def shunt(k):
    # With the bell uncovered the short escape takes most of the draught.
    # The long return passes behind the copper and discharges through the
    # turned-down louvres between the two uprights of the airing rack.
    for h in (.066, .210):
        plank(k, (.576, -.155, h), (.178, 1.989, .015), SCALE, .003)
    for y in (-1.145, .830):
        plank(k, (.577, y, .138), (.176, .016, .156), IRON)
    plank(k, (.663, -.156, .138), (.016, 1.98, .150), BLACK)
    plank(k, (.499, .035, .138), (.018, .970, .152), SCALE)
    for y in (-.412, .286):
        for z in (.057, .217):
            plank(k, (.577, y, z), (.186, .032, .014), COPPER)
        plank(k, (.485, y, .139), (.018, .032, .175), COPPER)
        rod(k, (.471, y, .147), (.489, y, .147), .008, SOLDER)
    for z in (.093, .164):
        plank(k, (.551, -.793, z), (.057, .671, .012), IRON, .003, turn=(0, -23, 0))


def register(k):
    # Borrow the low return: paired pipes come through the flagstone, one
    # to the round steamer, the other up behind the open airing rack.
    for x in (.521, .594):
        rod(k, (x, .336, -1.027), (x, .336, -.365), .024, COPPER, 14)
        rod(k, (x, .336, -1.027), (x, .336, -.973), .035, SCALE, 16)
        rod(k, (x, .336, -.369), (x, -1.118, -.369), .023, COPPER, 14)
        for y in (.336, -.381, -1.093):
            band(k, (x, y, -.369), Y, .029, .011, .045, SCALE, 16)
    bend(k, [(.52, .336, -.37), (.478, .426, -.329), (.428, .474, -.175),
             (.318, .473, -.149)], .021, COPPER, 14)
    rod(k, (.595, -1.075, -.369), (.025, -1.075, -.369), .022, COPPER, 14)
    rod(k, (.025, -1.075, -.369), (.025, -1.075, -.125), .024, COPPER, 16)
    for y in (-1.122, -.486):
        rod(k, (.519, y, -.37), (.519, y, .545), .020, COPPER, 14)
        band(k, (.519, y, -.131), Z, .032, .016, .029, IRON, 16)
    for z in (.015, .110, .205, .300, .395, .490):
        rod(k, (.519, -1.12, z), (.519, -.487, z), .012, COPPER, 12)
        for y in (-1.092, -.525):
            band(k, (.519, y, z), Y, .016, .008, .016, SCALE, 10)


def rack(k):
    for y in (-1.182, -.407):
        plank(k, (.352, y, -.110), (.421, .048, .061), DARK, .010)
        plank(k, (.321, y, .350), (.049, .043, .942), OAK, .008)
        for s in (-1, 1):
            rod(k, (.321+s*.148, y, -.107), (.321+s*.013, y, .159), .013, HONEY, 12)
        plank(k, (.336, y, .777), (.318, .053, .067), OAK, .008)
        rod(k, (.20, y, .756), (.320, y, .622), .011, DARK)
        rod(k, (.322, y-.033, .750), (.322, y+.033, .750), .011, SOLDER)
    plank(k, (.322, -.795, .068), (.036, .810, .057), DARK, .005)
    for x, z in ((.215, .782), (.450, .782), (.321, .383)):
        rod(k, (x, -1.238, z), (x, -.355, z), .014, HONEY, 20)
        for y in (-1.212, -.378):
            band(k, (x, y, z), Y, .020, .008, .016, SCALE, 16)


def build(lib):
    high, low, fan = Kit(), Kit(), Kit()
    shelf(high)
    seat(low)
    duct(low)
    prop(low)
    heater(low)
    bench(low)
    register(low)
    shunt(low)
    rack(low)
    hearth_food.air(low)
    hearth_food.paring(low)
    hearth_food.steamer(low)
    hearth_food.stores(low)
    wheel(fan)
    for k, at, name in ((high, CRADLE, 'SM_FilterCradle'), (low, SOCKET, 'SM_FilterHearth'),
                        (fan, np.zeros(3), 'SM_FilterFan')):
        for p, *_ in k.parts:
            p += at
        k.write(lib, name)


if __name__ == '__main__':
    assets = Assets(Path(sys.argv[1]))
    build(assets)
    assets.commit()
