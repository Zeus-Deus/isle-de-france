"""Le Morne understory. All geometry and cuticle charts are grown in metres.

UV0: tissue chart. UV1: transmitted fraction and surface roughness.
RGB: linear pigment. A: local access to diffuse light, not an opacity mask.
"""
from math import cos, sin, pi, tau
from pathlib import Path
import argparse
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.interpolate import CubicHermiteSpline
from assets import Assets, block, mesh


Z = np.array([0., 0., 1.])
BARK = np.array([.108, .087, .069])
TWIG = np.array([.122, .067, .031])
GOLD = np.array([.339, .207, .073])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


def bearing(a):
    return np.array([cos(a), sin(a), 0.])


def mix(a, b, t):
    return a + (b-a)*t


def areoles(chart):
    # Offset ranks of small cushions. Keep the two sides out of register.
    rng = np.random.default_rng(9071+chart)
    for side in range(2):
        for row in range(9):
            v = .089 + .104*row + .013*side
            count = (3, 4, 5, 6, 5, 6, 5, 4, 3)[row]
            for k in range(count):
                x = (k+.5+rng.uniform(-.165,.165))/count
                t = v+rng.uniform(-.019,.019)
                radius = np.sqrt(1.-(2.*t-1.)**2)
                yield .5*side+.25+(x-.5)*.484*radius, t, rng.uniform(.63,1.37)


