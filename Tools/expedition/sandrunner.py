"""A resident of the wrack line. Local +Y towards the mouth, +Z up, mm."""
from pathlib import Path
import sys
import numpy as np
from numpy import sin,cos,pi,exp
from scipy.ndimage import gaussian_filter
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Assets,block
from sandrunner_shape import Sculpt

# Coxa, carpal hinge, and planted tip. Mirrored sets from front to back.
LEGS=np.array([[[14,7,17],[36,19,34],[41,25,0]],
               [[15,2,17],[41,6,37],[53,6,0]],
               [[14,-4,16],[39,-12,35],[50,-16,0]],
               [[11,-10,16],[29,-25,32],[35,-34,0]]],float)
JOINT=[207,144,63]
CHALK=[226,218,180]
CELADON=[155,163,113]


def shell(a):
    # Broad exorbital shoulders, sunken orbital ledge, narrower stern.
    t=np.arange(60)*2*pi/60
    def squash(q):return np.sign(q)*abs(q)**.54
    rings=[]
    for z,r in [(11,.25),(11.4,.51),(12,.72),(14,.86),(16,.95),(19,1),(22,1),
                (24,.99),(25.7,.97),(27,.92),(28.4,.82),(29.2,.69),(29.85,.54),(30.25,.36),(30.5,.18),(30.6,.06)]:
        y=16.95*r*squash(sin(t))
        x=19.85*r*squash(cos(t))*(.952+.0042*y)
        ridge=np.maximum(0,(z-23.)/7.)
        top=z-ridge*(.53*np.cos(x*.64+y*.04)+.24*cos(.72*y))-.072*np.maximum(y-9.,0.)
        rings.append(np.c_[x,y,top])
    def colour(x,y,z,u,v):
        seam=abs(abs(x)-4.5-1.42*cos(.52*y)-.18*sin(2*y))
        garland=exp(-seam**2/1.76)*exp(-(y/10.)**4)
        dots=.07*sin(2.12*x+.2*y)*cos(y*1.72-x*.44)+.04*sin(8*x+y)
        pigment=np.array([159,168,113])*(.94+.08*cos(.62*x-.22*y)+dots-.25*garland)[:,None]
        under=np.clip((z-15.)/10.,0.,1.)[:,None]
        return pigment*under+[184,176,139]*(1-under)
    # Pinch the gastric groove and stipple two denser fields either side
    # of it. Seat each grain on an actual triangle, not the ideal envelope.
    dome=np.asarray(rings)
    x,y,z=dome.transpose(2,0,1)
    groove=abs(abs(x)-4.5-1.42*cos(.52*y)-.18*sin(2*y))
    z+=np.clip((z-24.)/4.,0.,1.)*(.37*cos(y*.36)-.36*exp(-groove**2/1.76))
    a.loft(dome,colour,.455,(3.1,1.3))
    p,t=a.parts[-1][:2];tri=p[t]
    tri=tri[(tri[:,:,2].min(1)>26.2)&(abs(tri[:,:,0].mean(1))>4.5)]
    for i in a.rng.choice(len(tri),107,replace=False):
        centre=a.rng.dirichlet([1.5]*3)@tri[i]
        a.bead(centre,a.rng.uniform(.15,.43)*np.array([1.,1.,.72]),
               a.rng.uniform(.91,1.11)*np.array([180,181,125]),6,3,.44)
    a.bead([0,15,18],[8,3.8,5.8],[98,90,58],12,7)
    a.tube([[0,15,27],[0,17,25],[0,18,23]], [2,1.8,.61],CELADON,12)
    for s in (-1,1):
        def line(path,r,c,n=10):a.tube(np.array(path)*[s,1,1],r,c,n)
        a.rig=(1,0)
        # Branchial seam curls up behind each pointed orbital corner.
        line([[15,-8.6,22],[17.6,-4,23],[18.3,1,23.4],[18.7,7,24],[18,12,24.8]],
             [.25,.61,.74,.56,.27],[181,189,129],8)
        line([[1,15,25],[6,16.3,25.9],[12,15.9,25.7],[17,14.4,25.8],[20.2,13.4,26.8]],
             [.72,1.05,1.28,1.62,.21],[185,186,133])
        line([[2,16,22],[6,16,21],[12,15,21.3],[17,14,22],[19,12,25]],
             [.78,1.04,1.18,1.28,.6],[205,194,134])
        line([[4,16,23.7],[9,16,23.55],[15,15,23.3],[18,13,24]],
             [1.32,1.64,1.48,.64],[71,70,44])
        a.bead([s*3.1,17.8,17.6],[2.67,1.44,4.14],[173,171,122])
        a.rig=(12+(s>0),1)
        for i in range(4):
            line([[4.6,18.3,15+i],[3.3,19.5,15+i],[1.6,19.3,15.6+i]],
                 [.21,.29,.26],CHALK,6)
        a.rig=(10+(s>0),0)
        line([[4,16,22],[4.4,17,25],[5.3,17.7,30],[5.8,17.9,34]],
             [2.28,1.84,1.5,2.1], [187,179,128],13)
        def eye(x,y,z,u,v):
            return np.array([43,32,24])+(np.clip(abs(z-34.1)*.34,0.,1.)**1.3)[:,None]*[126,111,55]
        a.bead([s*5.96,17.8,34.3],[2.49,2.52,4.47],eye,18,12,.132)
        line([[6,17.8,37],[6.26,17.85,39.1],[6.9,17.9,45],[7.49,17.78,49],[7.52,17.71,49.5]],
             [1.38,1.17,.82,.39,.175],[107,66,40],10)
        a.rig=(12+(s>0),0)
        line([[1,18,21],[1.8,19.6,21.6],[2.2,21,22.4],[2.7,24,23.2]], [.55,.52,.33,.15],JOINT,7)
        line([[2,19,21],[3,21,20.8],[6,23,21.6]],[.44,.27,.12],CHALK,6)


