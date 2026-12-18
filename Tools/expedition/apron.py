"""Broken lava shelves and old reef framework. Model and plant in metres."""
from pathlib import Path
from math import hypot, sin, cos, radians
import struct
import sys

import numpy as np
from scipy.spatial import cKDTree, ConvexHull

if __name__ == '__main__':
    sys.path.append(str(Path.cwd() / 'Tools/expedition'))
from assets import Assets, block, mesh, load
from patchreef import Bank, frame, channel, chart, AXES


def mix(a, b, t):
    return np.asarray(a) + np.clip(t, 0, 1)[...,None]*(np.asarray(b)-a)


def fleck(x, y):
    return (.48*np.sin(x-.36*y)*np.cos(1.7*y+.31*x) + .35*np.cos(x*1.83+y)
            + .26*np.sin(2.4*y-.64*x) + .17*np.sin(.9*y+3.46*x))


# The central low ledge enters the holdfast. Further out the blocks rise
# into the gaps under the branches, trailing smaller fragments down-current.
# Offset, half lengths, strike angle, crown height, sediment colour bias.
STRATA = (
    [(0,0,.392,.232,-24,.056,0),(.286,-.14,.242,.147,-27,.084,1),
     (-.277,.084,.226,.139,24,.069,0),(.064,.217,.146,.107,-8,.043,2),
     (-.5,.20,.17,.109,-18,.039,2),(.423,-.258,.182,.123,-37,.046,0)],
    [(0,0,.323,.258,28,.044,1),(-.24,-.255,.233,.159,62,.088,0),
     (-.235,.117,.146,.064,62,.054,2),(.251,.012,.18,.176,23,.061,1),
     (-.279,-.443,.148,.111,46,.045,2)],
    [(0,0,.414,.255,19,.036,2),(-.218,.133,.154,.106,113,.031,0),
     (.352,.04,.228,.151,7,.061,1),(.102,-.238,.189,.105,27,.034,0),
     (-.416,.056,.182,.092,-44,.037,2)],
    [(0,0,.493,.264,-17,.043,0),(-.388,.051,.249,.128,22,.074,1),
     (.363,-.234,.252,.132,7,.051,2),(.433,.012,.102,.136,-35,.039,0),
     (-.38,-.16,.232,.088,32,.063,1),(-.112,-.311,.121,.081,7,.024,2)],
    [(0,0,.485,.221,32,.051,1),(-.322,-.235,.209,.132,33,.054,0),
     (.036,.314,.144,.186,9,.048,0),(.147,-.252,.145,.076,-7,.029,2),
     (.301,.204,.28,.138,6,.086,1),(.52,.245,.144,.076,-46,.044,2),
     (-.442,-.238,.143,.062,-17,.036,2)],
    [(0,0,.36,.19,-54,.038,0),(-.099,.267,.246,.149,-51,.082,0),
     (.273,-.13,.205,.157,8,.089,2),(-.223,-.109,.158,.083,74,.05,1),
     (-.146,.422,.182,.118,-27,.063,1)])

# Exposed stems, then the runnels in which grit collects.
SNAGS = {1:(.393,.205,32,.132), 3:(-.535,-.268,-75,.186), 5:(.432,.031,-8,.128)}
LEE = (((.332,.134),(-.463,-.072),(.432,-.33)),
       ((.045,-.424),(-.4,.046),(-.114,.314)),
       ((-.393,-.158),(.414,-.117),(.161,.279)),
       ((.441,-.10),(-.312,.278),(-.211,-.348)),
       ((-.434,.009),(-.172,.338),(.378,-.223)),
       ((-.368,.295),(-.26,-.234),(.051,-.32)))


