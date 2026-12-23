"""Oren | make a private fitting: python -IB lockkeeper.py INPUT NEW_OUTPUT.

Uses the graphical data pinned in worker_sources.json (MakeHuman Team, MPFB2,
CC0 1.0; see scaffold/LICENSE.md §C and LICENSE.ASSETS.md). No add-on code.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tailor
import tailor_mesh as mesh
from tailor_portrait import hands, g


class Watchman(tailor.Pattern):
    """Change the proportions in bind space; keep the work rig axes untouched."""
    def __init__(self, files):
        super().__init__(files, False)
        self.name = 'Oren'
        self.rng = np.random.default_rng(74631)
        self.sections = {}
        # Long upper arms, leaner frame, narrow stance. Move the entire hand
        # rigidly from the wrist to retain the nail beds and joint centres.
        J = self.J
        for side, sign in [('l', -1), ('r', 1)]:
            shoulder = np.array([-.021, .185*sign, 1.422])
            elbow = shoulder + [.018, .181*sign, -.211]
            wrist = elbow + [.187, .123*sign, -.129]
            E, W = J['lowerarm_'+side], J['hand_'+side]
            arm = self.v[:,1]*sign > abs(E[1])-.065
            blend = tailor.ramp(0, 1, (self.v[arm]-E) @ (W-E)/np.sum((W-E)**2))
            self.v[arm] += (elbow-E) + blend[:,None]*((wrist-W)-(elbow-E))
            for k in self.names[23:53]:
                if k.endswith(side):
                    J[k] += wrist-W
            for k, point in [('upperarm', shoulder), ('lowerarm', elbow), ('hand', wrist),
                             ('thigh', [-.036,.103*sign,.939]), ('calf', [-.021,.116*sign,.512]),
                             ('foot', [-.060,.119*sign,.091]), ('ball', [.084,.123*sign,.037]),
                             ('clavicle', [.002,.025*sign,1.441])]:
                J[k+'_'+side] = np.asarray(point)
        for key,x,z in [('pelvis',-.042,.966), ('spine_01',-.057,1.046),
                        ('spine_02',-.069,1.141), ('spine_03',-.077,1.235),
                        ('neck_01',-.025,1.512), ('head',.001,1.603)]:
            J[key] = np.array([x,0.,z])
        # Rebalance the three male age targets on the skull about the eye
        # helpers. Preserve the arm and hand regions already fitted above.
        delta = np.zeros_like(self.v)
        for key,amount in [('african',-.40), ('asian',.26), ('caucasian',.34)]:
            data = np.loadtxt(files[key+'-male-old.target.gz'])
            delta[data[:,0].astype(int)] += amount*data[:,[3,1,2]]*[.1066,-.1094,.0976]
        use = (self.v[:,2]>self.eye[2]-.205) & (abs(self.v[:,1]) < .151)
        self.v[use] += delta[use]
        helper = np.concatenate([np.arange(i,j+1) for i,j in self.groups['joint-r-eye']])
        source = self.v[helper].mean(0)
        self.v[use] = (self.v[use]-[source[0],0,source[2]])*[1.008,.946,1.018]+[.093,0,1.637]
        self.eye = self.v[helper].mean(0)
        self.h = self.v[use,2].max()
        for side,sign in [('r',1),('l',-1)]:
            eye = self.eye*[1,sign,1] - [.0004,0,.00155]
            J['eye_'+side] = eye
            J['brow_'+side] = eye + [-.019,0,.016]
            for part in ('upper','lower'):
                J['lid_'+part+'_'+side] = eye - [.001,0,.0009]

    def cut(self, name, fn):
        start = len(self.pieces)
        fn(self)
        self.sections[name] = slice(start,len(self.pieces))


def knuckles(a):
    from lockkeeper_face import relax
    first = len(a.pieces)
    hands(a)
    for i,side in enumerate(('r','l'),first):
        p,t,w,c,s,r,uv = a.pieces[i]
        c = c.copy()
        elbow, wrist = (a.J[k+'_'+side] for k in ['lowerarm','hand'])
        u = (p-elbow)@mesh.unit(wrist-elbow)
        # No arm running up inside the coat; only a seam allowance in cuff.
        t = t[u[t].mean(axis=1)>.151]
        for digit in ('thumb','index','middle','ring','pinky'):
            for k in (1,2):
                crease = np.linalg.norm(p-a.J[f'{digit}_0{k}_{side}'],axis=1)
                c += g(crease,.009,.006)[:,None]*[12,4,5]
        # Move the axes off the backs of the fingers through their centres.
        # Diffuse on the welded finger topology, never across adjacent tips.
        sign = 1 if side=='r' else -1
        palm = -sign*mesh.unit(np.cross(a.J['index_01_'+side]-wrist,
                                        a.J['pinky_01_'+side]-wrist))
        for digit in ('index','middle','ring','pinky'):
            for k in (1,2,3):
                a.J[f'{digit}_0{k}_{side}'] += .00435*palm
        w = relax(w,t,24)
        c += [39,35,27]
        a.pieces[i] = p,t,w,c,s,r,uv


def fit(root):
    import lockkeeper_boot, lockkeeper_coat, lockkeeper_face
    a = Watchman(tailor.load(root))
    a.cut('boot', lockkeeper_boot.boots)
    a.cut('trouser', lockkeeper_boot.breeches)
    a.cut('jacket', lockkeeper_coat.jacket)
    a.cut('collar', lockkeeper_coat.collar)
    a.cut('sleeve', lockkeeper_coat.sleeves)
    a.cut('hand', knuckles)
    a.cut('face', lockkeeper_face.sculpt)
    a.cut('hair', lockkeeper_face.groom)
    return a


def dress(root, out):
    import lockkeeper_dye
    a = fit(root)
    mesh.save(a, out)
    lockkeeper_dye.atlas(a, out)


def build(root, out):
    out.mkdir(parents=True, exist_ok=False)
    dress(root, out)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: lockkeeper.py INPUT NEW_OUTPUT')
    build(*map(Path,sys.argv[1:]))
