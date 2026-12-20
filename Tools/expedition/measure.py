"""The measuring street, in the surveyed frame of the tide court.

The high port looks across the mouths, the wet one across the carrier lane.
Between the two sits the intake. A narrow, already-polished channel on the
lower ledge leads back to the second receiver from underneath the fourth.
"""
from math import pi,cos,sin
import numpy as np
from cistern import Yard,stone,courses,pavement,tint,spindle,tube,spall
from cistern import ROCK,STONE,CUT,CLAY,SLIP,OXIDE,BRASS
import measure_flow, undercroft


# Shared vertical datum; all dimensions in metres. A register is read in
# order along +Y. The maker of the pale replacement also cut the bypass.
MOUTHS=(-6.197,-5.854,-5.511,-5.168)
BASIN=(105.978,-4.718)
LOAM=(.166,.076,.031,.3)
MILK=(.491,.425,.319,.7)
GLAZE=(.056,.168,.146,.7)


def arch(g,y,Y,r,R,angle,end,tone,bond):
    # Four bevelled arrises around a curved voussoir. Sweep towards the
    # north end of the hall. X,Z run clockwise as seen from +Y.
    sections=[];shades=[]
    for pos,inset,value in ((y,.015,.78),(y+.016,.001,1.04),(Y-.021,.0,.93),(Y,.017,.74)):
        t=np.linspace(angle+inset/r,end-inset/r,bond+1)
        arc=np.r_[t,t[::-1]]
        radius=np.r_[np.full_like(t,r+inset),np.full_like(t,R-inset)]
        x=105.655+radius*np.cos(arc)
        z=3.595+radius*np.sin(arc)
        sections.append(np.column_stack((x,np.full_like(x,pos),z)))
        shades.append(value*g.r.uniform(.78,1.12,len(x)))
    g.skin(sections,tint(tone,g.r.uniform(.8,1.12)),shades,soft=.19)


def vault(g):
    # Solid cap and shell. A hairline gap between dressed voussoirs may
    # reveal wet rock, never sky. The side frames grow out of the heel.
    stone(g,102.91,108.45,-11.68,11.56,6.12,6.603,tint(ROCK,.63),.021,detail=0)
    # Leave the last bay open all the way through the bed behind the facing.
    back=tint(ROCK,.67)
    stone(g,108.148,108.448,-11.65,7.99,-.54,6.31,back,.016,detail=0)
    stone(g,108.148,108.448,10.05,11.54,-.54,6.31,back,.016,detail=0)
    stone(g,108.148,108.448,7.95,10.09,2.77,6.31,back,.016,detail=0)
    for y,Y in ((-11.68,-7.76),(3.25,11.56)):
        stone(g,102.93,103.144,y,Y,.071,6.34,tint(ROCK,.76),.023,detail=0)
    stone(g,102.929,103.119,-8.07,3.54,2.77,6.44,ROCK,.024,detail=0)
    for y,Y in ((-11.699,-11.286),(11.148,11.542)):
        stone(g,102.894,108.411,y,Y,-.431,6.53,tint(ROCK,.62),.031,detail=0)
    # A shoulder strip sits just above the long pocket of the side draw.
    for x,X in ((103.017,103.341),(107.949,108.356)):
        courses(g,[x,X,-11.515,11.283],[2.99,3.492,3.69],1.92,axis=1,mat=tint(CUT,.72),r=.037)
    for x,X,y,Y in [(103.008,103.224,-11.47,-7.71),(103.019,103.208,3.29,11.25),
                    (107.863,108.331,-11.55,7.94),(107.863,108.331,10.10,11.39)]:
        courses(g,[x,X,y,Y],[.216,.952,1.53,2.01,2.984],2.116,mat=ROCK,r=.047,detail=2)
    for y in (7.94,10.10):
        for i,(z,Z) in enumerate(zip((.291,.78,1.48,1.87),(.78,1.48,1.87,2.63))):
            stone(g,107.812,108.486,y-.143,y+.143,z,Z,CUT if i!=2 else GLAZE,.024,detail=3)
    stone(g,107.782,108.509,7.624,10.408,2.623,2.992,STONE,.025,detail=3)
    for y,Y in ((-11.54,-11.181),(11.039,11.48)):
        courses(g,[103.09,108.25,y,Y],[.16,1.06,2.71,3.41,4.55,6.22],1.41,axis=0,mat=STONE)
    # Offset ribs: room for the tall return, then the narrow relief slot,
    # the sorting bays, and finally the full width of a two-person litter.
    springs=(-11.185,-7.502,-3.591,.874,4.017,7.127,11.03)
    for j,y in enumerate(springs):
        for side in (-1,1):
            x=105.655+side*2.351
            for a,b,w in ((.22,.719,.161),(.712,2.955,.116),(2.93,3.155,.188),(3.12,3.67,.306)):
                stone(g,x-w,x+w,y-.196-w*.38,y+.196+w*.38,a,b,tint(CUT,.77+.15*j/6),.037,detail=3)
            if j not in (0,6):
                band=CLAY if j in (1,5) else GLAZE
                stone(g,x-.142,x+.142,y-.274,y+.274,1.155,1.241,band,.014,detail=2)
        for k in range(13):
            tone=SLIP if k==6 and j%2 else CUT if k in (3,6,9) else STONE
            arch(g,y-.213,y+.207,2.164+.017*sin(1.7*k+j)-.041*(k==6),2.553,
                 pi*k/13+.001,pi*(k+1)/13-.001,tone,4)
    for j,(a,b) in enumerate(zip(springs,springs[1:])):
        for k in range(21):
            # Four large shells per bay would be fantastically heavy. Leave
            # a real bond running across each strip of narrow curved slabs.
            ends=np.r_[a+.14,np.linspace(a,b,5)[1:4]+.20*sin(k*2.19),b-.14]
            for i,(l,h) in enumerate(zip(ends,ends[1:])):
                tone=CLAY if (i+j*3+k*7)%29==4 else ROCK if k<2 or k>=19 else tint(STONE,.86)
                arch(g,l+.001,h-.001,2.348+g.r.uniform(-.021,.021),2.663,
                     pi*k/21+.0006,pi*(k+1)/21-.0006,tone,2)


