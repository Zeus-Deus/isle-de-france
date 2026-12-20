"""Garden in the lee of the return. Work is in the same local metres as cistern.

The high walk is never inundated. A narrow, lower crossing to the eastern
portico opens once the street drains. Water comes from the back of the
north pier, falls along a repaired channel and disappears into the floor.
"""
from math import cos,sin,pi
import numpy as np
from assets import mesh
from cistern import (Yard,stone,courses,pavement,tint,spindle,tube,spall,
                     STONE,ROCK,CUT,CLAY,SLIP,OXIDE,SAND)


# Old ceramic is buff. A later repair uses a pale slip and a different thread.
COPPER=(.102,.112,.075,.3)
REED=(.274,.154,.059,.3)
LIME=(.42,.395,.331,.9)
SOIL=(.107,.046,.023,.82)
LEAF=(.085,.137,.052,.65)
WATER=(.031,.066,.059,.95)
PANS=((95.29,96.92,1.05,2.50,.817), (95.29,96.92,-.89,.83,.761),
      (95.29,96.92,-2.61,-1.11,.659),(95.29,96.92,-4.58,-2.84,.591),
      (99.91,102.17,-.87,2.46,.65),(99.91,100.63,-5.43,-3.04,.689))


def shell(lib):
    g=Yard(8271)
    # The quay already has a rock core and paving to y=3.54. A bed of lime
    # under the new flags stops point-sized light leaks through the joints.
    stone(g,94.82,102.46,-7.76,3.55,.173,.307,ROCK,.009,level=True,detail=0)
    pavement(g,94.96,102.41,-7.58,3.54,10)
    # The settlement grows on the other side of a thick, relieved spine.
    courses(g,[94.58,95.18,-8.25,3.24],[.14,.86,1.88,2.62,3.80,5.25,7.99],1.92)
    courses(g,[95.04,102.69,-8.21,-7.34],[.24,.79,1.39,2.87,4.76,7.93],2.08,axis=0,mat=ROCK)
    courses(g,[102.33,102.94,-8.05,3.12],[.15,.85,1.51,2.91,4.74,7.89],2.11,mat=tint(ROCK,1.4))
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
    for j in range(11):
        hi=2.64-.76*j;lo=hi-.755
        z=.665+.022*hi
        for x in (97.054,97.418):
            stone(g,x,x+.116,lo,hi,.299,z+.153,CLAY if j==6 else tint(STONE,g.r.uniform(.76,1.15)),.023,detail=3)
        stone(g,97.15,97.426,lo-.007,hi,.308,z-.012,ROCK,.018,detail=2)
        for x in (97.082,97.464):
            stone(g,x,x+.064,lo+.018,hi-.019,z+.13,z+.17,SLIP if j in (1,9) else CLAY,.009,detail=2)
    for y in (1.43,-4.62):
        # The valve web ends in the bush. Keep every supporting stone out
        # of the swept finger envelope; the handle itself is a moving part.
        stone(g,96.794,97.346,y-.314,y+.298,.319,1.962,tint(STONE,.84),.044,detail=3)
        stone(g,96.684,97.375,y-.368,y+.378,1.925,2.034,tint(CLAY,.92),.021,detail=3)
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
    for x,X,y,Y,h in PANS:
        for a,b in [(x-.093,x+.06),(X-.05,X+.087)]:
            courses(g,[a,b,y-.085,Y+.085],[.276,h+.084],.827,r=.024,mat=tint(STONE,.78))
        for a,b in [(y-.077,y+.066),(Y-.066,Y+.077)]:
            courses(g,[x+.06,X-.05,a,b],[.257,h+.099],.857,r=.022,mat=CUT,axis=0)
    # Two grooved stones, not an unexplained floating floor beyond the bend.
    for i in range(7):
        stone(g,101.97,102.41,-7.35,-6.91,.37+i*.464,.793+i*.464,STONE,.034)
    # The dressed gallery face has worn vertical joints. Back it with the
    # continuous basalt that carries it, not open ocean leaking through.
    stone(g,102.896,103.056,-8.123,3.52,.083,8.06,tint(ROCK,.52),.013,detail=0)
    g.emit(lib,'SM_DryGardenBody')