def cuticle(folder):
    """Eight guarded RG gradient / B value / A weathering charts, one fetch."""
    n = 512
    book = np.empty((n*2,n*4,4), np.uint8)
    y,x = np.mgrid[:n,:n].astype('f')
    u,v = ((x+.5)/n-.04)/.92, ((y+.5)/n-.04)/.92
    q = 2*u-1
    for chart in range(8):
        rng = np.random.default_rng(20999+chart)

        def noise(w,h=None):
            h = h or w
            field = rng.standard_normal((h,w)).astype('f')
            return map_coordinates(field, [y*h/n,x*w/n], order=3, mode='grid-wrap')

        def edge(a):
            return np.clip(a,0,1)

        fleck = noise(319)
        cloud = noise(7) + .58*noise(17) + .22*noise(37)
        grain = noise(95) + .4*fleck
        weather = edge((noise(51)+grain*.41+.37*cloud-1.94)*1.6)
        ink = .5+.043*cloud+.026*grain
        h = .48*cloud+.2*grain+.084*fleck
        if chart == 0:
            # Fibre bundles part around knots and lift from a dark underlayer.
            groove = noise(39,7)+.6*noise(98,22)+.38*noise(185,65)
            line = u+.012*noise(11,5)+.004*noise(34,12)+.0017*grain
            splits = edge(1.-np.abs(np.sin(line*113.+.31*groove))*4.)*edge(.65+groove)
            scales = edge((np.abs(groove)-.69)*1.6)
            ink += .071*groove+.068*scales-.274*splits
            h += .87*groove+.43*scales-1.32*splits
            weather = .51*edge((grain*.49+cloud-.8)*1.55)
        elif chart <= 3:
            # Creased pits with rusty haloes, pale wool, cork islands and pores.
            cork = edge((cloud+.44*noise(27)+.31*grain+1.6*(1-v)**3-2.65)*2)
            weather = edge(cork*.91+weather*.68)
            ink += .047*noise(58,26)-.13*weather
            h = h*.54+cork*.55+.064*noise(107,73)
            # Older pads scar from the heel up, the margins retaining more bloom.
            fissure = noise(125,29)+.63*noise(43,11)
            ribs = edge((fissure+.37*cloud-.53)*1.46)*edge((.33-v+.027*cloud)*5.)
            ink += .071*ribs-.19*edge(fissure-1.6)*ribs
            weather += .46*ribs
            h += .61*ribs
            for a,b,w in areoles(chart):
                i,j = int((a*.92+.04)*n),int((b*.92+.04)*n)
                window = np.s_[j-18:j+19,i-18:i+19]
                du = (u[window]-a)*82./w
                dv = (v[window]-b)*75./w
                r = np.hypot(du,dv)+.112*grain[window]
                lens = np.exp(-2.*r*r)
                pit = np.exp(-((r-.55)*4.)**2)
                nub = np.exp(-17.*r*r)
                h[window] += 1.86*lens-.79*pit+1.04*nub+.13*grain[window]*lens
                ink[window] += -.33*lens-.186*pit+.56*nub+grain[window]*lens*.096
                weather[window] += .73*lens+.26*pit
                # Short fibres grow in broken tufts at the centres of older pits.
                ray = np.sin(np.arctan2(dv,du)*11.+grain[window]*.53)
                tuft = edge((ray-.53)*2.65)*edge(1.-r*1.35)
                ink[window] += .37*tuft
                h[window] += .57*tuft
        elif chart in (4,5):
            # Brochidodromous vein loops turn up short of the rolled margin.
            lateral = np.abs(q)
            spine = np.exp(-(q/(.024-.012*v))**2)*(1.-.6*v)
            vein = spine.copy()
            for side in (-1,1):
                s = q*side
                for base in np.linspace(.035,.87,8):
                    birth = base+rng.uniform(-.03,.03)
                    line = v-birth-(.094*s+.14*s**3)*(1.-.79*birth)-.0026*grain
                    vein += (s>0)*.64*np.exp(-(line/.0046)**2)*edge(2.-2*s**3)
            capillaries = np.exp(-(noise(97,48)*6)**2)*edge(.56+.36*cloud)
            margin = edge((lateral-.82+.036*grain)*6.)
            weather = edge(weather+.65*edge((cloud+.27*grain+margin*1.12-2.2)*2.1))
            h = .45*h+1.84*vein+.21*capillaries-.61*weather
            ink += .28*vein+.051*capillaries+.078*margin-.23*weather
        elif chart == 6:
            folds = noise(45,5)+.5*noise(116,12)
            h = .28*h+.36*folds
            ink += .051*folds+.12*edge((v-.85)*7.)
            weather *= .21
        else:
            fibres = noise(38,4)+.44*noise(95,21)
            rib = np.exp(-(q*23)**2)
            h = .37*h+.35*fibres+.95*rib
            ink += .053*fibres+.14*rib
            weather = .53*edge(fibres+cloud*.44-1.19)+.31*weather
        dy,dx = np.gradient(h)
        tile = np.stack((.5-.54*dx,.5-.44*dy,ink,weather),axis=-1)
        i,j = n*(chart%4),n*(chart//4)
        book[j:j+n,i:i+n] = np.uint8(np.clip(tile*255.+.5,0,255))
    Image.fromarray(book).save(folder/'T_CollineCuticle.png',compress_level=4)


SKIN = """
float4 printInk = Texture2DSample(Lamina,LaminaSampler,AtlasUV);
float wear = saturate(printInk.a);
float value = clamp(.32 + 1.36*printInk.b,.25,1.65);
float3 tint = lerp(Pigment.rgb,Pigment.rgb*float3(1.48,.67,.40)+float3(.037,.013,.004),wear);
float3 colour = min(.82,tint*value*lerp(.63,1.,Access));
Nrm = normalize(float3((printInk.rg-.5)*.81,1.));
Spec = lerp(.28,.164,saturate(Tissue.y+wear*.28));
Rough = clamp(Tissue.y + .105*wear + .095*(.5-printInk.b),.47,.96);
Cavity = saturate(Access*(.83+.28*printInk.b));
"""


def materials(lib):
    lib.texture('T_CollineCuticle','data')
    for name,thin in [('M_CollineRaquette',False),('M_CollineSilk',True)]:
        through = 'LightThrough = colour*Tissue.x*float3(.86,1.,.72);\n' if thin else ''
        layer = block('Cuticle / cork and parenchyma',SKIN+through+'return colour;',
                      'Albedo Nrm Rough Spec Cavity'+(' LightThrough' if thin else ''),
                      Lamina='T_CollineCuticle', AtlasUV='UV', Tissue='UV1',
                      Pigment='Vertex', Access='Alpha')
        lib.material(name,layer,kind='leaves' if thin else 'surface',double=thin,instance=True)


class Plant:
    def __init__(self,seed):
        self.rng = np.random.default_rng(seed)
        self.rand = self.rng.uniform
        self.v = []
        self.tri = []
        self.count = 0

    def surface(self,p,t,uv,chart,rgb,access,tissue):
        shape = p.shape[:-1]
        v = np.empty((*shape,11),float)
        v[...,:3] = p
        v[...,3:5] = ((np.asarray(uv)*.92+.04)+(chart%4,chart//4))/(4.,2.)
        v[...,5:7] = tissue
        v[...,7:10] = rgb
        v[...,10] = access
        self.v.append(v.reshape(-1,11))
        self.tri.append(t+self.count)
        self.count += v.size//11

    def sheet(self,p,chart,rgb,access,tissue,reverse=False,uv=None):
        m,n = p.shape[:2]
        if uv is None:
            uv = np.stack(np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m)),axis=-1)
        t = mesh.grid(m,n)
        self.surface(p,t[:,::-1] if reverse else t,uv,chart,rgb,access,tissue)

    def cap(self,ring,tint,reverse=False):
        n = len(ring)-1
        a = np.arange(n)*tau/n
        uv = np.stack((np.cos(a),np.sin(a)),axis=1)*.185+.5
        t = np.stack((np.full(n,n),np.arange(n),(np.arange(n)+1)%n),axis=1)
        p = np.vstack((ring[:-1],ring[:-1].mean(axis=0)))
        self.surface(p,t[:,::-1] if reverse else t,np.vstack((uv,[.5,.5])),0,tint,.81,(0.,.82))

    def rod(self,path,radius,tint=BARK,sides=6,flute=.065,cap=True,subdivide=1,foot=False,knurl=0.):
        # Transport the frame through elbows; prevent the ridges spinning at forks.
        path = np.asarray(path,float)
        knots = path
        if subdivide>1:
            # Keep each socket fixed; trim the derivative beside tight bends.
            k = np.arange(len(path))
            spline = CubicHermiteSpline(k,path,np.gradient(path,axis=0)*.91)
            path = spline(np.linspace(0,len(path)-1,(len(path)-1)*subdivide+1))
        tangent = unit(np.gradient(path,axis=0))
        if knurl:
            # The inside of a short crook has a smaller radius than the stem.
            # Distribute its frame rotation across both adjacent internodes.
            coarse = unit(np.gradient(knots,axis=0))
            at = np.linspace(0,len(knots)-1,len(path))
            tangent = unit(np.stack([np.interp(at,np.arange(len(knots)),w) for w in coarse.T],axis=1))
        side = np.eye(3)[np.argmin(abs(tangent[0]))]
        axes = []
        for normal in tangent:
            side = unit(side-normal*np.dot(side,normal))
            axes.append(side)
        a = np.array(axes)[:,None,:]
        b = np.cross(tangent[:,None,:],a)
        s = np.linspace(0,1,len(path))[:,None]
        theta = np.linspace(0,tau,sides+1)[None,:]
        phase = self.rand(0,tau)
        grain = np.sin(theta*3+s*3.1+phase)+.63*np.cos(theta*5-s*6.7)
        r = np.interp(s,np.linspace(0,1,len(radius)),radius)*(1.+flute*grain)
        # Buttress ridges and asymmetric collar swelling are proportional to
        # cambium depth. Swellings increase towards the bases of the live pads.
        scar = np.cos(2.*theta+s*4.3+phase)
        bulb = np.exp(-((s-.81)*6.8)**2)
        r *= 1.+knurl*(.14*scar+.18*bulb+.16*np.cos(5*theta+1.6*s)*np.exp(-5*s))
        p = path[:,None,:]+r[...,None]*(a*np.cos(theta[...,None])+b*np.sin(theta[...,None]))
        rgb = tint*(.89+.14*s+.083*grain)[...,None]
        rgb = mix(rgb,np.array([.073,.089,.047]),(.55*knurl*bulb*(.57+.41*scar))[...,None])
        self.sheet(p,0,rgb,.69+.26*s,(0.,.794),True)
        if cap:self.cap(p[-1],tint*1.19)
        if foot:self.cap(p[0],tint*.72,True)
        return knots

    def emit(self,lib,name):
        v = np.concatenate(self.v)
        t = np.concatenate(self.tri)
        p = v[:,:3]
        # Normalise before accumulating so fine folded margins retain their shape.
        fn = unit(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]))
        normal = mesh.unit(mesh.accum(len(p),t,fn))
        # Soften the chart seam on round stems, not the flat ends of broken twigs.
        _,key,count = np.unique(np.round(p,7),axis=0,return_inverse=True,return_counts=True)
        key = key.ravel()
        pair = count[key]==2
        merged = np.stack([np.bincount(key,w) for w in normal.T],axis=1)[key]
        smooth = pair & (np.linalg.norm(merged,axis=1)>1.65)
        # The two planar paddle charts meet along the rounded perimeter.
        pad_skin = (v[:,3]>.25) & (v[:,4]<.5)
        smooth |= pair & pad_skin
        normal[smooth] = unit(merged[smooth])
        v[:,10] *= .63+.37*np.clip(p[:,2]/.22,0.,1.)
        # Dapple the interior without baking a sun direction. Convolve projected
        # tissue area over a short stem scale; the same branch contributes less
        # on the open side of a crown. Not a substitute for runtime shadowing.
        area = np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)*.5
        step = .032
        cell = (p-p.min(axis=0))/step+2.
        size = np.ceil(cell.max(axis=0)).astype(int)+3
        mass = np.zeros(size,float)
        np.add.at(mass,tuple(np.rint(cell[t].mean(axis=1)).astype(int).T),area)
        density = map_coordinates(gaussian_filter(mass,2.4),cell.T,order=1)/step**2
        v[:,10] *= .73+.27*np.exp(-2.16*density)
        mat = 'M_CollineRaquette' if name.startswith('SM_Pad') else 'M_CollineSilk'
        lib.add(name,mat,p,t,n=normal,uv=v[:,3:5],uv1=v[:,5:7],c=v[:,7:],collision=False,nanite=False)