class Outcrop:
    def __init__(self, k):
        self.k = k
        self.rng = np.random.default_rng(10859+73*k)
        self.verts, self.faces, self.count = [], [], 0

    def close(self, p, color, ao, relief, uv, top, bottom):
        # Rings from bottom to top, no open edges underneath the sand.
        rows,n = p.shape[:2]
        v = np.concatenate((p,uv,np.broadcast_to(relief,(rows,n))[...,None],
                            color,ao[...,None]),axis=2).reshape(-1,10)
        v = np.vstack((v,v[:n].mean(0),v[-n:].mean(0)))
        v[-2:,:3] = bottom,top
        i = np.arange(n); j = (i+1)%n; h = (rows-1)*n
        a = i + np.arange(rows-1)[:,None]*n
        b = j + np.arange(rows-1)[:,None]*n
        side = np.stack((a,b,a+n,b,b+n,a+n),-1).reshape(-1,3)
        t = np.vstack((side,np.column_stack((j,i,i*0+len(v)-2)),
                      np.column_stack((i+h,j+h,j*0+len(v)-1))))
        self.verts.append(v); self.faces.append(t+self.count); self.count+=len(v)

    def roof(self, x, y):
        # A low saddle under the shoulders. Leave the underside of the
        # thicket and especially the first whorl of the plate untouched.
        r = np.hypot(x,y)
        if self.k==2:return .012 + .104*np.maximum(r-.092,0.)
        if self.k in (3,4):return .16
        return .010 + .236*np.maximum(r-.086,0.)

    def stone(self, x, y, a, b, strike, height, bank, size):
        rng = self.rng
        n = (7,11,31,44)[size]
        th = (np.arange(n)+rng.uniform(-.22,.22,n))*(2*np.pi/n)
        phase = rng.uniform(-np.pi,np.pi,5)
        # Clip corners of the angular lava block. Incisions survive the
        # bevel at the lip; the deep course retreats a little under it.
        co,si = np.cos(th),np.sin(th)
        shape = (np.abs(co)**3+np.abs(si)**3)**(-1./3)
        shape *= (1+.126*np.sin(3*th+phase[0])+.081*np.cos(5*th+phase[1])
                  +.059*np.cos(9*th+phase[4])+rng.uniform(-.065,.065,n))
        fissure = np.exp(-((np.cos(th+phase[0])-.31)/.107)**2)
        shape *= 1-.26*fissure
        r = np.r_[.77,.98,1.,.926,np.linspace(.84,.84/(2+size*4),2+size*4)][:,None]
        if size>=2:
            # Break the broad flats into interrupted ribs. The current has
            # undercut the cross-strike faces; leave sand between courses.
            waist = (.64,.61,.41,.62,.68,.44)[self.k]
            b *= (waist if size==3 else .86) + .075*sin(phase[3])
            groove = np.exp(-((np.sin(th+phase[1])+.18)/.21)**2)
            shape *= 1.-.32*groove-.08*fissure
            # Abraded ends have lost the irregular points of the flanks.
            shape = np.minimum(shape,1.093/np.maximum(.1,np.abs(co)))
            height *= 1.59 if size==3 else 1.84
        co,si = co*shape*a,si*shape*b
        c,s = cos(radians(strike)),sin(radians(strike))
        u,v = x+(c*co-s*si)*r,y+(c*si+s*co)*r
        w = (fleck(u*28+phase[3],v*28)+.54*fleck(u*73,v*73+phase[2]))
        vein = np.exp(-((co*r/a+.2*si*r/b+.16+.095*w)/.105)**2)
        pits = np.maximum(0.,fleck(u*61+3,v*61)+.43*w-.40)
        cut = .31*vein+.31*fissure*r+.36*r**4+.32*pits
        z = height*(.95+.19*w+.16*np.sin(3*th+phase[4])*r-cut)
        z = np.minimum(z,self.roof(u,v)*(.906+.082*w))
        z[4:] = np.maximum(.0025,z[4:])
        if size>=2:
            # Break planar faces into scalloped terraces, then round the lip.
            shelf = .82+.11*np.sin(23*u+11*v+.67*w)+.085*fleck(u*38,v*38)
            # Opposing shoulders flare against a darker fracture line.
            split = np.exp(-((si*r/b+.16*co*r/a+.11*np.sin(21*u+phase[3]))/.145)**2)
            shelf -= .47*split
            z[4:] *= np.clip(shelf[4:],.23,1.)
            z[4:6] *= np.array([.79,.96])[:,None]
        if size==3:
            # Keep sound rock at the centre of the seam. The host foot
            # enters this tenon below the first whorl of living tissue.
            tenon = np.clip((.056-np.hypot(u,v))/.025,0.,1.)
            z[4:] = np.maximum(z[4:],.008*tenon[4:])
        z[3] = np.maximum(.001,z[4]*.50)
        z[2] = .23*z[3]-.004
        if size>=2:
            # Sand overtakes scalloped sections of the lip and climbs
            # partly up the flank. Keep the rounded outer ring below it.
            wash = np.clip(.27+.68*np.sin(5*th+phase[2])+.54*np.cos(8*th),0.,1.)
            z[3:7] -= wash*(z[3:7]+.003)*np.array([1.,.85,.47,.12])[:,None]
        z[2] = np.minimum(z[2],-.0042)
        z[1] = np.minimum(-.006,-.012-.004*w[1]); z[0] = -.024-.010*size
        # Dark basalt seams, tan calcareous cement and rose coralline
        # staining broken into patches with olive turf, not a grey cover.
        lichen = fleck(u*16+phase[1],v*16+phase[0])+.48*fleck(u*51,v*51)
        worn = np.clip(.32+.45*w+.25*lichen+.19*bank-.46*cut,0,1)
        rgb = mix([.063,.052,.045],[.386,.307,.214],worn)
        rgb = mix(rgb,[.15,.151,.072],(.27+lichen)*.82)
        rgb = mix(rgb,[.312,.119,.101],(-lichen-.38)*1.48)
        # Lighter skirts at the sediment boundary and pockets of lime.
        edge = np.clip((r-.61)*1.85+.22*w+.17*bank,0.,.86)
        rgb = mix(rgb,[.46,.394,.282],edge*.68)
        if size<2:
            rgb = mix(rgb,[.604,.533,.368],rng.uniform(.09,.85)*(.70+w*.36))
        else:
            # Fresh carbonate freckles, in contrast to the dark seams.
            crest = (.47+.52*fleck(u*32+phase[2],v*42)+.23*w)*np.clip(z*16,0,1)
            rgb = mix(rgb,[.631,.523,.336],.80*crest)
            rgb = mix(rgb,[.105,.075,.051],.68*split)
        rgb *= (1+.23*fleck(u*124,v*124)+.15*rng.random(u.shape)-.29*cut)[...,None]
        # Occlusion softens towards the pale fringe; exposed flanks
        # are pitted and darkest on the sheltered, inward-facing faces.
        shade = np.clip((.34-np.hypot(u,v))*(2.1 if self.k in (3,4) else 1.),0,.47)
        ao = np.clip(.94+.095*w-.36*cut-.31*(z<.005)-shade,.38,1.)
        uv = np.stack((u+.3*z,v+.44*z),-1)/.068
        p = np.stack((u,v,z),-1)
        self.close(p,rgb,ao,.37+.38*worn,uv,(x,y,z[-1].mean()),(x,y,z[0,0]))

    def crust(self, x, y, width, tall, bearing):
        # Tattered oxidised rims collected on one flank of a larger clast.
        # Fold the edge of each old cup inward; an eroded pit is left in
        # the centre. Each has a solid foot reaching through to the bed.
        a = np.arange(15)*2*np.pi/15
        co,si = np.cos(a),np.sin(a)
        lip = 1+.123*np.cos(5*a+3*x)+.07*np.sin(7*a+4*y)+.18*co
        r = np.array([.56,.74,.91,1.,.945,.71,.30])[:,None]
        u,v = width*r*lip*co,width*r*lip*si*.72
        c,s = cos(bearing),sin(bearing)
        u,v = x+c*u-s*v,y+s*u+c*v
        rib = fleck(u*81,v*81)
        z = np.array([-.025,-.009,.35*tall,.90*tall,tall,.84*tall,.69*tall])[:,None]
        z = z*(1+.11*co+.064*np.sin(a*6+y)+.061*rib)
        z = np.minimum(z,self.roof(u,v)*.92)
        clay = mix([.135,.069,.056],[.371,.225,.124],.48+.38*rib+.36*si)
        edge = np.array([0,0,.03,.35,.82,.22,0])[:,None]
        rgb = mix(clay,[.566,.463,.293],edge+.11*rib)
        ao = np.clip(np.array([.59,.66,.72,.91,.96,.78,.62])[:,None]+.079*rib,.53,1.)
        uv = np.stack((u-.15*z,v+.59*z),-1)/.044
        self.close(np.stack((u,v,z),-1),rgb,ao,.84,uv,
                   (x,y,z[-1].mean()*.89),(x,y,z[0].mean()))

    def snag(self, x, y, strike, reach):
        # Storm-torn dead staghorn. Chalk in the fresh fracture recess,
        # muddy green at the base; worn gnarled stems rather than live buds.
        d = radians(strike)
        out = np.array([cos(d),sin(d),0.]); side=np.array([-sin(d),cos(d),0.])
        up = np.array([0.,0.,1.]); base = np.array([x,y,0.])
        def bone(start,end,width,hook):
            vec = end-start
            axis = vec/np.linalg.norm(vec)
            a = np.cross(axis,side); a/=np.linalg.norm(a); b=np.cross(axis,a)
            n = 12
            th = np.arange(n)*(2*np.pi/n)
            t = np.r_[np.linspace(0,.89,10),.957,1.,.984,.952][:,None]
            # Keep the fractured cup concentric with the last bend. An
            # offset throat would cut through the outer wall of a twig.
            bend = np.sin(t*4.4)
            bend[-4:] = bend[-4]
            path = start + t*vec + bend*hook
            radial = a*np.cos(th[:,None])+b*np.sin(th[:,None])
            r = width*(1.12-.49*t+.084*np.sin(13*t+2*th)+self.rng.normal(0,.056,(len(t),n)))
            r[-3:] = r[-4]*np.array([.88,.55,.24])[:,None]
            p = path[:,None]+r[...,None]*radial
            p[-4:]+=axis*(width*.085*np.sin(3*th))[:,None]
            x0,y0,z0 = np.moveaxis(p,-1,0)
            wear = .47+z0*3.1+.26*fleck(82*x0,82*y0)-.12*np.sin(17*t+4*th)
            rgb = mix([.116,.104,.057],[.647,.565,.407],wear)
            rgb[-3:]*=np.array([1.13,.75,.49])[:,None,None]
            ao = np.clip(.57+3.5*z0,.44,.96); ao[-1]*=.64
            uv = np.stack((x0+.2*z0,y0+.62*z0),-1)/.039
            self.close(p,rgb,ao,.86,uv,path[-1]-axis*.001,path[0])
        joint = base + reach*(.45*up+.079*out)
        bone(base-.032*up,joint,.021,.005*side)
        for i,(t,l,h) in enumerate(((.515,.16,.29),(-.36,.222,.452),(-.026,-.278,.49))):
            fork = joint+reach*(side*t+out*l+up*h)
            bone(joint-.020*up,fork,.0118,.005*side*(-1)**i)
            if i!=1:
                spur=.45*(joint-.020*up)+.55*fork+.005*side*np.sin(.55*4.4)
                bone(spur,spur+.038*up+.024*out,.007,-.002*side)

    def save(self,lib):
        for j,course in enumerate(STRATA[self.k]):self.stone(*course,2 if j else 3)
        for x,y in LEE[self.k]:
            rng=self.rng
            for i in range(13):
                angle = rng.uniform(-180,180)
                radius = rng.uniform(.046,.112)/(1+i*.32)
                u,v = (rng.uniform(-1,1,2)*(.049+.013*i))+[x,y]
                self.stone(u,v,radius,radius*rng.uniform(.27,.75),angle,
                           rng.uniform(.011,.017)+radius*.24,int(rng.integers(3)),int(i<2))
        # Small discontinuous runs of old growth. The ridge on the
        # massive head runs cross-strike, not concentrically about it.
        runs = (((.396,-.235,.067,-.4),(-.39,.118,.049,1.)),
                ((-.212,-.333,.064,-.6),),
                ((.411,.003,.043,1.12),(-.343,.068,.035,-1.62)),
                ((-.412,.097,.083,-2.61),(.39,-.18,.053,-.74)),
                ((.353,.197,.082,-.65),(-.387,-.181,.061,-.51)),
                ((-.115,.361,.068,1.25),(.263,-.163,.066,.74)))
        for x,y,h,d in runs[self.k]:
            for i,(a,b,w,exposure) in enumerate(((0,0,.065,1),(.049,.016,.045,.84),
                    (-.065,.024,.051,.77),(.016,-.053,.040,.64),(-.083,.062,.032,.58))):
                self.crust(x+a*cos(d)-b*sin(d), y+b*cos(d)+a*sin(d), w,h*exposure,d+i*.78)
        if self.k in SNAGS:self.snag(*SNAGS[self.k])
        v = np.vstack(self.verts)
        # M_Garden: metric pore UV, strength & living fraction, linear
        # pigment and shelter. Everything here is non-living framework.
        lib.add(f'SM_Apron{self.k}','M_Garden',v[:,:3],np.vstack(self.faces),uv=v[:,3:5],
                uv1=np.column_stack((v[:,5],np.zeros(len(v)))),c=v[:,6:10],
                nanite=False,collision=False)


