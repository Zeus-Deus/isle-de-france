"""Reef framework, laminae and a crevice grazer. Dimensions in metres."""
from pathlib import Path
import sys
import numpy as np
from numpy import pi, sin, cos, exp
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image

if __name__ == '__main__':
    sys.path.append(str(Path.cwd() / 'Tools/expedition'))
from assets import Assets, block, mesh


TISSUE = """
float3 cup = Texture2DSample(Polyp, PolypSampler, ReefUV).rgb;
float relief = Covering.x;
float living = Covering.y;
float pit = (cup.b - .5) * relief;
Nrm = normalize(float3((cup.rg * 2.0 - 1.0) * relief, 1.0));
Spec = .235 + .135 * living;
Rough = saturate(.876 - .21 * living - .075 * pit);
Cavity = saturate(Shelter * (1.0 + min(pit, 0.0) * .81));
return saturate(Pigment * (1.0 + .84 * pit));
"""


def pores(lib):
    # Periodic jittered calices. The small septa give way to a shared wall
    # where neighbouring polyps meet. RG tangent slope, B value modulation.
    rng = np.random.default_rng(815)
    width, cells = 512, 16
    y, x = np.indices((width, width)) * (cells / width)
    j, i = np.indices((cells, cells))
    sites = np.column_stack(((i + .5 * (j % 2)).ravel(), j.ravel()))
    sites = (sites + rng.normal(0, .13, sites.shape)) % cells
    query = np.stack((x, y), -1)
    dist, idx = cKDTree(sites, boxsize=cells).query(query, 2)
    delta = (query - sites[idx[..., 0]] + cells / 2) % cells - cells / 2
    a = np.arctan2(delta[..., 1], delta[..., 0])
    phase = rng.uniform(-pi, pi, cells*cells)[idx[..., 0]]
    r = dist[..., 0] / (dist[..., 0] + dist[..., 1]) * 2
    r *= 1 + .043 * sin(5*a + phase) + .022 * sin(8*a - phase)
    septa = (.5 + .5*cos(a*12 + phase + .6*r))**3
    mouth = exp(-(r/.286)**2)
    lip = exp(-((r-.697)/.214)**2)
    rib = septa * exp(-((r-.536)/.35)**2)
    grit = rng.normal(0, 1, x.shape)
    h = gaussian_filter(.62*lip - .67*mouth + .32*rib + .18*grit, 1.1, mode='wrap')
    slopes = [.5 + (np.roll(h, 1, axis=k)-np.roll(h, -1, axis=k))*.91 for k in (1, 0)]
    value = .443 + .172*lip - .32*mouth + .226*rib + .036*grit
    data = np.stack([*slopes, value], -1)
    Image.fromarray(np.uint8(np.clip(data*255 + .5, 0, 255))).save(lib.d/'T_GardenPores.png')
    lib.texture('T_GardenPores', 'data')
    lib.material('M_Garden', block('Skeletal relief and living edge', TISSUE,
                 'Albedo Nrm Rough Spec Cavity', ReefUV='UV', Covering='UV1',
                 Pigment='Vertex', Shelter='Alpha', Polyp='T_GardenPores'),
                 nanite=True, instance=True)


UP = np.array([0., 0., 1.])


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1.e-10)


def radial(a):
    return np.stack((cos(a), sin(a), np.zeros_like(a)), -1)


def frame(axis):
    p = unit(np.cross(axis, UP if abs(axis[2]) < .88 else [0., 1., 0.]))
    return p, np.cross(axis, p)


def lerp(a, b, t):
    return np.asarray(a) + np.asarray(t)[..., None] * (np.asarray(b)-a)


def ramp(x):
    a = np.clip(x, 0, 1)
    return a*a*(3-2*a)


def grain(p, scale):
    x, y, z = np.moveaxis(p * scale, -1, 0)
    return (sin(1.7*x+y-.8*z)*cos(y-z+x*.57) + .72*sin(z*2.35-x+y*.62)
            + .45*cos(3.4*y+1.23*x+z) + .31*sin(x*4.85-z*3.1+y)) * .56


