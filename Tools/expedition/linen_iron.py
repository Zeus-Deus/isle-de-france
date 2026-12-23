"""Joinery of the hot cupboard. Dimensions in metres about the live slide."""
import numpy as np
from hardware import Kit
from assets import mesh

ORIGIN = np.array([106.65, -5.50, 0.])
IRON = ('393a36', .59, .54, .58)
BLACK = ('242624', .73, .31, .49)
SCALE = ('41554f', .63, .28, .71)
TIN = ('aaa68f', .44, .68, .39)
RUB = ('be9058', .39, .52, .43)
BRASS = ('866036', .51, .65, .56)
PIPE = ('8d5137', .52, .54, .63)
WOOD = ('714634', .67, .0, .66)
BEECH = ('ba8755', .56, .0, .51)
ASH = ('827b6a', .9, .0, .4)


def bar(k, centre, size, colour, cut=.003, axis=None, turn=None):
    """Plane along the stock, clipping the four long edges. Flat normals at cuts."""
    if axis is None:
        axis = int(np.argmax(size))
    u, v, w = np.roll(np.eye(3), -axis-1, axis=0)
    a, b, d = np.roll(size, -axis-1) * .5
    r = min(cut, .72 * min(a, b))
    xy = np.array([(-a+r,-b), (a-r,-b), (a,-b+r), (a,b-r),
                   (a-r,b), (-a+r,b), (-a,b-r), (-a,-b+r)])
    rim = centre + xy @ np.array([u,v])
    first = len(k.parts)
    fan = np.array([(0,i,i+1) for i in range(1,7)])
    for s in (-1,1):
        k.add(rim+s*d*w, fan if s>0 else fan[:,::-1], colour, xy*4)
    p = np.stack((rim-d*w, np.roll(rim,-1,0)-d*w, np.roll(rim,-1,0)+d*w, rim+d*w),1)
    t = (np.arange(8)[:,None]*4 + [0,1,2,0,2,3]).reshape(-1,3)
    uv = np.zeros((8,4,2))
    uv[:,1:3,0] = np.linalg.norm(p[:,1]-p[:,0],axis=1)[:,None]*5
    uv[:,2:,1] = d*2.7
    k.add(p,t,colour,uv,density=np.repeat([.96,1.27,1.,1.16,1.,1.28,.94,1.13],4))
    if turn:
        k.turn(np.asarray(centre), turn, first)


def rod(k, path, r, colour, n=10, steps=1):
    """Close both ends and split the cap normals from the bent side wall."""
    k.cord(path, r, colour, n=n, s=steps)
    p,t,uv,*_ = k.parts[-1]
    uv[:,1] *= np.linalg.norm(np.diff(path,axis=0),axis=1).sum() * 3 / (len(path)-1)
    rim = p.reshape(-1,n+1,3)
    angle = np.arange(n)*2*np.pi/n
    cap = np.column_stack((np.cos(angle),np.sin(angle))) * .22
    fan = np.array([(0,i,i+1) for i in range(1,n-1)])
    k.add(rim[0,:n].copy(),fan[:,::-1],colour,cap)
    k.add(rim[-1,:n].copy(),fan,colour,cap)


def pin(k,x,y,z,r=.008,c=BRASS):
    rod(k,[(x+.006,y,z),(x-.003,y,z)],r,c,14 if r>.01 else 10)