def tools(lib):
    g=Yard(683)
    # A long rake laid ACROSS the deserted catch pan. One tine is gone;
    # short broken shoulder beside the bound handle and a spare in the pot.
    x,y,z=96.248,-3.82,.786
    tube(g,[(x,y,z),(x-.231,y+.67,z+.048),(x-.509,y+1.458,z+.107),(x-.662,y+1.81,z+.131)],
         [.024,.021,.018,.016],REED,n=18,across=(0.,0.,1.))
    stone(g,x-.367,x+.352,y-.073,y+.019,z-.027,z+.018,REED,.01,detail=4)
    for i in range(14):
        u=x-.324+.049*i;length=.058 if i==8 else .177+.013*cos(i*2.1)
        tube(g,[(u,y-.022,z),(u+.004,y-.06,z-.028),(u+.003,y-length,z-.037)],
             [.014,.013,.008],tint(REED,.55+.036*i),n=8,across=(1.,0.,0.))
    for i in range(9):
        spindle(g,(x-.004*i,y+.012*i,z+.001*i),[(.023,.0,.58),(.026,.002,.96),(.024,.01,.77)],
                SAND,axis=(-.328,.942,.073),n=12)
    # Ceramic tally rack. The outer track has a gap and a matching loose
    # shoe; replacement stock left to dry on a bar above eye height.
    for j,loads in enumerate(((3,4),(1,5),(5,2))):
        z=1.332+j*.127
        tube(g,[(102.03,-5.46,z),(102.03,-3.05,z)],[.016,.016],OXIDE,n=12,across=(1.,0.,0.))
        for side,k in enumerate(loads):
            for i in range(k):
                y=(-5.22+i*.099) if side==0 else (-3.21-i*.089)
                spindle(g,(102.03,y,z),[(.037,-.039,.63),(.052,-.026,1.),(.05,.024,.98),(.039,.036,.69),
                        (.021,.038,.45),(.02,-.04,.43)],SLIP if (i+j)%3 else CLAY,axis=(0,1,0),n=14,loop=True)
    for y in (-5.47,-3.04):
        stone(g,101.99,102.46,y-.043,y+.052,1.18,1.74,STONE,.024,detail=2)
    for i in range(7):
        y=-5.87+i*.53
        stone(g,102.132,102.478,y,y+.474,1.99,2.106,tint(STONE,.75),.017,detail=2)
        if i==3:continue
        spindle(g,(102.29,y+.254,2.077),[(.091,0,.69),(.101,.03,.77),(.092,.156,.9),(.111,.212,1.),
                (.098,.231,.98),(.08,.229,.74),(.073,.021,.38)],CLAY if i%3 else SLIP,n=27,loop=True)
    # Thin wet supply and a blind tap against the northern headwall.
    tube(g,[(97.295,3.364,1.29),(97.295,2.89,1.29),(97.295,2.6,1.16),(97.295,2.4,.94)],
         [.11,.106,.099,.098],tint(CLAY,.68),n=26,across=(1.,0.,0.),hollow=.074)
    for j in range(3):
        spindle(g,(97.295,2.912+.049*j,1.29),[(.110,0,.75),(.122,.01,1),(.12,.027,.91),(.105,.029,.71)],OXIDE,axis=(0.,1.,0.),loop=True,n=23)
    g.emit(lib,'SM_DryGardenTools')