def walkers(a):
    for j in range(8):
        s=-1 if j<4 else 1
        hip,knee,toe=LEGS[j%4]*[s,1,1]
        k=[.94,1.,.96,.79][j%4]
        def coat(x,y,z,u,v):
            olive=np.array([154,161,116])
            dark=.37*exp(-((v-.93)/.092)**2)+.18*exp(-((u-.48)/.12)**2)
            return olive*(1.-dark+.095*sin(x*3+y*2)*cos(z*2)+.06*sin(21*u+48*v))[:,None]
        a.rig=(j+2,0)
        a.bead(hip,[3.64,3.42,3.36],JOINT)
        def segment(p,q,r,paint,bulge,n=11):
            t=np.array([0,.09,.26,.56,.82,.96,1])[:,None]
            path=p+(q-p)*t+4*t*(1-t)*np.array(bulge)
            a.tube(path,r*k*np.array([.5,.84,1,.93,.76,.66,.46]),paint,n,.69,repeat=(.42,.97))
            # Keel of small blunt denticles running out towards the carpus.
            if n==13:
                plate=a.parts[-1][0][:-2].reshape(7,n+1,3)
                for j0 in (1,2,3,4):
                    row=plate[j0];p0=np.argmax(row[:,2]+row[:,1]*.24)
                    for d in (.14,.51,.88):
                        o=(1.-d)*row[p0]+d*plate[j0+1,p0]
                        a.bead(o,[.37,.37,.45],[196,191,119],5,3)
        segment(hip,knee,3.43,coat,[.25*s,0,1.07],13)
        a.bead(knee,np.array([2.31,2.34,2.46])*k,JOINT,10,6)
        a.rig=(j+2,1)
        ankle=knee+(toe-knee)*.31+[s*4.3,.57,.7]
        joint=knee+(toe-knee)*.725+[s*3.18,.39,.25]
        segment(knee,ankle,2.92,coat,[s*.62,0,0])
        a.bead(ankle,np.array([1.98,1.92,1.81])*k,[193,137,69])
        segment(ankle,joint,2.14,coat,[s*.52,0,.2])
        a.bead(joint,np.array([1.31,1.31,1.39])*k,JOINT,8,4)
        shaft=joint+(toe-joint)*.58+[s*1.03,.12,0]
        a.tube([joint,shaft,toe+[0,0,1.4],toe],[1.17*k,.82*k,.42,.089],[124,79,34],9)


