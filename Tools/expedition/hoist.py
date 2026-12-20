"""Night freight: one rim, two runs and the checking post.

The sling stays on the carrier's runners until its two pins are completely
under the upper hood. The moving parts use BrakeRig origins, not map space.
The static frame and open transfer at the lower end use court metres.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets
from hardware import Kit
import sling
from sling import WAX,LINE,WOOD,COPPER,BRASS,PATINA,INK,SLIP,UP


IRON=('37332c',.55,.63,.36)
BRIGHT=('d9b677',.27,.77,.13)
DYE=('793f32',.61,0.,.61)
LEATHER=('552a19',.68,.04,.57)
X=106.165
BED,RINGS=5.98,6.62
WHEEL=(105.959,6.30,2.50)
FOOT=-2.514


def box(k,o,span,r,col):
    k.box(o,span,r,col,N=2)


def carrier(k):
    # The captive shoe is cantilevered off an iron tongue behind the
    # sling. Leave the far edge open for the fork on the laundry side.
    box(k,(-.206,0.,-.021),(.042,.174,.146),.007,PATINA)
    box(k,(-.206,0.,-.011),(.045,.054,.096),.006,WOOD)
    k.shaft((-.206,0.,.021),(-.206,0.,.069),.018,BRASS,n=20)
    for side in (-1,1):
        y=.071*side
        box(k,(-.098,y,-.056),(.232,.035,.038),.004,IRON)
        k.shaft((-.199,y,-.119),(.077,y,-.049),.011,COPPER,n=12)
        box(k,(-.206,y,-.083),(.034,.026,.097),.005,IRON)
        k.shaft((-.228,y,-.094),(-.181,y,-.094),.012,BRASS,n=12)


def tray(k):
    carrier(k)
    box(k,(.01,0.,-.034),(.268,.225,.04),.006,WOOD)
    for s in (-1,1):
        box(k,(.014,s*.071,-.007),(.266,.039,.014),.003,BRIGHT)
        for x in (-.086,.092):
            k.shaft((x,s*.11,-.035),(x,s*.116,-.035),.009,COPPER,n=14)
    box(k,(.143,0.,-.034),(.012,.205,.033),.004,PATINA)


def rings(k):
    carrier(k)
    # Stacked, separately cast weights. A split key passes through the top
    # of the central stud. The lighter replacement has two drill marks.
    k.shaft((0,0,-.093),(0,0,.147),.028,IRON,n=24)
    for j in range(5):
        z=-.073+j*.039
        k.lathe((0,0,z),UP,[(0.,.003),(0.,.114),(.003,.121),(.012,.124),(.033,.122),
                            (.037,.118),(.038,.085),(.038,.003)],BRASS if j==3 else IRON,48)
        for i in range(3):
            h=-.062+.051*i+.006*j
            k.shaft((-.111,h,z+.018),(-.125,h,z+.018),.005,PATINA if j!=3 else INK,n=8)
    k.shaft((0,-.069,.132),(0,.047,.132),.009,COPPER,n=12)
    box(k,(0,-.065,.132),(.028,.026,.026),.006,BRIGHT)


def fork(k):
    # Twin fingers approach from below the two side lugs. Nothing passes
    # through the moving bed or has to reach through a clay disc.
    box(k,(-.046,0.,-.159),(.061,.386,.034),.006,IRON)
    for s in (-1,1):
        y=.161*s
        box(k,(-.048,y,-.068),(.021,.022,.184),.003,BRASS)
        box(k,(-.04,y,.011),(.011,.026,.022),.003,LEATHER)
        box(k,(-.046,s*.19,-.148),(.077,.023,.066),.004,PATINA)
        k.shaft((-.046,s*.184,-.146),(-.046,s*.206,-.146),.012,BRIGHT,n=12)


def wheel(k):
    # A running rope bears on the groove, never on a spoke. Outboard is
    # a second, smaller drum whose spring brake can be seen from below.
    ax=(1.,0.,0.)
    k.lathe((0,0,0),ax,[(-.028,.268),(-.024,.324),(-.018,.329),(-.013,.324),
                       (-.010,.315),(-.007,.3112),(0.,.3106),(.007,.3112),(.010,.315),(.013,.324),(.018,.329),
                       (.024,.324),(.028,.268),(.019,.264),(-.023,.264),(-.028,.268)],PATINA,100)
    k.shaft((-.055,0,0),(.052,0,0),.067,IRON,n=40)
    for j in range(8):
        a=j*np.pi*.25;v=np.array([0.,np.cos(a),np.sin(a)])
        k.shaft(v*.037,v*.282,.02,WOOD,.013,n=14)
        k.shaft(v*.24,v*.264,.018,COPPER,n=12)
        k.shaft(v*.291+[-.029,0.,0.],v*.291+[.029,0.,0.],.009,BRASS,n=10)
    k.lathe((0,0,0),ax,[(-.101,.00001),(-.101,.124),(-.098,.131),(-.094,.135),
                         (-.058,.135),(-.052,.128),(-.052,.00001)],COPPER,88)
    for j in range(12):
        a=j*np.pi/6.;p=np.array([-.10,.098*np.cos(a),.098*np.sin(a)])
        k.shaft(p,p+[-.007,0,0],.006,SLIP if j==1 else BRASS,n=9)
    k.shaft((-.114,0,0),(-.096,0,0),.039,BRIGHT,n=24,grip=.03)


def shoe(k):
    box(k,(-.076,0.,.150),(.032,.113,.030),.003,LEATHER)
    box(k,(-.076,0.,.178),(.042,.149,.032),.004,INK)
    for s in (-1,1):
        k.shaft((-.076,.042*s,.18),(-.076,.042*s,.323),.008,BRASS,n=12)
        k.shaft((-.101,.042*s,.178),(-.051,.042*s,.178),.006,COPPER,n=10)


def line(k):
    # A unit length. The two parallel parts share this section, not UVs
    # from a rigid crosspiece which would stretch visibly with the load.
    k.lathe((0,0,0),UP,[(0,.0001),(0,.0084),(.008,.009),(.992,.009),(1.,.0084),(1.,.0001)],LINE,20,.059)


def hatch(k):
    # A heavy blind of thin elm, dark at the bottom where the heat bleeds
    # out. The ribbon of tin on one board runs through the two iron combs.
    box(k,(0.,0.,.179),(.019,.54,.354),.0025,WOOD)
    for i in range(7):
        z=.028+.049*i
        box(k,(-.011,0.,z),(.006,.509,.047),.002,[INK,PATINA,WOOD,DYE,WOOD,WAX,WOOD][i])
        if i in (0,3,6):
            for s in (-1,1):
                k.shaft((-.019,s*.194,z),(-.012,s*.194,z),.0054,BRASS,n=12)
    for s in (-1,1):
        box(k,(-.015,s*.194,.175),(.005,.024,.337),.002,COPPER)
    box(k,(-.013,0.,.008),(.014,.518,.012),.002,BRIGHT)


def frame(k):
    x,y,z=WHEEL
    # Buckled hardwood guide frame: the two adjacent bays share one post.
    for i,a in enumerate((5.72,6.30,6.868)):
        post=x+.124 if i==1 else x
        box(k,(post,a,-.234),(.094,.067,6.592),.008,WOOD)
        for j,h in enumerate((-3.394,-2.712,-1.247,-.767,.761,1.665,2.973)):
            box(k,(post,a,h),(.107,.081,.075 if j!=4 else .132),.005,PATINA if j%3 else COPPER)
            k.shaft((post-.066,a,h),(post-.041,a,h),.012,BRASS,n=10)
    for h in (-3.265,1.747,2.998):
        box(k,(x+.063,y,h),(.067,1.26,.092),.008,WOOD)
    # Fixed tackle and the head arc. The line's centre travels at .32 m.
    def bend(u,v):
        # Exact horizontal sections at either tangent, even when the
        # renderer has taken the entire slack out of one vertical run.
        r=.32+.0088*np.cos(2*np.pi*v)
        return x+.0088*np.sin(2*np.pi*v),y-r*np.cos(np.pi*u),z+r*np.sin(np.pi*u)
    k.sheet(bend,(81,17),LINE,orient=-1)
    k.shaft((x+.024,y,z),(x+.15,y,z),.039,COPPER,n=28)
    box(k,(x+.118,y,z),(.063,.118,.121),.01,IRON)
    box(k,(x-.076,y,z+.312),(.064,.221,.044),.006,PATINA)
    for s in (-1,1):
        k.shaft((x-.076,y+s*.085,z+.315),(x+.109,y+s*.085,2.999),.016,IRON,n=15)
    # Lower fork runs on a pair of tracks. The bright parts start on the
    # fixed side of the travelling tray, not over the sling's drop.
    for s in (-1,1):
        box(k,(106.858,BED+s*.071,FOOT-.008),(1.074,.039,.016),.002,BRIGHT)
        box(k,(106.858,BED+s*.071,FOOT-.054),(1.072,.061,.079),.006,WOOD)
        box(k,(106.647,BED+s*.219,FOOT-.159),(1.17,.022,.042),.005,COPPER)
        for xx in (106.412,106.889,107.32):
            box(k,(xx,BED+s*.26,-3.003),(.057,.048,1.077),.006,PATINA)
            box(k,(xx,BED+s*.252,-3.471),(.111,.11,.092),.007,BRASS)
        # Carry the twin runners from beyond the dogs' furthest stroke.
        # A knee on either intermediate leg would foul the crossbar.
        k.box((107.342,BED+s*.164,-2.706),(.05,.053,.346),.005,IRON,turn=(s*29.,0.,0.),N=2)
        box(k,(107.34,BED+s*.087,FOOT-.088),(.091,.126,.069),.006,PATINA)
        box(k,(107.34,BED+s*.171,FOOT-.126),(.091,.193,.055),.006,WOOD)
    # Covered continuation. The moving pile disappears beyond the sight
    # baffle; its tails remain under cover until the dogs have returned.
    for s in (-1,1):
        box(k,(107.117,BED+s*.252,-2.357),(.71,.026,.341),.005,WOOD)
        # Tongues on the back of the jamb keep oblique sightlines out.
        box(k,(106.763,BED+s*.251,-2.352),(.058,.034,.351),.002,IRON)
        box(k,(106.720,BED+s*.293,-2.247),(.119,.041,.641),.005,WOOD)
        for x0 in (106.69,106.749):
            box(k,(x0,BED+s*.268,-2.236),(.022,.048,.566),.003,BRASS)
        for h in (-2.473,-2.219,-1.993):
            k.shaft((106.648,BED+s*.293,h),(106.689,BED+s*.293,h),.009,PATINA,n=12)
    box(k,(106.744,BED,-2.164),(.019,.523,.104),.003,IRON)
    box(k,(106.721,BED,-1.921),(.124,.628,.039),.006,PATINA)
    box(k,(107.12,BED,-2.194),(.718,.532,.046),.004,DYE)
    box(k,(107.451,BED,-2.413),(.042,.538,.452),.005,INK)
    for j in range(8):
        box(k,(106.854+.069*j,BED,-2.166),(.023,.538,.016),.004,BRASS if j==1 else WAX)


def build(lib):
    for part in (tray,rings,fork,wheel,shoe,line,frame,hatch):
        k=Kit();part(k);k.write(lib,'SM_Freight'+part.__name__.capitalize())


if __name__=='__main__':
    lib=Assets(Path(sys.argv[1]));sling.build(lib);build(lib);lib.commit()
