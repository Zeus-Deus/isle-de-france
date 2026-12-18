"""Survey launch and reef. Original synthesis without sample inputs.

python -B marine.py --out assets [--only Idle]
Interleaved stereo signed little-endian 16 bit, 48000 frames/second.
Whole-file loops: Idle (11 s), Drive (13 s), Hull (29 s), Under (43 s),
Regulator (13 s). WaterKit: eight independent 1 s cues in order: crank,
stop, ladder, left foot, right foot, latch, plunge, surface.
Time in seconds, pan positive right, delays in samples, levels in dBFS RMS.
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator

SR = 48000
TAU = np.pi*2


def frames(seconds):
    return round(seconds*SR)


def clock(n):
    return np.arange(n)/SR


def unit(x):
    return x/np.sqrt(np.mean(x*x) + 1e-20)


def drift(r, n, interval):
    """Periodic interpolation of a loose sequence of bounded controls."""
    k = max(4, round(n/(interval*SR)))
    knots = r.uniform(.61, 1.39, k).cumsum()
    knots *= n/knots[-1]
    y = r.uniform(-1, 1, k)
    spline = PchipInterpolator(np.r_[knots[-2:]-n, knots, n+knots[0]],
                               np.r_[y[-2:], y, y[0]])
    return spline(np.arange(n))


def shape(n, values):
    return PchipInterpolator(np.linspace(0, n-1, len(values)), values)(np.arange(n))


def ease(n, attack, release):
    env = np.ones(n)
    for side, dt in ((env, attack), (env[::-1], release)):
        k = min(n, max(2, frames(dt)))
        side[:k] *= np.sin(np.linspace(0, np.pi/2, k))**2
    return env


def colour(x, lo, hi, order=2):
    # Prime with the same tail: continuous state for periodic sources.
    sos = signal.butter(order, (lo,hi), 'bandpass', fs=SR, output='sos')
    k = min(len(x), frames(10/lo))
    return signal.sosfilt(sos, np.concatenate((x[-k:],x)), axis=0)[k:]


def noise(r, n, lo, hi, order=2):
    return unit(colour(r.standard_normal(n),lo,hi,order))


def field(bus, r, lo, hi, gain, width, lag=0):
    n = len(bus)
    centre = noise(r,n,lo,hi)*np.sqrt(1-width**2)
    for c in range(2):
        g = np.roll(gain, frames(lag)) if lag and c else gain
        bus[:,c] += g*(centre + width*noise(r,n,lo,hi))


def put(bus, sec, x, pan, level=1., delay=13):
    """Point emitter on a circular buffer; fold event tails, never fade a loop."""
    for channel, side in enumerate((-1,1)):
        pos = (frames(sec)+round(delay*max(0.,-side*pan))) % len(bus)
        n = min(len(bus)-pos,len(x))
        amp = level*np.sqrt(1 + pan*side)
        bus[pos:pos+n,channel] += x[:n]*amp
        if n<len(x):
            bus[:len(x)-n,channel] += x[n:]*amp


def finish(bus, level, top=15800):
    x = colour(bus, 27, top, 3)
    x = .76*np.tanh(unit(x)*(10**(level/20)/.76))
    x -= x.mean(0)
    # Choose the splice at a shallow slope in both channels, close to the downbeat.
    cut = 1+np.argmin(np.max(abs(np.diff(x[:240],axis=0)),axis=1))
    return np.roll(x,-cut,axis=0)


def strike(freq, decay, bite=.00028, bend=0.):
    t = clock(frames(6*decay))
    phase = TAU*freq*(t + bend*decay*(1-np.exp(-t/decay)))
    return np.sin(phase)*np.exp(-t/decay)*ease(len(t),bite,decay)


def fire(r, phase, running):
    """One combustion every half turn. Different runners, lash and compression."""
    n = len(phase)
    exhaust, block, valve, puff = np.zeros((4,n))
    # Cylinder sequence 1,3,4,2. The outlet is closer to one end of the block.
    runners = ((1.12,.00013),(.96,.00061),(1.04,.00089),(.86,.00037))
    times = np.interp(np.arange(0,round(phase[-1]*2))*.5,phase,clock(n))
    for j, at in enumerate(times):
        charge, delay = runners[j%4]
        at += r.normal(0,.00013 if running else .00067)
        pressure = charge*r.uniform(.82,1.14)
        if not running and r.random()<.067:
            pressure *= .64
        span = .00124 if running else .00216
        size = span*r.uniform(.76,1.21)
        t = clock(frames(.023 if running else .04))
        # Blowdown, then a smaller inverted pressure return from the midsection.
        gas = (1-np.exp(-t/(.21*size)))*np.exp(-t/size)
        back = np.roll(gas,frames(.0018+delay))
        idx = (frames(at+delay)+np.arange(len(t)))%n
        exhaust[idx] += pressure*(gas-.54*back)
        block[frames(at)%n] += pressure
        puff[idx] += pressure*np.exp(-t/(size*3.1))
        for dt in (0., .0032 if running else .011):
            valve[frames(at+dt+r.uniform(0,.0013))%n] += r.uniform(.22,1.)
    # Distinct resonance families: casing, rubber-mounted transom and exhaust.
    low = unit(colour(exhaust,42,313))
    case = unit(colour(block,210,526)) + .61*unit(colour(block,620,985))
    tick = unit(colour(valve,1120,2830)) + .43*unit(colour(valve,3610,6680))
    rasp = unit(noise(r,n,378,1700)*(.36+puff))
    air = unit(noise(r,n,106,364)*(.13+puff))
    return low, case, tick, rasp, air


def outboard(r, running):
    n = frames(13 if running else 11)
    bus = np.zeros((n,2))
    # 780 turns through a 12:5 reduction: 325 full prop rotations. Neutral
    # has 146 turns, no blade rate. Both loops close on complete cam cycles.
    turns = 780 if running else 146
    load = drift(r,n,.83) + .29*drift(r,n,.132)
    rate = 1 + (.012 if running else .029)*load
    rate += (.004 if running else .021)*drift(r,n,.041)
    phase = np.cumsum(rate)
    phase *= turns/phase[-1]
    phase -= phase[0]
    low, case, tick, rasp, air = fire(r,phase,running)
    angle = TAU*phase
    mount = np.sin(angle+.5) + .47*np.sin(2*angle+1.52)
    core = .92*low + (.36 if running else .26)*case + .39*mount
    # Soft pressure saturation; distant outlet and sharper cowling, not a stereo chorus.
    core = unit(np.tanh(.94*core))*(1+.074*load)
    put(bus,0.,core,-.057,1.,9)
    put(bus,.0007,tick,-.13,.124 if running else .154)
    put(bus,.0014,rasp,.036,.227)
    put(bus,.0031,air,-.25,.31 if running else .38)
    put(bus,.0047,colour(core,95,680),.33,.217)
    put(bus,.0073,colour(case,182,780),-.45,.119)
    field(bus,r,79,240,.173+.048*load,.52)
    field(bus,r,398,1310,.127+.047*drift(r,n,.097),.87)
    field(bus,r,1810,5600,(.063 if running else .042)*(1+.39*load),.91)
    if running:
        blade = angle*5/12*3
        pull = .91+.18*load+.15*drift(r,n,.102)
        thrash = np.sin(blade) + .35*np.sin(2*blade+.4) + .18*np.sin(3*blade+2.)
        put(bus,.0021,thrash*pull,.045,.36)
        shear = pull*(.9+.27*np.cos(blade-.4)+.19*drift(r,n,.026))
        field(bus,r,173,531,.312*shear,.65)
        field(bus,r,890,3470,.112*shear,.95)
        # Small gear-mesh sidebands follow load and shaft speed, not a fixed tone.
        mesh = np.sin(angle*15 + .7*np.sin(angle) + 1.25*drift(r,n,.012))
        put(bus,0.,mesh*pull,.07,.092)
    else:
        # Uneven coughs and spits from the relief port over a loping idle.
        for sec in r.uniform(0,11,115):
            m = frames(r.uniform(.022,.114))
            x = noise(r,m,146,534)+.34*noise(r,m,665,1440)
            x *= ease(m,.004,m/SR*.86)*(1+.54*drift(r,m,.007))
            put(bus,sec,x,r.uniform(-.42,.24),r.uniform(.067,.37))
    return finish(bus,-19.8 if running else -21.4,11600)


def bead(f, rise, loss):
    """Damped gas pocket. Near-surface pressure release bends the pitch up."""
    # Minnaert scale f ~ 3/radius in metres, stronger losses at small radii.
    d = (.043*f+.0014*f**1.5)*loss
    t = clock(max(18, frames(6/d)))
    # Smoothly saturate the rise to keep even the smallest grains band limited.
    a = d*t
    cycles = f*(t + rise*(a + 2*np.expm1(-a*.5))*2/d)
    return np.sin(TAU*cycles)*np.exp(-a)*np.minimum(1,t*f*3.1)


def foam(bus, r, sec, span, pan, count, centre, gain, deep=False):
    """A patch of aerated water. Larger pockets first, smaller ones behind."""
    radii = r.lognormal(0,.68,count)
    times = r.beta(1.3,2.4,count)
    for u, scale in zip(times,radii):
        f = min(9260., max(138., centre*(.8+.91*u)/scale))
        rise = r.uniform(.002,.029) if deep else r.uniform(.025,.146)
        x = bead(f,rise,r.uniform(.81,1.52))
        amp = r.uniform(.19,1.)*gain*(1.-.49*u)
        side = np.clip(pan+r.normal(0,.135+u*.16),-.97,.97)
        put(bus,sec+span*u,x,side,amp,5 if deep else 21)


def sheet(bus, r, sec, length, pan, gain, bright):
    """A collapsing crest, low hollow sound arriving before the spindrift."""
    n = frames(length)
    t = clock(n)
    hit = noise(r,n,67,179) + .64*noise(r,n,161,475)
    hit *= np.exp(-6.7*t/length)*ease(n,.008,.043)
    put(bus,sec,hit,pan*.59,1.32*gain)
    run = .85 + .49*drift(r,n,.053) + .28*drift(r,n,.008)
    skiff = noise(r,n,374,1320) + .55*noise(r,n,1560,3950)
    skiff += .33*bright*noise(r,n,3870,10900)
    skiff *= run*ease(n,length*.143,length*.84)
    put(bus,sec+.012,skiff,pan,gain,19)
    foam(bus,r,sec+.008,length*.87,pan,round(162*length),840*bright,gain*.81)
    foam(bus,r,sec+length*.18,length*.73,pan,round(270*length),3180,gain*.74)


def hull(r):
    n = frames(29)
    bus = np.zeros((n,2))
    # Broader troughs modulate the chine wash on different time scales. The
    # far side meets the same wave a little later and has a different froth.
    swell = 1 + .48*drift(r,n,1.44) + .19*drift(r,n,.38)
    slip = swell*(.8+.35*drift(r,n,.178)+.19*drift(r,n,.024))
    field(bus,r,57,169,.39*swell,.58,.104)
    field(bus,r,149,428,.52*slip,.82,.127)
    field(bus,r,381,1280,.43*slip,.91,.085)
    field(bus,r,1100,3420,.31*slip,.95,.18)
    field(bus,r,2940,8930,.18*slip**1.4,.98,.276)
    for side in (-1,1):
        sec = r.uniform(0,.66)
        while sec<29:
            pan = side*r.uniform(.34,.83)
            charge = swell[frames(sec)%n]*r.uniform(.57,1.25)
            gap = r.uniform(.43,1.94)
            sheet(bus,r,sec,r.uniform(.28,.92),pan,.75*charge,r.uniform(.71,1.29))
            # The stern loads after the bow; short flat slap, then run-off.
            if r.random()<.54:
                slap = sec+r.uniform(.27,.64)
                slap_pan = pan*r.uniform(-.24,.96)
                m = frames(.205)
                x = noise(r,m,79,197)+.52*noise(r,m,232,671)+.32*noise(r,m,705,3240)
                x *= ease(m,.002,.07)*np.exp(-clock(m)/.046)
                put(bus,slap,x,slap_pan,1.16*charge)
                put(bus,slap+.007,strike(113,.026,.002,.23),slap_pan,charge)
                foam(bus,r,slap+.018,.367,slap_pan,50,646,charge*.79)
            sec += gap
    # Tiny wakes stitch the gaps without turning the whole field into white noise.
    for sec in r.uniform(0,29,312):
        pan = r.uniform(-.89,.89)
        foam(bus,r,sec,r.uniform(.068,.38),pan,r.integers(10,36),
             r.uniform(1260,4760),r.uniform(.18,.68))
    return finish(bus,-22.3)


def reef_snap(bus, r, sec, pan, gain):
    # Pressure collapse, preceding disturbance and a short scattered tail. No
    # isolated full-scale impulses; vary width and sign with each tiny cavity.
    f = r.uniform(2450,6150)
    n = frames(.008)
    t = clock(n)
    s = (t-.0007)*f*4
    x = s*np.exp(-s*s*.5)*3
    x += .23*r.standard_normal(n)*np.exp(-abs(t-.00079)*r.uniform(930,3900))
    x -= .22*np.roll(x,r.integers(7,29))
    put(bus,sec,x,pan,gain*r.choice((-1,1)),5)
    put(bus,sec+r.uniform(.0018,.009),x,-pan*.56,gain*.18,5)


def rubble(bus, r, sec, pan, length, gain):
    # Coarse stick-slip: neighbouring holes resonate briefly as coral rubble
    # grinds, stops, then settles under another smaller shove.
    m = frames(length)
    load = shape(m,[0,.52,1,.49,.87,.23,.17,0])
    drive = np.zeros(m)
    pos = 0
    while pos<m:
        drive[pos] = load[pos]*r.uniform(.21,1.)
        pos += frames(r.uniform(.002,.017)/(load[pos]+.32))
    x = np.zeros(m)
    for freq,q,amp in ((267,3.,.84),(543,6.,1.),(967,4.,.62),(1795,2.,.28)):
        f = freq*r.uniform(.66,1.3)
        x += amp*unit(signal.lfilter(*signal.iirpeak(f,q,fs=SR),drive))
    x += load*(noise(r,m,121,430)+.7*noise(r,m,645,1630))
    put(bus,sec,x*ease(m,.012,.057),pan,gain,5)


def under(r):
    n = frames(43)
    bus = np.zeros((n,2))
    # Diffuse reef, movement of water in the rock, and long swells overhead.
    force = .93 + .48*drift(r,n,3.8) + .16*drift(r,n,.78)
    field(bus,r,37,96,.69*force,.57,.047)
    field(bus,r,84,219,.54*(.27+.79*force),.73,.14)
    field(bus,r,189,486,.36*(.65+.37*force+.22*drift(r,n,.327)),.83,.086)
    field(bus,r,415,1170,.179*(.87+.28*drift(r,n,1.6)),.94,.39)
    field(bus,r,857,2340,.073*force,.97,.312)
    field(bus,r,1800,7410,.039*(1+.37*drift(r,n,1.18)),.98,.17)
    # Swirls confined to one side of the listener.
    for sec in r.uniform(0,43,26):
        m = frames(r.uniform(.51,2.45))
        f = r.uniform(85,326)
        x = noise(r,m,f*.74,f*1.35,3)+.29*noise(r,m,f*1.67,f*2.7)
        x *= ease(m,m/SR*.33,m/SR*.68)*(1+.36*drift(r,m,.11))
        put(bus,sec,x,r.uniform(-.92,.92),r.uniform(.13,.46),5)
    # Diffuse little crackles and nearer, directional bunches with a few loud snaps.
    for sec in r.uniform(0,43,4620):
        reef_snap(bus,r,sec,r.uniform(-.96,.96),r.uniform(.063,.39))
    for sec in r.uniform(0,43,101):
        pan = r.uniform(-.82,.82)
        charge = r.uniform(.6,2.4)
        for dt in r.exponential(.137,r.integers(2,10)):
            reef_snap(bus,r,sec+dt,pan+r.uniform(-.13,.13),charge*r.uniform(.24,1.))
    for sec,pan,gain in ((1.85,.54,.24),(5.16,-.76,.18),(9.93,.26,.31),
                         (15.46,-.57,.28),(17.12,-.46,.17),(23.73,.71,.18),
                         (28.2,.39,.33),(33.79,-.56,.21),(39.1,.64,.27)):
        duration = r.uniform(.18,.64)
        rubble(bus,r,sec,pan,duration,gain)
        rubble(bus,r,sec+duration+r.uniform(.05,.4),pan*.83,duration*.38,gain*.56)
    return finish(bus,-23.6,11200)


def draw(bus, r, sec, duration, profile, effort):
    n = frames(duration)
    pressure = shape(n,profile)*ease(n,.036,.076)
    air = pressure*(1+.119*drift(r,n,.053)+.063*drift(r,n,.008))
    # The mouthpiece is a moving acoustic load on a jet of compressed gas.
    # The low, enclosed component is largely common to both ears.
    rate = .69+.44*pressure+.09*drift(r,n,.31)+.046*drift(r,n,.042)
    travel = np.cumsum(rate)
    m = int(travel[-1])+2
    duct = .56*noise(r,m,427,819,3)+.53*noise(r,m,1160,1740,4)
    duct += .37*noise(r,m,2120,2920)
    x = np.interp(travel,np.arange(m),duct)
    x += .27*noise(r,n,143,362)*(.61+.49*drift(r,n,.142))
    put(bus,sec,x*air,.026,effort,4)
    jet = .53*noise(r,n,3220,6790) + .38*noise(r,n,6060,9900,3)
    jet += .14*noise(r,n,11200,13400,5)
    put(bus,sec+.012,jet*air**1.48,.069,.82*effort,6)
    for side in (-1,1):
        x = noise(r,n,1660,5460)+.64*noise(r,n,5860,11800)
        put(bus,sec+.016+side*.0021,x*air,side*.88,.149*effort,6)
    # The diaphragm cracks open; a softer, double seat on release.
    for dt,gain in ((.015,.71),(duration-.109,.48),(duration-.067,.25)):
        m = frames(.096)
        t = clock(m)
        flutter = noise(r,m,375,841)+.38*noise(r,m,1290,5400)
        flutter *= np.exp(-t/.021)*ease(m,.001,.019)
        put(bus,sec+dt,flutter,.042,gain,5)
        put(bus,sec+dt,strike(247,.014,.001,.47),-.03,gain,5)


def vent(bus, r, sec, duration, profile, effort):
    n = frames(duration)
    breath = shape(n,profile)*ease(n,.053,.29)
    # Breath pushes the exhaust mushroom off its seat in irregular bursts.
    # Broad gas motion in the mouth, then clouds peel away past either ear.
    flutter = .88+.39*drift(r,n,.079)+.21*drift(r,n,.016)
    chest = noise(r,n,96,238)+.69*noise(r,n,314,689)+.23*noise(r,n,920,1700)
    put(bus,sec,chest*breath*flutter,.018,.49*effort,5)
    spill = np.zeros_like(bus)
    dt = .006
    while dt<duration:
        p = breath[min(n-1,frames(dt))]
        pan = r.choice((-1,1))*r.uniform(.17,.57)
        a = sec+dt
        strength = p*r.uniform(.58,1.22)
        foam(spill,r,a,.138,pan,r.integers(6,15),r.uniform(267,572),strength,True)
        foam(spill,r,a+.038,.255,pan,r.integers(8,19),1320,strength*.76,True)
        foam(spill,r,a+.161,.497,pan*1.41,12,1990,strength*.31,True)
        # A low wet valve flap under the higher, much shorter detachment grains.
        put(spill,a,strike(r.uniform(89,166),.017,.002,.36),pan*.69,strength*.72,5)
        dt += r.uniform(.027,.084)/(.36+p)
    bus += colour(spill,77,5570,3)*effort*1.12


def regulator(r):
    n = frames(13)
    bus = np.zeros((n,2))
    # Residual air and transmitted hose movement continue through reversals.
    field(bus,r,71,376,.027*(1+.49*drift(r,n,.28)),.67,.023)
    field(bus,r,327,1400,.013,.89)
    draw(bus,r,.155,2.117,[.06,.83,.94,.88,1.,.88,.81,.62,.48,.41,.13,0.],.843)
    vent(bus,r,2.565,3.54,[0.,.77,1.,.84,.93,.58,.78,.74,.39,.45,.21,0.],1.03)
    draw(bus,r,6.37,2.32,[0.,.68,.78,.93,.86,.92,.89,.76,.53,.61,.41,.16,0.],.819)
    vent(bus,r,8.972,3.92,[0.,.59,.94,1.,.79,.72,.86,.63,.74,.52,.33,.41,.25,0.],.97)
    return finish(bus,-22.2)


def contact(bus, r, sec, pan, strength, modes, hardness):
    # Inharmonic mode groups: each is (Hz, decay constant, relative pressure).
    for f,decay,gain in modes:
        x = strike(f*r.uniform(.989,1.012), decay*r.uniform(.83,1.12),
                   .00023/hardness, .017)
        put(bus,sec+r.uniform(0,.00036),x,pan,strength*gain,9)
    n = frames(.064)
    x = noise(r,n,280*hardness,1560*hardness)
    x += .46*noise(r,n,1620*hardness,4290*hardness)
    x *= np.exp(-clock(n)*109*hardness)*ease(n,.0003,.007)
    put(bus,sec,x,pan,strength*.72,9)


def scuff(bus, r, sec, duration, pan, gain, speed):
    n = frames(duration)
    drag = .79+.51*drift(r,n,.016)+.22*drift(r,n,.002)
    grit = r.standard_normal(n)*(r.random(n)<.077*drag)
    x = .76*unit(colour(grit,680*speed,3100*speed))+.71*noise(r,n,315,1260)
    x += .37*noise(r,n,1370*speed,4930*speed)
    x *= drag*ease(n,duration*.37,duration*.66)
    put(bus,sec,x,pan,gain,11)


DECK = ((97,.043,.72),(164,.036,1.),(284,.021,.78),(502,.014,.43),(755,.009,.29))
LEVER = ((494,.014,.86),(897,.011,.64),(1720,.015,.71),(2654,.007,.62),(4805,.004,.37))


def turn_key(bus, r, start):
    # Key and relay, then unsteady compression strokes; a short overspeed on
    # catching. On key-off the compression fights the last turn and rocks back.
    contact(bus,r,.014,.17,.67,LEVER,1.22)
    contact(bus,r,.041,.09,.46,LEVER,1.15)
    n = SR
    t = clock(n)
    if start:
        rpm = [0,122,230,254,232,286,289,276,325,385,549,1004,1150,993,847,806,796]
        env = [0,.28,.35,.32,.37,.31,.36,.48,1.,.89,.81,.74,.54,.11,0]
        contact(bus,r,.061,-.14,.91,DECK,.78)
    else:
        rpm = [796,788,735,608,565,421,282,172,78,11,0,0,0,0,0,0,0]
        env = [0,1.,.83,.77,.57,.28,.31,.08,0,0,0,0,0,0,0]
        contact(bus,r,.468,-.08,.96,DECK,.63)
        contact(bus,r,.542,-.13,.53,DECK,.77)
        foam(bus,r,.448,.401,-.21,56,497,.42)
    rate = shape(n,rpm)/60
    rate *= 1+.123*np.sin(TAU*2*np.cumsum(rate)/SR)*np.clip(1-rate/15,0,1)
    angle = np.cumsum(rate)*TAU/SR
    if start:
        # Starter pinion whirr and tooth chatter break away at ignition.
        motor = np.sin(angle*81+.37*np.sin(6*angle))+.44*np.sin(angle*162)
        motor += .61*noise(r,n,310,1160)+.41*noise(r,n,1100,3900)
        motor *= (.74+.31*np.sin(angle*2+1.9))*(1+.19*drift(r,n,.034))
        motor *= np.interp(t,[0,.059,.112,.44,.51,.57,1.],[0,0,.69,.78,.51,0,0])
        put(bus,0,motor,-.089,.53,8)
    pressure = shape(n,env)*ease(n,.028,.143)
    beats = np.arange(.49,angle[-1]/TAU,.5)
    for sec in np.interp(beats,angle/TAU,t):
        amp = pressure[frames(sec)]*r.uniform(.82,1.11)
        put(bus,sec,strike(79,.022,.001,.63),-.063,amp*1.7)
        put(bus,sec+.002,strike(172,.016,.001,.42),-.12,amp*.84)
        contact(bus,r,sec+.003,-.104,amp*.59,DECK,.94)
        contact(bus,r,sec+.009,.05,amp*.21,LEVER,.93)
    put(bus,0.,noise(r,n,103,377)*pressure,.13,.43,11)
    put(bus,0.,noise(r,n,411,1720)*pressure,-.23,.26,17)


def ladder(bus, r):
    rail = ((312,.057,.69),(618,.113,.72),(995,.061,.37),(1376,.155,.86),
            (2239,.084,.44),(3768,.045,.36),(5642,.021,.29))
    scuff(bus,r,.003,.138,-.19,.33,.78)
    contact(bus,r,.047,-.21,1.,rail,1.48)
    contact(bus,r,.051,-.13,.71,DECK,.74)
    contact(bus,r,.071,-.26,.42,rail,1.27)
    contact(bus,r,.191,-.09,.73,rail,1.13)
    contact(bus,r,.229,-.17,.23,rail,1.29)
    scuff(bus,r,.205,.157,.04,.14,.82)
    foam(bus,r,.281,.456,-.37,26,1951,.19)


def foot(bus, r, right):
    pan,heel,toe,weight = (.195,.019,.153,1.07) if right else (-.182,.032,.122,.94)
    scuff(bus,r,.004,.098,pan,.17,.83)
    for sec,force,hard in ((heel,weight,.52),(toe,1.41-weight*.74,.76)):
        contact(bus,r,sec,pan,force,DECK,hard)
        n = frames(.194)
        x = noise(r,n,79,240)+.53*noise(r,n,253,513)
        x *= ease(n,.007,.041)*np.exp(-clock(n)/.044)
        put(bus,sec,x,pan,.73*force,8)
        put(bus,sec+.014,strike(127,.048,.004,.09),-pan,.43*force)
    scuff(bus,r,toe-.021,.129 if right else .17,pan,.23,1.06)
    scuff(bus,r,toe+.134,.076,pan,.082,.64)


def latch(bus, r):
    catch = ((785,.009,.61),(1572,.011,.93),(3464,.018,.54),
             (4107,.012,.67),(6834,.004,.46),(8765,.003,.23))
    scuff(bus,r,.006,.132,.093,.21,.97)
    contact(bus,r,.048,.13,.57,LEVER,1.45)
    for i,sec in enumerate((.091,.134,.159,.178)):
        contact(bus,r,sec,.15,.13+.04*i,catch,1.89)
    contact(bus,r,.197,.09,1.,catch,1.82)
    contact(bus,r,.208,.15,.67,LEVER,1.33)
    contact(bus,r,.244,.045,.34,catch,1.71)
    scuff(bus,r,.228,.178,.08,.14,1.44)


def crossing(bus, r, up):
    # The meniscus moves past the ears. One side clears first. Plunge has a
    # hard leading edge and deep cavity; emergence ends in rivulets and drips.
    water = np.zeros_like(bus)
    n = SR
    if up:
        env = shape(n,[0,.51,.78,1.,.74,.22,.07,0.,0.,0.,0.])
        foam(water,r,.018,.429,0,198,390,.61,True)
        for side,sec in ((-.58,.289),(.62,.343)):
            sheet(bus,r,sec,.461,side,.74,1.38)
            scud = noise(r,frames(.46),1120,5480)*ease(frames(.46),.065,.39)
            put(bus,sec+.016,scud,side,.36,20)
            foam(bus,r,sec+.131,.478,side,132,2050,.87)
            for dt in r.uniform(.28,.6,13):
                put(bus,sec+dt,bead(r.uniform(630,3680),.15,1.),side,r.uniform(.22,.62))
    else:
        env = shape(n,[0,.34,.81,1.,.83,.61,.49,.37,.23,.09,0])
        sheet(bus,r,.009,.232,-.56,1.22,1.27)
        sheet(bus,r,.052,.224,.59,1.17,1.43)
        put(water,.094,strike(68,.061,.004,.7),.02,2.1,4)
        for i,sec in enumerate((.097,.157,.221,.378,.451,.588)):
            foam(water,r,sec,.353,r.uniform(-.55,.55),146,312+i*91,1.23-i*.15,True)
    field(water[:n],r,48,143,env*.88,.63,.039)
    field(water[:n],r,136,446,env*.73,.82,.031)
    field(water[:n],r,352,963,env*.41,.92,.026)
    bus += colour(water,38,1160,3)


def waterkit(r):
    clips = []
    for i,level in enumerate((-20.7,-22.5,-23.9,-23.4,-23.6,-25.1,-19.7,-20.4)):
        # Allow all point contacts to die outside the one-second crop.
        bus = np.zeros((2*SR,2))
        if i<2:
            turn_key(bus,r,i==0)
        elif i==2:
            ladder(bus,r)
        elif i<5:
            foot(bus,r,i==4)
        elif i==5:
            latch(bus,r)
        else:
            crossing(bus,r,i==7)
        x = colour(bus,37,15600,3)[:SR]
        guard = ease(SR,.007,.086)
        guard[:128] = guard[-128:] = 0
        x = .708*np.tanh(unit(x)*(10**(level/20)/.708))
        x = signal.sosfilt(signal.butter(2,31,'high',fs=SR,output='sos'),x,axis=0)
        clips.append((x-np.average(x,weights=guard,axis=0))*guard[:,None])
    return np.vstack(clips)


TRACKS = {'Idle': (293, lambda r: outboard(r,False)),
          'Drive': (673, lambda r: outboard(r,True)),
          'Hull': (151, hull), 'Under': (811, under),
          'Regulator': (317, regulator), 'WaterKit': (967, waterkit)}


def pcm(name):
    seed, synth = TRACKS[name]
    rng = np.random.default_rng(seed)
    x = synth(rng)
    if not np.isfinite(x).all() or abs(x).max() >= .90:
        raise ValueError(f'{name}: insufficient headroom')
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
