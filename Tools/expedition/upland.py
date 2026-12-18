"""Lee woodland, shoulder air and near-field Foley. All sources are synthesized.

python -B upland.py --out assets
Raw 48 kHz interleaved stereo, signed little-endian 16 bit. No media inputs.
Copse / Updraft: loop whole files, 71 / 53 seconds. Edit stem faders at the
loop() calls or pass stems={} to either synth to collect its scaled layers.
Litter / Ledge: 8 half-second slots each. Ledge is feet 0–3, palms 4–7.
Rig: eight one-second slots (line haul, line tension, harness, clasp close,
clasp open, earth landing, cloth gather, wing fill). Use --only for one bank.

Times in seconds unless noted; n is frames, delay is samples, pan is -1..1,
gains are linear, levels are stereo RMS dBFS. Each bank owns its random stream.
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator

SR = 48000
TAU = np.pi * 2


def frames(seconds):
    return round(seconds * SR)


def clock(n):
    return np.arange(n) / SR


def unit(x):
    return x / np.sqrt(np.mean(x*x) + 1e-20)


def band(r, n, low, high, order=2):
    # Prime each filter so that small events don't begin with a change of colour.
    skip = min(3200, round(SR*3/low))
    filt = signal.butter(order, (low, high), btype='bandpass', fs=SR, output='sos')
    return unit(signal.sosfilt(filt, r.standard_normal(n + skip))[skip:])


def drift(r, n, seconds):
    """Smooth aperiodic controls with irregular knot spacing, bounded by ±1."""
    count = int(n/(seconds*SR)*2) + 3
    knots = np.cumsum(r.uniform(.5, 1.5, count) * seconds*SR)
    return PchipInterpolator(knots-knots[0], r.uniform(-1, 1, count))(np.arange(n))


def curve(n, values):
    return PchipInterpolator(np.linspace(0, n-1, len(values)), values)(np.arange(n))


def edge(n, attack, release):
    x = np.ones(n)
    for side, seconds in ((x, attack), (x[::-1], release)):
        k = min(n, max(2, frames(seconds)))
        side[:k] *= np.sin(np.linspace(0, np.pi/2, k))**2
    return x


def place(bus, sec, x, pan, gain=1., delay=0.):
    """Near-centre or distant point, positive to the right; optional arrival lag."""
    for c, side in enumerate((-1, 1)):
        start = frames(sec) + round(max(0., -side*pan)*delay)
        size = min(len(x), len(bus)-start)
        if size > 0:
            bus[start:start+size, c] += x[:size] * (gain*np.sqrt(1 + pan*side))


def atmosphere(bus, r, low, high, env, width, transit):
    """Shared pressure field under independent lateral eddies, crossing at a lag."""
    n = len(bus)
    common = band(r, n, low, high)
    for side in range(2):
        gain = np.roll(env, side * frames(transit)) if side else env
        # No wrap-around in the modulation itself at the start of the take.
        if side and transit:
            gain[:frames(transit)] = env[0]
        bus[:, side] += gain * (common * np.sqrt(1-width**2) + width*band(r,n,low,high))


def loop(seconds, level, stems, **layers):
    """Fold overruns onto the heads, keeping the join inside continuous audio.

    Each layer is a stereo buffer and linear fader. Give the synth an empty
    stems dict to retain phase-aligned post-fader parts for remix or analysis.
    """
    n = frames(seconds)
    master = np.zeros((n, 2))
    for bus, gain in layers.values():
        k = len(bus)-n
        phase = np.linspace(0, np.pi/2, k)[:, None]
        bus[:k] = bus[n:]*np.cos(phase) + bus[:k]*np.sin(phase)
        master += bus[:n] * gain
    scale = 10**(level/20) / np.sqrt(np.mean(master*master))
    if stems is not None:
        for name, (bus, gain) in layers.items():
            stems[name] = bus[:n] * (scale * gain)
    return master * scale


def scatter(r, x, decay, level):
    # Many unequal paths, not a row of equally spaced echoes.
    n = frames(decay)
    stereo = np.zeros((len(x)+n, 2))
    for c in range(2):
        t = clock(n)
        taps = r.standard_normal(n) * (r.random(n) < (.07 + t/decay*.5))
        taps *= np.exp(-5*t/decay) * (t > .005 + c*.0012)
        taps = signal.sosfilt(signal.butter(2, 4400, fs=SR, output='sos'), taps)
        taps *= level / np.linalg.norm(taps)
        stereo[:-1, c] = signal.fftconvolve(taps, x)
    return stereo


# Broken contact notes, with an aspirated pickup, changing focus and occasional
# split phonation. These are imagined exchanges, not samples or transcriptions.
CONTOURS = (
    (4120, 4070, 4380, 3630, 3180, 3020),
    (2660, 3050, 3610, 3470, 3650, 3220, 2850, 2340),
    (3720, 3320, 3460, 3840, 3970, 3890, 3470),
    (2870, 2600, 3200, 3110, 2990, 3310, 3550, 3350, 2750),
    (4210, 3920, 3700, 2950, 2380, 2510, 2650),
)


def note(r, index, length, scale):
    n = frames(length)
    pitch = curve(n, CONTOURS[index]) * scale
    pitch *= 1 + .016*drift(r,n,.006) + .006*drift(r,n,.0012)
    phase = np.cumsum(pitch) * (TAU/SR)
    opening = curve(n, [0., .45, .96, .77, 1., .52, .12, 0.])
    if index in (0, 4):
        opening = curve(n, [0., .88, .97, .44, .24, 0.])
    split = np.cumsum(pitch*(.865 + .067*drift(r,n,.012))) * (TAU/SR)
    throat = np.sin(phase) + (.16 + .1*drift(r,n,.009))*np.sin(phase*2+.57)
    throat += (.08 + .23*(index == 3)) * np.sin(split) * opening
    breath = band(r,n,2300,5850) * (.24 - .16*opening)
    return (throat+breath)*opening*(1 + .21*drift(r,n,.003))*edge(n,.003,.006)


def flock(bus, r):
    # Time, pan, pitch scale, distance gain, list of onset / shape / ms / strength.
    exchanges = (
        (5.18, -.56, 1.01, .78, [(0,0,33,.52),(.068,1,112,1),(.38,2,72,.72)]),
        (5.83, -.23, 1.09, .43, [(0,4,70,.81),(.125,3,121,1)]),
        (15.96, .65, .88, .72, [(0,3,175,1),(.24,4,59,.56)]),
        (27.06, .36, 1.04, .71, [(0,2,98,.86),(.146,0,36,.57),(.209,1,124,1)]),
        (28.51, .49, .96, .64, [(0,0,39,.63),(.074,1,101,.93)]),
        (41.39, -.78, .92, .48, [(0,4,93,1)]),
        (52.62, -.29, .98, .92, [(0,3,179,.87),(.208,2,119,1),(.48,4,89,.54)]),
        (53.01, -.68, 1.07, .49, [(0,0,31,.56),(.059,1,132,1)]),
        (64.75, .73, .94, .64, [(0,2,87,.88),(.19,4,95,.77)]),
    )
    for onset, pan, scale, proximity, calls in exchanges:
        x = np.zeros(frames(.62))
        for dt, shape, ms, strength in calls:
            voice = note(r,shape,ms*.001,scale*r.uniform(.965,1.036))
            x[frames(dt):frames(dt)+len(voice)] += voice*strength
        x = signal.sosfilt(signal.butter(2, 2950+2300*proximity, fs=SR, output='sos'), x)
        x *= .94*proximity
        place(bus,onset,x,pan,delay=22*abs(pan)**.44)
        wet = scatter(r,x,.22,.33-.16*proximity)
        bus[frames(onset):frames(onset)+len(wet)] += wet


def timbal(r, n, centre, speed):
    # Doublets of buckling clicks excite two broad shell modes. Neighbours are
    # deliberately out of time, and the intervals wander within each swell.
    drive = np.zeros(n)
    intervals = r.uniform(.71, 1.34, int(speed*n/SR*1.6)+2)
    at = (np.cumsum(intervals)*SR/speed).astype(int)
    at = at[at < n-128]
    drive[at] = r.uniform(.32,1,len(at))
    drive[at + r.integers(16,123,len(at))] = -r.uniform(.12,.79,len(at))
    x = signal.lfilter(*signal.iirpeak(centre, 19, fs=SR), drive)
    x += .48*signal.lfilter(*signal.iirpeak(centre*1.24, 11, fs=SR), drive)
    chatter = .61 + .23*drift(r,n,.052) + .15*drift(r,n,.012)
    return (unit(x)*.68 + band(r,n,.87*centre,1.18*centre,3)*.65)*chatter


def brush(r, n, bright):
    """Uneven leaf or cloth surface rubbing, then small independent creases."""
    x = band(r,n,455*bright,1700*bright)*.53 + band(r,n,1700*bright,4600*bright)*.34
    x *= (.75 + .57*drift(r,n,.021) + .18*drift(r,n,.002))**2
    for _ in range(round(58*n/SR)):
        start = r.integers(n-1)
        length = min(n-start, frames(r.uniform(.005,.037)))
        f = r.uniform(1750,4600)*bright
        if length > 16:
            grain = band(r,length,f*.55,f*1.56)*np.hanning(length)
            x[start:start+length] += grain*r.uniform(.08,.57)
    return x


def copse(r, stems=None):
    n = frames(74)
    bus = np.zeros((n, 2))
    swell = .93 + .48*drift(r,n,3.8) + .19*drift(r,n,.76)
    atmosphere(bus,r,89,325, .56*(.5 + .55*swell), .46, .22)
    atmosphere(bus,r,275,1110, .73*swell, .83, .67)
    atmosphere(bus,r,915,3270, .47*swell*(1+.29*drift(r,n,.14)), .94, .38)
    atmosphere(bus,r,2750,7500, .19*swell**1.5, .99, .28)
    canopy, bus = bus, np.zeros_like(bus)
    # A gust arrives through more than one crown; the smaller leaves settle last.
    for onset in (1.3, 8.6, 12.46, 20.2, 23.89, 32.2, 38.64, 46.32, 49.8, 58., 67.8, 71.4):
        pan = r.uniform(-.76,.76)
        for j in range(r.integers(3,8)):
            length = frames(r.uniform(.21,1.27))
            x = brush(r,length,r.uniform(.79,1.41))
            x *= edge(length,r.uniform(.06,.31),r.uniform(.16,.76))
            place(bus,onset+j*r.uniform(.07,.24),x,pan+r.uniform(-.18,.18),
                  r.uniform(.14,.41),17)
    leaves, bus = bus, np.zeros_like(bus)
    # Small groups emerge from a soft remote insect bed, not a sustained sine.
    atmosphere(bus,r,5160,7300,.112*(1+.36*drift(r,n,1.42)), .98, .65)
    for i, pan in enumerate((-.68,.57,.17,-.37,.81)):
        onset = r.uniform(.2,6.)+i*1.32
        while onset < 72:
            sec = r.uniform(1.7,6.8)
            length = frames(sec)
            x = timbal(r,length,r.uniform(4900,6940),r.uniform(185,348))
            x *= edge(length,sec*r.uniform(.17,.5),sec*r.uniform(.27,.57))
            place(bus,onset,x,pan,r.uniform(.1,.24),19)
            onset += sec + r.uniform(3.2,11.4)
    insects, bus = bus, np.zeros_like(bus)
    flock(bus,r)
    return loop(71, -23.7, stems, canopy=(canopy, 1.), leaves=(leaves, 1.68),
                insects=(insects, .89), birds=(bus, 1.37))


def eddy(r, n, frequency, speed):
    # A moving band of wind through a notch. Change the resonant scale by
    # resampling breath noise, without introducing a voiced carrier.
    travel = np.cumsum(speed)
    hiss = band(r, int(travel[-1])+2, frequency*.77, frequency*1.28, 3)
    return np.interp(travel, np.arange(len(hiss)), hiss)


def flutter(bus, r, sec, pan, gain, count):
    # Tension builds and the folds slap in successively shorter intervals.
    for i in range(count):
        n = frames(r.uniform(.044,.12))
        x = band(r,n,114,470) + .62*band(r,n,480,1120)
        x += .41*brush(r,n,1.35)
        x *= edge(n, r.uniform(.002,.016), n/SR*.81)
        x *= 1 + .26*drift(r,n,.003)
        place(bus,sec,x,pan+r.uniform(-.1,.1),gain*r.uniform(.65,1.19),8)
        sec += r.uniform(.049,.13) * (1.14-.54*i/count)


def updraft(r, stems=None):
    n = frames(56)
    bus = np.zeros((n, 2))
    weather = [(0,.75),(1.6,.68),(4.1,.93),(6.7,.58),(9.2,.31),
               (11.4,.53),(14.2,1.18),(15.6,.81),(17.3,.96),(20.,.47),
               (24.6,.29),(26.2,.37),(27.1,.82),(29.7,1.05),(32.4,.53),
               (34.9,.61),(37.4,.35),(41.1,.68),(43.4,1.18),(44.7,1.02),
               (46.9,.57),(48.1,.88),(50.6,.46),(53.8,.72),(56,.94)]
    time, amplitude = zip(*weather)
    force = PchipInterpolator(time,amplitude)(clock(n))
    pressure = force * (1 + .18*drift(r,n,.57) + .09*drift(r,n,.11))
    atmosphere(bus,r,61,155, .62*pressure, .47, .12)
    atmosphere(bus,r,143,475, .77*(.13+.92*pressure), .72, .29)
    atmosphere(bus,r,421,1190, .51*force*(1+.31*drift(r,n,.64)), .85, .44)
    atmosphere(bus,r,970,2760, .28*(.10+force**1.62), .94, .36)
    atmosphere(bus,r,2650,7190, .174*(.063+pressure**1.84), .99, .31)
    wind, bus = bus, np.zeros_like(bus)
    # Thin, shearing fronts with a partially sheltered wake at the other ear.
    for start, duration, gain, pan in ((2.78,2.4,.24,-.54), (5.6,1.2,.19,.68),
            (11.9,4.1,.35,-.73), (14.3,3.8,.28,.69), (19.9,1.7,.13,.24),
            (26.1,2.92,.38,-.62), (27.9,3.7,.33,.74), (34.1,1.9,.18,.38),
            (40.4,3.7,.36,-.48), (42.7,2.5,.36,.78), (47.4,2.,.28,-.73),
            (52.1,3.2,.26,.45)):
        m = frames(duration)
        front = edge(m,duration*.4,duration*.61)
        speed = .81 + .42*front + .12*drift(r,m,.32) + .055*drift(r,m,.054)
        x = eddy(r,m,r.uniform(580,1550),speed)
        x += .55*eddy(r,m,r.uniform(2250,3960),speed)
        x *= front * (1 + .37*drift(r,m,.12) + .18*drift(r,m,.032))
        place(bus,start,x,pan,gain,19)
    shear, bus = bus, np.zeros_like(bus)
    for sec, pan, strength, count in ((4.7,.32,.23,2), (14.06,-.53,.39,4),
            (16.27,-.48,.21,2), (28.2,.49,.35,3), (30.4,.43,.22,2),
            (42.85,-.37,.32,5), (44.82,-.22,.28,2), (48.31,.45,.25,3)):
        ncloth = frames(r.uniform(.27,.65))
        cloth = brush(r,ncloth,1.13) * edge(ncloth,.13,.27)
        place(bus,sec-.14,cloth,pan,strength*.87,7)
        flutter(bus,r,sec,pan,strength,count)
    return loop(53, -23.6, stems, wind=(wind, 1.), shear=(shear, 1.), cloth=(bus, 1.65))


def one_shot(r, bus, target, ceiling=.74, room=.14):
    # Small outdoor scatter, DC block and soft crest control. Leave digital
    # silence at both cuts so an individual slot can play in isolation.
    bus += scatter(r,bus.mean(1),.115,room)[:len(bus)]
    filt = signal.butter(2, 54, btype='high', fs=SR, output='sos')
    bus = signal.sosfilt(filt, bus, axis=0)
    bus *= edge(len(bus),.002,.065)[:,None]
    bus[:64] = bus[-64:] = 0
    x = unit(bus) * 10**(target/20)
    return ceiling * np.tanh(x / ceiling)


def knock(r, base, decay, ratios, bite=.45):
    # Short, inharmonic modes with different losses and a ragged excitation.
    n = frames(6*decay)
    t = clock(n)
    x = np.zeros(n)
    for i, ratio in enumerate(ratios):
        f = base*ratio*r.uniform(.94,1.08)
        tau = decay*r.uniform(.72,1.24)/(1+.23*i)
        phase = TAU*f*(t + .00019*(1-np.exp(-300*t)))
        x += np.sin(phase+r.uniform(-.6,.6))*np.exp(-t/tau)/(1+.36*i)
    x += bite*band(r,n,base*.69,min(13500,base*5))*np.exp(-t/(.68*decay))
    return x*edge(n,.00022,.002)


def weight(bus,r,start,pan,gain,hardness,scale=1.):
    # Shoe leather and substrate give before the faster upper-mid knock.
    n = frames(.202)
    t = clock(n)
    x = .87*band(r,n,86*scale,235*scale) + .71*band(r,n,231*scale,590*scale)
    x *= edge(n,.008,.021)*np.exp(-t/(.053-.017*hardness))
    x += (.26+hardness*.49)*band(r,n,421,1520)*edge(n,.002,.01)*np.exp(-t/.024)
    place(bus,start,x,pan,gain,5)
    thunk = knock(r,166*scale,.019,(1,1.7,2.52,4.14),.74)
    place(bus,start+.003,thunk,pan,gain*(.34+.42*hardness),7)


def scrape(bus,r,start,duration,pan,gain,scale,grain):
    # A friction patch rides on many short, clustered slip events. The grain
    # control moves from continuous friction to separate grains in the tread.
    n = frames(duration)
    t = clock(n)
    density = np.maximum(.001, .5 + .32*drift(r,n,.016) + .18*drift(r,n,.002))
    rhythm = np.exp(-1.83*t/duration) * edge(n,duration*.095,duration*.4)
    for layer, (freq, strength) in enumerate(((537,.94),(1460,.78),(3950,.54))):
        f = freq*scale*r.uniform(.85,1.16)
        drive = r.normal(size=n) * (r.random(n) < (.19-.166*grain)*density)
        filt = signal.butter(2,(f*.53,f*1.72),btype='bandpass',fs=SR,output='sos')
        grains = unit(signal.sosfilt(filt,drive))
        x = grain*grains + (1.-.61*grain)*band(r,n,f*.58,f*1.53)
        x *= rhythm * density * (1 + .26*drift(r,n,.004))
        place(bus,start+.002*layer,x,pan+.09*(layer-1),gain*strength,6)


def fracture(bus,r,start,pan,gain):
    # Snapping woody fibres recoil at different times.
    root = r.uniform(635,1280)
    for delay, size in ((0,1.),(r.uniform(.002,.006),.58),(r.uniform(.008,.025),.36)):
        f = root*r.uniform(.87,1.34)
        x = knock(r,f,r.uniform(.0022,.0052),(1,1.73,3.8,5.2),.93)
        place(bus,start+delay,x,pan,gain*size,9)


def litter(r):
    # Heel time, toe time, weight, crunch, stick time, scuff length, level.
    profiles = ((.018,.126,1.12,.84,.087,.198,-21.0),
                (.036,.164,.95,1.17,.176,.166,-21.5),
                (.008,.086,1.31,.72,0,.129,-20.4),
                (.024,.173,.89,1.18,.047,.234,-21.9),
                (.015,.112,1.03,1.09,.138,.242,-20.7),
                (.045,.199,.83,1.22,0,.189,-22.3),
                (.011,.132,1.19,.86,.032,.159,-20.5),
                (.038,.154,1.,1.02,.216,.184,-21.7))
    clips = []
    for heel,toe,load,crunch,snap,duration,level in profiles:
        bus = np.zeros((frames(.5),2))
        pan = r.uniform(-.085,.085)
        weight(bus,r,heel,pan,load,.3,r.uniform(.84,1.17))
        weight(bus,r,toe,-pan,.56*crunch,.18,1.17)
        scrape(bus,r,.002,toe+.016,pan,.83*crunch,r.uniform(.86,1.16),.78)
        scrape(bus,r,toe-.036,duration,-pan,1.03*crunch,r.uniform(.93,1.34),.92)
        if snap:
            fracture(bus,r,snap,r.uniform(-.19,.19),r.uniform(.57,1.08))
        for _ in range(r.integers(10,19)):
            # Dry leaves slip sideways, a few flecks settle behind the boot.
            n = frames(r.uniform(.022,.082))
            at = .005 + r.beta(1.38,2.4)*(toe+.235)
            x = brush(r,n,r.uniform(.94,1.54))*edge(n,.004,n/SR*.86)
            place(bus,at,x,r.uniform(-.45,.45),crunch*r.uniform(.12,.53),13)
        clips.append(one_shot(r,bus,level))
    return np.vstack(clips)


def stone(bus, r, sec, pan, gain, roll):
    # Angular chips skitter and lose energy after each bounce.
    f = r.uniform(1240,2120)
    gap = r.uniform(.054,.092)
    for _ in range(roll):
        x = knock(r,f,r.uniform(.003,.008),(1,1.56,2.77,3.54),.62)
        place(bus,sec,x,pan,gain,11)
        sec += gap
        pan *= 1.18
        gap *= r.uniform(.52,.81)
        gain *= r.uniform(.38,.72)


def ledge(r):
    clips = []
    # Four sole contacts: edge set, flat weight, scrape-in, toe adjustment.
    for heel,toe,drag,length,load,level in ((.013,.111,.063,.17,1.,-20.7),
            (.009,.069,.003,.12,1.17,-20.4),(.046,.154,.003,.225,.95,-21.6),
            (.022,.186,.121,.156,.86,-21.2)):
        bus = np.zeros((frames(.5),2))
        pan = r.uniform(-.12,.12)
        weight(bus,r,heel,pan,load,1.,r.uniform(.88,1.12))
        weight(bus,r,toe,-pan,.56,.67,1.24)
        x = knock(r,r.uniform(424,634),.012,(1,1.82,3.09,4.71),.51)
        place(bus,heel+.002,x,pan,.67,8)
        scrape(bus,r,drag,length,-pan,.87,.79,.38)
        if heel > .015:
            scrape(bus,r,.002,.095,pan,.39,1.,.51)
        stone(bus,r,toe+.044,r.uniform(-.31,.31),.31,r.integers(1,4))
        clips.append(one_shot(r,bus,level,room=.19))
    # Four hand contacts: fingers touch at successively smaller lateral offsets,
    # then a padded palm seats or drags. No boot-sized low impact.
    for palm,drag,length,force,level in ((.036,.054,.19,.53,-23.9),
            (.095,.014,.254,.87,-23.2),(.059,.122,.133,.69,-24.4),
            (.134,.008,.153,.87,-23.8)):
        bus = np.zeros((frames(.5),2))
        pan = r.uniform(-.117,.117)
        for j in range(3):
            start = .004 + j*palm*r.uniform(.22,.37)
            pad = knock(r,r.uniform(481,798),.0085,(1,1.64,2.47),1.24)
            place(bus,start,pad,pan+.071*(1-j),r.uniform(.31,.53),6)
        weight(bus,r,palm,pan,.42,.29,1.91)
        scrape(bus,r,drag,length,pan,force,.93,.35)
        # Shorter release with a trace of grit under the fingers.
        scrape(bus,r,palm+.076,length*.57,-pan,.39,.79,.68)
        if length > .18:
            stone(bus,r,palm+.102,-.26,.14,3)
        clips.append(one_shot(r,bus,level,ceiling=.62,room=.16))
    return np.vstack(clips)


def haul(bus,r,sec,duration,pan,gain,rate):
    n = frames(duration)
    pressure = curve(n,[.13,.77,1,.78,.85,.39,0.]) * edge(n,.023,.024)
    velocity = curve(n,[.11,.48,.91,1,.84,.69,.32,.11])
    velocity *= 1 + .21*drift(r,n,.016) + .19*drift(r,n,.003)
    # Traverse the ridges of the braid as the line speeds up and slows down.
    travel = np.cumsum(velocity)*rate/SR
    rib = (.5+.5*np.cos(TAU*travel))**3
    rub = eddy(r,n,1260,.47+velocity*.84)
    rub += .69*band(r,n,2400,6100) + .74*band(r,n,440,1080)
    rub *= .38 + .71*rib + .19*drift(r,n,.009)
    rub += .32*band(r,n,224,605)*(.72+.5*drift(r,n,.026))
    x = rub*pressure*gain
    place(bus,sec,x*(1-travel/travel[-1]),pan-.19,delay=8)
    place(bus,sec,x*(travel/travel[-1]),pan+.19,delay=8)


def fold(bus,r,sec,duration,pan,gain,bright):
    n = frames(duration)
    x = brush(r,n,bright)
    x += .44*band(r,n,235,906)*(.8+.46*drift(r,n,.032))
    x *= edge(n,duration*.18,duration*.52)
    place(bus,sec,x,pan,gain,10)


def metal(bus,r,start,pan,gain,pitch):
    # A short damped alloy edge; finger pressure immediately chokes the ring.
    x = knock(r,pitch,.024,(1,1.53,2.13,3.54,4.06),.46)
    place(bus,start,x,pan,gain*.81,7)
    body = knock(r,490,.009,(1,1.71,2.76),.67)
    place(bus,start+.001,body,pan,gain,5)
    tail = knock(r,pitch*1.27,.013,(1,1.46,2.6),.33)
    place(bus,start+r.uniform(.006,.013),tail,pan+.074,gain*.46,9)


def inflate(bus,r):
    # A narrow initial pull opens into two spreading panel wakes. Air fills
    # under the cloth and drops back behind the last leading-edge flutter.
    n = len(bus)
    air = curve(n,[0.,.04,.21,.53,.74,1.,.91,.54,.27,.11,0.]).clip(0, 1)
    atmosphere(bus,r,73,239, air*.95,.52,.034)
    atmosphere(bus,r,182,740, air*.76,.78,.063)
    atmosphere(bus,r,725,3720, air**1.18*.52,.96,.08)
    fold(bus,r,.006,.19,.09,.43,1.35)
    flutter(bus,r,.079,.03,.35,3)
    for side in (-1,1):
        start = .174 + r.uniform(-.034,.041)
        for i in range(3):
            pan = side*(.23+.28*i)
            fold(bus,r,start,.28,pan,.51,1.32)
            flutter(bus,r,start+.054,pan,.36+.11*i,2)
            start += r.uniform(.142,.186)
    place(bus,.491,knock(r,119,.044,(1,1.48,2.17),1.2),-.13,1.1,6)
    flutter(bus,r,.723,-.64,.24,2)


def rig(r):
    clips = []
    for i, target in enumerate((-23.5,-24.,-24.2,-26.5,-27.,-21.1,-23.9,-20.3)):
        bus = np.zeros((SR,2))
        if i == 0:  # Line through a glove, a breath between pulls
            haul(bus,r,.012,.439,-.16,.71,142)
            haul(bus,r,.501,.307,.13,.45,110)
            fold(bus,r,.283,.265,-.26,.24,.89)
        elif i == 1:  # Line takes weight; the grip stops suddenly
            haul(bus,r,.006,.279,.09,.71,91)
            weight(bus,r,.206,.12,.58,.23,1.17)
            flutter(bus,r,.235,-.21,.23,2)
            for k, sec in enumerate((.279,.316,.399,.561)):
                haul(bus,r,sec,.09,-.18,.22+.035*k,207)
            fold(bus,r,.38,.33,.13,.19,.83)
        elif i == 2:  # Harness shifts, a fitting nudges its neighbour
            fold(bus,r,.007,.358,-.32,.42,.71)
            haul(bus,r,.117,.24,-.25,.25,73)
            metal(bus,r,.304,.19,.28,1820)
            metal(bus,r,.343,.27,.13,2080)
            fold(bus,r,.338,.374,.39,.66,.85)
            weight(bus,r,.415,.24,.28,.16,1.8)
            fold(bus,r,.64,.18,.16,.21,.96)
        elif i == 3:  # Catch closes with a two-part click and soft follow-through
            fold(bus,r,.003,.164,.1,.18,1.18)
            metal(bus,r,.053,.08,.56,1630)
            metal(bus,r,.106,.12,1.,2180)
            metal(bus,r,.131,.15,.37,2180)
            fold(bus,r,.18,.292,.22,.21,.83)
        elif i == 4:  # Release, webbing pulls away to the left
            metal(bus,r,.012,-.11,.74,2110)
            scrape(bus,r,.049,.12,-.12,.34,1.42,.19)
            metal(bus,r,.175,-.18,.49,1590)
            haul(bus,r,.219,.254,-.26,.26,124)
            fold(bus,r,.362,.171,-.42,.14,.95)
        elif i == 5:  # A heavier dry-earth landing and loose grit run-out
            weight(bus,r,.014,-.14,1.27,.39,.94)
            weight(bus,r,.114,.19,1.48,.35,.82)
            scrape(bus,r,.023,.345,-.15,1.03,1.15,.84)
            scrape(bus,r,.164,.428,.21,1.37,.91,.79)
            for _ in range(13):
                stone(bus,r,r.uniform(.153,.55),r.uniform(-.4,.4),r.uniform(.08,.27),3)
            fold(bus,r,.343,.44,.32,.38,.72)
        elif i == 6:  # Dry crinkle of gathering ripstop, held briefly, then lifted
            for sec,pan,gain in ((.002,-.5,.51),(.072,.22,.76),(.21,.54,.52),
                                 (.486,.36,.78),(.553,-.33,.67),(.64,-.51,.34)):
                fold(bus,r,sec,r.uniform(.173,.297),pan,gain,r.uniform(1.16,1.61))
            flutter(bus,r,.041,-.31,.27,2)
            flutter(bus,r,.496,.32,.36,4)
        else:
            inflate(bus,r)
        clips.append(one_shot(r,bus,target,room=.107))
    return np.vstack(clips)


TRACKS = {'Copse': (731, copse),
          'Updraft': (653, updraft),
          'Litter': (137, litter),
          'Ledge': (859, ledge),
          'Rig': (991, rig)}


def pcm(name):
    seed, synth = TRACKS[name]
    rng = np.random.default_rng(seed)
    x = synth(rng)
    if not np.isfinite(x).all() or abs(x).max() >= .90:
        raise ValueError(f'{name}: insufficient headroom')
    # One triangular dither at conversion, never a post-quantization gain.
    q = np.rint(x*32768 + rng.random(x.shape) - rng.random(x.shape))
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
