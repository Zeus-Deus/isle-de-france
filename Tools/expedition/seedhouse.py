"""Garden in the lee of the return. Work is in the same local metres as cistern.

The high walk is never inundated. A narrow, lower crossing to the eastern
portico opens once the street drains. Water comes from the back of the
north pier, falls along a repaired channel and disappears into the floor.
"""
from math import cos,sin,pi
import numpy as np
from assets import mesh
from cistern import (Yard,stone,courses,pavement,tint,spindle,tube,spall,wrap,
                     STONE,ROCK,CUT,CLAY,SLIP,OXIDE,SAND)


# Old ceramic is buff. A later repair uses a pale slip and a different thread.
COPPER=(.102,.112,.075,.3)
REED=(.274,.154,.059,.3)
LIME=(.42,.395,.331,.9)
SOIL=(.107,.046,.023,.82)
LEAF=(.085,.137,.052,.65)
WATER=(.031,.066,.059,.95)
PANS=((95.29,96.92,1.05,2.50,.817), (95.29,96.92,-.89,.83,.761),
      (95.29,96.92,-2.61,-1.11,.626),(95.29,96.92,-4.58,-2.84,.589),
      (99.91,102.17,-.87,2.46,.65),(99.91,100.63,-5.43,-3.04,.689))


# Mouth centre and end of the run. The two high trays are hand watered.
RUNS={2:(-1.52,95.67),3:(-3.205,95.95)}
RAKE=(96.26,-3.87,.661)
PITCH=.066


def race(x,y):
    # A millimetre of crossfall towards the mouths; keep even the ripple
    # slope below the grade, except at the impact of the delivery pipe.
    return .681+.022*y+.004*(x-97.16)+.00073*np.cos(12*y+5*x)+.003*np.exp(-((y-2.27)/.09)**2)


def fall(x,y):
    # Shallow throat, a 30 mm fall over the rounded apron, then a 1:100 run.
    return race(97.16,y)-.010*(97.16-x)-.030*np.clip((96.905-x)/.12,0,1)


def furrow(x,y):
    t=np.maximum(0,96.87-x)
    return y+.013*np.sin(12*t),.091+.014*np.sin(17*t)+.012*np.sin(6*t)


def silt(x,y,j):
    centre,end=RUNS[j]
    bed=PANS[j][-1]+.006*np.sin(19*x+.83*y)+.004*np.cos(23*x+7*y)
    if j==3:
        # A shove through damp earth. The stubble between teeth holds ridges;
        # the broken peg leaves an undisturbed strip in the comb marks.
        dx=x-RAKE[0];dy=y-RAKE[1]
        track=dx+.063*dy
        sweep=np.clip((.333-abs(track))/.04,0,1)*np.clip((.19-abs(dy-.116))/.062,0,1)
        bed+=sweep*(.009*np.cos(2*pi*track/PITCH)-.002)*np.clip(abs(track-2.5*PITCH)/.027,0,1)
        bed+=.024*np.exp(-((dy+.302+.02*np.sin(21*dx))/.078)**2-(dx/.305)**4)
    line,width=furrow(x,centre)
    # The water retreats into the soil when the draw takes 21 mm off the film.
    bank=np.clip((abs(y-line)-width+.033)/.058,0,1)
    weight=(1-bank)*np.clip((x-end-.18*(y-line)**2)/.095,0,1)
    return bed+weight*(fall(x,centre)-.014-bed)