def handle(k, x, y, z, live):
    # The cheeks carry the pull load; the worn spindle stops short of both flares.
    for s in (-1,1):
        h = z+s*.135
        bar(k,(x-.001,y,h),(.016,.068,.096),IRON,.013,axis=0)
        pin(k,x-.009,y,h+s*.031,.008,TIN if live and s==1 else BRASS)
        rod(k,[(x,y,h),(x-.034,y,h),(x-.059,y,h-s*.008),
               (x-.072,y,h-s*.022),(x-.073,y,h-s*.05)],.012,BRASS,22 if live else 14,4 if live else 3)
        # The edge under the thumb is cleaner than the field beside the bolt.
        p,_,_,_,c = k.parts[-3]
        shine = np.clip((x-.027-p[:,0])*24,0,1)*np.clip(.6+37*(p[:,1]-y),0,1)
        c[:,:3] *= (.78+.85*shine[:,None])
        c[:,3] -= .16*shine
        rod(k,[(x-.073,y,z+s*.108),(x-.073,y,z+s*.084)],.019,IRON,24 if live else 14)
    if not live:
        rod(k,[(x-.073,y,z-.09),(x-.073,y,z+.09)],.016,WOOD,16)
    else:
        # Stained end grain beneath the ferrules. The polish drifts to one side.
        for h in (-.087,.083):
            rod(k,[(x-.073,y,z+h),(x-.073,y,z+h+.004)],.0195,RUB,24)
        q = np.linspace(-1.,1.,41)
        radius = .0161+.0038*(1.-q*q)+.00054*np.cos(q*8)
        # Two shallow grooves survive where the old whipping came off.
        radius -= .0012*np.exp(-((abs(q)-.8)/.039)**2)
        rod(k,[(x-.073,y,z-.086),(x-.073,y,z+.086)],radius,BEECH,48,40)
        p,_,_,_,c = k.parts[-3]
        h = (p[:,2]-z)/.086
        theta = np.arctan2(p[:,1]-y,p[:,0]-x+.073)
        grain = np.cos(18*theta+1.9*h)+.7*np.sin(7*theta-2*h)
        wear = np.clip((x-.067-p[:,0])*41,0,1)*np.exp(-((h+.08)/.59)**4)
        # The hand has gone through the dark finish, except in the two
        # rebates. A dark split stops before the centre of the spindle.
        split = np.exp(-((theta-2.55-.16*h)/.095)**2-((h-.46)/.34)**4)
        c[:,:3] *= (.32+.85*wear+.088*grain)[:,None]
        c[:,:3] *= (1.-.72*split-.57*np.exp(-((abs(h)-.8)/.046)**2))[:,None]
        c[:,3] = .68-.31*wear+.043*grain


def stile(k,x,y,w,colour,level,live):
    """Shallow field worked into the pull stile, not another facing box.
    Mill the finger hollow in the same piece; polish across its grain.
    """
    nx,nz = (42,62) if live else (15,32)
    width = w/2
    half = .0245
    cut = .006
    line = np.linspace(width-cut,-width+cut,nx+1)
    edge = [(half-cut,-width),(half,-width+cut),(half,width-cut),
            (half-cut,width),(-half+cut,width)]
    rim = np.array([(-half,q) for q in line]+[(-half+cut,-width)]+edge)
    height = np.linspace(-3.221,-1.329,nz+1)
    p = np.zeros((len(rim),len(height),3))
    p[:,:,:2] = rim[:,None]+[x,y]
    p[:,:,2] = height
    a = line[:,None]/width
    h = height[None,:]-level
    field = np.clip((.83-abs(a))*12.,0,1)*np.clip((.77-abs(h))*27.,0,1)
    field[:,[0,-1]] = 0
    hollow = np.exp(-(a/.44)**2-(h/.178)**4)
    grain = np.sin(28*a+1.3*np.sin(h*2.7+y*5)+6*y)+.46*np.cos(69*a-3*h+y*15)
    p[:nx+1,:,0] += field*(.0018+.0022*hollow+.00019*grain)
    # The panels are cut from different stocks; old water has risen from
    # the sockets. Don't carry grain across the two enamelled replacements.
    exposure = .93+.12*np.sin(a*9+y*32)+.078*grain
    if colour==SCALE:
        exposure = .91+.08*np.cos(a*4+10*h)
    damp = np.clip((-height-2.86)*3.2+.08*grain,0,1)
    rub = np.exp(-((a-.08)/.39)**2-((h+.013)/.137)**2)
    skin = np.ones(p.shape[:2]);skin[:nx+1] = exposure-.39*damp+.34*rub-.08*field
    skin[[0,nx]] *= 1.24
    skin[nx+1:] = np.array([1.13,.91,.77,.71,.83,1.21])[:,None]
    faces = mesh.grid(2,nz+1)
    for i in range(len(rim)):
        pair = [i,(i+1)%len(rim)]
        uv = np.stack(np.meshgrid([i,i+1],height,indexing='ij'),axis=-1)
        uv *= [.104,.58]
        k.add(p[pair],faces,colour,uv,skin[pair])
    fan = np.array([(len(rim),i,(i+1)%len(rim)) for i in range(len(rim))])
    for i in [0,-1]:
        cap = np.vstack((p[:,i], [x,y,height[i]]))
        k.add(cap,fan if i else fan[:,::-1],colour,cap[:,:2]-[x,y])


