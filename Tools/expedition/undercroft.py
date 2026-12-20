"""A service stair and the under-street of the measuring hall. Survey metres.

The intake slab itself is the ceiling. At the narrow end of the rock a
stepped soffit follows the descent rather than cutting through the crown.
"""
import numpy as np
from math import sin
from cistern import Yard,stone,courses,tint,ROCK,STONE,CUT,CLAY,SLIP


# The going is measured nose to nose. Rubbed tracks are not quite centred:
# a laden trip down keeps to the side opposite the returning sling.
LIP,GOING,RISE,COUNT=7.65,.36,.16,24
HIGH,LOW=.32,-3.52
LEFT,RIGHT=108.408,110.139
JADE=(.052,.137,.139,.7)


def mortise(g):
    # Cut the two-way rope well in place. Don't re-lay the walk under the
    # carrier's feet or change the random stone sequence in the next bay.
    # Interpolate each corner's colour and wear on the same cut edge.
    wall=((0,105.856,1),(0,106.425,-1),(1,5.646,1),(1,6.937,-1))
    offset=0;parts=[];count=0
    for p,t,c,soft in g.parts:
        t=t-offset;offset+=len(p)
        if all(((p[:,axis]-a)*sign>0).any() for axis,a,sign in wall):
            corner=np.column_stack((p,c,soft));tri=[]
            for ids in t:
                poly=corner[ids]
                for axis,a,sign in wall:
                    outside=[];inside=[]
                    u=poly[-1];du=(u[axis]-a)*sign
                    for v in poly:
                        dv=(v[axis]-a)*sign
                        if du*dv<0:
                            hit=u+(v-u)*(du/(du-dv))
                            inside.append(hit);outside.append(hit)
                        if dv>=0:inside.append(v)
                        if dv<=0:outside.append(v)
                        u,du=v,dv
                    for i in range(2,len(outside)):
                        tri.extend((outside[0],outside[i-1],outside[i]))
                    if len(inside)<3:break
                    poly=inside
            if not tri:continue
            packed,ids=np.unique(np.round(tri,10),axis=0,return_inverse=True)
            p,c,soft=packed[:,:3],packed[:,3:7],packed[:,7]
            t=ids.reshape(-1,3)
        parts.append((p,t+count,c,soft));count+=len(p)
    g.parts=parts;g.count=count


def step(g,i):
    z=HIGH-RISE*(i+1)
    foot=LIP-GOING*(i+1)
    repaired=i==0 or i==14
    # The arris at the lower end of the tread is also the next riser.
    x=np.linspace(RIGHT,LEFT,35)
    rubbed=np.exp(-((x-109.12+.043*sin(i*1.12))/.22)**2)+.62*np.exp(-((x-109.58)/.19)**2)
    flake=g.r.uniform(0.,1.,len(x))**11
    chip=.016*flake*(1.-.57*rubbed)*(.26 if repaired else 1.)
    section=[(.011,-.208,.54),(.007,-.157,.63),(.002,-.063,.78),
             (.003,-.032,.94),(.008,-.016,1.21),(.016,-.007,1.26),
             (.041,-.002,1.14),(.083,0.,1.02),(.179,0.,1.),(.308,0.,.92),
             (.357,-.002,.76),(.364,-.012,.56),(.364,-.208,.54)]
    rings=[];colour=[]
    for k,(u,v,tone) in enumerate(section):
        y=np.full_like(x,foot+u);h=np.full_like(x,z+v)
        if 2<=k<=6:
            y+=chip*(.27,.83,1.,.86,.31)[k-2]
            h-=chip*(.21,.24,.46,.49,.18)[k-2]
        if 6<=k<=10:h-=.0028*rubbed+.0006*flake
        rings.append(np.c_[x,y,h]);colour.append(tone*(.93+.18*rubbed-.1*flake))
    g.skin(np.stack(rings,1),tint(SLIP if repaired else CUT,g.r.uniform(.82,1.04)),
           np.stack(colour,1),soft=.45)
    stone(g,LEFT,RIGHT,foot-.003,foot+GOING+.003,-3.908,z-.034,ROCK,.014,detail=0)