def build(lib):
    for i in range(6):Outcrop(i).save(lib)


# Turning volumes already include the largest swept body, blades and fish.
RESERVES = np.array([[-431.17,-588.17,-3.21,-414.83,-571.83,-1.45],
                     [-420.72,-588.12,-3.57,-416.83,-583.18,-2.50],
                     [-432.12,-582.92,-6.09,-427.38,-575.28,-4.83],
                     [-422.02,-575.22,-4.15,-418.33,-571.53,-3.33],
                     [-432.93,-588.93,-4.16,-419.27,-571.07,-1.43]])
RADII = np.array([.493,.388,.611,.414,.407,.264])


def hull(p):
    return p[ConvexHull(p).vertices]


# Separate on sloping planes as well as vertical ones. Low weathered rock
# can reach under a neighbour without overlapping a single living tip.
PLANES = np.vstack((np.tile(AXES,7),np.repeat([0.,-.45,.45,-1.,1.,-2.,2.],16)))
PLANES /= np.linalg.norm(PLANES,axis=0)


def bounds(p):
    q = p @ PLANES
    return q.min(0),q.max(0)


def clear(a,b):
    return a is None or b is None or max((a[0]-b[1]).max(),(b[0]-a[1]).max())>.013


def plant(folder, reef, slip, bank, nursery):
    data = reef.read_bytes()
    if struct.unpack_from('<4sI',data)!=(b'RF01',1866) or len(data)!=8+32*1866:
        raise ValueError('Expected reef placement table')
    rows = np.array(list(struct.iter_unpack('<I7f',data[8:])))
    depth = chart(slip)
    cells = np.memmap(slip,dtype='<u2',mode='r',offset=32,shape=(2913,2753))
    bed = Bank(bank)
    coral, shelf, snags = [],[],[]
    for i in range(6):
        p = load(nursery/f'SM_Garden{i}.bin')[0][:,:3].astype(float)
        if np.linalg.norm(p,axis=1).max()>RADII[i]:raise ValueError('Unexpected colony radius')
        coral.append(hull(p))
        p = load(folder/f'SM_Apron{i}.bin')[0][:,:3].astype(float)
        shelf.append(hull(p))
        # Six closed stems of fourteen twelve-sided rings and two end caps.
        snags.append(hull(p[-6*(14*12+2):]) if i in SNAGS else None)
    tree = cKDTree(rows[:,1:3])
    live = []
    for k,x,y,z,p,yaw,r,s in rows:
        h,gx,gy = bed.plane(x,y)
        pitch,roll,basis = frame(gx,gy,yaw)
        if abs(h-z)>1.e-6 or abs(depth(x,y)+z)>.012 or max(abs(p-pitch),abs(r-roll))>1.e-5:
            raise ValueError('Unseated colony')
        live.append(bounds(coral[int(k)]@basis*s+[x,y,z]))
    rng = np.random.default_rng(85671)
    planted, installed = [],{}
    # Densest along the near shoulder. Offshore, work broken strands;
    # leave open windows down to the sand even among mature heads.
    radii = np.linalg.norm(rows[:,1:3]+[422,580],axis=1)
    order = np.argsort(radii+rng.uniform(-4,4,len(rows))-5*(rows[:,0]==2))
    order = [*range(9),*(j for j in order if j>=9)]
    for j in order:
        kind,x,y,z,_,_,_,s = rows[j]; kind = int(kind)
        if kind==5 or abs(x+422)>37 or abs(y+580)>45:continue
        seam = sin(.54*x+.34*y)+.7*cos(.81*y-.3*x)
        if radii[j]>13 and seam+rng.random() < .033*(radii[j]-22)-.51*(kind==2):continue
        close = sorted(i for i in tree.query_ball_point([x,y],2.35) if i!=j)
        course = channel(x,y)
        plane = bed.plane(x,y)
        # The furthest query is within 1.90 + 1.0 m of this root. The
        # bilinear depth is bounded above by the surrounding grid samples.
        u,v = int((x+789)/.375),int((y+1044)/.375)
        bottom = float(cells[v-8:v+10,u-8:u+10].max())*.004-16.
        bound = s*RADII[kind]
        yaw0 = rng.uniform(-180,180)
        # Lead one end of the broken course towards the closest colony.
        if close and rng.random()<.78:
            other = min(close,key=lambda i:hypot(rows[i,1]-x,rows[i,2]-y))
            yaw0 = np.degrees(np.arctan2(rows[other,2]-y,rows[other,1]-x)) + rng.uniform(-23,23)
        large = rng.uniform(1.115,1.26) if radii[j]<12 else rng.uniform(.80,1.245)
        options = [3,4] if kind==2 else [2] if kind==3 else [0,0,1,5]
        for trial in range(15):
            k = int(rng.choice(options))
            ratio = large*(1.-.033*trial)
            # Keep a full shoulder between the bleached forks and the
            # smallest live framework; switch to a bare course below it.
            if k==3 and ratio<.947:k=4
            if k in (1,5) and ratio<.65:k=0
            scale = float(np.float32(ratio*s))
            strike = (-25,-119,5,157,24,112)[k]
            yaw = float(np.float32((yaw0-strike+trial*137.5+180)%360-180))
            pitch,roll,basis = frame(*plane[1:],yaw)
            q = shelf[k]@basis*scale
            radius = np.hypot(*q[:,:2].T).max()+.0001
            if radius>1. or course-radius<3.031:continue
            # FGarden: at every body centre sweeping this stone the
            # smoothstep fraction is at most fade. One root suffices.
            fade = max(0.,(radius+1.90-bound-1.97)/(4.-bound-1.97))
            crown = -z-bound
            limit = crown+max(0.,bottom-crown)*fade*fade*(3.-2.*fade)
            if limit+z+q[:,2].max()>-.032:continue
            q += [x,y,z]
            lo,hi = q.min(0),q.max(0)
            if hi[2]>-1.66 or (np.maximum(RESERVES[:,:3]-hi,lo-RESERVES[:,3:]).max(1)<.105).any():continue
            if not bed.fits(x,y,plane,radius,.015*scale):continue
            foot = bounds(q)
            if any(not clear(foot,live[i]) for i in close):continue
            tips = bounds(snags[k]@basis*scale+[x,y,z]) if k in SNAGS else None
            if any(not clear(tips,installed[i][0]) or not clear(foot,installed[i][1])
                   for i in close if i in installed):continue
            # Recede bare flanks into the sand around a longspine's test.
            # Keep the full-size reservation for all later neighbours.
            if tips is None and any(rows[i,0]==5 and hypot(rows[i,1]-x,rows[i,2]-y)<1.10 for i in close):
                small = float(np.float32(.87*scale))
                if bed.fits(x,y,plane,radius,.015*small):scale = small
            installed[j] = foot,tips
            planted.append((k,x,y,z,pitch,yaw,roll,scale))
            break
        if len(planted)>=490:break
    if not planted:raise ValueError('No suitable substrate')
    with (folder/'Apron.foot').open('xb') as f:
        f.write(struct.pack('<4sI',b'FOOT',len(planted)))
        for row in planted:f.write(struct.pack('<I7f',*row))
    print('Hardground',len(planted))


if __name__=='__main__':
    output, reef, slip, bank, nursery = map(Path,sys.argv[1:])
    output.mkdir(parents=True,exist_ok=False)
    assets = Assets(output)
    build(assets)
    assets.commit()
    plant(output,reef,slip,bank,nursery)