def pincers(a):
    # Fixed hooked fingers and independently pivoted cutting edges.
    for s in (-1,1):
        major=s>0
        a.rig=(14 if major else 16,0)
        def line(coords,r,col,n=11):a.tube(np.array(coords)*[s,1,1],r,col,n)
        line([[12,9,16],[16,12,15],[19,15,15],[20,18,15]], [3.15,3.4,3.21,2.37],CELADON)
        a.bead([20*s,18,15],[2.52,2.65,2.5],JOINT)
        line([[20,18,15],[19,21,15],[17,23,15]], [2.52,3.29,2.66], [184,183,131])
        r=np.array([7.22,4.65,6.42] if major else [5.26,3.29,4.39])
        o=np.array([14.5*s,23.5,14.4]);a.bead(o,r,[209,204,157],21,12,.425)
        for i in range(30 if major else 17):
            t=a.rng.uniform(.15,2.99);q=a.rng.uniform(-1.22,1.22)
            v=o+r*[cos(q)*cos(t),cos(q)*sin(t),sin(q)]
            a.bead(v,a.rng.uniform(.27,.53),CHALK,6,3)
        if major:
            line([[14,23,10.6],[10,24,10.1],[6,24,9],[3,24,8.5],[1.75,24,9.43]],
                 [2.4,2.67,1.82,.94,.33],CHALK)
            for i in range(7):
                a.bead([7+i*1.95,24,8+.047*(i-3)**2],[.62,.66,.85],CHALK,7,4)
            a.rig=(15,0)
            line([[10,24,16],[10,26.8,16],[10,27.7,16]],[1.84,1.69,1.21],[120,106,65])
            a.bead([10,27.69,16],[.91,.37,.91],[207,159,80],10,5)
            a.bead([5.56,24,13.23],[.81,.94,.71],CHALK,8,4)
            line([[10,24,16],[7,24,15.6],[4.4,24,14.25],[2.39,24,12.7],[1.69,24,11.44]],
                 [1.89,2.,1.55,1.08,.42],CHALK)
        else:
            line([[13,23,12],[10,24,11],[6.1,25,9.7],[3,25,9.18],[2.39,25,9.64]],
                 [1.82,1.52,1.04,.67,.29],CHALK)
            a.rig=(17,0)
            line([[11,24,15],[11,25.9,15],[11,26.7,15]],[1.39,1.3,1.03],[122,100,66])
            a.bead([-11,26.7,15],[.74,.28,.74],[199,159,84],9,5)
            a.bead([-5.3,25.,13.14],[.53,.61,.49],CHALK,8,4)
            line([[11,24,15],[8,24.5,14.9],[5,25,14.12],[3,25,13.3],[2.33,25,12.25]],
                 [1.61,1.58,1.08,.77,.29],CHALK)


def texture(lib):
    rng=np.random.default_rng(371)
    def dust(scale):
        v=gaussian_filter(rng.normal(size=(512,512)),scale,mode='wrap')
        return v/v.std()
    pearl=np.maximum(0,dust(2.75)-1.21)
    pigment=.49+.124*dust(13.)+.076*dust(4.)+.06*dust(.7)+.21*pearl
    v,u=np.gradient(.46*pearl+.036*dust(1.46))
    data=np.clip(np.stack([.5-u,.5-v,pigment],-1)*255.,0,255).astype('uint8')
    Image.fromarray(data).save(lib.d/'T_SandGrain.png')
    lib.texture('T_SandGrain','data')
    # Long split fibres and short bleached streaks; random phase bends round
    # the knots, and wraps at the tile boundaries in both directions.
    from scipy.ndimage import map_coordinates
    y,x=np.mgrid[:512,:512]
    path=y+4.*sin(4*pi*x/512.+.24*sin(6*pi*y/512.))+1.46*dust(26.)
    strand=map_coordinates(dust((1.,22.)),[path,x],mode='grid-wrap')
    pore=map_coordinates(dust((.5,6.)),[path,x],mode='grid-wrap')
    scar=np.maximum(0.,-strand-.97)
    tone=.52+.107*strand+.064*pore-.124*scar+.081*dust((9.,39.))+.043*dust(.8)
    dv,du=np.gradient(.146*strand+.088*pore-.155*scar+.044*dust(1.))
    fibres=np.clip(np.stack([.5-du,.5-dv,tone],-1)*255.,0,255).astype('uint8')
    Image.fromarray(fibres).save(lib.d/'T_StrandFibre.png')
    lib.texture('T_StrandFibre','data')


def build(lib):
    animal=Sculpt()
    shell(animal);walkers(animal);pincers(animal)
    animal.write(lib,'SM_SandRunner')
    from sandrunner_refuge import refuge
    refuge(lib)
    texture(lib)
    root=Path(__file__).parent/'shaders'
    common=(root/'sandrunner_joint.hlsl').read_text()
    def vec(p):return 'float3('+','.join(str(q) for q in p)+')'
    table=[]
    for j,(hip,knee,toe) in enumerate(LEGS):
        table.append(f'if (pair == {j}) {{ hip={vec(hip)}; knee={vec(knee)}; foot={vec(toe)}; }}')
    common=common.replace('// @legs','\n    '.join(table))
    motion=dict(Rig='UV1',Heave='S:0',Alert='S:0',Breath='S:0',Rake='S:0',Grip='S:0',
                **{f'Toe{j}':'V:0,0,0' for j in range(8)})
    pigment=block('Granular shell and bleached wrack',common+(root/'sandrunner.hlsl').read_text(),
                  'Albedo Nrm Rough Spec Cavity',Chart='UV',Tint='Vertex',Film='Alpha',Grit='T_SandGrain',Fibre='T_StrandFibre',**motion)
    gait=block('Grounded fans',common+(root/'sandrunner_gait.hlsl').read_text(),'Bend',**motion)
    lib.material('M_SandRunner',pigment,gait,instance=True)


if __name__=='__main__':
    library=Assets(Path(sys.argv[1]))
    if len(sys.argv)>2:
        library.join(Path(sys.argv[2]))
    build(library)
    library.commit()