def pigment(p, colour, age):
    # Exposed, turf-colonised skeleton. Islands of encrusting rose and olive.
    mottling = grain(p, 32.) + .42*grain(p, 97.)
    pink = ramp((grain(p+.03, 23.)-.25)*2.)
    crust = lerp([.096,.089,.047], [.257,.238,.137], ramp(.5+.76*mottling))
    crust = lerp(crust, [.207,.081,.075], pink*.78)
    return lerp(colour, crust, age) * (1+.185*mottling+.09*grain(p, 180.))[...,None]


class Colony:
    """Closed sweeps; split the cylindrical UV seam but weld for shading."""
    def __init__(self, seed):
        self.parts, self.faces, self.count = [], [], 0
        self.rng = np.random.default_rng(seed)

    def shell(self, p, bottom, top, rgb, relief, life, ao, repeat=1., length=None, uv=None):
        rows, n = p.shape[:2]
        def field(v):
            return np.broadcast_to(v, (rows, n))
        if uv is None:
            u = np.arange(n+1)*repeat/n
            uv = np.stack(np.broadcast_arrays(u, np.asarray(length)[:,None]), -1)
        else:
            uv = np.concatenate((uv, uv[:, :1]), axis=1)
        detail = np.stack([field(relief),field(life)], -1)
        v = np.concatenate([p, detail, np.broadcast_to(rgb,p.shape), field(ao)[...,None]], -1)
        v = np.concatenate((v,v[:,:1]),axis=1)
        v = np.concatenate((v, uv), -1).reshape(-1,11)
        ends = np.stack([v[:n].mean(0),v[-n-1:-1].mean(0)])
        ends[:,:3] = bottom, top
        v = np.vstack((v, ends))
        k = np.arange(n); h = k+(rows-1)*(n+1)
        t = np.vstack((mesh.grid(rows,n+1)[:,::-1],
                       np.column_stack((k+1,k,k*0+len(v)-2)),
                       np.column_stack((h,h+1,k*0+len(v)-1))))
        self.parts.append(v); self.faces.append(t+self.count); self.count+=len(v)

    def save(self, lib, index):
        v, t = np.vstack(self.parts), np.vstack(self.faces)
        p = v[:,:3]; a,b,c = p[t].transpose(1,0,2)
        _, weld = np.unique(p,axis=0,return_inverse=True)
        normals = mesh.unit(mesh.accum(weld.max()+1,weld[t],np.cross(b-a,c-a)))[weld]
        lib.add('SM_Garden%d'%index, 'M_Garden', p,t,n=normals, uv=v[:,9:11],
                uv1=v[:,3:5],c=v[:,5:9], nanite=index!=5,collision=False)

    def lathe(self, base, axis, shape, n, colour, ao=.86, relief=.08, life=.92):
        z,r = np.array(shape).T
        a = np.arange(n)*(2*pi/n)
        u,v = frame(axis)
        side = cos(a)[:,None]*u+sin(a)[:,None]*v
        p = base+z[:,None,None]*axis+r[:,None,None]*side
        self.shell(p,base+axis*z[0],base+axis*z[-1], colour, relief, life, ao,
                   repeat=.25, length=(z-z[0])/.036)


