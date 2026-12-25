"""Glass Row. Local metres. Lay each room around a real aisle, not a facade.

The long street and its three returned bays close against the glass stair.
The public and working sides of the market share the same worn openings.
A lens can be changed without taking down the masonry underneath it.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets, block
from cistern import Yard, tint, STONE, CUT, ROCK, SLIP, OXIDE, CLAY


# East faces the pressure works. The last flags meet the comb on GlassTurn.
BAYS = (22.75, 41.16, 60.22, 84.50, 102.12)
MARKET = (26.70, 57.60, -15.65, -9.32, 3.01, 3.29)
STREET = (22.75, 102.12, -13.10, -10.60, 3.12, 3.38)
HOUSE = (73.45, 83.75, -16.36, -13.10, 3.32, 3.64)
OVEN = (95.96, 99.94, -16.46, -13.10, 3.15, 3.45)
HEAT_DOORS = ((76.34,77.82),(78.08,80.89),(81.19,82.65))
BAKE_DOOR = ((96.31,99.55),)
CUTS = (34.63,46.19)
ASH = (.088, .092, .081, .1)
GRIT = (.122, .131, .131, .1)
LIME = (.372, .348, .287, .3)
BLUE = (.065, .18, .18, .7)
OCHRE = (.316, .195, .087, .5)
PLASTER = (.276, .241, .191, .3)


def bed(g, x, X, y, Y, z, Z, mat=ASH):
    assert X>x and Y>y and Z>z
    g.skin([[(x,y,h),(X,y,h),(X,Y,h),(x,Y,h)] for h in (z,Z)],mat,[[.68],[.95]],soft=0.)


def cut(g, x, X, y, Y, z, Z, mat, r=.009, sole=False, broad=False):
    """Hewn arris with chipped corners. A square, deep foot holds the joint."""
    r=min(r,(X-x)*.12,(Y-y)*.12,(Z-z)*.21)
    assert r>0.,(x,X,y,Y,z,Z)
    bevel=g.r.uniform(1.0,1.94,4)*r
    loose=g.r.uniform(.04,.32,8)
    def lip(m):
        a,b,c,d=bevel
        return np.array([[x+a,y+m],[X-b,y+m],[X-m,y+b],[X-m,Y-c],
                         [X-c,Y-m],[x+d,Y-m],[x+m,Y-d],[x+m,y+a]])
    def ring(p,h):
        return np.column_stack((p,np.broadcast_to(h,8)))
    rings=[ring(lip(r*.58),z),ring(lip(0.),z+r),ring(lip(r*.045),Z-r*(1.1+loose))]
    shade=[np.full(8,.67),np.full(8,.82),g.r.uniform(.80,1.,8)]
    up=lip(r*.80)
    rings.append(ring(up,Z-r*loose*.33));shade.append(g.r.uniform(.96,1.12,8))
    if sole:
        centre=np.array([(x+X)*.5,(y+Y)*.5]);pad=centre+(up-centre)*.71
        along=abs(pad[:,1]+11.85)
        if broad:
            along=np.minimum(along,abs(pad[:,1]+13.56))
            for crossing in CUTS:along=np.minimum(along,abs(pad[:,0]-crossing))
        path=np.exp(-(along/.58)**2)
        rings.append(ring(pad,Z-.0021*path))
        shade.append(.95+.092*path+.034*np.sin(pad[:,0]*8.1+pad[:,1]*3.2))
    g.skin(rings,mat,shade,soft=.19 if sole else .35)


def joints(g, a, b, span):
    n=max(1,round((b-a)/span));v=np.linspace(a,b,n+1)
    v[1:-1]+=g.r.uniform(-.18,.18,n-1)*(b-a)/n
    return zip(v,v[1:])


def lay(g, x, X, y, Y, broad):
    # The course near each drain is made of smaller replacement flagstones.
    bed(g,x,X,y,Y,-.02,.306)
    edges=np.linspace(y,Y,1+max(2,round((Y-y)/.70)))
    for i,(l,r) in enumerate(zip(edges,edges[1:])):
        size=(1.03 if broad else .89)*(.84 if i%2 else 1.)
        for a,b in joints(g,x,X,size):
            mat=GRIT if i%2 else STONE
            if g.r.random()<.14:mat=g.r.choice([CUT,ASH,PLASTER])
            cut(g,a+.004,b-.004,l+.003,r-.003,.19,.32-g.r.uniform(.0,.0013),
                tint(mat,g.r.uniform(.86,1.15)),.008,True,broad)


def wall(g, x, X, face, back, h, style, *, cross=False, bottom=.304, relief=.076):
    """Coursed facing plus backing. Reverse the joint order on the work side."""
    sign=1 if back>face else -1
    def fill(a,b,d,D):
        v,w=sorted((face+sign*d,face+sign*D))
        return (v,w,a,b) if cross else (a,b,v,w)
    depth=abs(back-face)
    bed(g,*fill(x,X,relief*.68,depth),bottom,h,ROCK)
    levels=[bottom]+[t for t in (.63,1.065,1.211,1.77,2.38,2.705) if bottom+.08<t<h-.08]+[h]
    for z,Z in zip(levels,levels[1:]):
        belt=abs(z-1.065)<.001
        for a,b in joints(g,x,X,.48 if belt else g.r.uniform(.83,1.32)):
            if belt:mat=style if g.r.random()>.085 else SLIP
            elif z<.63:mat=GRIT
            elif z<1.065:mat=CUT if g.r.random()>.32 else STONE
            else:mat=LIME if style==OCHRE else PLASTER if style==BLUE else STONE
            lose=g.r.uniform(.001,.009) if not belt else 0.
            cut(g,*fill(a+.002,b-.002,lose,relief),z+.001,Z-.003,
                tint(mat,g.r.uniform(.85,1.09)),.006 if belt else .014)


def head(g, a, b, crown, style):
    # Cambered, open all the way through. The little side doors borrow
    # the spring from the broad middle arch; don't fill behind the key.
    wide=b-a>2.;rise=.30 if wide else .127
    split=np.linspace(a,b,14 if wide else 8)
    for i,(l,r) in enumerate(zip(split,split[1:])):
        L,R=l+.0016,r-.0016
        def segment(u,v,floor,tall):
            z,Z=2.58+rise*np.sin((np.array([u,v])-a)*np.pi/(b-a))
            bottom=[(u,-13.10,z+floor),(v,-13.10,Z+floor),(v,-12.916,Z+floor),(u,-12.916,z+floor)]
            return [bottom,[(x,y,h+tall if tall else crown)for x,y,h in bottom]]
        g.skin(segment(l,r,.111,0.),STONE,[[.68],[.79]],soft=.05)
        material=SLIP if i==len(split)//2-1 else style if i%3==0 else CUT
        g.skin(segment(L,R,0.,.122),material,[[.93],[1.]],soft=.12)
    for x,X in ((a-.112,a),(b,b+.112)):
        for z,Z,mat in ((.306,.553,GRIT),(.554,2.388,LIME),(2.390,2.612,style)):
            cut(g,x,X,-13.10,-12.918,z,Z,mat,.012)


def side(g, a, b, north):
    # Open spans have their own returns: never lay a continuous wall and
    # punch holes with invisible collision. Each back lane has two exits.
    x,X,y,Y,h,roof=STREET
    face,back=(-10.79,Y) if north else (-12.934,y)
    doors=[(MARKET[0],MARKET[1])]
    if not north:doors.extend([*HEAT_DOORS,*BAKE_DOOR,(100.31,101.94)])
    at=a
    for s,e in doors+[(b,b)]:
        if e<=a or s>=b and s!=b:continue
        if at<min(s,b):wall(g,at,min(s,b),face,back,h,BLUE if north else CUT)
        if not north and 70.<s<100. and a<s<b:head(g,s,e,h,OCHRE if s>90. else BLUE)
        at=max(at,e)
    if at<b:wall(g,at,b,face,back,h,CUT)
    if north:
        # Narrow returns, with real stone behind the removable blind panel.
        if a==x:wall(g,y,Y,22.968,x,h,GRIT,cross=True)
        if b==X:wall(g,y,Y,101.94,X,h,BLUE,cross=True,relief=.064)
    for zone in (MARKET,HOUSE,OVEN):
        s,e,l,r,top,_=zone
        start,end=max(a,s),min(b,e)
        if start>=end or (north and zone!=MARKET):continue
        style=OCHRE if zone==OVEN else BLUE if zone==HOUSE else GRIT
        face,back=(r-.169,r) if north else (l+.19,l)
        wall(g,start,end,face,back,top,style)
        low,high=(Y,r) if north else (l,y)
        if start==s:wall(g,low,high,s+.189,s,top,style,cross=True)
        if end==e:wall(g,low,high,e-.183,e,top,style,cross=True)
        if not north and zone!=MARKET:
            slots=BAKE_DOOR if zone==OVEN else HEAT_DOORS
            pos=s
            for u,v in (*slots,(e,e)):
                wall(g,pos,u,y-.094,y,top,style,relief=.056)
                if u<v:bed(g,u,v,y-.093,y,h-.05,top,style)
                pos=v


def counter(g, a, b):
    # Vary counter lengths by trade. Thin seams between the stones carry
    # through to the returns. Queues go on the wide side, staff on the other.
    posts=(29.56,32.36,33.66,35.60,38.67,40.86,44.01,45.21,47.17,51.58,54.64)
    # The short turnbacks carry sorting trays. A missing pair of spans
    # lets a carrier cross the counter line without going round the hall.
    for i,(left,right) in enumerate(zip(posts,posts[1:])):
        x,X=max(a,left),min(b,right)
        if x>=X:continue
        if any(left<c<right for c in CUTS):
            cut(g,x-.065,X+.065,-11.24,-10.65,2.61,2.746,BLUE if i==2 else CLAY,.017)
            for c in (left+.31,right-.31):
                cut(g,c-.085,c+.085,-11.229,-10.69,2.57,2.698,SLIP,.011)
            continue
        z=(1.194,1.10,0.,1.231,1.201,1.177,.987,0.,1.14,1.254)[i]
        bed(g,x,X,-11.175,-10.751,.307,z-.097)
        for s,e in joints(g,x,X,.62):
            cut(g,s+.003,e-.003,-11.197,-10.729,.326,z-.108,
                tint((STONE,CLAY,GRIT)[i%3],g.r.uniform(.80,1.09)),.014)
        for s,e in joints(g,x,X,1.42):
            cut(g,s+.002,e-.002,-11.253,-10.68,z-.11,z,SLIP if i in (0,6) else CUT,.013)
        if i in (0,3,5,8,9) and X-x>1.3:
            # A lip on the working side, interrupted at the receiving hand.
            cut(g,x+.082,X-.48,-10.755,-10.667,z-.022,z+.093,BLUE if i%2 else CLAY,.009)
        if i in (1,6):
            for u in (left+.14,right-.14):
                cut(g,u-.03,u+.03,-11.17,-10.77,z-.029,1.964,OXIDE,.009)
            cut(g,left+.102,right-.102,-11.21,-10.705,1.897,1.957,CLAY,.01)
    for i,pos in enumerate(posts):
        if not a<=pos<b:continue
        cut(g,pos-.064,pos+.064,-11.172,-10.757,.317,2.892,ASH,.014)
        cut(g,pos-.093,pos+.093,-11.235,-10.697,2.42,2.505,BLUE if i%3 else OCHRE,.008)
        cut(g,pos-.10,pos+.10,-11.238,-10.69,2.742,3.018,CUT,.018)


def soffit(g, a, b, y, Y, h, H, market):
    bed(g,a,b,y,Y,h,H)
    for s,e in joints(g,a,b,1.21):
        cut(g,s+.003,e-.003,y+.001,Y-.001,h-.051,h+.095,
            tint(PLASTER if market else CUT,g.r.uniform(.83,1.07)),.014)
    # A shallow cambered rib cut from a stack of wedges. Its feet finish
    # against the wall, not over the emitting surfaces in the centre.
    edges=np.linspace(y+.06,Y-.06,10)
    occupied=market or y< -13.11
    n=max(1,round((b-a)/(4.32 if occupied else 3.49)))
    for j in range(n):
        at=a+(j+(.34,.67,.40,.48)[j%4])*(b-a)/n
        height=(.36,.274,.32)[j%3] if not occupied else .392
        for i,(u,v) in enumerate(zip(edges,edges[1:])):
            heights=h-height+.213*np.sin(np.pi*(np.array([u,v])-y)/(Y-y))
            rings=[]
            for k in (0,1):
                lo,hi=heights if not k else (h+.037,h+.037)
                rings.append([(at-.098,u+.002,lo),(at+.098,u+.002,lo),
                              (at+.098,v-.002,hi),(at-.098,v-.002,hi)])
            g.skin(rings,tint(CUT if i!=4 else SLIP,g.r.uniform(.88,1.12)),[[.94],[.62]],soft=.06)


def zones(a,b):
    for i,zone in enumerate((MARKET,HOUSE,OVEN)):
        x,X,y,Y,h,H=zone
        if min(b,X)>max(a,x):yield (max(a,x),min(b,X),y,Y,h,H,i==0)
    x,X,y,Y,h,H=STREET
    for first,last in ((x,MARKET[0]),(MARKET[1],X)):
        if min(b,last)>max(a,first):yield (max(a,first),min(b,last),y,Y,h,H,False)


def surface(lib):
    shader=(Path(__file__).parent/'shaders'/'row_stone.hlsl').read_text(encoding='ascii')
    lib.material('M_RowStone',block('Ground basalt / burnt slip / worked lime',shader,
        'Albedo Nrm Rough Spec Cavity',Source='Vertex',Family='Alpha',Point='Original',Seat='UV',
        Flecks='T_Patch',Lava='T_Dolerite',LavaN='T_DoleriteN',SandN='T_SandN',Spill='T_MarketSpill',Pecked='T_Pecked',Station='V:-544,-785,-12.5'))


def build(lib):
    surface(lib)
    for i,(a,b) in enumerate(zip(BAYS,BAYS[1:]),1):
        floor,north,south,sky=(Yard(7721+i*31+j) for j in range(4))
        for x,X,y,Y,h,H,market in zones(a,b):
            lay(floor,x,X,y,Y,market)
            soffit(sky,x,X,y,Y,h,H,market)
        side(north,a,b,True);counter(north,a,b);side(south,a,b,False)
        for name,g in [('Flags',floor),('North',north),('South',south),('Soffit',sky)]:
            g.emit(lib,'SM_Row'+name+str(i),'M_RowStone')


if __name__=='__main__':
    out=Assets(sys.argv[1]);build(out);out.commit()