def shell(lib):
    g=Yard(8271)
    # The quay already has a rock core and paving to y=3.54. A bed of lime
    # under the new flags stops point-sized light leaks through the joints.
    stone(g,94.82,102.46,-7.76,3.55,.173,.307,ROCK,.009,level=True,detail=0)
    pavement(g,94.96,102.41,-7.58,3.54,10)
    # The settlement grows on the other side of a thick, relieved spine.
    courses(g,[94.58,95.18,-8.25,3.24],[.14,.86,1.88,2.62,3.80,5.25,7.99],1.92)
    courses(g,[95.04,102.69,-8.21,-7.34],[.24,.79,1.39,2.87,4.76,7.93],2.08,axis=0,mat=ROCK)
    # Rebed the same five stones in each lower course. Rerolling the
    # masonry also changes the bearing surface under the gardener's rake.
    start=len(g.parts)
    courses(g,[102.33,102.94,-8.05,3.12],[.15,.85,1.51,2.91,4.74,7.89],2.11,mat=tint(ROCK,1.4))
    for j in range(3):
        split=-4.53+.31*sin(j*3.1+1.23);joint=.84+.26*cos(j*2.7)
        bonds=((-8.05,-6.98),(-5.65,split),(split+.007,-2.77),(-1.23,joint),(joint+.009,3.12))
        for i,(a,b) in enumerate(bonds):
            edge=g.parts[start+5*j+i][0][:,1]
            edge[:]=a+(b-a)*(edge-edge.min())/np.ptp(edge)
    # A colonnade under the return channel; an upper-level run can be read
    # between the piers. The shadow line along the sill is non-structural.
    for y,h in ((-7.03,4.0),(-4.27,3.67),(-.32,3.75),(2.72,3.87)):
        stone(g,99.81,100.63,y-.29,y+.29,.263,.69,tint(ROCK,1.59),.041,detail=3)
        stone(g,99.85,100.58,y-.219,y+.22,.659,h-.32,STONE,.059,detail=2)
        stone(g,99.44,100.87,y-.384,y+.41,h-.64,h+.06,tint(CUT,.73),.055,tilt=.08)
        stone(g,99.68,100.66,y-.356,y+.32,h-.93,h-.58,tint(STONE,.89),.036)
    for x,X in [(94.92,97.28),(99.57,102.79)]:
        for y in (-7.23,-4.15,-.34,2.58):
            stone(g,x,X,y-.26,y+.24,3.56,4.03,STONE,.057)
        # Split the upper service walk around the draw. A solid slab here
        # would intersect the leaf in the middle of its travel.
        spans=[(x,X)] if x<99 else [(x,99.748),(100.031,X)]
        for a,b in spans:courses(g,[a,b,-7.89,3.21],[3.93,4.28],1.23,r=.037)
    for y in (-7.17,-4.98,-1.87,.31,2.68):
        stone(g,94.83,96.51,y-.16,y+.22,3.23,3.66,STONE,.061,tilt=.12)
        stone(g,95.03,95.61,y-.11,y+.16,.32,3.37,ROCK,.038)
    # Intake rain teeth on the upper edge and a gallery with open voids.
    for i in range(24):
        y=-7.19+.432*i
        if i not in (4,5,14,18,19):
            stone(g,99.59,99.738,y,y+.194,4.245,4.76+.088*cos(i*2.7),SLIP if i==12 else STONE,.021,detail=2)
        if i%4==0:stone(g,99.55,99.746,y-.12,y+.29,4.16,6.91,ROCK,.042)
    # Mirrored rake light: the rain cleft itself is not a daylight skylight.
    for j in range(6):
        stone(g,95.80,97.55,-6.61+1.54*j,-5.89+1.54*j,4.11,4.36,tint(SLIP,.71),.031,tilt=-.41)
    # Transverse joint: two worn cheeks and a three-piece bearing. Low
    # terracotta alignment studs continue into the branch, not the bars.
    for x in (97.14,99.40):
        for i in range(4):
            stone(g,x-.114,x+.114,2.916,4.105,.32+i*.568,.879+i*.568,CUT,.027,detail=3)
        for j in range(3):
            stone(g,x-.071,x+.071,4.095,4.132,1.4+j*.117,1.428+j*.117,SLIP if j<2 else CLAY,.008)
    stone(g,97.05,99.49,2.944,4.114,2.50,2.757,STONE,.051,detail=2)
    for i in range(12):
        y=4.22-i*.838
        if i==2:continue
        stone(g,98.977,99.112,y-.049,y+.048,.298,.324,SLIP if i in (0,4,10) else CLAY,.005,detail=2,level=True)
    # A channel down the left, a low spillway beyond the dry path.
    short=[]
    for j in range(11):
        hi=2.64-.76*j;lo=hi-.755
        z=.681+.022*hi
        mouth=next((v for v,_ in RUNS.values() if lo<v<hi),None)
        split=lo if mouth is None else mouth+.13
        if mouth is not None:short.append((lo,mouth-.13,z))
        for x in (97.054,97.418):
            a=split if x<97.2 else lo
            stone(g,x,x+.116,a,hi,.223 if j<=8 else .299,z+.071+.009*sin(j*4),
                  CLAY if j==6 else tint(STONE,g.r.uniform(.76,1.15)),.019,detail=round(2.26/(hi-a)))
        stone(g,97.15,97.426,lo-.007,hi,.308,z-.052,ROCK,.009,detail=2)
        for x in (97.082,97.464):
            a=split if x<97.2 else lo
            cap=SLIP if j in (1,9) else CLAY if j in (3,6,8) else ROCK
            stone(g,x,x+.064,a+.018,hi-.019,z+.045,z+.076+.017*cos(j*2.7+x*7),cap,.008,detail=2)
    for y in (1.43,-4.62):
        # The valve web ends in the bush. Keep every supporting stone out
        # of the swept finger envelope; the handle itself is a moving part.
        stone(g,96.794,97.346,y-.314,y+.298,.887,1.842,tint(STONE,.84),.044,detail=3)
        stone(g,96.724,97.375,y-.368,y+.378,1.821,1.911,tint(CLAY,.92),.021,detail=3)
        spindle(g,(97.318,y,1.54),[(.241,0,.52),(.244,.019,.88),(.233,.059,1.),(.187,.083,.92),
                (.127,.095,.64),(.088,.121,.85),(.074,.130,.49),(.048,.128,.26),(.038,0,.29)],OXIDE,axis=(1,0,0),n=38,loop=True)
        for idx in range(8):
            phi=.785398*idx;pos=(97.376,y+.192*cos(phi),1.54+.192*sin(phi))
            spindle(g,pos,[(.014,0,.62),(.019,.02,.98),(.014,.028,1.)],SLIP if idx==2 else COPPER,axis=(1,0,0),n=8)
        for i in range(1 if y>0 else 2):
            # Paired cuts on the second control end in an encrusted red cup.
            h=1.008+i*.081
            stone(g,97.33,97.387,y-.122,y+.115,h,h+.038,SLIP if i==0 else CLAY,.009,detail=3)
    # A failed supply is legible: old high-water scallops, open seats,
    # a travelling obstruction still on its guides and damp holes below it.
    for sign in (-1.,1.):
        y=-2.+sign*.967
        # A U-shaped guide. Polished bearing surfaces on the inside, then
        # the rough cheeks. Copper staples stitch them to the abutments.
        stone(g,100.031,100.32,y-.152,y+.152,.21,4.078,ROCK,.032,detail=2)
        stone(g,99.58,99.747,y-.15,y+.15,.245,4.03,STONE,.023,detail=2)
        stone(g,99.737,99.779,y-.122,y+.122,.305,5.48,tint(COPPER,1.73),.008)
        stone(g,100.002,100.04,y-.12,y+.12,.305,5.48,COPPER,.008)
        for i in range(6):
            z=.49+.606*i
            stone(g,99.547,99.631,y-.14,y+.14,z,z+.147,tint(CLAY,.79),.012,detail=2)
            for h in (-.084,.084):
                spindle(g,(99.563,y+h,z+.067),[(.023,0,.81),(.029,.023,.8),(.024,.039,1.12)],
                        OXIDE if i!=1 else SLIP,axis=(-1,0,0),n=9)
        # The line feeds through the roof shoe into a blind tail race.
        # Keep the guides visible from the upper gallery as well as below.
        u=-2.+sign*.704
        spindle(g,(99.89,u,5.41),[(.064,0,.51),(.104,.04,.96),(.113,.18,.84),(.042,.18,.34),
                (.042,.011,.41)],OXIDE,loop=True,n=23)
        stone(g,99.607,100.24,y-.169,y+.169,5.439,5.931,ROCK,.041)
    stone(g,99.61,100.21,-3.101,-.906,5.53,5.914,tint(CUT,.92),.044,detail=2)
    stone(g,100.038,100.392,-3.071,-.934,2.75,3.125,tint(STONE,.87),.033,detail=3)
    for y in np.linspace(-2.70,-1.33,6):
        stone(g,100.11,100.25,y,y+.048,.295,.324,OXIDE,.008,detail=1)
    for j,(x,X,y,Y,h) in enumerate(PANS):
        if j>=4:
            for a,b in [(x-.093,x+.06),(X-.05,X+.087)]:
                courses(g,[a,b,y-.085,Y+.085],[.276,h+.084],.827,r=.024,mat=tint(STONE,.78))
            for a,b in [(y-.077,y+.066),(Y-.066,Y+.077)]:
                courses(g,[x+.06,X-.05,a,b],[.257,h+.099],.857,r=.022,mat=CUT,axis=0)
            continue
        for a,b in [(x-.093,x+.06),(X-.05,X+.087)]:
            top=Y+.085 if j not in RUNS or a<x else RUNS[j][0]-.13
            courses(g,[a,b,y-.085,top],[.21 if j==2 else .276,h+.049],(top-y+.085)/2 if j in RUNS else .827,r=.019,mat=tint(STONE,.69))
        for a,b in [(y-.077,y+.066),(Y-.066,Y+.077)]:
            courses(g,[x+.06,X-.05,a,b],[.21 if j==2 else .257,h+.055],.857,r=.018,mat=tint(STONE,.88),axis=0)
    # Two grooved stones, not an unexplained floating floor beyond the bend.
    for i in range(7):
        stone(g,101.97,102.41,-7.35,-6.91,.37+i*.464,.793+i*.464,STONE,.034)
    # The dressed gallery face has worn vertical joints. Back it with the
    # continuous basalt that carries it, not open ocean leaking through.
    stone(g,102.896,103.056,-8.123,3.52,2.716,8.06,tint(ROCK,.52),.013,detail=0)
    # A continuous cut in the lining over the stepped blocks. Even at low
    # head there is a narrow run down the middle, not eleven disconnected pools.
    x,y=np.mgrid[97.148:97.432:13j,-5.70:2.55:155j]
    depth=.029-.018*((x-97.29)/.14)**2
    bank=.038*np.clip(np.maximum(-5.55-y,y-2.34)/.065,0,1)
    lining=.681+.022*y-depth+bank+.001*np.sin(14*y+31*x)
    trough=np.stack([x,y,lining],-1).transpose(1,0,2)
    base=trough[:,[-1,0]].copy();base[:,:,2]=.34
    g.skin(np.concatenate([trough,base],1),tint(ROCK,.83),1.,soft=.71)
    # The two console heels carry the cantilever, not a pier in the water.
    for y in (1.43,-4.62):
        stone(g,96.789,97.139,y-.312,y+.296,.275,.921,STONE,.027)
    for lo,hi,z in short:
        stone(g,97.054,97.17,lo,hi,.299,z+.062,ROCK,.016)
        stone(g,97.068,97.156,lo+.006,hi-.005,z+.048,z+.092,CLAY,.01)
    for j,(y,_) in RUNS.items():
        h=PANS[j][-1]
        stone(g,96.87,97.005,y+.13,PANS[j][3]+.085,.27,h+.058,STONE,.017)
        stone(g,96.881,97.175,y-.131,y+.131,.26,race(97.16,y)-.022,CLAY,.012,level=True)
        for side in (-1,1):
            v=y+side*.122
            stone(g,96.812,97.18,v-.042,v+.042,.262,h+.066,ROCK if side<0 else CLAY,.013)
            for i in range(7):
                u=96.791+i*.049
                spall(g,(u,v-side*.033,h+.029-.031*(i==0)),(.029,.019,.027),(.1,0,.1),tint(CUT,.84),n=5)
    # Independent repair pass. The upper port is for carriers. A travelling
    # leaf rides the far face of the other jamb when the lower street is wet.
    g.r=np.random.default_rng(2831)
    for y,Y in ((-8.123,-6.96),(-5.67,-2.75),(-1.25,3.52)):
        stone(g,102.896,103.056,y,Y,.083,2.771,tint(ROCK,.52),.013,detail=0)
    for y,Y in ((-6.98,-5.65),(-2.77,-1.23)):
        stone(g,102.22,103.13,y-.19,Y+.19,2.65,2.928,tint(CUT,.92),.033,detail=4)
        for side in (-1,1):
            a,b=(y-.21,y+.045) if side<0 else (Y-.045,Y+.21)
            for z,Z in ((.274,.661),(.656,1.54),(1.535,2.404),(2.398,2.662)):
                stone(g,102.265,103.123,a,b,z,Z,STONE if z<2. else CUT,.024,detail=4)
    g.emit(lib,'SM_DryGardenBody')