def head(m, scales, centre, ochre, foot=False):
    # Irregular broad dome with growth depressions and retreating basal margin.
    n, rows = (78,29) if foot else (266,161)
    a = np.arange(n)*2*pi/n
    q = np.linspace(-pi/2,pi/2,rows+2)[1:-1,None]
    sphere = radial(a)*cos(q)[...,None] + UP*sin(q)[...,None]
    x,y,z = np.moveaxis(sphere,-1,0)
    ridge = grain(sphere,3.8)
    relief = .08*grain(sphere,1.35)+.051*ridge+.014*grain(sphere,9)+.005*grain(sphere,23)
    relief -= .13*exp(-((x+.31)**2+(y-.43)**2)/.024)*ramp(z*3)
    relief += .035*sin(8*a+z*2)*cos(q)**2
    if foot:
        relief += (.075*grain(sphere,4.7)+.042*grain(sphere,9.3))*cos(q)
        relief += .105*sin(5*a+z*2)*cos(q)**3
    shape = sphere.copy()
    shape[...,2] = z*(1.22-.22*z*z)
    shape[...,:2] *= (1+.22*z)[...,None]
    p = centre + shape * (1+relief[...,None])*scales
    lesion = .95*exp(-((x-.52)**2+(z-.62)**2)/.018)*ramp(-y*4)
    age = ramp((.045-z+.16*ridge+.21*grain(sphere+.08,2.1)+.035*grain(sphere,16))*7)
    age = np.maximum(age,lesion)
    if foot: age = np.maximum(age,.88)
    band = .5+.21*ridge+.13*grain(p,23)+.09*sin(z*68+ridge*4)
    rgb = pigment(p,lerp(ochre,[.58,.385,.117],band),age)
    rgb += (.09*age*(1-age)*4)[...,None]
    # V follows the meridian and U the circumference. Preserve a whole repeat at the seam.
    m.shell(p,p[0].mean(0)-UP*.00045,p[-1].mean(0)+UP*.00045,rgb,.94-.28*age,
            1-age,.58+.41*ramp(z+.37),round(4.9*scales[0]/.035),q.ravel()*scales[2]/.034)


def shelves(m):
    head(m,[.117,.106,.102],[0,0,.063],[.19,.13,.08],True)
    # Each whorl has a different attachment bias and incomplete growing margin.
    for layer,(bearing,reach,height,spread) in enumerate([
            (.16,.365,.037,.87),(3.36,.33,.06,.93),(1.72,.305,.092,.98),
            (5.0,.29,.113,.92),(.42,.239,.14,.93),(2.87,.19,.153,.97)]):
        n, rows = 184, 20
        a = np.arange(n)*2*pi/n
        u = np.linspace(.035,.973,rows)
        r = np.r_[u, .995, 1., .996, u[::-1]][:,None]
        side = np.r_[-np.ones(rows),-.65,0.,.65,np.ones(rows)][:,None]
        t = a-bearing
        scallop = .082*sin(6*t+layer)+.053*sin(11*t+1)+.027*sin(19*t)+.014*sin(36*t+1)
        lobe = (.655+.34*cos(t)) * (1+scallop-.165*exp(-((cos(t+.67)-.97)/.046)**2))
        notch = exp(-(1-cos(t-.39-layer*.21))/.005) + .57*exp(-(1-cos(t+1.24))/.009)
        lobe *= 1-.27*notch
        radius = reach*r*lobe
        xy = radius[...,None]*radial(a)
        xy[...,1] *= spread
        ripples = .014*sin(4*t+layer)+.011*cos(7*t+1)+.005*sin(15*t)+.0022*cos(28*t+r*2)
        z = height + r**1.8*(.048+lip_fold(t,layer)+.77*ripples) + .006*r*sin(3*t+r*5)
        z += side*(.008-.0052*r)+.003*grain(xy+height,46)*r
        z += .0013*sin(71*t+2*sin(12*t)+r*2)*r*(side>0)
        p = xy+z[...,None]*UP
        weather = ramp((.48-r+.12*sin(2*t+layer)+.08*grain(p,30))*4)
        age = np.maximum(weather,.62*ramp(-side))
        rim = ramp((r-.941+.017*sin(8*t)+.014*grain(p,43))/.054) * (1-.76*notch)
        age = np.maximum(age,notch*ramp((r-.70+.08*grain(p,49))/.18))
        live = lerp([.166,.057,.044],[.454,.194,.091],.38+.35*grain(p,17)+.24*r+.13*sin(layer*2.4))
        rgb = pigment(p,live,age)
        rgb = lerp(rgb,[.743,.54,.32],rim*.88)
        bottom = np.array([0.,0.,height-.008]);top=bottom+UP*.016
        m.shell(p,bottom,top,rgb,.84-.45*age,1-age,.51+.47*ramp(r+.18*side),
                uv=xy[...,:2]/.037)


def lip_fold(t, layer):
    return .024*cos(t*2+layer*.71)+.011*sin(t*3-1.)


