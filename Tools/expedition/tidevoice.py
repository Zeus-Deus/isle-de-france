"""Pressure refuge. Procedural stereo signed LE16, 48000 frames/second.

python -B tidevoice.py --out assets [--only Fall]
Fall (31 s), Siphon (47 s), Court (37 s) loop independently. Seal contains
six separate 2 s actions: mask, harness, gauge, purge, stone, water lock.
Seconds, pan positive right, linear pressure except for transfer levels (dBFS).
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy import signal

from marine import (SR, TAU, bead, clock, colour, contact, drift, ease, field,
                    foam, frames, noise, put, shape, strike, unit)


def loop(bus, db, top):
    """All tails already wrapped. Pick a low-slope stereo cut near time zero."""
    x = unit(colour(bus, 29, top, 3))
    x = .68*np.tanh(x*(10**(db/20)/.68))
    x -= x.mean(0)
    k = frames(.1)
    # Favour a steady patch rather than cutting across a rise in flow.
    y = np.vstack((x[-k:], x[:3*k]))
    power = np.r_[0., np.cumsum(np.sum(y*y, axis=1))]
    window = power[k:] - power[:-k]
    slope = abs(y[k:k*3] - y[k-1:k*3-1]).max(axis=1)
    contrast = abs(np.log(window[:2*k]/window[k:3*k]))
    return np.roll(x, -np.argmin(slope+.002*contrast), axis=0)


def gravel(r, load, frequency, density):
    """A moving contact patch; rate and pressure both follow local load."""
    n = len(load)
    impact = np.zeros(n)
    pos = np.flatnonzero(r.random(n) < density*load/SR)
    impact[pos] = r.normal(size=len(pos))*np.sqrt(load[pos])
    # Smaller clasts have a higher, shorter, broad impact resonance.
    return unit(signal.lfilter(*signal.iirpeak(frequency, 1.17, fs=SR), impact))


def fall(r):
    n = frames(31)
    bus = np.zeros((n, 2))
    # Water pulling over the edge carries the bass, not the sand grains.
    tow = .94 + .42*drift(r, n, 2.43) + .21*drift(r, n, .47)
    field(bus, r, 41, 126, .56*tow, .44, .054)
    field(bus, r, 102, 295, .48*tow, .73, .106)
    field(bus, r, 254, 723, .27*(.59*tow+.4+.28*drift(r, n, .36)), .81, .02)
    # Two terraces slip in succession. Material fans out and loses its
    # coarse fraction on the first step; the second is thin and scattered.
    for sec, span, pan, weight in ((.8, 3.4, -.52, .68), (3.15, 2.6, .37, .82),
                                    (6.6, 4.7, -.21, 1.), (10.4, 1.6, -.67, .44),
                                    (12., 3.77, .12, .78), (15.8, 1.42, .61, .41),
                                    (16.6, 4.4, .44, .95), (20.2, 1.68, -.48, .57),
                                    (22.8, 4.8, -.37, 1.09), (26.1, 2.2, .14, .74),
                                    (29.27, 3.1, .53, .59)):
        m = frames(span)
        pull = ease(m, span*r.uniform(.09, .4), span*.75)
        pull *= 1 + .44*drift(r, m, .23) + .19*drift(r, m, .047)
        x = noise(r, m, 91, 214) + .71*noise(r, m, 213, 446)
        put(bus, sec, pull*x, pan*.71, .48*weight, 5)
        for dt, pitch, rate, level, side in ((.08, 1540, 670, .145, pan),
                                             (.24, 3380, 2360, .129, pan+.14),
                                             (.49, 6330, 6110, .085, pan*.78)):
            patch = pull*(.9+.59*drift(r, m, .063)+.27*drift(r, m, .009))
            x = gravel(r, patch, pitch*r.uniform(.79, 1.24), rate)
            x = colour(x, 559, 8480, 2)*ease(m, .012, .04)
            put(bus, sec+dt, x, side, level*weight, 5)
            put(bus, sec+dt+.0068, x, -.64*side, .21*level*weight, 5)
        # A few much heavier fragments check, bounce and stop against rock.
        for _ in range(r.integers(3, 10)):
            at = sec+span*r.beta(1.7, 2.3)
            f = r.uniform(376, 1220)
            strength = weight*r.uniform(.21, .85)
            for dt in (0, r.uniform(.027, .093), r.uniform(.105, .159)):
                put(bus, at+dt, strike(f*r.uniform(.89, 1.17), 5/f, .0005, .15),
                    pan, strength, 5)
                strength *= .54
    return loop(bus, -23.8, 9840)


def throat(r, n, volume, pull):
    """Air in a wet port. Work in a warped time coordinate as the head moves."""
    # Effective length includes the air just outside the rim. Pulse the
    # pressure with turbulent flow, not a phase-locked reed or pitch track.
    f = 343/TAU*np.sqrt(.0056/(volume*.17))
    speed = 1+.067*pull+.026*drift(r, n, .34)+.009*drift(r, n, .062)
    travel = np.cumsum(speed)
    m = int(travel[-1])+2
    jet = r.standard_normal(m)

    def mode(x, frequency, q):
        return unit(signal.lfilter(*signal.iirpeak(frequency, q, fs=SR), x))

    # The lip chokes on one half-cycle. Feed its uneven spill back into
    # two short side passages; their resonances colour the same breath.
    neck = mode(jet, f, 8.7)
    lip = np.tanh(1.46*neck+.43)-.58*neck
    lip += .096*jet
    throat = .34*mode(lip, 313, 4.8) + .18*mode(lip, 761, 4.1)
    wet = .82*neck + .4*mode(jet, f*1.061, 11) + throat
    return np.interp(travel, np.arange(m), wet)


def siphon(r):
    n = frames(47)
    bus = np.zeros((n, 2))
    field(bus, r, 39, 114, .145+.066*drift(r, n, 2.8), .47, .038)
    field(bus, r, 108, 331, .084+.042*drift(r, n, 1.4), .78, .063)
    field(bus, r, 316, 853, .026+.012*drift(r, n, .71), .92, .17)
    # Unequal draws, a loss of prime, then one long load and a broken
    # return. The hiss arrives before the pressure swells; the rim spits
    # as the head falls. Leave the pauses to the outside water field.
    for sec, length, litres, gain, profile in (
            (1.1, 5.34, 13.4, .49, [0, .34, .83, 1, .47, .41, .12, 0]),
            (8.3, 8.9, 11.6, .86, [0, .13, .52, .78, .68, 1, .83, .4, .15, .26, 0]),
            (18.7, 3.2, 14.2, .34, [0, .9, .47, .78, .23, 0]),
            (25.5, 12.6, 12.6, 1., [0, .09, .24, .59, .87, .57, .81, 1, .92, .57, .6, .29, 0]),
            (38.2, 2.9, 10.1, .47, [0, .68, .47, .79, .84, .07, 0]),
            (42.7, 2.5, 13.1, .32, [0, .21, .91, .78, .41, 0])):
        m = frames(length)
        pull = shape(m, profile)*ease(m, .26, .49)
        pulse = gain*pull*(.94+.14*drift(r, m, .24)+.067*drift(r, m, .039))
        x = throat(r, m, litres*.001, pull)*pulse
        put(bus, sec, x, -.095, .77, 5)
        put(bus, sec+.0127, colour(x, 58, 489), .49, .21, 5)
        put(bus, sec+.0216, x, -.37, -.104, 5)
        hiss = noise(r, m, 136, 418)+.45*noise(r, m, 486, 975)
        put(bus, sec-.36, hiss*np.sqrt(pull)*gain, .22, .19, 5)
        field(bus[frames(sec):frames(sec)+m], r, 49, 172, pulse*.34, .67)
        for dt in r.uniform(.71, 1.04, r.integers(3, 9)):
            foam(bus, r, sec+dt*length, .31, -.2, 21, 526, .113*gain, True)
    return loop(bus, -24.4, 2790)


def reflections(bus, wet, wrap):
    """One air space for the standing water and the lock. Return only."""
    r = np.random.default_rng(3491)
    n = frames(3.1)
    t = clock(n)
    source = bus.mean(1)
    for c, side in enumerate((-1, 1)):
        ir = np.zeros(n)
        # Late diffusion blooms behind the first wall images. Each pass
        # around the chamber costs more at the short wavelengths.
        for lo, hi, rt, amp in ((49, 408, 2.85, 1.), (407, 1730, 2.1, .84),
                                (1725, 7250, 1.24, .69), (7000, 13500, .8, .37)):
            y = colour(r.standard_normal(n), lo, hi)
            ir += y*np.exp(-6.908*t/rt)*amp/np.sqrt(SR*rt/13.816)
        ir *= np.interp(t, [0, .029, .045, .081], [0, 0, .42, 1])
        # Excess paths in metres to a pier, the soffit, baffles and far wall.
        for path, pan, strength in ((3.8, .63, .42), (5.5, -.43, .32),
                                    (8.4, -.79, .37), (11.7, .18, .24),
                                    (18.6, .76, .23), (25.1, -.62, .18),
                                    (31.7, -.1, .12), (48.2, .5, .09)):
            delay = frames((path-.081*pan*side)/343)
            ir[delay] += strength*np.sqrt(1+pan*side)
        echo = signal.oaconvolve(source, colour(ir, 48, 7910))
        bus[:, c] += wet*echo[:len(bus)]
        if wrap:
            bus[:n-1, c] += wet*echo[len(bus):]


def drop(bus, r, sec, pan, strength, pool):
    """Small wet contact; only a drop into a pool traps a ringing pocket."""
    m = frames(.043)
    t = clock(m)
    x = noise(r, m, 710, 2780)+.72*noise(r, m, 2920, 8130)
    x *= np.exp(-t/r.uniform(.0021, .0067))*ease(m, .00032, .009)
    put(bus, sec, x, pan, strength*.44, 21)
    if pool:
        ring = bead(r.uniform(1890, 4820), r.uniform(.032, .088), .84)
        put(bus, sec+r.uniform(.004, .011), ring, pan, strength*1.65, 21)
    else:
        put(bus, sec+.001, strike(r.uniform(514, 1360), .009), pan, strength*.63, 21)


def court(r):
    n = frames(37)
    bus = np.zeros((n, 2))
    # Air is moving far behind stone. A wide, soft shoulder in the duct
    # rather than a sustained pitched sound. Little direct line of sight.
    draft = .85+.39*drift(r, n, 3.06)+.17*drift(r, n, .91)
    vent = noise(r, n, 81, 209)+.63*noise(r, n, 233, 479)
    vent += .34*noise(r, n, 438, 912, 3)+.21*noise(r, n, 136, 158)
    put(bus, 0., vent*draft, -.27, .165, 21)
    field(bus, r, 64, 227, .12*draft, .85, .065)
    field(bus, r, 379, 1140, .079*(.57+.56*draft), .91, .21)
    field(bus, r, 1127, 4040, .022*(1+.46*drift(r, n, .58)), .97)
    # The ledge on the left sheds in pairs. A second leak is above a pool
    # across the court. Between clusters, let the last return die away.
    for when, pan, strength, pool in (
            (1.21, -.47, .78, False), (1.59, -.48, .51, False),
            (4.72, .58, 1.15, True), (5.44, .54, .58, True),
            (10.91, .61, .83, True), (12.8, -.46, .74, False),
            (12.99, -.44, .61, False), (13.73, -.48, .49, False),
            (17.04, .25, 1.32, True), (17.19, .23, .62, True),
            (23.63, -.51, .93, False), (24.19, -.46, .48, False),
            (26.11, .56, .87, True), (29.92, .58, .69, True),
            (30.55, .54, 1.03, True), (35.67, -.47, .79, False)):
        drop(bus, r, when, pan, strength, pool)
        for dt in r.exponential(.063, r.integers(1, 5)):
            drop(bus, r, when+dt+.038, pan+r.uniform(-.08, .08),
                 strength*r.uniform(.09, .29), False)
    # The same water level lifts in two stone returns. A few wet seams
    # weep a moment after it falls; no unbroken fountain sound.
    for sec, length, side in ((3.6, 1.16, .64), (15.8, 1.8, .37), (28.4, 2.1, .66)):
        m = frames(length)
        x = noise(r, m, 256, 738)+.57*noise(r, m, 804, 2160)
        x *= ease(m, length*.39, length*.73)*(.81+.41*drift(r, m, .037))
        put(bus, sec, x, side, .129, 21)
        foam(bus, r, sec+.26, length*.83, side, 169, 1780, .32)
    reflections(bus, .98, True)
    return loop(bus, -25.1, 13100)


def drag(bus, r, sec, duration, side, level, pitch):
    """Contact texture from individual fibres, slips and a slow pull."""
    n = frames(duration)
    load = ease(n, duration*.36, duration*.58)
    load *= 1+.47*drift(r, n, .03)+.24*drift(r, n, .004)
    teeth = gravel(r, load, pitch, 6100)
    x = noise(r, n, pitch*.16, pitch*.71)*load
    put(bus, sec, x+.68*teeth*ease(n, .009, .021), side, level, 10)


def mask(bus, r):
    # Each skirt catches separately, air escapes, then the elastic seats.
    for sec, side in ((.014, -.36), (.108, .46)):
        drag(bus, r, sec, .35, side, .27, 1470)
        put(bus, sec+.21, strike(249, .026, .004, .49), side, .68, 8)
    n = frames(.38)
    tuck = shape(n, [0, .22, .58, .69, 1, .17, .11, 0])
    put(bus, .254, noise(r, n, 836, 3200)*tuck, .12, .32, 6)
    put(bus, .461, strike(105, .042, .004, .84), -.07, 1.98, 4)
    put(bus, .506, strike(176, .026, .003, .42), .21, .71, 6)
    drag(bus, r, .659, .35, -.41, .167, 793)
    put(bus, .893, strike(129, .029, .002, .63), -.26, .83, 6)


def harness(bus, r):
    strap = ((484, .017, .8), (998, .013, .63), (2453, .021, .44), (3947, .006, .31))
    tank = ((173, .061, .7), (558, .126, .37), (1136, .08, .27), (1921, .062, .16))
    contact(bus, r, .028, .33, .38, strap, 1.27)
    drag(bus, r, .053, .394, .29, .254, 2280)
    for sec, force in ((.27, .33), (.39, .57), (.405, 1.36), (.443, .56)):
        contact(bus, r, sec, .25, force, strap, 1.33)
    contact(bus, r, .417, -.18, .82, tank, .54)
    drag(bus, r, .558, .49, -.41, .21, 1742)
    contact(bus, r, .878, -.32, .53, tank, .62)
    put(bus, .883, strike(92, .051, .009, .27), -.14, .87, 6)


def gauge(bus, r):
    # Suppressed glass modes under a finger, with a cord and a sliding stop.
    lens = ((1137, .019, .56), (2716, .03, .76), (4261, .017, .48), (5832, .007, .2))
    drag(bus, r, .018, .274, -.29, .18, 826)
    contact(bus, r, .176, -.21, .35, lens, 1.21)
    drag(bus, r, .226, .196, -.16, .08, 1820)
    for sec, strength in ((.32, .27), (.37, .44), (.403, .84), (.422, .21)):
        contact(bus, r, sec, -.13, strength, lens, 1.67)
    put(bus, .406, strike(419, .031, .002, .08), -.14, .64, 5)
    drag(bus, r, .58, .25, -.26, .093, 1040)


def purge(bus, r):
    # Spring opens, the jet chokes briefly, gas peels off the skirt and
    # the spring comes back to its seat while bubbles are still rising.
    for sec, level in ((.025, 1.3), (.457, .93), (.48, .54)):
        put(bus, sec, strike(271, .014, .001, .46), .09, level, 5)
    n = frames(.491)
    air = shape(n, [0, .91, 1, .78, .93, .95, .87, .82, .64, .07, 0])
    jet = noise(r, n, 944, 2160)+.56*noise(r, n, 2770, 7130)
    put(bus, .027, jet*air*(1+.19*drift(r, n, .008)), .09, .41, 5)
    for dt in r.uniform(.061, .49, 18):
        side = r.uniform(-.45, .54)
        foam(bus, r, dt, .26, side, 21, 593, .84, True)
        foam(bus, r, dt+.124, .62, side*1.35, 29, 1510, .48, True)
        put(bus, dt, strike(r.uniform(113, 197), .021, .003, .27), side, .62, 5)


def release(bus, r):
    # The bypass catches at first, moves a short way, then falls home.
    block = ((83, .052, .96), (143, .043, .83), (281, .024, .75), (607, .013, .34))
    for sec, length, level in ((.013, .21, .24), (.27, .43, .43), (.634, .225, .33)):
        drag(bus, r, sec, length, -.11, level, 847)
        for dt in r.exponential(.043, 13):
            contact(bus, r, sec+dt, -.22, level*r.uniform(.09, .53), block, .49)
    contact(bus, r, .796, .12, 1.72, block, .39)
    contact(bus, r, .879, .17, .74, block, .54)
    for dt in r.exponential(.097, 18):
        put(bus, .86+dt, strike(r.uniform(626, 1780), .008), r.uniform(-.37, .34), .34, 5)


def lock(bus, r):
    # A retaining dog unloads; a plug of water clears before the iron
    # checks hard. The last part of the sound is almost entirely the room.
    dog = ((134, .069, .84), (362, .088, .76), (852, .134, .61),
           (1453, .082, .32), (2372, .047, .25))
    contact(bus, r, .032, -.21, .72, dog, .89)
    n = frames(.914)
    flow = shape(n, [0, .34, .78, .93, 1, .61, .46, .22, .13, .04, 0])
    body = noise(r, n, 68, 203)+.69*noise(r, n, 163, 564)
    put(bus, .058, flow*body, -.15, .39, 8)
    for side in (-.58, .49):
        spill = noise(r, n, 441, 1756)+.52*noise(r, n, 1520, 5080)
        put(bus, .134+side*.039, spill*flow*(1+.32*drift(r, n, .027)), side, .16, 19)
        foam(bus, r, .192, .645, side, 273, 1050, .58)
    for sec, force in ((.54, .41), (.602, 1.8), (.668, .64)):
        contact(bus, r, sec, .17, force, dog, 1.03)
    drop(bus, r, .985, .39, .28, True)
    reflections(bus, .73, False)


def seal(r):
    clips = []
    for action, level, top in ((mask, -23.4, 8840), (harness, -23.2, 11900),
                               (gauge, -25.6, 6960), (purge, -22.5, 8670),
                               (release, -22.9, 4140), (lock, -21.2, 10900)):
        # Render on a longer bus so nothing can wrap into the next action.
        bus = np.zeros((4*SR, 2))
        action(bus, r)
        x = colour(bus, 38, top, 3)[:2*SR]
        x = .654*np.tanh(unit(x)*(10**(level/20)/.654))
        x = signal.sosfilt(signal.butter(2, 31, 'high', fs=SR, output='sos'), x, axis=0)
        guard = ease(len(x), .011, .21)
        guard[:160] = guard[-160:] = 0
        clips.append((x-np.average(x, axis=0, weights=guard))*guard[:, None])
    return np.vstack(clips)


TRACKS = {'Fall': (1741, fall), 'Siphon': (7919, siphon),
          'Court': (2377, court), 'Seal': (3643, seal)}


def pcm(name):
    seed, synth = TRACKS[name]
    r = np.random.default_rng(seed)
    x = synth(r)
    if not np.isfinite(x).all() or abs(x).max() >= .90:
        raise ValueError(f'{name}: insufficient headroom')
    q = np.rint(x*32768 + r.random(x.shape) - r.random(x.shape))
    q[x == 0] = 0
    return q.astype('<i2').tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('assets'))
    parser.add_argument('--only', choices=TRACKS)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in TRACKS if not args.only else [args.only]:
        data = pcm(name)
        path = args.out/(name+'.pcm')
        path.write_bytes(data)
        print(path.name, len(data), hashlib.sha256(data).hexdigest(), flush=True)


if __name__ == '__main__':
    main()
