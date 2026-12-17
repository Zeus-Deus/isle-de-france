"""Exercise the real wrack CLI and validate the on-disk interchange contract."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from PIL import Image


class Wrack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)
        source = Path(__file__).with_name('generate.py')
        if source.exists():
            subprocess.run([sys.executable, '-B', source, '--out', cls.out], check=True)

    def family(self, name, count, span, budget):
        files = sorted(self.out.glob(f'SM_Wrack{name}*.npz'))
        self.assertEqual(len(files), count, name)
        sizes = []
        for path in files:
            with np.load(path, allow_pickle=False) as data:
                p, t, n, uv, c = [data[k] for k in ('p','t','n','uv','c')]
            for a, width in ((p,3),(t,3),(n,3),(uv,2),(c,4)):
                self.assertEqual(a.dtype, np.int32 if a is t else np.float32)
                self.assertEqual(a.shape, (len(t) if a is t else len(p),width))
                self.assertTrue(np.isfinite(a).all(), path)
            self.assertTrue(0 < len(t) <= budget, (path,len(t)))
            self.assertTrue(t.min() >= 0 and t.max() < len(p))
            np.testing.assert_allclose(np.linalg.norm(n,axis=1),1,atol=1e-5)
            self.assertTrue((c >= 0).all() and (c <= 1).all() and np.ptp(c[:,0]) > .015, path)
            self.assertTrue(.28 < c[:,3].mean() < .96)
            np.testing.assert_allclose(p[:,:2].max(0),-p[:,:2].min(0),atol=1e-6)
            self.assertEqual(p[:,2].min(),0)
            s = np.ptp(p,axis=0).max()
            self.assertTrue(span[0] <= s <= span[1],(path,s))
            sizes.append(round(float(s),5))
            a,b,e = p[t].transpose(1,0,2)
            f = np.cross(b-a,e-a)
            self.assertGreater(np.linalg.norm(f,axis=1).min(),1e-12,path)
            self.assertTrue((np.einsum('ij,ij->i',f,n[t].sum(1)) > 0).all(),path)
            u,v,w = uv[t].transpose(1,0,2)
            self.assertTrue((np.abs(np.linalg.det(np.stack([v-u,w-u],axis=1))) > 1e-11).all(),path)
        self.assertEqual(len(set(sizes)),count)

    def test_loose_needle_mats(self):
        self.family('Needles',5,(.05,.38),950)


    def test_sunworn_coral_skeletons(self):
        self.family('Finger',5,(.034,.23),50000)
        self.family('Colony',4,(.035,.175),50000)
        for path in [*self.out.glob('*Finger*.npz'),*self.out.glob('*Colony*.npz')]:
            with np.load(path) as a:
                p,n,t = a['p'],a['n'],a['t']
            v0,v1,v2 = p[t].transpose(1,0,2)
            self.assertGreater((np.cross(v1,v2)*v0).sum(),0)
            self.assertGreater((n*p).sum(1).mean(),.002)
            self.assertGreater(len(t),2200)
            self.assertLess(np.quantile(p[:,2],.03),.005)


    def test_surface_tiles(self):
        for kind in ('Coral','Fibre','Salt'):
            for channel in ('M','N'):
                path = self.out/f'T_Wrack{kind}_{channel}.png'
                self.assertTrue(path.is_file(),path)
                data = np.asarray(Image.open(path),dtype=float)/255
                self.assertEqual(data.shape,(512,512,3))
                for axis in (0,1):
                    edge = np.abs(data.take(0,axis)-data.take(-1,axis)).mean()
                    self.assertLess(edge,np.abs(np.diff(data,axis=axis)).mean()*2)
                if channel == 'N':
                    np.testing.assert_allclose(np.linalg.norm(data*2-1,axis=2),1,atol=.008)
                    self.assertGreater(data[...,0].std(),.047)
                else:
                    self.assertTrue((data.mean((0,1)) > .62).all())
                    self.assertGreater(data[...,0].std(),.045)


    def test_shells_and_chips(self):
        self.family('Shell',6,(.019,.08),9800)
        for path in self.out.glob('*Shell*.npz'):
            with np.load(path) as a:
                self.assertGreater(a['c'][:,0].mean(),a['c'][:,2].mean())
                self.assertLess(a['p'][:,2].max(),.03)


    def test_stranded_grass_and_weed(self):
        self.family('Grass',5,(.063,.42),3800)
        self.family('Sargassum',5,(.06,.32),9800)
        for path in [*self.out.glob('*Grass*.npz'),*self.out.glob('*Sargassum*.npz')]:
            with np.load(path) as a:
                self.assertLess(a['p'][:,2].max(),.068)
                self.assertLess(np.quantile(a['p'][:,2],.075),.006)
                self.assertGreater(np.ptp(a['c'][:,1]),.033)


    def test_casuarina_valves_and_stalks(self):
        self.family('Cone',4,(.017,.063),5700)
        for path in self.out.glob('*Cone*.npz'):
            with np.load(path) as a:
                self.assertGreater(len(a['t']),1250)
                self.assertLess(a['p'][:,2].max(),.024)
                self.assertLess(a['c'][:,:3].mean(),.22)


    def test_driftwood_and_twigs(self):
        self.family('Wood',5,(.138,.605),39500)
        self.family('Twig',5,(.055,.33),3850)
        for path in [*self.out.glob('*Wood*.npz'),*self.out.glob('*Twig*.npz')]:
            with np.load(path) as a:
                self.assertLess(a['p'][:,2].max(),.116)
                self.assertLess(np.quantile(a['p'][:,2],.03),.009)
                self.assertGreater(np.ptp(a['c'][:,0]),.055)


    def test_rigid_pieces_rest_on_a_face(self):
        for path in self.out.glob('SM_Wrack*.npz'):
            if path.stem.startswith(('SM_WrackGrass','SM_WrackSargassum','SM_WrackNeedles')):
                continue
            with np.load(path) as a:
                p = a['p']
            supports = np.unique(p[p[:,2] < .000001,:2],axis=0)
            self.assertGreaterEqual(len(supports),3,path)
            self.assertEqual(np.linalg.matrix_rank(supports-supports.mean(axis=0)),2,path)


    def test_skeletal_cups_have_real_depth(self):
        for variant in (2,4):
            with np.load(self.out/f'SM_WrackColony{variant}.npz') as a:
                p,n,t,c = [a[k] for k in ('p','n','t','c')]
            # Centres have a ring of at least eight higher, paler neighbours.
            centre = t.ravel()
            neighbour = np.roll(t,1,1).ravel()
            rise = np.einsum('ij,ij->i',p[neighbour]-p[centre],n[centre])
            lit = c[neighbour,0]-c[centre,0]
            good = (rise > .00033) & (lit > .037)
            self.assertGreater((np.bincount(centre[good])>=8).sum(),75 if variant==2 else 285)


    def test_axial_bores_at_fractured_ends(self):
        # At a tip or break a small patch of darker, exposed medulla is
        # distinguishable from the outer chalk via its roughness and albedo.
        for path in self.out.glob('*Finger*.npz'):
            with np.load(path) as a:
                c = a['c']
            pore = c[:,3] > .91
            self.assertGreater(pore.sum(),10,path)
            self.assertLess(c[pore,0].mean(),c[~pore,0].mean()*.74,path)


    def test_shell_lamella_visible_in_chipped_lip(self):
        for path in self.out.glob('*Shell*.npz'):
            with np.load(path) as a:
                c = a['c']
            lip = c[(c[:,3]>.66)&(c[:,3]<.72)]
            self.assertGreater(len(lip),350,path)
            self.assertGreater(np.ptp(lip[:,0]-lip[:,2]),.18,path)


    def test_silky_strand_density_and_bead_finish(self):
        for path in self.out.glob('*Grass*.npz'):
            with np.load(path) as a:
                p = a['p'][a['t']]
                edge = np.linalg.norm(np.roll(p,1,1)-p,axis=2)
                self.assertLess(np.quantile(edge,.75),.0058,path)
        for path in self.out.glob('*Sargassum*.npz'):
            with np.load(path) as a:
                c = a['c']
            amber = c[c[:,3]<.4]
            self.assertGreater(len(amber),25,path)
            self.assertGreater(amber[:,1].mean(),.11,path)


    def test_articulated_needle_and_cone_detail(self):
        # Mature cones need a dark inner slit in each light woody valve pair.
        for path in self.out.glob('*Cone*.npz'):
            with np.load(path) as a:
                c = a['c']
            self.assertGreater((c[:,0]<.021).mean(),.13,path)
        # Joint collars narrower than the stem diameter on the two hero tufts.
        for variant in (1,2):
            with np.load(self.out/f'SM_WrackNeedles{variant}.npz') as a:
                p,c = a['p'],a['c']
            self.assertGreater((c[:,3]>.85).sum(),78)


    def test_weathering_and_knots(self):
        for path in self.out.glob('*Wood*.npz'):
            with np.load(path) as a:
                c = a['c']
            cracks = c[c[:,3]>.9]
            self.assertGreater(len(cracks),18,path)
            self.assertLess(cracks[:,0].mean(),c[:,0].mean()*.67,path)


    def test_closed_winding_across_uv_splits(self):
        import trimesh
        for path in sorted(self.out.glob('SM_Wrack*.npz')):
            with self.subTest(asset=path.name), np.load(path) as a:
                m = trimesh.Trimesh(a['p'],a['t'])
                self.assertTrue(m.is_watertight)
                self.assertTrue(m.is_winding_consistent)
                self.assertGreater(m.volume,0)
                if 'Finger' in path.name or 'Colony' in path.name:
                    self.assertEqual(m.body_count,1)


if __name__ == '__main__':
    unittest.main()