def street(lib):
    g=Yard(1483)
    # Join to the gallery under the old edge. Seal joints below the sole,
    # not with a second layer of walking surfaces on the same plane.
    stone(g,102.35,108.38,-11.64,11.49,-.632,.306,tint(ROCK,.52),.009,level=True,detail=0)
    pavement(g,102.412,108.27,-11.47,11.41,21)
    undercroft.mortise(g)
    for y,r in ((-6.32,.71),(-2.,.84)):
        for side in (-1,1):
            x=102.615;v=y+side*r
            for i in range(4):
                stone(g,x-.31,x+.459,v-.053,v+.053,.309+i*.575,.87+i*.575,
                      tint(CUT,.71+.1*i),.013,detail=3)
    vault(g)
    # Structural runners on both sides of the mortise and the stop on the
    # quiet end. The through-leaf itself travels with the garden draw.
    for x in (103.145,103.348):
        for z,Z in ((.275,.326),(2.598,2.724)):
            stone(g,x-.021,x+.021,-2.889,.487,z,Z,OXIDE,.008,detail=2)
    stone(g,103.102,103.389,.451,.58,.29,2.807,STONE,.023,detail=2)
    stone(g,103.101,103.381,-2.963,-2.821,.29,2.813,STONE,.022,detail=2)
    for y in (-10.9,10.832):
        # Quarter-round returns terminate the side channels at the stands.
        for j in range(8):
            x=103.64+j*.549
            stone(g,x,x+.491,y-.031,y+.032,.294,.328,CLAY if j%4 else SLIP,.006,level=True)
    g.emit(lib,'SM_MeasureStreet')
    g=Yard(103)
    for i in range(15):
        y=-2.72+i*1.44/14
        stone(g,103.196,103.267,y-.027,y+.027,.346,2.594,OXIDE if i not in (1,7,9) else LOAM,.011,detail=2)
    for j,z in enumerate((.335,.791,1.877,2.471)):
        stone(g,103.178,103.306,-2.773,-1.227,z,z+.104,CLAY if j==1 else BRASS,.012,detail=2)
    g.emit(lib,'SM_SideDraw')