def soil(lib):
    g=Yard(215)
    for j,(x,X,y,Y,z) in enumerate(PANS):
        stone(g,x,X,y,Y,.264,z-.021,SOIL,.007,detail=1)
        n,m=17,29
        a,b=np.mgrid[x:X:n*1j,y:Y:m*1j]
        wash=.003*np.sin(a*36+b*5.7)+.004*np.cos(23*a+7*b)+.009*np.sin(19*a+.83*b)
        dirt=np.stack([a,b,z+wash+g.r.uniform(-.003,.003,(n,m))],-1)
        g.add(dirt,mesh.grid(n,m),SOIL,g.r.uniform(.68,1.21,(n,m)),soft=.62)
        # Folded, veined shoots in the silt. Growth follows the little
        # irrigated furrows rather than a random carpet across the masonry.
        for i in range(17 if j<3 else 8):
            u,v=g.r.uniform([x+.124,y+.121],[X-.132,Y-.142]);h=g.r.uniform(.044,.144)
            if j==3 or (j==4 and v<-.32):continue
            for l in range(5):
                phi=2.38*l+2.2*sin(i*.88);d=np.array([cos(phi),sin(phi),0.]);span=np.cross([0,0,1],d)
                r=h*g.r.uniform(.65,1.34);reach=g.r.uniform(.18,1.36)
                rings=[]
                for t in (0.,.16,.47,.77,.94,1.):
                    p=np.array([u,v,z-.024])+r*(d*(reach*t**1.67)+[0.,0.,t*(1.68-.80*reach*t)])
                    size=r*(.017+.157*sin(t*pi)**.7)
                    rings.append([p+size*(span*c+[0.,0.,abs(c)*.23])for c in (-1.,0.,1.)])
                # Give each blade real thickness. Separate faces keep the
                # top and back lit independently when seen from below.
                front=np.array(rings).reshape(-1,3);faces=mesh.grid(6,3)
                normal=np.cross(front[3]-front[0],front[2]-front[0]);normal/=np.linalg.norm(normal)
                g.add(front,faces,tint(LEAF,.51+1.22*g.r.random()),np.tile([1.,.61,.94],6),soft=.71)
                g.add(front-.00048*normal,faces[:,::-1],tint(LEAF,.74),soft=.71)
        for i in range(29):
            u,v=g.r.uniform([x+.06,y+.06],[X-.06,Y-.06]);h=g.r.uniform(.011,.045)
            spall(g,(u,v,z),(h,h*.81,h*.44),(-.09,.07,.08),tint(SOIL,g.r.uniform(.45,2.3)),n=5)
    g.emit(lib,'SM_DryGardenChannel','M_DryGarden')


def hydraulics(lib):
    # The high feed falls away from the head, not a rising blue plate.
    # Downstream wets after the inlet. A pale mineral fringe only occurs in
    # the low beds which the old brine drain can actually overtop.
    g=Yard(6831)
    x,y=np.mgrid[97.16:97.428:12j,-5.62:2.41:184j]
    h=.681+.022*y+.0019*np.cos(12*y+5*x)+.003*np.exp(-((y-2.27)/.09)**2)
    g.add(np.stack([x,y,h],-1),mesh.grid(*h.shape),WATER,soft=.85)
    tube(g,[(97.295,2.456,.98),(97.295,2.39,.92),(97.295,2.345,.806),(97.295,2.334,.727)],
         [.051,.046,.035,.041],WATER,n=15,across=(1.,0.,0.))
    g.emit(lib,'SM_DryGardenFlow','M_DryGarden')
    g=Yard(888)
    for x,X,y,Y,z in PANS[2:4]:
        for i in range(120):
            u=g.r.uniform(x+.074,X-.078);v=g.r.uniform(y+.082,Y-.094)
            if i%3!=0:u=X-.084-abs(g.r.normal(0,.082))
            r=g.r.uniform(.013,.083)
            spall(g,(u,v,z+.009),(r,.66*r,g.r.uniform(.008,.028)),(.07,.18,-.03),tint(LIME,g.r.uniform(.69,1.29)),n=5)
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