def flight(g):
    # Two turn-outs. A thin nested bed seals the joints without a second
    # wearing face. The upper course laps the old slab but not its flags.
    stone(g,108.27,110.17,7.652,10.44,-.739,.305,ROCK,.008,detail=0,level=True)
    for k,(a,b) in enumerate(((7.65,8.315),(8.319,9.43),(9.434,10.407))):
        stone(g,108.267,RIGHT,a,b,.09,.319,SLIP if not k else STONE,.013,detail=3,level=True)
    for i in range(COUNT):step(g,i)
    # The last step and the turning bay share a datum, not a coplanar top.
    stone(g,LEFT,110.17,-3.63,-.966,-3.927,LOW-.014,ROCK,.013,detail=0,level=True)
    for a,b in ((-3.54,-2.628),(-2.624,-1.621),(-1.617,-.994)):
        stone(g,LEFT,RIGHT,a,b,-3.694,LOW,CUT,.013,level=True,detail=2)
    # Outer wall behind the rail; leave the opposite side to the hall and
    # the abutment below it. A crawl space would not fit above the flight.
    for j in range(6):
        end=LIP-j*GOING*4;start=end-4*GOING
        low=HIGH-(j+1)*RISE*4
        stone(g,110.069,110.221,start-.042,end+.034,-3.893,low+4.032,ROCK,.017,detail=1)
        stone(g,108.321,110.187,start-.041,end+.035,low+3.405,low+3.99,tint(ROCK,.69),.022,detail=1)
        for k in range(2):
            b=end-k*.72
            stone(g,108.373,110.155,b-.725,b,low+3.18-k*.278,low+3.64,CUT,.029,detail=2)
    for start,end,sole,head in ((-3.623,-.932,-3.965,-.012),(7.585,10.442,-.71,4.07)):
        stone(g,110.066,110.233,start,end,sole,head,ROCK,.023,detail=1)
        stone(g,108.30,110.20,start,end,head-.449,head,tint(ROCK,.81),.014,detail=1)
    stone(g,108.238,110.22,10.216,10.446,-.745,4.063,ROCK,.022,detail=2)
    stone(g,108.244,110.22,-3.56,-3.32,-3.94,.04,ROCK,.02,detail=1)
    stone(g,108.342,110.205,7.568,7.814,3.407,4.003,STONE,.022,detail=2)


def floor(g):
    stone(g,102.91,108.456,-10.98,11.,-3.955,LOW-.015,ROCK,.008,level=True,detail=0)
    v=np.linspace(-10.89,10.94,24)
    v[1:-1]+=g.r.uniform(-.135,.135,len(v)-2)
    for j,(a,b) in enumerate(zip(v,v[1:])):
        x=np.linspace(103.022,108.425,5)
        x[1:-1]+=g.r.uniform(-.286,.286,3)
        for k,(u,w) in enumerate(zip(x,x[1:])):
            colour=CUT if k<2 else ROCK
            stone(g,u+.002,w-.002,a+.003,b-.003,-3.77,LOW-g.r.uniform(0,.002),
                  tint(colour,g.r.uniform(.82,1.07)),.013,level=True,detail=2)


def street(g):
    floor(g)
    stone(g,102.922,103.094,-10.94,10.983,-3.815,-.485,ROCK,.019,detail=0)
    # Back of the lower turn. The two inset cheeks run right up to the
    # underside of the floor above. No second vault occupying that room.
    for a,b in ((-10.962,-3.126),(-1.272,10.958)):
        stone(g,108.16,108.453,a,b,-3.835,-.412,tint(ROCK,.79),.016,detail=0)
    for a,b in ((-11.082,-10.586),(10.797,11.013)):
        stone(g,102.978,108.406,a,b,-3.863,-.427,ROCK,.02,detail=0)
    for a,b in ((-10.73,-3.103),(-1.284,10.87)):
        courses(g,[107.822,108.315,a,b],[-3.63,-2.97,-2.53,-1.814,-1.21,-.57],1.27,mat=ROCK,r=.036)
    courses(g,[103.001,103.184,-10.69,10.851],[-3.65,-3.07,-2.46,-1.912,-1.39,-.49],1.73,mat=STONE,r=.033)
    for a,b in ((-10.771,-10.391),(10.659,10.887)):
        courses(g,[103.015,108.214,a,b],[-3.64,-2.69,-1.71,-.491],1.52,axis=0,mat=STONE,r=.041)
    # Stone ribs with stepped shoulders take the weight of the row above.
    for j,y in enumerate((-10.388,-7.471,-3.618,.702,3.984,7.677,10.692)):
        stone(g,103.043,108.31,y-.16,y+.16,-1.027,-.551,tint(CUT,.69),.035,detail=2)
        for x in (103.187,106.24):
            stone(g,x-.144,x+.145,y-.203,y+.203,-3.604,-.845,ROCK,.04,detail=3)
            stone(g,x-.368,x+.368,y-.224,y+.224,-1.278,-.856,CUT,.039,detail=2)
            stone(g,x-.56,x+.56,y-.207,y+.207,-1.162,-.932,STONE,.027,detail=2)
            stone(g,x-.149,x+.149,y-.216,y+.216,-2.95,-2.898,CLAY if j in (2,3) else JADE,.009)
    stone(g,105.97,108.432,-3.165,-1.274,-1.172,-.564,STONE,.021,detail=2)
    # Grouted jambs lap the hewn edge on both sides of the upper floor.
    for x,X in ((105.802,105.884),(106.383,106.451)):
        stone(g,x,X,5.611,6.98,-.678,1.054,ROCK,.009,detail=2)
    for y,Y in ((5.592,5.683),(6.896,6.981)):
        stone(g,105.842,106.407,y,Y,-.691,1.054,CUT,.011,detail=2)


def build(lib):
    for name,sculpt,seed in (('SM_FreightStair',flight,7457),('SM_Undercroft',street,3122)):
        g=Yard(seed);sculpt(g);g.emit(lib,name)
