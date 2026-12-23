"""A reused printer over two short sockets, bolted into the lower paving."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Assets
from hardware import Kit
from hearth_stock import X,Y,Z,BLACK,COPPER,IRON,RUB,DARK,HONEY,SCALE,plank,rod,band,turned,stain


def build(lib):
    k=Kit()
    # The rail upstairs stands on a meter. Here a pair of flanged well
    # heads carry the same pins. Shorten the crossbar, not the paper.
    centre=np.array([106.204,1.38,-3.526]);half=.457*.76
    for s in (-1,1):
        foot=centre+s*half*Y
        turned(k,foot,Z,[(0.,.047),(.014,.047),(.017,.045),(.021,.036),
                         (.036,.033),(.049,.026),(.438,.024),(.459,.026),(.464,.026)],IRON)
        band(k,foot+Z*.044,Z,.032,.006,.014,SCALE)
        band(k,foot+Z*.456,Z,.032,.006,.018,COPPER)
        # A visible open ferule, not a cap on top of the mating shaft.
        band(k,foot+Z*.487,Z,.025,.011,.054,RUB)
        band(k,foot+Z*.509,Z,.027,.003,.008,SCALE)
        for a in range(4):
            at=foot+.036*(np.cos(a*np.pi/2)*X+np.sin(a*np.pi/2)*Y)+.015*Z
            turned(k,at,Z,[(0.,.006),(.007,.006),(.008,.005)],BLACK,6)
        rod(k,foot+.175*Z,foot-s*.204*Y+.357*Z,.009,COPPER)
    # Patched timber: dark end cuts, a long pale hand-worn arris and one
    # offset screw where the previous owner split the lower rail.
    start=len(k.parts)
    plank(k,centre+.355*Z-.032*X,(.042,2.*half+.064,.089),DARK,.005)
    stain(k,start,HONEY,lambda x,y,z:np.exp(-(((z+3.130)/.013)**2+((y-1.42)/.26)**2)))
    for s in (-1,1):
        at=centre+s*half*Y+.355*Z
        for i in (-1,1):
            screw=at-.053*X+i*.024*Z
            if s==1 and i<0:screw-=.009*Y
            turned(k,screw,-X,[(0.,.008),(.004,.008),(.006,.006)],RUB,12)
            plank(k,screw-.006*X,(.0012,.009,.0014),BLACK,.00025)
    k.write(lib,'SM_NightDesk')


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: nightdesk.py OUT')
    lib=Assets(Path(sys.argv[1]));build(lib);lib.commit()
