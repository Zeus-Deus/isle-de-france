"""Glass Row | Iri. Offline: python -IB baker.py INPUT NEW_OUTPUT.

Uses only the MPFB graphical data pinned by worker_sources.json (MakeHuman
Team, CC0 1.0; scaffold/LICENSE.md §C and LICENSE.ASSETS.md). No add-on.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tailor
import tailor_mesh as mesh
from tailor_portrait import hands, g
from tailor_work import fade
from lockkeeper_face import relax


class Baker(tailor.Pattern):
    def __init__(self, files):
        super().__init__(files, True)
        self.name = 'Iri'
        self.rng = np.random.default_rng(85511)
        J = self.J
        # Retain the game's identity rest rotations and absolute metre pivots.
        for name,x,z in [('pelvis',-33,912), ('spine_01',-48,986),
                         ('spine_02',-52,1079), ('spine_03',-41,1174),
                         ('neck_01',-24,1410), ('head',-8,1513)]:
            J[name] = np.array([x,0,z])*.001
        for side,sign in [('r',1),('l',-1)]:
            old = J['hand_'+side]
            elbow = J['lowerarm_'+side]
            for name,x,y,z in [('clavicle',-8,29,1368), ('upperarm',-22,182,1351),
                               ('lowerarm',-8,341,1122), ('hand',159,452,985),
                               ('thigh',-32,106,899), ('calf',-13,112,482),
                               ('foot',-46,119,90), ('ball',76,122,31)]:
                J[name+'_'+side] = np.array([x,sign*y,z])*.001
            # Enlarge the metacarpals and pad across the palm. Retain the
            # fingers' relative lengths. Apply the same map to the rig.
            W = J['hand_'+side]
            axis = mesh.unit(old-elbow)
            palm = -sign*mesh.unit(np.cross(J['index_01_'+side]-old,J['pinky_01_'+side]-old))
            basis = np.eye(3)*1.087-.072*np.outer(axis,axis)+.025*np.outer(palm,palm)
            use = self.v[:,1]*sign > abs(elbow[1])-.065
            d = self.v[use]-old
            blend = fade(d@axis,-.035,-.196)[:,None]
            self.v[use] = W+d@basis+blend*(J['lowerarm_'+side]-W-(elbow-old)@basis)
            for name in self.names[23:53]:
                if name.endswith(side):
                    J[name] = W+(J[name]-old)@basis
        # Shift the age mixture on the head and neck only; take the new
        # orbital helper as the origin so the crown stays independent of stride.
        head = (self.v[:,2]>self.eye[2]-.36)&(abs(self.v[:,1])<.225)
        for key,amount in [('african',.31),('asian',-.09),('caucasian',.04)]:
            v = np.loadtxt(files[key+'-female-old.target.gz'])
            idx = v[:,0].astype(int)
            self.v[idx] += head[idx,None]*v[:,[3,1,2]]*[.0985,-.0984,.1015]*amount
        ids = np.concatenate([np.arange(i,j+1) for i,j in self.groups['joint-r-eye']])
        ex,ey,ez = self.v[ids].mean(0)
        self.v[head] = (self.v[head]-[ex,0,ez])*[1.012,1.055,.987]+[.083,0,1.55]
        self.eye = self.v[ids].mean(0)
        self.h = self.v[head,2].max()
        for side,sign in [('l',-1),('r',1)]:
            eye = self.eye*[1,sign,1]-[.00022,0,.00062]
            J['eye_'+side] = eye
            J['brow_'+side] = eye+[-.018,0,.017-.0018*sign]
            for lid in ('upper','lower'):
                J['lid_'+lid+'_'+side] = eye-[.001,0,.0009]


def palms(a):
    start = len(a.pieces)
    hands(a)
    for i,side in enumerate(('r','l'),start):
        p,t,w,c,s,r,uv = a.pieces[i]
        wrist = a.J['hand_'+side]
        axis = mesh.unit(wrist-a.J['lowerarm_'+side])
        h = (p-wrist)@axis
        # Terminate under the turnback, well clear of the elbow lining.
        t = t[h[t].mean(axis=1) > (-.146 if side=='r' else -.13)]
        palm = mesh.unit(np.cross(a.J['index_01_'+side]-wrist,a.J['pinky_01_'+side]-wrist))
        if side=='r':
            palm = -palm
        c = c.copy()-[24,15,11]
        across = mesh.unit(np.cross(palm,a.J['middle_01_'+side]-wrist))
        forward = np.cross(across,palm)
        if side=='l':
            across = -across
        u,v = (p-wrist)@across,(p-wrist)@forward
        uv = mesh.asuv('hide',.33+u*3.84,.687-v*3.35)
        normal = mesh.normals(p,t)
        dorsal = fade(normal@palm,-.2,-.77)
        # Tendons fan out from the wrist into the four knuckles. Avoid
        # changing the finger pads used to solve the two working contacts.
        relief = np.zeros(len(p))
        for digit in ('thumb','index','middle','ring','pinky'):
            if digit!='thumb':
                knuckle = a.J[digit+'_01_'+side]-wrist
                x = knuckle@across
                line = x*(.26+.74*fade(v,-.006,.095))
                relief += .0013*g(u,line,.0045)*g(v,.064,.046)
                relief += .0017*g(u,x,.009)*g(v,knuckle@forward,.01)
            for k in (1,2,3):
                name = f'{digit}_0{k}_{side}'
                if digit!='thumb':
                    a.J[name] += palm*(.0047 if k==1 else .004)
                crease = np.linalg.norm(p-a.J[name],axis=1)
                c += g(crease,.009,.005)[:,None]*[12,3,4]
        p = p-(relief*dorsal)[:,None]*palm
        c += (relief*dorsal)[:,None]*[5820,3230,1910]
        flex = (g(v,.077+.18*u,.002)+g(v,.048-.28*u,.0023)+g(u,.006+9*(v-.032)**2,.0027))
        c -= (flex*fade(normal@palm,.25,.78)*g(v,.049,.043))[:,None]*[16,13,9]
        # A little paler on the two pads that take the tray. Neighbours
        # follow the welded topology; never diffuse from finger to finger.
        pad = g(h,.046,.023)*fade((p-wrist)@palm,.003,.014)
        c += pad[:,None]*[9,15,10]
        a.pieces[i] = p,t,relax(w,t,16),c,s,r,uv


def fit(root):
    import baker_clothes as cloth
    import baker_face
    a = Baker(tailor.load(Path(root)))
    cloth.shoes(a)
    cloth.trousers(a)
    cloth.coat(a)
    cloth.sleeves(a)
    palms(a)
    baker_face.portrait(a)
    return a


def dress(root,out):
    import baker_dye
    a = fit(root)
    mesh.save(a,Path(out))
    baker_dye.atlas(a,Path(out))


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('usage: baker.py INPUT NEW_OUTPUT')
    output = Path(sys.argv[2])
    output.mkdir(parents=True,exist_ok=False)
    dress(Path(sys.argv[1]),output)