def frame(k,y,x,w,colour,level,live=False):
    # Each horse stands on a sliding shoe, with an inverted keeper overhead.
    rear = .918
    length = rear-x
    mid = x+length/2
    stile(k,x,y,w,colour,level,live)
    bar(k,(rear,y,-2.275),(.042,.063,1.892),WOOD,.006)
    for z,side in [(-1.345,1),(-3.207,-1)]:
        bar(k,(mid,y,z),(length,.061,.05),WOOD)
        bar(k,(mid,y,z+side*.041),(length+.028,.03,.046),IRON)
        bar(k,(mid,y,z+side*.068),(length+.028,.10,.028),BRASS)
        bar(k,(x-.025,y,z-side*.049),(.007,w+.002,.124),SCALE,.008,axis=0)
        for s in (-1,1):
            pin(k,x-.029,y+s*(w/2-.022),z-side*.06,.009)
    front = x-.0245
    for s in (-1,1):
        bar(k,(front,y+s*(w*.5-.017),-2.273),(.009,.013,1.64),WOOD if live else BLACK)
    start = len(k.parts)
    handle(k,front,y,level,live)
    if not live:
        for p,*_ in k.parts[start:]:
            p[:] = [front,y,level]+(p-[front,y,level])*[.91,.84,.83]
    if live:
        # Polished drying sticks, seated right through the rear post. An open
        # stick below the hand towel leaves room to pin up another narrow strip.
        for z,r in [(-1.52,.016),(-2.645,.014),(-3.122,.013)]:
            rod(k,[(x,y,z),(rear+.0215,y,z)],r,BEECH,24)
            for ax in (x+.024,rear-.030):
                rod(k,[(ax-.003,y,z),(ax+.013,y,z)],r+.005,BRASS,16)
            pin(k,front,y,z,r*1.14,BRASS)
            pin(k,front-.004,y,z,r*.70,BEECH)
        for side in (-1,1):
            for z in (-1.418,-3.141):
                bar(k,(.173,y+side*.031,z),(.14,.009,.038),IRON)
                for ax in (.14,.219):
                    rod(k,[(ax,y+.03*side,z),(ax,y+.04*side,z)],.007,RUB)
        # Join the side plates to the corner tenons under the rails.
        for z in (-1.387,-3.17):
            bar(k,(.17,y,z),(.14,.059,.03),WOOD)
    else:
        for z in (-1.528,-1.89,-2.26,-2.644,-3.04):
            rod(k,[(x,y,z),(rear,y,z)],.014,BEECH,8)
            if abs(z-level)>.20:
                pin(k,front,y,z,.0085,BRASS)


def guides(k,y):
    for side in (-1,1):
        # Fixed side lips catch the wide foot of the T on either side of
        # the narrow neck. The rubbing face is flush with the lower shoe.
        for z in (-1.277,-3.275):
            up = z > -2
            s = 1 if up else -1
            bar(k,(.497,y+.065*side,z+s*.002),(.934,.022,.092),IRON)
            bar(k,(.497,y+.042*side,z-s*.026),(.934,.044,.014),BLACK)
            bar(k,(.497,y+.042*side,z+s*.024),(.934,.044,.020),TIN,.0015)
            pin(k,.030,y+.065*side,z,.006,RUB)


def heater(k):
    # Copper headers with soldered cuffs behind the tilting screen.
    for z in (-1.595,-2.907):
        rod(k,[(.246,.903,z),(.246,1.394,z)],.043,PIPE,14)
        for y in (.923,1.366):
            rod(k,[(.246,y-.014,z),(.246,y+.014,z)],.051,TIN,12)
    for j in range(6):
        y = .96+.075*j
        rod(k,[(.246,y,-2.89),(.246,y,-1.61)],.022,PIPE,10)
        for z in (-2.851,-1.652):
            rod(k,[(.246,y,z-.021),(.246,y,z+.021)],.032,BRASS,10)
    for y in (.899,1.401):
        bar(k,(.187,y,-2.277),(.211,.038,2.1),BLACK)
    for z in (-1.862,-2.496):
        bar(k,(.166,1.15,z),(.042,.499,.033),IRON)
    for j,z in enumerate(np.linspace(-3.139,-1.407,19)):
        # A knocked vane and its unpainted neighbour above the hot return.
        angle = {2:35,3:28,16:19}.get(j,23)
        bar(k,(.118,1.15,z),(.018,.493,.073),IRON if j==3 else SCALE,.003,turn=(0,angle,0))
        p,_,_,_,c = k.parts[-1]
        c[:,:3] *= (.68+.28*min(1,j/6)+.13*(p[:,2]>z))[:,None]
    # Short, cooled solder bead on the side of the replaced ferrule.
    rod(k,[(.194,.921,-2.897),(.194,.924,-2.911),(.199,.924,-2.926),
           (.207,.921,-2.94)],.0047,TIN,8,4)
    # A tipped-out grate on two trunnions, with the ash drawer ajar below it.
    bar(k,(.042,1.15,-3.364),(.221,.476,.048),IRON)
    bar(k,(-.065,1.15,-3.319),(.017,.499,.126),SCALE)
    for side in (-1,1):
        y = 1.15+side*.228
        bar(k,(.027,y,-3.263),(.033,.023,.228),BRASS,turn=(0,-18,0))
        rod(k,[(.055,y,-3.355),(.055,y+side*.043,-3.355)],.018,TIN)
    for j in range(6):
        bar(k,(.048-j*.0095,1.15,-3.33+j*.029),(.021,.455,.018),IRON)
    rng = np.random.default_rng(216)
    for j in range(41):
        x,y = rng.uniform([-.043,.934],[.119,1.365])
        r = rng.uniform(.009,.024)
        bar(k,(x,y,-3.341),(r*1.53,r*1.8,r),ASH if j%4 else BLACK,r*.31,
            turn=(12,13,rng.uniform(0,90)))