def tally(g):
    # Seven shares per rod. The pale centre is off the middle rod, bore up
    # on the ledge. Leave a finger's width between the other counters.
    x,y=102.185,-4.06
    buff=tint(SLIP,1.43);red=(.318,.053,.019,.5)
    profile=[(.038,-.037,.61),(.049,-.031,.85),(.055,-.019,1.03),
             (.055,.016,.95),(.053,.022,.78),(.047,.031,1.06),
             (.039,.037,.81),(.019,.037,.51),(.017,.032,.5),(.017,-.037,.34)]
    stone(g,102.281,102.447,y-.412,y+.412,1.337,1.861,tint(ROCK,.42),.016)
    for side in (-1,1):
        v=y+side*.424
        stone(g,102.097,102.46,v-.042,v+.042,1.292,1.881,STONE,.013,detail=2)
        for z in (1.47,1.62,1.77):
            spindle(g,(102.117,v,z),[(.017,0,.7),(.025,.022,.92),(.019,.031,1.1)],
                    COPPER,axis=(-1,0,0),n=12)
    for j,z in enumerate((1.47,1.62,1.77)):
        tube(g,[(x,y-.434,z),(x,y+.434,z)],[.015,.015],tint(OXIDE,1.53),n=16,across=(1.,0.,0.))
        for k in range(-3,4):
            if j==1 and k==0:continue
            # Settle the slightly oversized bore onto the upper arc of the rod.
            spindle(g,(x,y+.106*k,z-.00175),profile,red if k%2 else buff,axis=(0,1,0),n=24,loop=True)
    stone(g,102.022,102.452,y-.467,y+.467,1.305,1.366,tint(ROCK,1.32),.009,level=True)
    spindle(g,(102.099,y+.018,1.403),profile,buff,n=24,loop=True)
    # The drying ledges stop short of the crossing. Set the clay feet on
    # the flat instead of passing the vessels through the wall.
    for i in range(5):
        a=-5.672+i*.50
        stone(g,102.084,102.478,a,a+.474,1.99,2.106,tint(STONE,.75),.017,level=True)
        if i==3:continue
        spindle(g,(102.205,a+.254,2.106),[(.091,0,.69),(.101,.03,.77),(.092,.156,.9),(.111,.212,1.),
                (.098,.231,.98),(.08,.229,.74),(.073,.021,.38)],CLAY if i%3 else SLIP,n=27,loop=True)