# Bough envelopes: knots in metres followed by crown azimuth, outward tilt,
# segment length and growth habit. Broad mature fan vs a wind-broken stool.
FANS = (
    (((0,0,-.21),(-.012,.01,.083),(.034,.009,.29),(.014,.036,.46),(-.053,.052,.57),
      (-.084,.034,.76),(-.043,.021,.864),(-.069,.046,1.02)),
     ((5, [(-.22,.04,.814),(-.33,.034,.974),(-.367,.006,1.081)], 3.28,.52,.345,0),
      (7, [], .28,.058,.326,1),
      (3, [(.173,-.019,.521),(.276,-.07,.649),(.412,-.089,.736),(.536,-.098,.912)], -.29,.62,.307,2),
      (2, [(-.092,-.069,.371),(-.279,-.128,.391),(-.406,-.141,.507)], 3.44,.95,.314,3),
      (4, [(.048,.22,.659),(.161,.316,.704),(.222,.386,.847)], 1.24,.63,.314,1),
      (5, [(-.116,-.134,.851),(-.088,-.279,.884)], -1.43,.88,.289,4))),
    (((0,0,-.19),(.018,.004,.036),(-.046,.01,.186),(-.129,.017,.31),(-.105,.028,.423),
      (-.18,.027,.529),(-.208,0,.689)),
     ((6, [], 2.71,.14,.302,2),
      (3, [(-.29,.018,.349),(-.394,.087,.427),(-.571,.109,.398)], 3.12,1.16,.325,0),
      (2, [(.091,.085,.243),(.221,.126,.305),(.304,.127,.401),(.472,.158,.51)], .08,.94,.313,3),
      (4, [(.001,-.034,.519),(.14,-.095,.558),(.224,-.149,.676)], -.52,.52,.325,0),
      (2, [(-.118,-.119,.235),(-.194,-.26,.278),(-.198,-.374,.376)], -1.82,.98,.276,4),
      (3, [(-.098,.184,.396),(-.037,.329,.44)], 1.33,.74,.338,2)))
)