def branch(m, root, direction, length, radius, depth, dead, palette, compact):
    rng=m.rng
    n = (8,9,12)[depth]; rows = (8,12,17)[depth]
    a = np.arange(n)*2*pi/n
    broken = rng.random() < (.53 if dead else .057)
    u = np.r_[np.linspace(0, .93, rows),.97,.992,1.,.992]
    e,f = frame(direction)
    twist = rng.uniform(-pi,pi)
    curl = (.068+.04*rng.random())*(e*cos(twist)+f*sin(twist))
    path = (u[:,None]*direction + (u*sin(u*4))[:,None]*curl
            + (.019*sin(8*u))[:,None]*f + (.148*u*u)[:,None]*UP)
    line = root + length*path
    axis = unit(np.gradient(line,axis=0))
    axis[-2:] = axis[-3]
    b = unit(np.cross(axis,e)); h = np.cross(b,axis)
    d = h[:,None,:]*cos(a)[:,None]+b[:,None,:]*sin(a)[:,None]
    radii = radius*(1-.45*u+.045*sin(u*9)+.14*exp(-u*12))
    if broken:
        radii[-4:] = radius*np.array([.59,.55,.44,.255])
    else:
        radii[-4:] = np.array([.45*radius,.0031,.00235,.00093])
    w = 1+.08*sin(3*a+u[:,None]*3)+.038*sin(5*a-u[:,None]*18)+rng.normal(0,.039,d.shape[:2])
    p = line[:,None]+d*(radii[:,None]*w)[...,None]
    if broken:
        p[-3:] += axis[-1]*(.0022*sin(a*3+twist))[:,None]
    old = ramp((.134-p[...,2]+.025*grain(p,35))/.096)
    if dead: old = np.maximum(old,.84+.15*sin(u[:,None]*11+twist))
    fresh = ramp((u[:,None]-.75+.023*sin(a*3+twist))/.206)
    live = lerp(palette[0],palette[1],fresh)
    rgb = pigment(p,live,old)
    if broken:
        rgb[-2:] = lerp(rgb[-2:],[.59,.51,.363],rng.uniform(.24,.88))
    rgb[-1] *= .74 if broken else .58
    m.shell(p,line[0],line[-1]-axis[-1]*.0007,rgb,.86-.42*old,1-old,
            .63+.35*ramp(p[...,2]*5),max(1,round(radius*4.8/.043)),u*length/.043)
    # Raised radial corallites lean along rather than orthogonal to the branch.
    count=(10,18,29)[depth]
    if dead: count = int(count*.49)
    for i in range(count):
        k = 1+int((i+rng.random())/count*(rows-1))
        j = int((i*.382+twist)*n)%n
        r = rng.uniform(.0015,.00245)
        point = p[k,j]
        stem = unit(d[k,j]+rng.uniform(.56,1.5)*axis[k])
        tint = rgb[k,j]*rng.uniform(.95,1.17)
        colours = tint[None,None,:]*np.array([.76,1.24,.47])[:,None,None]
        m.lathe(point,stem,[(-r*.76,r),(r*.85,r*.79),(r*.69,r*.37)],5,
                colours,.88,.17,1-old[k,j])
    if depth:
        count = (2 if depth==1 else (6 if compact else 5))
        for i in range(count):
            u0 = .18+.65*(i+rng.random())/count
            k = int(round(u0*(rows-1)))
            angle = twist + i*2.40+rng.uniform(-.45,.45)
            outward = h[k]*cos(angle)+b[k]*sin(angle)
            target = unit(.63*axis[k]+outward+UP*rng.uniform(.25,1.2))
            if target[2]<.06:target = unit(target+.5*UP)
            scale = rng.uniform(.46,.79) if depth==1 else rng.uniform(.47,.82)
            branch(m,line[k],target,length*scale,radius*rng.uniform(.58,.78),depth-1,
                   dead or rng.random()<.033,palette,compact)