def tools(lib):
    g=Yard(683)
    # The bowed pole rests on the .681 m sill; tooth tips bear on earth,
    # not the moving salt layer. One snapped peg leaves the old socket full.
    x,y,z=RAKE
    pole=[(x,y,z),(96.157,-3.68,.67),(95.914,-3.31,.69),(95.808,-2.945,.695),
          (95.76,-2.655,.7004),(95.744,-2.56,.702),(95.664,-2.10,.715),(95.669,-2.053,.717)]
    tube(g,pole,[.024,.023,.022,.021,.020,.020,.018,.021],tint(REED,1.43),n=20,across=(0.,0.,1.))
    stone(g,x-.34,x+.34,y-.033,y+.026,z-.032,z+.016,tint(REED,1.21),.009,detail=5)
    for i in range(10):
        u=x+(i-4.5)*PITCH
        v=y-(.076 if i==7 else .187+.014*cos(i*2.1))
        stop=z+.017 if i==7 else silt(u+.012,v,3)+.003
        tube(g,[(u,y-.007,z),(u+.002,y-.049,z+.008),(u+.012,v,stop)],
             [.016,.015,.013 if i==7 else .009],tint(REED,1.92 if i==7 else .37+.017*i),n=12,across=(1.,0.,0.))
    # Bright torn fibres at the stump, where the weathered skin has split.
    u=x+2.5*PITCH
    for i in (-1,0,1):
        tube(g,[(u+.009+.005*i,y-.071,z+.015),(u+.014+.008*i,y-.096+.01*i,z+.019+.005*i)],
             [.004,.0015],tint(REED,2.1),n=6,across=(1.,0.,0.))
    for i in range(7):
        t=.19+i*.063
        spindle(g,np.array(pole[0])*(1-t)+np.array(pole[1])*t,[(.023,0,.58),(.028,.003,.96),(.024,.011,.77)],
                SAND,axis=np.subtract(pole[1],pole[0]),n=14)
    tube(g,[(96.218,-3.79,.682),(96.246,-3.775,.675),(96.289,-3.78,.626),(96.33,-3.762,.594)],
         [.006,.005,.005,.003],SAND,n=8)
    g.r=np.random.default_rng(1083)
    tally(g)
    # Thin wet supply and a blind tap against the northern headwall.
    # Retain the tap's original grain independently of the two rebuilt props.
    g.r=np.random.default_rng(683)
    g.r.bit_generator.advance(4530)
    tube(g,[(97.295,3.364,1.29),(97.295,2.89,1.29),(97.295,2.6,1.16),(97.295,2.4,.94)],
         [.11,.106,.099,.098],tint(CLAY,.68),n=26,across=(1.,0.,0.),hollow=.074)
    for j in range(3):
        spindle(g,(97.295,2.912+.049*j,1.29),[(.110,0,.75),(.122,.01,1),(.12,.027,.91),(.105,.029,.71)],OXIDE,axis=(0.,1.,0.),loop=True,n=23)
    g.emit(lib,'SM_DryGardenTools')


