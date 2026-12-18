"""Windward survey equipment. Local metres, forward X, starboard Y, up Z."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from assets import Assets, block, mesh
from hardware import Kit, srgb
from pathlib import Path


# Thin two-sided scattering; folded allowances absorb more of the backlight.
NYLON = """
float2 rip = Chart * 136.;
float2 fw = max(fwidth(rip), .001);
float2 bands = (1.-smoothstep(.032, .032 + fw, abs(frac(rip)-.5))) * saturate(1.-fw);
float thread = max(bands.x, bands.y);
float3 scuff = Texture2DSample(Fibre,FibreSampler,Chart * 3.2).rgb - .5;
float2 twist = Texture2DSample(Fibre,FibreSampler,Chart * 17.4).gb - .5;
float3 dye = Pigment.rgb*(1. + dot(scuff,float3(.063,.043,.028)) - .084*thread);
LightThrough = dye * Transmission * float3(1.,.945,.84);
Cavity = .74 + .26*Transmission;
Rough = clamp(.557 + .12*thread + .175*scuff.r + .082*(1.-Transmission),.4,.84);
Spec = .307;
Nrm = normalize(float3(scuff.rg*.115 + twist*.095,1.));
return saturate(dye);
"""


def cloth(lib, name, *motion):
    surface = block('Cross yarns / cut and doubled nylon', NYLON,
                    'Albedo Nrm Rough Spec Cavity LightThrough', Chart='UV',
                    Pigment='Vertex', Transmission='Alpha', Fibre='T_Patch')
    lib.material(name, surface, *motion, kind='leaves', double=True, instance=True)


HALF = 22
IVORY, GOLD, BORDER, RUST = 'f0e9d4', 'ebad47', '2d5457', 'c35d37'
# Sparse profile controls are interpolated before the membrane billow is added.
ROOF = PchipInterpolator([0., .012, .045, .115, .24, .33, .50, .72, .9, 1.],
                         [.042, .077, .109, .141, .157, .154, .123, .064, .018, 0.])
BELLY = PchipInterpolator([.05, .09, .16, .29, .45, .64, .83, 1.],
                          [-.018, -.016, -.013, -.004, .006, .012, .006, 0.])


def frame(s):
    """Section origins and local radial direction on the arched span."""
    y = 5.57*(s - .091*s**3 - .078*s**7)
    z = 6.72 - 1.26*s*s - .96*s**4
    dy = 5.57*(1. - .273*s*s - .546*s**6)
    dz = -2.52*s - 3.84*s**3
    length = np.hypot(dy, dz)
    chord = 2.76*np.sqrt(1.-.969*s*s)
    return y, z, -dz/length, dy/length, chord


def membrane(cell, top):
    # Extra samples on the stitch lines keep the dark rib ghosts narrow.
    f = np.array([0., .018, .046, .104, .187, .29, .40, .5, .60, .71,
                  .813, .896, .954, .982, 1.])[:, None]
    s = (cell+f)/HALF
    s = s+.075*(s-s**5)+.028*(s-s**13)
    y, z, ny, nz, chord = frame(s)
    bulge = 4*f*(1.-f)
    cut = .181 + .177*s**2 + .325*s**6
    # Double pinstripe sweeps with the bias of the panel, not the world axes.
    stops = [.077, cut-.046, cut-.027, cut-.010, cut, .84, .977, .994, 1.]
    counts = [6, 1, 1, 1, 21, 7, 2, 1]
    swatches = [GOLD, 'f8cf78', BORDER, IVORY, IVORY, IVORY, 'ded5bc', RUST]
    if abs(cell+.5)>20:
        swatches[4:7] = [GOLD, RUST, RUST]
    elif abs(cell+.5)>19:
        swatches[4:7] = [BORDER, BORDER, BORDER]
    elif 15<abs(cell+.5)<17:
        swatches[5:7] = [GOLD, GOLD]
    elif cell in (-14,-12):
        swatches[5:7] = [RUST, RUST]
    cuts = [0]+list(np.cumsum(counts))
    u = np.concatenate([a+(b-a)*np.arange(n)[None,:]/n+0*s
                        for a,b,n in zip(stops,stops[1:],counts)]+[1.+s*0],axis=1)
    height = ROOF(u) if top else BELLY(u)
    if top:
        nose = np.array([.017,.012,.008,.003,.0006,0.,.0009,.003,.007,.012,.021,.036,.055])
        crown = np.array([.006,.010,.015,.022,.031,.042,.053,.061,.071,.077,
                          *ROOF(nose[10:])])
        extra = len(nose)
        u = np.c_[nose+s*0,u]
        height = np.c_[crown+s*0,height]
        cuts[1:] = [i+extra for i in cuts[1:]]
    # A shallow arc between load seams becomes twin scallops at the miniribs.
    taper = np.clip((1.-u)/.14, 0., 1.)
    fullness = bulge*(1.-.76*(1.-taper)*bulge**4)
    pressure = .020*(1.-.64*s*s)*fullness*(1.-.48*u+.074*np.sin(8*u))*np.sqrt(taper)
    wave = np.sin(45*u+6*f+cell)*np.sin(5.5*u-1.6*cell)
    pucker = .0032*bulge*np.sin(21*f+3*u+cell)*np.exp(-7*u)
    scallop = .016*bulge*np.exp(-19*u)*(1.-s**4)
    if top:
        roll = np.clip((height-.006)/.071, 0., 1.)
        pressure = pressure*(2*roll-1)
        u = u - scallop/chord
    else:
        pressure = -pressure
        u = u - .008*bulge*np.exp(-30*(u-.077))
    # Lash points draw the lower seams down into little fans.
    strain = np.zeros_like(height)
    if not top:
        for rib, edge in ((cell, f), (cell+1, 1.-f)):
            if abs(rib)%2 == 1:
                for col in (4, 15, 23, 36):
                    strain += np.exp(-((u-u[:,col:col+1])/.036)**2 - 7.*edge)
    h = height*chord + pressure + taper*(.0028*wave*bulge + pucker - .015*strain)
    h += chord*(.43-u)*(.027-.048*s*s)
    x = .145 - .46*s*s + chord*(.43-u)
    x -= .015*bulge*(.8+.2*np.sin(cell*2.7))*np.clip((u-.91)/.09,0.,1.)
    points = np.stack((x,y+h*ny,z+h*nz),axis=-1)
    uv = np.stack((5.56*s+0*u, u*chord),axis=-1)
    seam = np.exp(-29*np.minimum(f,1.-f))
    shade = (1.-.228*seam-.20*strain+.028*wave)*(.973+.027*np.cos(cell*3.9))
    shade[:,0] *= .86
    shade[:,1] *= .94
    shade[:,-1] *= .63
    trans = .84 - .37*seam - .2*strain - .14*(u<.13)
    return points, uv, shade, trans, cuts, swatches


def skin(kit, panel, top):
    p, uv, shade, trans, cuts, swatches = panel
    for i, colour in enumerate(swatches):
        sl = slice(cuts[i], cuts[i+1]+1)
        v = p[:,sl]
        t = mesh.grid(*v.shape[:2])
        c = shade[:,sl,None]*srgb(colour)
        rgba = np.c_[c.reshape(-1,3), trans[:,sl].ravel()]
        kit.add(v, t if top else t[:,::-1], (rgba,np.zeros((len(rgba),2))), uv[:,sl])


def baffle(kit, upper, lower, end):
    # Seen edge-on through the open mouths. Close the last few mouths at each tip.
    n = len(upper)-len(lower)
    # A fan from the lower hem to the rolled nose, followed by the rib web.
    tri = [[i,i+1,n+1] for i in range(1,n)]
    border = [0,n+2,n+3,n+4,n+5,n+6,n+1]
    tri.extend([a,1,b] for a,b in zip(border,border[1:]))
    line = upper[0]+np.array([.16,.38,.50,.62,.84])[:,None]*(lower[0]-upper[0])
    web = np.stack((upper[n:], lower),axis=1)
    v = np.vstack([upper[:n+1],lower[0],line])
    dye = ('927145' if not end else RUST, .22,0.,0.)
    winding = -1 if end and upper[0,1]>0 else 1
    kit.add(v,np.asarray(tri)[:,::winding],dye,v[:,[0,2]])
    faces = mesh.grid(len(web),2)
    # Weld the upper/lower trailing pair down to one point.
    k = 2*len(web)-4
    faces = np.vstack((faces[:-2], [k,k+2,k+1]))
    web = web.reshape(-1,3)[:-1]
    kit.add(web,faces[:,::winding],dye,web[:,[0,2]])


def collar(kit, roof, floor, narrow):
    # The doubled lip closes down into a V at each end of the opening.
    half = np.array([0.,0.,.16,.30,.367,.401,.413,.418,.413,.401,.367,.30,.16,0.,0.])
    if narrow:
        half *= .77
    centre = (roof+floor)*.5
    for sign,colour in ((1,'e7a340'),(-1,'d68a36')):
        low = centre+sign*half[:,None]*(roof-floor)
        high = roof if sign==1 else floor
        g = np.array([0.,.24,.68,1.])[None,:,None]
        lip = low[:,None]*(1.-g)+high[:,None]*g
        uv = np.stack(np.broadcast_arrays(np.linspace(0,.25,len(lip))[:,None],g[0,:,0]*.05),axis=-1)
        tri = mesh.grid(len(lip),4)
        kit.add(lip,tri if sign>0 else tri[:,::-1],(colour,.31,0.,0.),uv,
                np.tile([.37,.81,.98,.89],len(lip)))


def wing(lib):
    hull = Kit()
    ribs = {}
    for i in range(-HALF,HALF):
        roof, floor = membrane(i,True), membrane(i,False)
        skin(hull,roof,True)
        skin(hull,floor,False)
        top, bottom = roof[0], floor[0]
        ribs[i] = bottom[0]
        if abs(i)<=HALF-3 or i==-HALF:
            baffle(hull,top[0],bottom[0],i==-HALF)
        if i==HALF-1:
            baffle(hull,top[-1],bottom[-1],True)
        if abs(i+.5)>HALF-3:
            g = np.array([0.,.16,.38,.50,.62,.84,1.])[None,:,None]
            cap = top[:,:1]*(1.-g)+bottom[:,:1]*g
            hull.add(cap,mesh.grid(len(cap),7)[:,::-1],(RUST,.38,0.,0.),cap[:,:,[1,0]])
        else:
            collar(hull, top[:,0], bottom[:,0], i%2)
    hull.write(lib,'SM_SailWing','M_SailLawn')
    return ribs


# Finish channels follow the survey hardware atlas: roughness, metal, grain.
ALLOY = ('b2b9b9', .29, .89, .26)
OXIDE = ('68716f', .38, .79, .29)
RUBBER = ('282e30', .68, 0., .41)
INK = ('273438', .75, .0, .96)
TURMERIC = ('d98c31', .68, 0., .96)
BINDINGS = ('cd5638', '458692', 'd4b989', 'd79a33')


def braid(colour):
    return (colour,.71,0.,.92)


def tape(kit, path, width, thick, face, colour, piping, steps=32, tack=None):
    """Flat webbing: rounded woven selvage and an optional contrasting bar tack."""
    path = np.asarray(path)
    distance = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    spline = CubicSpline(distance,path)
    u = np.linspace(0.,distance[-1],steps+1)
    along = mesh.unit(spline(u,1))
    across = mesh.unit(np.cross(face,along))
    outward = np.cross(along,across)
    centre = spline(u)
    cross = np.array([[-1.,0.],[-.968,-.68],[-.90,-1.],[-.78,-1.],[-.7,-.85],
                      [.7,-.85],[.78,-1.],[.90,-1.],[.968,-.68],[1.,0.],
                      [.968,.68],[.90,1.],[.78,1.],[.70,.85],[-.70,.85],
                      [-.78,1.],[-.90,1.],[-.968,.68],[-1.,0.]])
    v = centre[:,None]+.5*(width*across[:,None]*cross[None,:,0:1]+
                            thick*outward[:,None]*cross[None,:,1:2])
    uv = np.stack(np.broadcast_arrays(u[:,None],np.linspace(0,2.*width,len(cross))[None,:]),axis=-1)
    colours = np.where((abs(cross[:,0])>=.78)[:,None],srgb(piping),srgb(colour))
    colours = np.tile(colours,(len(u),1))
    kit.add(v, mesh.grid(len(u),len(cross))[:,::-1],
            (np.c_[colours,np.full(len(colours),.716)],np.tile([0.,.963],(len(colours),1))),uv*8.)
    if tack:
        for start in (.19,.74):
            pos = np.linspace(start,start+.072,14)*distance[-1]
            tangent = mesh.unit(spline(pos,1))
            span = mesh.unit(np.cross(face,tangent))
            normal = np.cross(tangent,span)
            line = spline(pos) + normal*(.437*thick) + span*(width*.31*(-1.)**np.arange(14))[:,None]
            # Individual tight turns instead of interpolating across a fold.
            for a,b in zip(line,line[1:]):
                kit.cord([a,b],.00037,braid(tack),n=5,s=1)


def local(side, x, y, z):
    return np.array([x,y*side,z])


def link(kit, o, across, height, radius, finish):
    t = np.linspace(0,2.*np.pi,15)[:,None]
    oval = o + np.cos(t)*across + np.sin(t)*[0.,0.,height]
    kit.cord(oval,radius,finish,n=12,s=3)


def risers(gear, side):
    seat = local(side,.27,.305,-.04)
    transverse = local(side,.79,-.613,0.)
    facing = local(side,-.613,-.79,0.)
    up = np.array([0.,0.,1.])
    # The padded toggle turns out of the flat tape, leaving the grip clear.
    loop = [seat + x*transverse + z*up for x,z in
            [(0.,.128),(-.029,.085),(-.060,.032),(-.063,.009),(-.046,0.),
             (0.,0.),(.046,0.),(.063,.009),(.060,.032),(.029,.085),(0.,.128)]]
    tape(gear,loop,.013,.0039,facing,GOLD,'96532c',68,'faf1c9')
    grip = [seat + x*transverse + z*up for x,z in
            [(-.053,.002),(-.031,0.),(0.,0.),(.031,0.),(.053,.002)]]
    gear.cord(grip,.011,INK,n=24,s=6,width=1.09)
    for sign in (-1,1):
        for i in range(3):
            x = sign*(.038+i*.0057)
            a = seat + transverse*x + up*(.00045*i)
            gear.shaft(a-.0014*transverse,a+.0014*transverse,.0123,TURMERIC if i==2 else RUBBER,n=18)
        cap = seat + (.0524*sign)*transverse + .002*up
        gear.shaft(cap-.001*sign*transverse,cap+.0027*sign*transverse,.0126,RUBBER,n=22)
        gear.shaft(cap+.0024*sign*transverse,cap+.0031*sign*transverse,.0065,OXIDE,n=12)
        gear.shaft(cap+.0030*sign*transverse,cap+.0037*sign*transverse,.0034,INK,n=9)
    for i in range(-5,6):
        a = seat + transverse*(i*.0059)
        gear.shaft(a-.0019*transverse,a+.0019*transverse,.01195,braid('364143'),n=16)
    # The concealed harness side of the web bundle runs behind the handle.
    base = seat - .054*transverse + .006*up - .003*facing
    gear.box(base,(.020,.016,.027),.004,INK,turn=(0,0,-side*38))
    gear.shaft(base+.006*facing,base+.009*facing,.0048,OXIDE,n=12)
    fork = local(side,.209,.375,.138)
    tape(gear,[base,local(side,.197,.365,.035),fork],.024,.0056,
         facing,'263338','547172',28,'d9b469')
    tops = []
    for j in range(3):
        head = local(side,.288-.061*j,.368+.008*j,.36-.018*j)
        origin = fork+transverse*(1-j)*.008
        mid = .53*origin+.47*head + (j-1)*.008*facing
        ribbon = BINDINGS[j]
        tape(gear,[origin,mid,head],.0165,.0044,facing,'222f33',ribbon,34,ribbon)
        o = head + up*.012
        link(gear,o,transverse*.0095,.015,.0021,ALLOY)
        pin = o+transverse*.0094
        gear.shaft(pin-.006*up,pin+.006*up,.00315,OXIDE,n=12,grip=.049)
        # Fold-back, colour coding and the two bright sewn tracer threads.
        tape(gear,[head + .0021*facing - .027*up + (mid-head)*.168,
                   head + .0034*facing - .018*up + (mid-head)*.13,
                   head + .0031*facing],.0128,.0028,facing,ribbon,'bea677',14)
        for sign in (-1,1):
            d = transverse*(sign*.0049)+.0023*facing
            gear.cord([d+origin,d+mid,d+head],.00034,braid('b6aba0'),n=5,s=4)
        tops.append(o+.015*up)
    # Worn cambric keeper grips all three tapes at the fork.
    gear.box(fork,(.039,.016,.027),.004,INK,turn=(0,0,-side*38))
    face = fork+.008*facing
    gear.shaft(face-.002*facing,face+.002*facing,.006,OXIDE,n=16)
    gear.shaft(face+.001*facing,face+.003*facing,.0034,ALLOY,n=12)
    # A folded saddle captures the metal eye. Pale thread crosses the fold
    # twice on the left, once on the right, like the sleeve witness marks.
    tie = seat + .128*up
    gear.box(tie-.012*up,(.026,.009,.021),.0025,INK,turn=(0,0,-side*38))
    for i in range(2 if side<0 else 1):
        a = tie+.00455*facing-(.015-.005*i)*up
        gear.cord([a-.010*transverse,a+.010*transverse],.00081,braid('e7d8b8'),n=7,s=3)
    a = tie-.003*up
    curve = np.linspace(0.,np.pi,9)[:,None]
    gear.cord(a-.0047*up+.0047*(np.cos(curve)*facing+np.sin(curve)*up),
              .00187,TURMERIC,n=10,s=3)
    link(gear,tie+.005*up,transverse*.007,.009,.0018,OXIDE)
    guide = local(side,.137,.381,.258)
    gear.cord([guide+.009*up,guide+.031*up+.006*transverse,tops[2]-.034*up],
              .003,INK,n=7,s=5)
    link(gear,guide,.009*transverse,.009,.0023,OXIDE)
    gear.cord([tie+.014*up,local(side,.187,.33,.201),guide],.0018,TURMERIC,n=9,s=6)
    gear.shaft(tie+.013*up,tie+.028*up-.012*transverse-.006*facing,.003,INK,n=10)
    tops.append(guide)
    return tops


def thread(lines, a, b, radius, colour):
    # Small departures from a ruler-straight line visible against the light.
    a,b = np.array(a),np.array(b)
    bow = min(.012,np.linalg.norm(b-a)*.004)
    mid = .5*(a+b)+np.array([-bow,.41*bow*np.sin(5*b[1]),-.16*bow])
    lines.cord([a,mid,b],radius,braid(colour),n=7,s=3)


def webbing(lib):
    # These are the same weathered buckles and woven tapes as the field kit.
    # Let the whole toggle travel rigidly. Only the free leg pays out; the
    # locked links at the heads must keep meeting the original suspension.
    surface = block('Salt, elastic and webbing',
                    (Path(__file__).parent/'shaders/metal.hlsl').read_text(),
                    'Albedo Nrm Rough Spec Metal', TUV='UV', Finish='UV1',
                    Tone='Vertex', Weave='Alpha', Grain='T_Patch', Cloth='T_StrideNormal')
    bend = block('Independent brake lines', '''
float3 rest = VertexCm-WebAnchor;
float travel = 1.-smoothstep(10.6,24.5,dot(rest,WebUp));
return travel*(dot(rest,WebAcross)<0.?WebPort:WebStarboard);
''', 'Bend', VertexCm='Original', WebAnchor='V:0,0,0', WebUp='V:0,0,1',
                 WebAcross='V:0,1,0', WebPort='V:0,0,0', WebStarboard='V:0,0,0')
    lib.material('M_Riser', surface, bend, instance=True)


def suspension(lib, ribs):
    gear, lines = Kit(), Kit()
    for side in (-1,1):
        starts = risers(gear,side)
        for j,(start,col) in enumerate(zip(starts,(4,15,23,36))):
            shade = BINDINGS[j]
            for group in ((1,3,5,7),(9,11,13,15),(17,19,21)):
                seats = np.array([ribs[side*i][col] for i in group])
                middle = .55*start+.45*seats.mean(0)
                thread(lines,start,middle,.00227,shade)
                diff = middle-start
                lines.shaft(start-.001*diff,start+.022*diff,.00306,INK,n=8)
                lines.shaft(start+.022*diff,start+.027*diff,.00238,braid(shade),n=8)
                for pair in (seats[:2],seats[2:]):
                    split = .49*middle+.51*pair.mean(0)
                    thread(lines,middle,split,.00191,'504639' if j!=3 else 'a36a33')
                    for seat in pair:
                        thread(lines,split,seat,.00161,'544b40')
                        # Embed a narrow doubled reinforcement directly in the rib.
                        end = seat+.025*(split-seat)
                        lines.shaft(end,seat,.0027,braid(shade),end=.007,n=8)
    lines.write(lib,'SM_SailLines')
    webbing(lib)
    gear.write(lib,'SM_SailGear','M_Riser')


def signed(x, p):
    return np.sign(x)*np.abs(x)**p


def cinch(x):
    return np.exp(-((np.abs(x)-.186)/.049)**2)


def witness(kit, panel):
    # The two rust bars repeat the asymmetric marks on the flying cloth.
    # Match the underlying triangulation, including each wrinkle in the bag.
    x,y = np.indices(panel.shape[:2])
    rim = np.minimum.reduce([x,len(x)-1-x,y,y.shape[1]-1-y])
    face = panel.copy()
    face[:,:,2] += .0013+.0007*np.minimum(1,rim)
    order = [0,2,4,6,8,18,19,22]
    for i,colour in enumerate([BORDER,RUST,IVORY,RUST,'e1d3ac',BORDER,'b3b69a']):
        strip = face[order[i]:order[i+1]+1]
        kit.add(strip,mesh.grid(*strip.shape[:2])[:,::-1],braid(colour),strip[:,:,:2]*8.)
    for edge in (face[0],face[-1],face[:,0],face[:,-1]):
        kit.cord(edge,.00153,INK,n=7,s=2)
        for a,b in zip(edge,edge[1:]):
            c = a+.16*(b-a)+[0.,0.,.00141]
            d = a+.8*(b-a)+[0.,0.,.00141]
            kit.cord([c,d],.00049,braid('efe0b3'),n=5,s=1)
    for i in [11,14,16]:
        line = face[i,1:-1] + [0.,0.,.00031]
        kit.cord(line,.00071,braid('656759'),n=7,s=2)


def concertina(kit):
    # One long sleeve makes both return bends. Its inner curve stays inside
    # the outer shell but never turns inside out at the compressed end folds.
    length, radius = .309, .051
    rows = []
    for layer in range(3):
        sign = (-1.)**layer
        level = .049+2.*layer*radius
        for x in np.linspace(-length,length,109):
            rows.append([sign*x,level,0.,sign])
        if layer<2:
            for angle in np.linspace(0,np.pi,25)[1:-1]:
                rows.append([sign*(length+radius*np.sin(angle)),
                             level+radius*(1.-np.cos(angle)), -np.sin(angle),sign*np.cos(angle)])
    x,z,nx,nz = np.array(rows).T[:,:,None]
    t = np.linspace(0,2*np.pi,109)[None,:]
    # Uneven nylon crushed between the hard stops. Wrinkles ease out under
    # the straps; the material stretches flat on the inside of a turn.
    d = np.r_[0.,np.cumsum(np.hypot(np.diff(x[:,0]),np.diff(z[:,0])))][:,None]
    edge = np.minimum(d,d[-1]-d)
    taper = 1.-.73*np.exp(-edge/.018)
    Y = .212*signed(np.cos(t),.51)
    flat = np.clip((length-np.abs(x))/.047,0.,1.)
    H = (.0462+.00435*flat*(nz*np.sin(t)<0))*signed(np.sin(t),.45)
    a = 38*d+26*Y+1.6*np.cos(25*Y+4*d)
    b = 68*Y-52*d+1.02*np.sin(26*d+7*Y)
    creases = (.0032*np.sin(a)+.0023*np.cos(b)-.0039*np.exp(-6.*np.sin(.68*b+.39*a)**2)
               +.0015*np.sin(2.27*a+b)+.0016*np.cos(80*d-35*Y))
    turn = np.clip(flat + .15*(1.-np.abs(nx)),0.,1.)
    relax = (1.-.86*cinch(x))*turn*np.clip(edge/.032,0.,1.)
    H = (H+relax*creases*np.clip(.61+.51*nz*np.sin(t),.18,1.))*taper
    xp = x+nx*H
    yp = Y*(1.-.078*cinch(xp))*(.86+.14*taper) + relax*(.004*np.sin(21*d)+.60*creases)
    zp = .151+(z+nz*H-.151)*(1.-.091*cinch(xp))
    zp = np.where(zp<.04,zp-.0105*cinch(xp),zp)
    p = np.stack((xp,yp,zp),-1)
    uv = np.stack(np.broadcast_arrays(d,t*.157),-1)*6.
    # Three strips cut from the same bolt as the wing, edged in open weave.
    tone = np.full(xp.shape+(3,),srgb('d49138'))
    for region,colour in [(d<1.38,'b97237'),(d<.73,'385457'),(abs(Y)>.163,'42595a'),
                          (abs(Y)>.195,'283739'),((Y<-.137)&(Y>-.163),IVORY),
                          ((Y>.119)&(Y<.151),'b05335'),(edge<.028,'27373b')]:
        tone = np.where(region[:,:,None],srgb(colour),tone)
    dye = np.clip(.945+12*creases-.16*cinch(xp)-.41*np.clip(-nz*np.sin(t),0,1),.29,1.16)
    dye *= .72+.28*np.minimum(1.,np.abs((zp-.151)/.105))
    c = np.c_[(tone*dye[:,:,None]).reshape(-1,3),np.full(xp.size,.61)]
    kit.add(p,mesh.grid(*xp.shape)[:,::-1],(c,np.tile([0.,.94],(len(c),1))),uv)
    for k in (0,-1):
        points = p[k,:-1]
        idx = np.arange(len(points))
        faces = np.stack([idx,(idx+1)%len(idx),len(idx)+0*idx],axis=-1)
        kit.add(np.vstack([points,points.mean(0)]), faces[:,::-1] if k==0 else faces,
                INK,np.vstack([points,points.mean(0)])[:,1:]*6.)
    # Top piping follows the actual crumples, including the end roll.
    radial = np.hstack((nx,0.*nx,nz))
    for column,colour in ((11,'233839'),(12,'e6b560'),(43,'203536'),(44,'d3c7a6')):
        pts = p[-154:,column]+.0009*radial[-154:]
        kit.cord(pts,.00157,braid(colour),n=7,s=2)
    witness(kit,p[-76:-53,28:34])
    zipline = p[-108:,27]+[0.,0.,.0018]
    kit.box(zipline[2],(.028,.017,.007),.0025,INK,turn=(0.,-23.,0.))
    kit.cord(zipline,.0042,INK,n=9,s=2)
    kit.cord(zipline+[0.,0.,.0032],.0015,OXIDE,n=7,s=2)
    for i,point in enumerate(zipline[5:-8]):
        if abs(abs(point[0])-.186)>.019:
            kit.box(point+[0.,0.,.0033],(.0026,.0062,.0027),.0008,
                    OXIDE if i%2 else RUBBER,turn=(0.,0.,9.*(-1)**i),N=2)
    eye = zipline[-6]+[0.,0.,.004]
    kit.box(eye,(.026,.015,.008),.003,OXIDE)
    kit.box(eye+[.003,0.,.004],(.012,.009,.006),.002,ALLOY)
    kit.cord(eye+np.array([[.008,0.,.006],[.032,.009,.000],[.055,.019,-.034],
                           [.063,.024,-.062],[.057,.029,-.069],[.044,.023,-.046],
                           [.034,.014,-.006],[.008,0.,.006]]),.0022,TURMERIC,n=9,s=4)
    kit.box(eye+[.054,.024,-.051],(.009,.02,.026),.004,INK,turn=(0,-20,16))


def buckle(kit, x):
    # Open side-release buckle with lugs either side of the centre bridge.
    centre = np.array([x,-.088,.296])
    kit.box(centre,(.045,.043,.015),.005,RUBBER)
    for sign in (-1,1):
        kit.box(centre+[sign*.021,.007,0.],(.008,.023,.009),.003,OXIDE)
        for k in (-1,1):
            kit.box(centre+[sign*.019,.026*k,0.],(.006,.021,.009),.0025,RUBBER)
        kit.box(centre+[0.,sign*.034,0.],(.04,.006,.009),.0025,INK)
    for i in (-1,0,1):
        kit.box(centre+[0.,-.006+i*.004,.007],(.02,.0018,.0018),.0008,OXIDE,N=2)
    kit.box(centre+[0.,.013,.0075],(.018,.006,.002),.0009,TURMERIC,N=2)


def belt(kit,x):
    # Compression bands follow the squeezed envelope rather than cutting
    # through an undeformed bag. U goes continuously around the bundle.
    t = np.linspace(0,2.*np.pi,105)[:,None]
    q = np.array([-.014,-.0125,-.011,.011,.0125,.014])[None,:]
    y = .197*signed(np.cos(t),.339)
    z = .1446+.143*signed(np.sin(t),.33)
    thickness = np.array([.002,.0028,.0028,.0028,.0028,.002])[None,:]
    dy = np.sin(t); dz = -np.cos(t)
    outside = np.stack(np.broadcast_arrays(x+q,y-thickness*dz,z+thickness*dy),axis=-1)
    inside = np.stack(np.broadcast_arrays(x+q,y,z),axis=-1)
    path = np.concatenate((outside,inside[:,::-1],outside[:,:1]),axis=1)
    uv = np.stack(np.broadcast_arrays(t*.22,np.linspace(0,.062,path.shape[1])),axis=-1)
    kit.add(path,mesh.grid(*path.shape[:2]),INK,uv*7.)
    for i in (1,4):
        kit.cord(outside[:,i],.00081,braid('80908a'),n=5,s=1)
    buckle(kit,x)
    # Short, tucked awning of spare web and retaining band.
    tape(kit,[(x,-.06,.298),(x,-.019,.299),(x,.028,.296),
              (x+.004,.079,.301),(x+.012,.109,.295)],.022,.003,[0.,0.,1.],
         '37494a','66716a',22,'d8b576')
    kit.box((x,.052,.298),(.033,.016,.009),.0035,RUBBER)


def bag(lib):
    kit = Kit()
    concertina(kit)
    for x in (-.186,.186):
        belt(kit,x)
    # A taped carry loop and its softer, slightly off-centre padded saddle.
    tape(kit,[(-.19,.051,.301),(-.13,.052,.305),(-.084,.055,.34),
              (-.015,.053,.359),(.067,.051,.349),(.126,.05,.31),(.19,.052,.301)],
         .024,.004,[0.,0.,1.],'233839','bd9b5b',56,'d5b66e')
    tape(kit,[(-.09,.055,.338),(-.041,.055,.355),(.014,.053,.359),(.055,.051,.354),
              (.09,.05,.335)],.032,.011,[0.,0.,1.],'395452','203036',34,'aab1a1')
    kit.write(lib,'SM_SailBag')


# The hem stays pinned to its hoop; movement is in world centimetres and
# vertical only, so the complete marker can be yawed about its pole.
FLUTTER = """
float run = saturate(Leeway.x);
float lift = sin(8.7*Seconds-8.3*run+.59*sin(5.1*Seconds-2.2*run));
float flutter = sin(18.9*Seconds-18.2*run+Leeway.y*.71);
return float3(0.,0.,WindLift*run*run*(2.45*lift+.86*flutter));
"""


def marker(lib):
    mast = Kit()
    z = 1.91
    tangerine = ('be5a33',.53,.21,.56)
    pewter = ('818b87',.47,.72,.44)
    mast.shaft((0,0,-.224),(0,0,.196),.028,pewter,n=28)
    mast.shaft((0,0,.17),(0,0,1.108),.019,('e0daca',.58,.22,.59),end=.016,n=28)
    mast.shaft((0,0,1.104),(0,0,z),.0145,pewter,end=.010,n=24)
    for level,radius,height,coat in [(.15,.031,.048,OXIDE),(.23,.021,.031,tangerine),
                                     (1.061,.019,.053,RUBBER),(1.116,.016,.018,ALLOY),
                                     (1.694,.013,.087,tangerine),(1.794,.012,.02,tangerine),
                                     (1.843,.015,.037,OXIDE),(1.88,.018,.052,ALLOY),
                                     (1.932,.016,.008,RUBBER)]:
        mast.shaft((0,0,level),(0,0,level+height),radius,coat,n=24)
    for level,d in ((.172,.036),(1.081,.022)):
        mast.shaft((0,-d,level),(0,d,level),.005,ALLOY,n=12)
        mast.shaft((0,d-.002,level),(0,d+.004,level),.008,OXIDE,n=6)
    centre = np.array([.268,0.,z])
    link(mast,centre,[0.,.122,0.],.122,.0029,INK)
    pivot = np.array([.033,0.,z])
    mast.shaft((.012,0.,z),pivot,.0066,OXIDE,n=12)
    for angle in np.linspace(0,2.*np.pi,5)[:-1]:
        entry = centre+.122*np.array([0.,np.cos(angle),np.sin(angle)])
        mast.cord([pivot,entry],.00176,braid('b88e5b'),n=8,s=2)
        mast.shaft(.92*entry+.08*pivot,entry,.00325,INK,n=9)
    mast.write(lib,'SM_SailPole')

    sock = Kit()
    stops = [0.,.021,.18,.38,.59,.78,.963,.983,1.]
    for a,b,colour in zip(stops,stops[1:],('933e2e','db6433',IVORY,'df6e3c',
                                              'ece4c9','d45a34',GOLD,BORDER)):
        count = max(3,round(90*(b-a)))
        u,theta = np.meshgrid(np.linspace(a,b,count+1),np.linspace(0,2.*np.pi,65),indexing='ij')
        diagonal = 41*u+3*theta
        fold = np.sin(diagonal+.58*np.sin(21*u-2.*theta))+.72*np.sin(28*u-8.*theta)
        r = .122-.081*u + (.0021*fold+.0036*np.sin(theta*4.-9*u))*u
        x = .268+.775*u+.0032*fold*u
        y = r*np.cos(theta)+.017*u*np.sin(10.*u)
        h = z + r*np.sin(theta) - .064*u**1.65 + .018*u*np.sin(13*u+.21)
        points = np.stack((x,y,h),axis=-1)
        shade = 1.-.055*fold-.21*np.exp(-34*np.minimum(theta,2*np.pi-theta))
        shade[0] *= .83
        shade[-1] *= .83
        pigment = np.c_[(srgb(colour)*shade[:,:,None]).reshape(-1,3),np.full(u.size,.795)]
        chart = np.stack((.775*u,.102*theta),axis=-1)
        weight = np.stack((u.ravel(),np.sin(theta.ravel())),axis=-1)
        sock.add(points,mesh.grid(*u.shape)[:,::-1],(pigment,weight),chart)
    flex = block('Open sleeve / tail pulse',FLUTTER,'Bend',
                 Leeway='UV1',Seconds='Time',WindLift='S:1')
    cloth(lib,'M_SailPennant',flex)
    sock.write(lib,'SM_SailVane','M_SailPennant')


def build(lib):
    cloth(lib,'M_SailLawn')
    ribs = wing(lib)
    suspension(lib,ribs)
    bag(lib)
    marker(lib)


if __name__ == '__main__':
    import sys
    library = Assets(sys.argv[1])
    build(library)
    library.commit()