# Parent index, socket on margin (-1 to 1), angle from vertical, yaw, relative length.
SPRIGS = (
    ((0,-.75,-.43,-.48,.78),(0,.14,.21,.23,1.02),(0,.78,1.25,.25,.81),
     (2,-.54,-.27,.25,.71),(2,.51,.73,-.37,.93),(3,.43,.48,.56,.67)),
    ((0,.5,.68,.44,.94),(0,-.43,-.42,-.45,.99),(2,-.31,-.34,.73,.96),
     (2,.68,1.18,.52,.48),(1,.06,.22,-.45,.69)),
    ((0,-.32,-.13,-.42,1.),(0,.71,1.33,.35,.72),(1,.53,.9,.42,.67),
     (1,-.38,-.1,-.37,.88),(2,.32,.72,.44,.49)),
    ((0,.16,.73,-.08,.96),(0,-.81,-.44,.32,.91),(1,.66,1.18,-.21,.86),
     (1,-.56,-.22,.23,.92),(2,-.17,.085,.13,.61),(4,.32,.44,.48,.65)),
    ((0,.31,.85,.39,.92),(0,-.67,-.11,-.23,.86),(2,.16,.51,.85,.56)),
)


def pad_lens(n):
    """One convex cheek. Double spoke count at the shoulder and outer edge.

    Spend most of the resolution on silhouette, not the broad, almost flat
    centre. UV radius compensates for the last steep turn over the lip.
    """
    rings = [(n//4,.313,.309,.963),(n//2,.592,.582,.875),
             (n,.85,.835,.683),(n,.98,.942,.357),(n,1.,1.,0.)]
    coords = [(0.,0.,0.,1.)]
    faces = []
    start = previous = 0
    for count,r,uv_radius,height in rings:
        k = len(coords)
        for i in range(count):
            coords.append((tau*i/count,r,uv_radius,height))
            a = k+i
            b = k+(i+1)%count
            if previous == 0:
                faces.append((0,a,b))
            elif count == previous:
                c = start+i
                d = start+(i+1)%previous
                faces += [(c,a,b),(c,b,d)]
            elif not i%2:
                c = start+i//2
                d = start+(i//2+1)%previous
                faces += [(c,a,b),(c,b,d),(d,b,k+(i+2)%count)]
        start,previous = k,count
    return np.array(coords).T,np.array(faces)


def paddle(tree,root,az,tilt,length,old):
    rand = tree.rand
    chart = int(tree.rng.integers(1,4))
    axis = bearing(az)*sin(tilt)+Z*cos(tilt)
    width = bearing(az)*cos(tilt)-Z*sin(tilt)
    twist = rand(-.82,.82)
    width = width*cos(twist)+np.cross(axis,width)*sin(twist)
    front = np.cross(axis,width)
    a = length*rand(.204,.349)
    b = (.011+length*.024)*(.76+.32*old)
    bend,lean = rand(-.07,.066),rand(-.064,.068)
    phase = rand(0,tau)
    n = 36 if length<.228 else (44 if length>.318 else 40)
    (theta,r,tex_radius,z),faces = pad_lens(n)
    v = .5+.5*r*np.cos(theta)
    lateral = np.sin(theta)*r
    # The shoulder carries the mass, with a scar eating into one exposed edge.
    bite = np.exp(-((v-.59-.163*sin(phase))/.116)**2)*(.5+lateral*.5)**3
    variation = .042*np.sin(3*theta+phase)+.019*np.sin(6*theta-2.*phase)
    x = a*lateral*(.841+.303*v+.079*np.sin(5.2*v+phase)+variation*r**2-.129*bite)
    x += length*lean*np.sin(pi*v)
    y = length*bend*np.sin(pi*v)+.248*a*lateral*(v-.5)
    y += .0022*lateral*np.cos(v*16.+phase)
    depth = b*z*(1.17-.29*v+.062*np.sin(9.*v+phase)+.033*np.sin(3*theta+phase)*r)
    w = v+.017*lateral*np.sin(3.1*v+phase)+.007*r*r*np.sin(5.*theta)*np.cos(phase)
    rib = root+w[:,None]*axis*length+x[:,None]*width+y[:,None]*front
    tint = mix(np.array([.089,.168,.068]),np.array([.038,.092,.073]),old)*rand(.84,1.22)
    bleach = (.078+.063*old)*(.5+.5*np.cos(phase+2*lateral+5*v))
    base = np.clip(old*1.57-v*2.83-.36+.166*np.cos(6*lateral+v*5.),0,1)
    rgb = mix(tint,np.array([.123,.133,.056]),bleach[:,None])
    rgb = mix(rgb,BARK,np.maximum(.69*bite,base)[:,None])*(.85+.22*v+.051*np.sin(11*v+3*lateral))[:,None]
    uv = np.stack((.25+.25*np.sin(theta)*tex_radius,.5+.5*np.cos(theta)*tex_radius),axis=1)
    for side in range(2):
        cheek = rib+(1-2*side)*depth[:,None]*front
        tree.surface(cheek,faces if not side else faces[:,::-1],uv+[side*.5,0.],chart,rgb,
                     .74+.25*np.sin(pi*v)**.36,(0.,.578+.12*old))
    A,B,C = uv[faces].transpose(1,0,2)
    inverse = np.linalg.inv(np.stack([B-A,C-A],axis=-1))
    for alpha,t,w in areoles(chart):
        if rand() > .152:continue
        # Place the spine bases exactly on the same inked chart as the areoles.
        sign = 1. if alpha<.5 else -1.
        s,u = np.einsum('ijk,ik->ij',inverse,[alpha%.5,t]-A).T
        j = np.flatnonzero((s>=0)&(u>=0)&(s+u<=1.))[0]
        f = faces[j]
        p = rib[f]+sign*depth[f,None]*front
        at = p[0]*(1.-s[j]-u[j])+p[1]*s[j]+p[2]*u[j]
        normal = sign*unit(np.cross(p[1]-p[0],p[2]-p[0]))
        for k in range(1+int(rand()<.53)):
            spike = unit(normal+axis*rand(-.83,.42)+width*rand(-.42,.51))
            shade = np.array([.275,.202,.135])*rand(.66,1.44)
            tip = at+spike*w*rand(.006,.021)
            e = unit(np.cross(spike,axis))
            f = np.cross(spike,e)
            a = tree.rand(0,tau)+tau*np.arange(3)[:,None]/3.
            rim = at-spike*.00157+.00112*(np.cos(a)*e+np.sin(a)*f)
            tree.surface(np.vstack([rim,tip]),np.array([[0,1,3],[1,2,3],[2,0,3]]),
                         [[.31,.41],[.58,.42],[.46,.51],[.48,.89]],0,shade,.85,(0.,.78))
    return rib[-n:],axis


def opuntia(lib,index):
    tree = Plant(1791+index)
    path,arms = FANS[index]
    path = tree.rod(path,[.129,.097,.083,.071,.065,.047],sides=14,flute=.117,subdivide=4,foot=True,knurl=.68)
    for k in range(5):
        d = bearing(k*2.39+index)
        tree.rod([path[1]+.078*Z,.122*d-.004*Z,.198*d-.083*Z],
                 [.048,.04,.026],BARK*.73,7,.124,False)
    for k,(start,knots,az,tilt,size,habit) in enumerate(arms):
        branch = np.vstack([path[start],*knots])
        if knots:
            tree.rod(branch,[.069,.054,.041],BARK*tree.rand(.76,1.23),12,.092,subdivide=4,knurl=.89)
        if k in (0,2,4):
            at = branch[-2] if knots else path[start-1]
            direction = bearing(az+1.23)
            tree.rod([at,at+direction*.109+.062*Z,at+direction*.126+.116*Z],
                     [.033,.026,.014],BARK*1.22,8,.114,subdivide=2)
        first = branch[-1]-.054*(Z*cos(tilt)+bearing(az)*sin(tilt))
        limbs = [paddle(tree,first,az,tilt,size,.99)]
        for parent,side,incline,turn,factor in SPRIGS[habit]:
            p,axis = limbs[parent]
            socket = p[round(len(p)*1.087*side/tau)]
            angle = az+turn+tree.rand(-.19,.19)
            tilt = incline+tree.rand(-.139,.139)
            outward = bearing(angle)*sin(tilt)+Z*cos(tilt)
            root = socket-.009*axis-.016*outward
            age = np.clip(.55*factor+.19*(parent==0)-.16*(parent>1)+tree.rand(-.21,.114),0.,1.)
            limbs.append(paddle(tree,root,angle,tilt,size*factor*tree.rand(.9,1.09),age))
    tree.emit(lib,'SM_Pad'+str(index))


# Stem leaders are deliberately drawn, not grown by recursive symmetric forks.
# Coordinates in centimetres for convenient editing of individual crooks.
LEADERS = (
    (((0,0,-18),(-1,1,7),(4,1,23),(2,0,41),(8,-1,58),(14,-3,69),
      (15,-3,84),(23,-4,102),(20,-6,121)),
     ((1, [(-8,-2,19),(-14,-8,38),(-13,-12,56),(-24,-21,76),(-28,-20,92)]),
      (2, [(5,12,35),(1,17,51),(4,21,75),(12,27,83),(15,29,101)]),
      (3, [(16,2,47),(23,-2,51),(34,-6,64),(44,-8,73),(51,-7,89)]),
      (4, [(-4,7,69),(-14,12,74),(-26,12,83),(-30,19,96),(-39,21,103)]),
      (5, [(19,-14,76),(22,-19,89),(19,-24,96),(20,-28,103)]),
      (6, [(9,-3,93),(-1,-1,100),(-8,3,111),(-12,4,126)]))),
    (((0,0,-17),(2,0,6),(-1,2,19),(-10,1,27),(-14,0,38),(-25,3,49),
      (-32,4,64),(-40,4,72),(-45,2,90)),
     ((1, [(8,-5,18),(14,-15,29),(11,-21,40),(15,-31,56),(10,-34,68)]),
      (2, [(9,11,26),(18,15,37),(25,16,43),(30,14,54),(35,18,59)]),
      (2, [(-7,12,33),(-19,18,37),(-24,24,47),(-41,29,59),(-48,33,66)]),
      (3, [(-20,-8,31),(-25,-14,42),(-34,-21,44),(-47,-27,55),(-59,-31,67)]),
      (4, [(-12,4,46),(-4,9,59),(-7,10,78),(-5,12,92)]),
      (5, [(-26,-6,57),(-23,-17,64),(-28,-23,76),(-27,-24,82)])))
)


def leaf(tree,origin,az,slope,size,age,close):
    # Petiole and rolled blade share one skin. Each flank is sized separately;
    # long older leaves cup and dip, sometimes losing part of one margin.
    rand = tree.rand
    length = size*rand(.096,.152)
    width = rand(.146,.201)*length
    t = np.array([0.,.104,.167,.259,.412,.596,.765,.922,1.])[:,None]
    q = np.linspace(-1.,1.,5 if close else 3)[None,:]
    blade = np.array([.055,.052,.422,.742,.982,.924,.686,.334,.022])[:,None]
    blade = blade*(1.+q*rand(-.16,.16)+.061*np.sin(t*21.+az)*q)
    if rand()<.079:
        blade[tree.rng.integers(2,8),tree.rng.choice([0,-1])] *= rand(.46,.79)
    x = bearing(az)
    f = x*cos(slope)+Z*sin(slope)
    s = bearing(az+pi*.5)
    h = np.cross(f,s)
    roll = rand(-.57,.57)+rand(-.89,.89)*t**1.85+.14*np.sin(az+6.*t)
    cross = np.cos(roll)[...,None]*s+np.sin(roll)[...,None]*h
    up = np.cross(f,cross)
    drop = rand(.13,.41)+.189*age
    spine = origin+length*(t[...,None]*f+(t**1.5*(.139-drop*t))[...,None]*Z+
                           (t*t)[...,None]*s*rand(-.157,.143))
    cupping = rand(.011,.394)-.237*t*t+.138*np.sin(10.*t+az)
    fold = cupping*np.abs(q)-.34*q**4*(t-.23)+.094*np.sin(az+10.*t)*q**3
    p = spine+(q*blade*width)[...,None]*cross+(fold*blade*width)[...,None]*up
    pigment = mix(np.array([.104,.169,.058]),np.array([.037,.091,.057]),age)
    if rand()<.043: pigment = mix(pigment,GOLD*.71,rand(.38,.93))
    pigment *= rand(.72,1.32)
    tint = pigment*(.84+.19*t+.084*abs(q)+.051*np.sin(17.*t+az*q))[...,None]
    tint[:2] = TWIG*(.72+rand(0,.37))
    if rand()<.154: tint[-1] = GOLD*rand(.28,.65)
    # Allocate the vein chart to the blade rather than to the stem below it.
    uv = np.stack(np.broadcast_arrays(q*.5+.5,np.array([0.,.026,.085,.19,.367,.554,.746,.909,1.])[:,None]),axis=-1)
    tree.sheet(p,int(tree.rng.integers(4,6)),tint,.62+.361*t,(.74,.52+.134*age),uv=uv)


def flower(tree,origin,az,scale,bud):
    rand = tree.rand
    out = bearing(az)
    s = bearing(az+pi*.5)
    side = s*rand(-.014,.014)
    hook = np.array([origin,origin+.022*out+.008*Z,origin+.042*out+.58*side-.003*Z,
                     origin+.066*out+side-.045*Z])
    tree.rod(hook,[.0021,.00164,.003],np.array([.123,.102,.029]),6,0.,True,subdivide=2)
    axis = unit(.33*out-Z+s*rand(-.44,.44))
    across = unit(np.cross(axis,out))
    perpendicular = np.cross(axis,across)
    base = hook[-1]-.003*axis
    # Five imbricate panels unfurl independently. An open throat, not a red cone.
    for i in range(5):
        a = i*tau/5+az
        for calyx in (False,True):
            steps = 5 if calyx else (5 if bud else 9)
            t = np.linspace(0,1,steps)[:,None]
            q = np.linspace(-1.,1.,3 if calyx else (6 if bud else 8))[None,:]
            if calyx:
                radius = .00096+.0067*np.sin(t*2.13)+.0025*t
                fan = .168+.59*(1-t*t)
                height = t*rand(.015,.021)
                rgb = np.array([.087,.093,.017])*(.74+.46*t)[...,None]
            else:
                if bud:
                    radius = .001+.0087*np.sin(t*pi)**.63
                    height = .027*t
                else:
                    radius = (.0011+.019*np.sin(1.66*t)+.0108*t**5)*rand(.91,1.1)
                    height = t*rand(.039,.049)
                fan = .648+.177*np.sin(t*2.21)-.209*t**6
                rgb = mix(np.array([.161,.006,.008]),np.array([.485,.019,.032]),
                          (.2+.75*t+.13*q*q+.064*np.sin(q*7.+t*4))[...,None])*rand(.89,1.06)
            angle = a+q*fan+.31*t
            radial = np.cos(angle)[...,None]*across+np.sin(angle)[...,None]*perpendicular
            radius = radius*(1.+.093*q+.048*np.sin(q*5.+t*3.+i)*t)
            if not calyx:height = height*(1.-.146*q**4*t**3+.036*q*t+.021*np.cos(6.*q+i)*t**4)
            p = base+scale*(height[...,None]*axis+radius[...,None]*radial)
            tree.sheet(p,4 if calyx else 6,rgb,.64+.36*t,(.49,.62),True)
    if not bud:
        ivory = np.array([.467,.357,.182])
        core = base+axis*scale*.047
        tree.rod([base,core],[.0036,.00123],ivory,6,0.)
        for k in range(9):
            a = k*2.399
            radial = across*sin(a)+perpendicular*cos(a)
            tip = core+scale*(radial*rand(.0027,.0084)+axis*rand(-.007,.008))
            tree.rod([core-axis*.011*scale,tip-axis*.002,tip],[.0005,.00129,.00067],ivory,4,0.)


# A few petioles curl aside to leave room for their neighbours to set buds.
# Leader, shoot, node -> signed adjustments in bearing and elevation (radians).
PETIOLES = (
    {(1,2,3):(-.31,-.34), (3,3,4):(-.29,-.29), (3,4,13):(.89,.04),
     (5,3,7):(.39,.44), (5,4,10):(-.43,-.11), (5,4,12):(-.17,.23)},
    {(0,2,2):(.26,-.19)},
)


def trochetia(lib,index):
    tree = Plant(5557+index)
    rand = tree.rand
    main,arms = LEADERS[index]
    main = tree.rod(np.array(main)*.01,[.052,.035,.027,.02,.012,.0047],BARK,12,.121,subdivide=4,foot=True,knurl=.46)
    bloom_nodes = ({(1,2),(3,3),(5,1)}, {(0,2),(4,1)})[index]
    for k,path in enumerate([main]+[np.vstack([main[i],np.array(nodes)*.01]) for i,nodes in arms]):
        if k:
            tree.rod(path,[.02,.014,.009,.005],BARK*rand(.74,1.38),8,.106,subdivide=3,knurl=.39)
        yaw = np.arctan2(*path[-1,1::-1])
        shoot_count = 6
        for j in range(shoot_count):
            at = path[-1-j//2]
            axis = unit(path[-1-j//2]-path[-2-j//2])
            az = yaw+(.59 if j%2 else -.87)+rand(-1.,1.)
            if j>=4: az += 1.18*(-1)**j
            towards = bearing(az)
            vigour = rand(.86,1.18)
            forward = unit(.48*axis+(.59+rand(-.21,.36))*towards+Z*rand(-.28,.75))
            count = int(tree.rng.integers(10,16))
            t = np.linspace(0,1,count)[:,None]
            offset = (.038*np.sin(pi*t)+t**1.9*rand(-.058,.056))*bearing(az+pi*.5)
            branch = at+vigour*((.212*t*forward+offset)+(.108*t**2-.036*t)*Z)
            branch += .0029*np.sin(t*32)*towards
            # Short bare spurs are survivors of the previous flush.
            if j==5 and k%2:
                tree.rod(branch[::3],[.006,.003,.0019],BARK*1.36,5)
                tree.rod([branch[3],branch[3]+towards*.067+.045*Z],[.0031,.00096],BARK,4)
                continue
            tree.rod(branch,[.0053,.0034,.0023,.00163],TWIG*rand(.73,1.16),4,.028)
            if (k,j) in bloom_nodes:
                flower(tree,branch[-4],-pi*.5+rand(-.67,.67),rand(1.13,1.48),False)
            elif (j+2*k)%11==2:
                flower(tree,branch[-3],az,rand(.78,1.1),True)
            turn = rand(2.22,2.54)
            start = rand(-pi,pi)
            for i in range(1,count):
                f = i/(count-1)
                if rand()<.48*(1.-f)**2:continue
                face = start+turn*i+rand(-.31,.31)
                pitch = rand(-.25,.25)+.82*f*f+.11*(j%3)-.17
                size = vigour*(1.12-.46*f**5)
                yaw_bias,tip = PETIOLES[index].get((k,j,i),(0.,0.))
                leaf(tree,mix(branch[i],branch[i-1],.066),face+yaw_bias,pitch+tip,size,
                     np.clip(.98-.62*f**3+rand(-.17,.23),0.,1.),
                     (k,j) in bloom_nodes or (k==0 and j==1))
    tree.emit(lib,'SM_Bell'+str(index))


def blade(tree,origin,az,length,age,draught,lean):
    rand = tree.rand
    segments = 9+int(length>.319)+int(length>.456)+int(length>.614)
    t = np.linspace(0,1,segments+1)[:,None]
    q = np.array([-1.,0.,1.])[None,:]
    # Gravity bends the loaded tip; dry blades buckle on a single internode.
    snap = round(tree.rng.integers(4,8)*segments/9.) if rand()<.27*age else len(t)
    pitch = rand(.016,.366)+lean+t**1.72*(.61*age+rand(.49,1.53))
    pitch[snap:] += rand(.56,1.37)
    pitch = np.minimum(pitch,2.52)
    yaw = az+t*rand(-.81,.87)+.09*np.sin(7.*t+az)
    forward = np.column_stack((np.cos(yaw),np.sin(yaw),np.zeros_like(t)))
    direction = unit(np.cos(pitch)*Z+np.sin(pitch)*forward+draught*(.16+t**2))
    rib = origin+np.vstack((np.zeros(3),np.cumsum(direction[1:,:],axis=0)))*(length/segments)
    # Creased ends trail along the ground instead of continuing far below it.
    step = int(np.ceil(segments/3))
    rib[step:,2] = .006+np.logaddexp(0.,(rib[step:,2]-.006)*109.)/109.
    tangent = unit(np.gradient(rib,axis=0))
    # Parallel transport is essential where a folded, dry tip travels across
    # the prevailing wind. A fixed world-up frame would invert the margin.
    s = unit(np.cross(forward,Z))
    for i in range(1,len(tangent)):
        s[i] = unit(s[i-1]-np.dot(s[i-1],tangent[i])*tangent[i])
    up = unit(np.cross(tangent,s))
    cross = np.cross(up,tangent)
    roll = rand(-.84,.84)+rand(-2.2,2.1)*t**1.4
    side = cross*np.cos(roll)+up*np.sin(roll)
    normal = np.cross(tangent,side)
    width = rand(.0022,.0067)*(.77+.47*length)
    broken = rand()<.11*age
    radius = width*(1.-(.67 if broken else .964)*t**1.62)*(.92+.1*np.sin(t*21.+az))
    crest = radius*(.14+.34*(1-t))
    p = rib[:,None,:]+side[:,None,:]*(q*radius)[...,None]+normal[:,None,:]*(q*q*crest)[...,None]
    if broken:p[-1] += tangent[-1]*(q.T*min(rand(.001,.012),.44*np.linalg.norm(rib[-1]-rib[-2])))
    dry = mix(np.array([.17,.094,.038]),np.array([.403,.29,.145]),rand(.06,.98))
    live = mix(np.array([.042,.077,.014]),np.array([.158,.187,.035]),rand(.04,.86))
    straw = np.clip((age-.52)*2.65+.54*t**3+.24*t**9+.071*q,0,1)
    rgb = mix(live,dry,straw[...,None])*(.52+.58*np.sqrt(t)+.071*q**2)[...,None]
    rgb[0] = BARK*.61
    # Keep one deep attachment ring for sloping ground; skip the intervening
    # buried folds, not the straddling triangles or the visible crease.
    keep = p[:,:,2].max(axis=1)>-.002
    keep[0] = True
    tree.sheet(p[keep],7,rgb[keep],.49+.49*np.sqrt(t[keep]),(.57-.24*age,.608+.182*age))


def panicle(tree,origin,az,height,wind,open_head):
    rand = tree.rand
    out = bearing(az)
    side = bearing(az+pi*.5)
    t = np.linspace(0,1,17)[:,None]
    axis = origin+height*(t*Z+out*rand(.063,.43)*t**1.47+wind*t**2.5-
                          .122*t**5*Z+.041*np.sin(4.2*t)*side)
    tree.rod(axis,[.00227,.00156,.0012,.00048],GOLD*.71,4,.02)
    for i in range(9):
        angle = az+2.42*i+.37*sin(az*6.2+i*2.7)
        radial = bearing(angle)
        axis_dir = unit(axis[-2]-axis[-5])
        start = axis[11+i//2]
        spread = (.104 if open_head else .042)*rand(.74,1.16)*(1.-.059*i)
        reach = spread*(radial+axis_dir*rand(.39,1.53))
        curve = start+np.array([0.,.31,.69,1.])[:,None]*reach
        curve[1:3] += axis_dir*spread*.083
        tree.rod(curve,[.00087,.00044],GOLD*.86,4,.0,True,subdivide=2)
        for j in (1,2,3):
            # A small folded glume with an extended awn, individually oriented.
            aim = unit(axis_dir*rand(.28,.92)+radial*.62+side*rand(-.52,.52))
            away = unit(np.cross(aim,bearing(angle+1.23)))
            across = np.cross(away,aim)
            q = np.array([-1.,0.,1.])[None,:]
            length = rand(.016,.039)
            u = np.array([0.,.19,.41,.58,.72,1.])[:,None]
            width = np.array([.00033,.0019,.00237,.00131,.00032,.000081])[:,None]*rand(.77,1.13)
            root = mix(curve[j],curve[j-1],.085)
            p = root+(length*u)[...,None]*aim+width[...,None]*(q[...,None]*across+(.38+.55*u)[...,None]*(q**2)[...,None]*away)
            p += (.006*u*u)[...,None]*away+(.0021*u*(1.-u)*q)[...,None]*radial
            hull = GOLD*rand(.77,1.51)
            tree.sheet(p,7,hull*(.78+.46*u)[...,None],.91,(.42,.74))
            if j==3 or (j==1 and not i%2):
                # Shorter enclosing bract on the opposite side of the floret.
                tip = .81*length*u[:5]
                sheath = root+aim*tip[...,None]+(.82*width[:5]*q)[...,None]*across
                sheath -= (width[:5]*(.42+.41*q*q)+.002*tip/length)[...,None]*away
                tree.sheet(sheath,7,hull*.77,.82,(.29,.79),True)


def tussock(lib,index):
    tree = Plant(1593+index)
    rand = tree.rand
    wind = np.array([.92,.17,0.]) if index else np.array([.198,-.072,0.])
    clumps = 19 if index else 23
    for k in range(clumps):
        radius = (k/clumps)**.64
        az = 2.4*k+rand(-.52,.35)
        foot = bearing(az)*radius*(.147 if index else .122)-.057*Z
        foot[1] *= .73
        age = rand(.05,.46)+.34*radius+(.364 if not index else .077)
        length = rand(.517,.836) if index else rand(.41,.629)
        for i in range(int(tree.rng.integers(13,22))):
            lean = rand(.024,.27)+.21*radius
            base = foot+bearing(az+i*2.39)*rand(.0,.022)
            wear = np.clip(age+rand(-.31,.27),0.,1.)
            blade(tree,base,az+rand(-1.78,1.77),length*rand(.61,1.21)*(1.-.34*radius),
                  wear,wind*rand(.67,1.24),lean)
        if k in ((0,1,4,5,7,9,13,16) if index else (0,3,7,12)):
            panicle(tree,foot,az,rand(.683,.95) if index else rand(.534,.707),wind*.46,index)
    tree.emit(lib,'SM_Tussock'+str(index))


def build(lib):
    cuticle(lib.d)
    materials(lib)
    for grow in (opuntia,trochetia,tussock):
        for index in range(2):
            grow(lib,index)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    library = Assets(args.output)
    build(library)
    library.commit()
