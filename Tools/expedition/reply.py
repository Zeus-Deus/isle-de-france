"""Contact, return, loss of prime. No sampled inputs.

python -B reply.py --out assets
Reply.pcm: three 4 s one-shots, 48000 stereo frames/s, signed LE16, L then R.
Times in seconds; positive pan to the right.
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy import signal

from marine import SR, TAU, clock, drift, ease, foam, frames, noise, put, shape, unit
from tidevoice import reflections


def knock(r, modes, bite, grit, load):
    """Damped modes driven by a short, uneven contact. A harder touch
    shortens the contact patch and lets the high modes through.
    """
    t = clock(frames(7*max(d for _, d, _ in modes)))
    force = np.hanning(max(5, frames(bite)))
    force *= r.uniform(.48, 1.52, len(force))
    body = np.zeros_like(t)
    for hz, decay, level in modes:
        # The same shell each time, differently loaded by the hand or water.
        loss = decay*r.uniform(.88, 1.13)/load
        phase = TAU*hz*(t + .000053*load*(1-np.exp(-t/.008)))
        body += level*r.uniform(.79, 1.21)*np.sin(phase)*np.exp(-t/loss)
    body = np.convolve(body, force/force.sum())[:len(t)]
    # Abrasion continues after separation, independent of the ringing.
    lo, hi, duration, amount = grit
    rub = noise(r, len(t), lo, hi, 3)*np.exp(-t/duration)
    rub *= ease(len(t), 1.7*bite, .005)
    return (body + amount*rub)*ease(len(t), bite*.3, .025)


def contact(bus, r):
    # Glazed insulator, then spring steel touching the back of the clamp.
    cup = ((541, .017, .52), (1363, .026, .87), (2251, .019, -.76),
           (3486, .014, .66), (3678, .009, .39), (6175, .006, -.28))
    clip = ((306, .031, .66), (754, .058, -.47), (1786, .039, .58),
            (2861, .051, .32), (4892, .026, -.31))
    for sec, level, bite, lag, load in ((.222, .94, .00016, .0068, .98),
                                        (.463, .74, .00021, .0096, 1.25),
                                        (1.203, 1., .00014, .0054, .94)):
        x = knock(r, cup, bite, (710, 6980, .0037, .54), load)
        put(bus, sec, x, .096, level, 10)
        y = knock(r, clip, .000173, (390, 5100, .0058, .29), load)
        put(bus, sec+lag, y, .06, .71*level, 10)
        # One much weaker, less bright rebound. The last tap isn't choked.
        put(bus, sec+lag*3.1, knock(r, cup, .0004, (620, 2940, .002, .41), 2.),
            .11, .26*level, 10)
    reflections(bus, .21, False)


def return_path(bus, r):
    # A heavier stop well behind the grate. Short path through the bar,
    # slower path through air; each travel ends in a loose shoe checking.
    stop = ((97, .056, .65), (164, .072, -.81), (228, .045, .51),
            (417, .074, .57), (623, .036, -.52), (992, .042, .42),
            (1487, .021, .37), (2113, .017, -.26))
    shoe = ((148, .03, -.71), (371, .026, .74), (754, .081, .61),
            (1288, .044, -.39), (1786, .052, .33), (2651, .031, -.26))
    for sec, level, delay, load in ((.161, .81, .033, 1.14),
                                    (.456, 1., .024, .97),
                                    (1.279, .96, .047, .93)):
        hit = knock(r, stop, .00056, (118, 1170, .016, .73), load)
        check = knock(r, shoe, .00029, (376, 2340, .008, .62), load)
        put(bus, sec, hit, .11, level*.79, 10)
        put(bus, sec+.0127, hit, -.19, level*.62, 16)
        put(bus, sec+delay, check, -.13, level*.46, 16)
        put(bus, sec+delay+.027, check, .48, level*.17, 16)
        # A rough seat grinds a fraction farther after each impact.
        n = frames(delay*4.8)
        load_curve = ease(n, .013, delay*4.1)*(1+.69*drift(r, n, .009))
        grit = noise(r, n, 206, 697)+.47*noise(r, n, 890, 1780)
        put(bus, sec+delay*.66, grit*load_curve, -.21, level*.19)
    reflections(bus, 1.14, False)


def port(jet, speed, hz, q):
    """Change the length of one wet air column without pitching the jet."""
    time = np.cumsum(speed)
    ticks = np.arange(int(time[-1])+2)
    drive = np.interp(ticks, time, jet)
    ring = signal.lfilter(*signal.iirpeak(hz, q, fs=SR), drive)
    return unit(np.interp(time, ticks, ring))


def slip(bus, r):
    # Water pulls past a side opening. The upper branch clears first;
    # the lower one catches a sheet of water and loses prime in two steps.
    n = frames(2.42)
    draw = shape(n, [0, .13, .57, .81, .95, .53, .69, .34, .18, .16, .055, 0])
    opening = shape(n, [0, .13, .27, .61, .98, .92, .6, .18, .06, .3, 0])
    opening += .053*drift(r, n, .081)+.024*drift(r, n, .019)
    jet = r.standard_normal(n)
    neck = port(jet, .92+.22*opening, 101, 6.4)
    lip = jet+.51*(np.abs(neck)-.8)
    low = port(lip, 1.15-.29*opening, 407, 5.2)
    high = port(lip, .81+.39*opening, 913, 6.2)
    pulse = draw*(1+.18*drift(r, n, .068)+.12*drift(r, n, .011))
    put(bus, .142, pulse*(.75*neck+.62*low+.49*high), -.16, .74)
    put(bus, .173, pulse*(neck-.41*high), .33, .18)
    # Water slides down the wall before breaking into small trapped pockets.
    sheet = noise(r, n, 232, 643)+.61*noise(r, n, 870, 2070)
    put(bus, .078, sheet*np.sqrt(np.maximum(0, draw))*(1+.44*drift(r, n, .024)),
        .18, .23)
    for sec, length, centre, level in ((.73, .57, 683, .51), (1.29, .41, 472, .79),
                                       (1.54, .77, 1165, .61), (2.18, .35, 1830, .32)):
        foam(bus, r, sec, length, -.11, 57, centre, level)
    reflections(bus, 1.08, False)


def render(action, seed, peak, top):
    r = np.random.default_rng(seed)
    # Extra margin on a circular emitter bus: reflections must never wrap.
    bus = np.zeros((6*SR, 2))
    action(bus, r)
    sos = signal.butter(3, (44, top), 'bandpass', fs=SR, output='sos')
    x = signal.sosfilt(sos, bus[:4*SR], axis=0)
    x *= ease(len(x), .048, .46)[:, None]
    x[:192] = x[-192:] = 0
    x *= peak/np.max(abs(x))
    if not np.isfinite(x).all() or abs(x).max() >= .8:
        raise ValueError('Insufficient headroom')
    # Taper dither below the last few bits; keep silent stretches silent.
    q = x*32768
    q += (r.random(q.shape)-r.random(q.shape))*np.minimum(1, abs(q)/4)
    return np.rint(q).astype('<i2').tobytes()


def pcm():
    return (render(contact, 19268, .58, 9370)
            + render(return_path, 34016, .51, 3390)
            + render(slip, 7370, .29, 2830))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = pcm()
    path = args.out/'Reply.pcm'
    with path.open('xb') as f:
        f.write(data)
    print(path.name, len(data), hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