def thicket(m, kind):
    rng=m.rng
    compact=kind==1
    palette={0:([.267,.156,.085],[.72,.58,.356]),
             1:([.194,.118,.123],[.42,.362,.586]),
             4:([.232,.189,.089],[.634,.575,.367])}[kind]
    head(m,[.14,.114,.071],[0,0,.021],palette[0],True)
    stems = 8 if compact else 9
    for i in range(stems):
        theta = i*2.4+rng.uniform(-.22,.22)
        reach = np.sqrt((i+.1)/stems)
        side = radial(theta)*reach
        root = np.array([0.,0.,.041])+.079*side
        target = unit(side+(.22 if compact else .49)*UP + [.117,.061,0.])
        extent = {0:.254,1:.188,4:.212}[kind]*rng.uniform(.82,1.2)
        if kind==4:extent *= rng.uniform(.62,1.01)
        branch(m,root,target,extent,rng.uniform(.016,.022)*(1.08 if compact else 1.),
               2,rng.random()<(.72 if kind==4 else .06),palette,compact)


def grazer(m):
    rng = m.rng
    origin = np.array([0.,0.,.026]); size=np.array([.044,.042,.027])
    n,rows=110,50
    a = np.arange(n)*2*pi/n
    q = np.linspace(-pi/2,pi/2,rows+2)[1:-1,None]
    side = cos(q)[...,None]*radial(a)
    p = origin + (side*(1+.027*cos(10*a))[:,None]+sin(q)[...,None]*UP)*size
    spot = exp(-((q-.91)**2/.015 + (1.-cos(5*a))/.105))
    rays = exp(-((np.abs(sin(2.5*a))-.5)/.067)**2)*ramp(1.6-q)*ramp(q*4)*(.55+.45*sin(q*56)**2)
    rgb = lerp([.012,.006,.018],[.027,.215,.49],rays)
    rgb = lerp(rgb,[.785,.791,.724],spot)
    m.shell(p,origin-UP*size[2],origin+UP*size[2],rgb,.25,.83,.68+.23*sin(q),6,q.ravel())
    m.lathe(origin+UP*.025,UP,[(0,.005),(.004,.0045),(.006,.0044),(.007,.0039),(.006,.0028),(.004,.0024)],
            32,np.array([[.014,.009,.021],[.055,.019,.01],[.81,.127,.005],[.94,.26,.011],
                         [.532,.065,.01],[.012,.004,.014]])[:,None,:])
    # Uneven fans with bare gaps along ambulacra, short interstitial spines below.
    for i in range(590):
        primary = i<183
        theta = rng.integers(5)*2*pi/5+rng.choice([-.37,.37])+rng.normal(0,.137)
        elev = np.arcsin(rng.uniform(-.39,.939) if primary else rng.uniform(-.91,.944))
        support = radial(theta)*cos(elev)+UP*sin(elev)
        base = origin+support*size*.923
        angle = theta+rng.uniform(-.14,.14)
        pitch = elev+rng.uniform(-.11,.16)
        length = rng.uniform(.104,.212) if primary else rng.uniform(.015,.068)
        pitch = max(pitch,-np.arcsin(min(.94,(base[2]+.001)/length)))
        axis=radial(angle)*cos(pitch)+UP*sin(pitch)
        radius = rng.uniform(.00086,.00126) if primary else rng.uniform(.00049,.00083)
        tint = np.array([.013,.007,.021])*rng.uniform(.57,1.56)
        if primary and rng.random()<.07:tint *= [3.4,2.86,3.2]
        shape = [(0,radius*1.35),(.004,radius*1.6),(.006,radius),
                 (.22*length,radius*.96),(.69*length,radius*.56),(length,radius*.074)]
        if length<.029:shape[3]=(.008,radius*.9)
        shade=np.array([.83,1.85,.88,1.27,1.,1.98])[:,None,None]
        m.lathe(base,axis,shape,7 if primary else 5,shade*tint,.87,.039,.99)


def build(lib):
    pores(lib)
    for i in range(6):
        m=Colony(858+i*11)
        if i in (0,1,4):thicket(m,i)
        elif i==2:head(m,[.419,.354,.303],[0,0,.211],[.208,.112,.037])
        elif i==3:shelves(m)
        else:grazer(m)
        m.save(lib,i)


if __name__=='__main__':
    assets=Assets(Path(sys.argv[1]))
    build(assets)
    assets.commit()