def case(k):
    bar(k,(.985,-.056,-2.296),(.043,2.89,2.36),BLACK)
    for y in (-1.538,1.446):
        bar(k,(.54,y,-2.294),(.937,.079,2.412),IRON,.009)
        bar(k,(.076,y,-2.297),(.075,.085,2.435),SCALE,.009)
        for z in (-3.453,-2.277,-1.18):
            pin(k,.038,y,z,.017,TIN)
    for z in (-1.159,-3.407):
        up = z > -2
        bar(k,(.518,-.046,z),(.938,2.919,.177 if up else .206),IRON,.008)
        bar(k,(.054,-.046,z),(.065,2.929,.142 if up else .171),SCALE,.006)
        for s in (-1,1):
            bar(k,(.028,-.046,z+s*.064),(.033,2.955,.021),BRASS if up else BLACK)
        for y in np.linspace(-1.42,1.336,13):
            pin(k,.021,y,z,.009)
    # Cap screws over the two cheeks of the heater.
    for y in (.886,1.396):
        bar(k,(.017,y,-1.159),(.015,.057,.118),IRON,.007,axis=0)
        pin(k,.010,y,-1.159,.013,TIN)
    # Socket the feet into the paving; scuff the kick plate at the active slot.
    for y in (-1.492,-.802,.007,.923,1.39):
        bar(k,(.468,y,-3.493),(.82,.137,.061),BLACK)
    bar(k,(.013,-.012,-3.406),(.024,.414,.094),BRASS)
    # Narrow exposed brass runs where a boot scraped the oxidised kick plate.
    for y,z,length in [(-.126,-3.42,.062),(-.076,-3.408,.027),(-.039,-3.4,.032),
                       (.006,-3.421,.073),(.041,-3.391,.058),(.11,-3.412,.024)]:
        bar(k,(.0012,y,z),(.0018,length,.003),RUB,.00046,turn=(12,0,0))
    for y in (-.18,.16):
        pin(k,.001,y,-3.406,.01,TIN)
    # A vacant pitch on the approach side lets the operator reach behind
    # the hanging leaf. The other horses have unequal depths of insertion.
    for y,x,w,col,h in [(-1.32,.132,.276,WOOD,-2.245),(-1.022,.109,.249,SCALE,-2.182),
                         (-.725,.201,.253,WOOD,-2.31),(-.397,.127,.258,WOOD,-2.215),
                         (.423,.162,.241,SCALE,-2.245),(.725,.102,.268,WOOD,-2.176)]:
        frame(k,y,x,w,col,h)
        guides(k,y)
    guides(k,0.)
    # Fixed heat baffle just inside the mouth. The live stile passes it
    # on the hot side; at rest it screens the private corner of the sheet.
    bar(k,(.541,.132,-2.272),(.85,.024,2.073),BLACK,.004)
    bar(k,(.119,.133,-2.272),(.024,.031,2.06),SCALE,.004)
    # A returned edge behind the closed stile makes a light trap without
    # touching the wood or cutting into the moving cloth envelope.
    bar(k,(.145,.116,-2.273),(.017,.036,1.854),IRON,.002)
    for z in (-1.382,-2.76,-3.141):
        pin(k,.107,.133,z,.007,TIN)
    heater(k)
    for y in (-.211,.222):
        rod(k,[(.876,y,-3.32),(.876,y,-1.23)],.029,PIPE,14)
        for z in (-1.41,-2.84):
            rod(k,[(.876,y,z-.013),(.876,y,z+.013)],.036,TIN,12)


def build(lib):
    fixed, live = Kit(), Kit()
    case(fixed)
    frame(live,0.,.106,.215,('955935',.59,0.,.69),-2.216,True)
    for kit,name in [(fixed,'SM_FreightDryer'),(live,'SM_FreightHorse')]:
        for p,*_ in kit.parts:
            p += ORIGIN
        kit.write(lib,name)