def intake(lib):
    g=Yard(5471)
    # The race separates the public walk from two work bays. The space
    # behind it is the water carriers' passage, not a second player path.
    for y,Y in ((-7.958,-6.531),(-4.301,-1.82),(-1.04,3.11),(3.91,7.231)):
        courses(g,[105.55,106.373,y,Y],[.209,.64,.943],1.11,mat=ROCK,r=.024)
        courses(g,[105.518,106.418,y,Y],[.928,1.058],.916,mat=CUT,r=.018)
    undercroft.mortise(g)
    for y in (-1.43,3.51):
        # Two narrow draw throats along the carrier lane.
        for z in (.541,.883):
            tube(g,[(105.624,y-.519,z),(105.624,y+.519,z)],[.034,.034],BRASS,across=(1,0,0))
    for y,Y in ((-8.006,-7.823),(7.093,7.25)):
        courses(g,[105.777,108.105,y,Y],[.178,.573,1.144],.94,axis=0,mat=STONE,r=.027)
    # Header over the board. The supply falls from a throat above the
    # glazed teeth. Four separate openings; none passes through solid clay.
    for y in (-6.567,-4.334):
        stone(g,106.234,106.494,y-.099,y+.099,.229,3.32,ROCK,.043,detail=2)
        stone(g,106.127,106.624,y-.162,y+.162,2.764,3.38,tint(STONE,1.08),.035)
    # The gauge is serviced from the staff walk. There is a waist-high
    # sill, not a second wall across the operator's face and left wrist.
    stone(g,106.242,106.41,-6.535,-4.352,.23,1.087,tint(ROCK,.73),.019,detail=3)
    stone(g,106.052,106.477,-6.611,-4.269,2.479,2.707,STONE,.032,detail=3)
    stone(g,105.856,106.347,-6.555,-4.392,2.972,3.266,tint(CUT,.76),.041,detail=3)
    stone(g,105.586,106.386,-6.546,-4.32,.172,.603,tint(ROCK,.73),.028,detail=2)
    for i,y in enumerate(MOUTHS):
        stone(g,105.645,106.284,y-.172,y+.172,1.286,1.362,tint(STONE,.72),.009,level=True)
        stone(g,105.817,106.296,y-.101,y+.101,1.365,1.412,GLAZE if i==1 else SLIP,.012,level=True)
        stone(g,105.503,106.089,y-.158,y+.158,.517,.637,tint(CLAY,.85),.023,level=True)
        for x,X in ((105.475,105.549),(105.955,106.051)):
            # The replacement lip is lower than the old cheek at the
            # ward. A diver on the towpath can see the surface it feeds.
            top=.875 if i==1 and x<105.55 else .987
            stone(g,x,X,y-.171,y+.17,.578,top,SLIP if i==1 else CLAY,.017,detail=2)
        for k in range(i+1):
            u=y+(k-.5*i)*.053
            stone(g,105.614,105.676,u-.012,u+.012,1.317,1.377,MILK,.005,detail=2)
    for i,y in enumerate(np.linspace(-6.3685,-4.9965,5)):
        stone(g,105.72,106.326,y-.077,y+.084,1.355,1.606+.031*sin(4*i),tint(CUT,1.13),.034,detail=4)
        stone(g,105.474,106.055,y-.026,y+.026,.572,1.04,tint(CLAY,.84),.013,detail=3)
    x,y=BASIN
    # Keep a continuous thrown wall outside the bore. A wide hollow with
    # a pinched waist can turn through itself, even with correct winding.
    spindle(g,(x,y,.59),[(.157,0,.49),(.196,.011,.64),(.195,.029,.71),(.187,.033,.8),
            (.224,.048,.87),(.235,.076,1.),(.239,.124,1.),(.241,.372,.97),(.244,.413,1.),
            (.252,.43,1.),(.258,.467,.87),(.253,.473,1.),(.227,.478,1.08),(.221,.469,.91),
            (.217,.354,.82),(.214,.121,.68),(.208,.079,.60),(.195,.067,.55),(.149,.059,.37)],GLAZE,n=55)
    g.emit(lib,'SM_Headworks')
    g=Yard(3191)
    # This is the floating load. Its eye is a real opening. The hollow
    # foot clears the vessel floor even at full displacement.
    spindle(g,(x,y,.941),[(.004,0,.36),(.031,.003,.48),(.087,.016,.69),(.123,.041,.88),
            (.162,.081,1.),(.177,.133,.96),(.181,.157,1.08),(.174,.163,1.22),(.165,.16,.74),(.161,.125,.79),
            (.155,.089,.77),(.114,.047,.79),(.065,.022,.66),(.004,.012,.51)],tint(BRASS,2.24),n=70,loop=True)
    g.emit(lib,'SM_Charge')


def build(lib):
    street(lib);intake(lib)
    measure_flow.build(lib,MOUTHS,BASIN)
    undercroft.build(lib)