def soil(lib):
    g=Yard(215)
    catch=np.random.default_rng(864)
    border=np.array([0,3,6,9,12,15,16,17,14,11,8,5,2,1])
    for j,(x,X,y,Y,z) in enumerate(PANS):
        stone(g,x,X,y,Y,.264,z-(.073 if j in RUNS else .021),SOIL,.007,detail=1)
        n,m=17,29
        grain=g.r.uniform(-.003,.003,(n,m))
        shade=g.r.uniform(.68,1.21,(n,m))
        if j in RUNS:
            centre,end=RUNS[j]
            bank=np.r_[np.linspace(y,centre-.18,32 if j==3 else 18,endpoint=False),
                       np.linspace(centre-.18,centre+.18,21),np.linspace(centre+.18,Y,6)[1:]]
            edge=np.linspace(x,X,49)
            if j==3:
                # Resolve each tooth with six samples, without coincident
                # rows where the fine grid joins the rest of the bed.
                edge=np.r_[np.linspace(x,95.90,18,endpoint=False),np.linspace(95.90,96.62,68),np.linspace(96.62,X,10)[1:]]
            a,b=np.meshgrid(edge,bank,indexing='ij')
            h=silt(a,b,j)
            shade=1+.13*np.sin(79*a+23*b)+.09*np.cos(35*a-83*b)-.28*(h<z-.012)
            if j==3:
                marks=(abs(a-RAKE[0])<.32)&(abs(b-RAKE[1]-.116)<.151)
                shade+=marks*.32*np.cos(2*pi*(a-RAKE[0]+.063*(b-RAKE[1]))/PITCH)
        else:
            a,b=np.mgrid[x:X:n*1j,y:Y:m*1j]
            wash=.003*np.sin(a*36+b*5.7)+.004*np.cos(23*a+7*b)+.009*np.sin(19*a+.83*b)
            h=z+wash+grain
        dirt=np.stack([a,b,h],-1)
        g.add(dirt,mesh.grid(*shade.shape),SOIL,shade,soft=.62)
        # Folded, veined shoots in the silt. Growth follows the little
        # irrigated furrows rather than a random carpet across the masonry.
        for i in range(17 if j<3 else 8):
            u,v=g.r.uniform([x+.124,y+.121],[X-.132,Y-.142]);h=g.r.uniform(.044,.144)
            if j==4 and v<-.32:continue
            if j in RUNS:
                u=end+(.032+.122*(i//2) if j==2 else .27+.148*(i//2))+.04*(u-96.1)
                v=centre+(-1 if i%2 else 1)*(.189+.02*(v-y))
                h=.057+.75*h
            elif j<2:h*=1.17
            rng=catch if j==3 else g.r
            for l in range(5):
                phi=2.38*l+2.2*sin(i*.88);d=np.array([cos(phi),sin(phi),0.]);span=np.cross([0,0,1],d)
                r=h*rng.uniform(.65,1.34);reach=rng.uniform(.18,1.16 if j in RUNS else 1.36)
                rings=[]
                for t in (0.,.16,.47,.77,.94,1.):
                    p=np.array([u,v,z-.024])+r*(d*(reach*t**1.67)+[0.,0.,t*(1.68-.80*reach*t)])
                    size=r*(.017+.157*sin(t*pi)**.7)
                    rings.append([p+size*(span*c+[0.,0.,abs(c)*.23])for c in (-1.,0.,1.)])
                # Give each blade real thickness. Separate faces keep the
                # top and back lit independently when seen from below.
                front=np.array(rings).reshape(-1,3);faces=mesh.grid(6,3)
                leaf=(.104,.192,.054,.65) if j<4 else LEAF
                g.add(front,faces,tint(leaf,.51+1.22*rng.random()),np.tile([1.,.61,.94],6),soft=.71)
                if j<4:
                    # Keep the underside on the inside as the blade curls.
                    normal=np.cross(*np.gradient(np.asarray(rings),axis=(0,1))).reshape(-1,3)
                    back=front-.00048*mesh.unit(normal)
                    g.add(np.vstack([back[border],front[border]]),wrap(2,len(border)),leaf,soft=.19)
                else:
                    normal=np.cross(front[3]-front[0],front[2]-front[0])
                    back=front-.00048*(normal/np.linalg.norm(normal))
                g.add(back,faces[:,::-1],tint(leaf,.74),soft=.71)
        for i in range(29):
            u,v=g.r.uniform([x+.06,y+.06],[X-.06,Y-.06]);h=g.r.uniform(.011,.045)
            if j in RUNS and abs(v-RUNS[j][0])<.17:v=RUNS[j][0]-.21
            if j==3 and abs(u-RAKE[0])<.36 and v<-3.52:u-=.51
            ground=silt(u,v,j) if j in RUNS else z
            spall(g,(u,v,ground),(h,h*.81,h*.44),(-.09,.07,.08),tint(SOIL,g.r.uniform(.45,2.3)),n=5)
    g.emit(lib,'SM_DryGardenChannel','M_DryGarden')


def crust(g):
    # Discontinuous efflorescence caught along the inner face of the coping.
    # Seat each shard on its local bank; leave the two wet notches bare.
    for j,(mouth,_) in RUNS.items():
        _,X,y,Y,_=PANS[j]
        for i,v in enumerate(np.linspace(y+.109,Y-.10,93)):
            if abs(v-mouth)<.186 or sin(i*.42)+cos(i*.21)<-.55:continue
            w=.009+.061*(.5+.5*cos(i*.28))**2
            u=X-.054-.51*w
            spall(g,(u,v,silt(u,v,j)+.003),(.6*w,.024,.013),(.15,.06,.06),
                  tint(LIME,g.r.uniform(.65,1.25)),n=6)
    # A low ridge pushed up in front of the teeth. Bury the envelope at
    # both ends, then break its silhouette with coarse, damp crystals.
    dx,t=np.mgrid[-.38:.38:37j,-1.:1.:17j]
    u=RAKE[0]+dx
    v=RAKE[1]-.323+.013*np.sin(dx*18)+t*(.191+.024*np.cos(dx*27))
    ridge=np.maximum(0,1-(dx/.38)**4)*np.maximum(0,1-t*t)
    h=silt(u,v,3)-.007+ridge*(.062+.013*np.cos(dx*34)+g.r.uniform(-.009,.008,dx.shape))
    g.add(np.stack([u,v,h],-1),mesh.grid(*h.shape),LIME,g.r.uniform(.62,1.26,h.shape),soft=.33)
    for _ in range(105):
        i=g.r.integers(1,len(u)-1);k=g.r.integers(1,u.shape[1]-1)
        r=g.r.uniform(.007,.027)
        spall(g,(u[i,k],v[i,k],h[i,k]),(r,r*.83,.52*r),(.1,.18,.12),tint(LIME,g.r.uniform(.76,1.3)),n=5)


def hydraulics(lib):
    # The high feed falls away from the head, not a rising blue plate.
    # Downstream wets after the inlet. A pale mineral fringe only occurs in
    # the low beds which the old brine drain can actually overtop.
    g=Yard(6831)
    edge=np.linspace(-5.62,2.41,184)
    offsets=np.linspace(-1.,1.,11)
    for centre,_ in RUNS.values():
        edge=np.sort(np.r_[edge[abs(edge-centre)>.10],centre+.091*offsets])
    x,y=np.meshgrid(np.linspace(97.16,97.428,12),edge,indexing='ij')
    h=race(x,y)
    g.add(np.stack([x,y,h],-1),mesh.grid(*h.shape),WATER,soft=.85)
    for centre,end in RUNS.values():
        x,t=np.meshgrid(np.linspace(end,97.16,62),offsets,indexing='ij')
        line,width=furrow(x,centre)
        # Carry the film under the irregular banks rather than ending it in air.
        y=line+t*(width+.018*np.clip((96.90-x)/.10,0,1))
        h=fall(x,y)+.00018*np.sin((97.16-x)*26)*np.cos(8*t)
        g.add(np.stack([x,y,h],-1),mesh.grid(*h.shape),WATER,soft=.88)
    tube(g,[(97.295,2.456,.98),(97.295,2.39,.92),(97.295,2.345,.806),(97.295,2.334,.727)],
         [.051,.046,.035,.041],WATER,n=15,across=(1.,0.,0.))
    g.emit(lib,'SM_DryGardenFlow','M_DryGarden')
    g=Yard(888)
    crust(g)
    g.emit(lib,'SM_DryGardenSalt','M_DryGarden')
    g=Yard(982)
    for i in range(13):
        y=-2.816+i*.128
        stone(g,99.822,99.938,y,y+.062,.276,2.697,tint(OXIDE,.72+.18*cos(i)),.016,detail=2)
    for j,z in enumerate((.31,.56,1.79,2.36)):
        stone(g,99.804,99.973,-2.924,-1.076,z,z+.147,CLAY if j==1 else COPPER,.018,detail=3)
    for y in (-2.866,-1.134):
        stone(g,99.80,99.98,y-.064,y+.064,.213,2.686,STONE,.027)
    for y in (-2.704,-1.296):
        spindle(g,(99.89,y,2.47),[(.077,0,.53),(.076,.047,.75),(.047,.079,.99),(.042,.151,.93),
                (.031,.161,.77)],SLIP,n=23)
    g.emit(lib,'SM_DryGardenShutter')
    g=Yard(71)
    # Local metre from heel to head. The exposed length shortens as the
    # leaf rises. Neither span extends through the beam or below the shoe.
    for y in (-2.704,-1.296):
        spindle(g,(99.89,y,0.),[(.021,0,.65),(.021,.997,.93),(.020,1,.78)],tint(OXIDE,1.47),n=16)
    g.emit(lib,'SM_DryGardenLift')
    g=Yard(82)
    x,y=np.mgrid[99.682:100.904:21j,-2.96:-1.037:37j]
    h=.518+.0031*np.sin(x*11+y*13.)
    g.add(np.stack([x,y,h],-1),mesh.grid(*h.shape),WATER)
    g.emit(lib,'SM_DryGardenStreet','M_DryGarden')


def build(lib):
    shell(lib);tools(lib);soil(lib);hydraulics(lib)
