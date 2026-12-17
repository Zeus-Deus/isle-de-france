"""Exercise the deliverable through its actual CLI in a clean private folder."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np


class Stride(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)
        entry = Path(__file__).with_name('generate.py')
        if entry.is_file():
            subprocess.run([sys.executable, '-B', str(entry), '--out', str(cls.out)], check=True)

    def mesh(self, name):
        path = self.out / f'SM_{name}Stride.npz'
        self.assertTrue(path.is_file(), f'missing generated {path.name}')
        with np.load(path, allow_pickle=False) as data:
            self.assertEqual(set(data.files), {'p', 't', 'n', 'uv', 'c'})
            p, t, n, uv, c = (data[key] for key in ('p', 't', 'n', 'uv', 'c'))
        for a, dim in ((p, 3), (n, 3), (c, 4), (uv, 2)):
            self.assertEqual(a.shape, (len(p), dim))
            self.assertEqual(a.dtype, np.float32)
            self.assertTrue(np.isfinite(a).all())
        self.assertEqual(t.dtype, np.int32)
        self.assertEqual(t.shape, (len(t), 3))
        self.assertGreaterEqual(t.min(), 0)
        self.assertLess(t.max(), len(p))
        self.assertTrue(np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-5))
        self.assertTrue(np.all((c > 0) & (c < 1)))
        a, b, d = p[t].transpose(1, 0, 2)
        cross = np.cross(b-a, d-a)
        self.assertGreater(np.linalg.norm(cross, axis=1).min(), 1e-11)
        self.assertGreater((cross * n[t].mean(axis=1)).sum(axis=1).min(), 0)
        return p*1000, n, t, c

    def test_right_sole_ground_footprint_and_outward_stripe(self):
        p, n, t, c = self.mesh('Shoe')
        x, y, z = p[p[:, 2] < 30].T
        self.assertAlmostEqual(z.min(), 0, places=4)
        self.assertAlmostEqual(x.min(), -70, delta=3)
        self.assertAlmostEqual(x.max(), 210, delta=3)
        self.assertTrue(98 < np.ptp(y) < 116)
        self.assertLess(y[x > 206].mean(), -3)
        self.assertGreater(n[p[:, 1] > 51, 1].mean(), .35)
        self.assertLess(n[p[:, 2] == 0, 2].mean(), -.4)
        self.assertTrue(np.any((p[:, 2] > 12) & (p[:, 2] < 23) & (c[:, 0] < .16)))


    def test_sculpted_upper_and_sock(self):
        p, n, t, c = self.mesh('Shoe')
        x,y,z = p.T
        self.assertAlmostEqual(z.max(), 230, delta=3)
        top = (x > 153) & (x < 185) & (abs(y) < 23) & (z > 35)
        self.assertTrue(47 < z[top].max() < 65)
        self.assertGreater(n[top,2].mean(), .6)
        self.assertGreater(c[top,0].mean(), .44)
        self.assertGreater(c[top,0].mean(), c[top,2].mean())
        self.assertTrue(57 < np.ptp(y[z > 140]) < 88)
        self.assertGreater(z[(x < -46) & (z < 105)].max(), 74)
        self.assertGreater(z[(x > 60) & (x < 70)].max(), 85)


    def test_tailored_facings_and_hardware(self):
        p, n, t, c = self.mesh('Shoe')
        x,y,z = p.T
        metal = (c[:,3] < .4) & (z > 43)
        for a in range(48, 124, 15):
            for s in (-1, 1):
                grommet = metal & (y*s > 6) & (abs(x-a) < 7)
                self.assertGreater(grommet.sum(), 45)
                self.assertTrue(6 < np.ptp(x[grommet]) < 12)
                self.assertGreater(np.ptp(c[grommet, 0]), .15)
        thread = (c[:,3] > .82) & (z > 33) & (x > 145) & (x < 175)
        self.assertGreater(np.ptp(y[thread]), 75)
        self.assertGreater(np.count_nonzero((c[:,0]-c[:,2] > .23) & (x > 146)), 40)
        self.assertGreater(z[(x > 33) & (x < 44) & (y < 9) & (y > -9) & (z < 115)].max(), 103)


    def test_criss_crosses_and_loose_bow(self):
        p,n,t,c = self.mesh('Shoe')
        x,y,z = p.T
        lace = (c[:,3] > .87) & (c[:,0] > .52)
        for mid in np.arange(55,124,15):
            at_cross = lace & (abs(y) < 7) & (abs(x-mid) < 6)
            self.assertGreater(at_cross.sum(), 25)
        bow = lace & (x > 40) & (x < 100) & (z > 87)
        self.assertGreater(np.ptp(y[bow]), 90)
        self.assertGreater(z[bow].max(), 112)
        self.assertLess(z[bow].max(), 126)
        self.assertLess(len(t), 48000)


    def test_low_sock_hidden_and_bow_draped(self):
        p,n,t,c = self.mesh('Shoe')
        x,y,z = p.T
        inner = np.isclose(c[:,3], .9) & (z < 67)
        self.assertTrue(inner.any())
        self.assertLess(np.abs(y[inner]).max(), 25)
        above = np.isclose(c[:,3], .895) & (z > 87)
        self.assertLess(np.max(abs(y[above])), 51)
        # Collar facing must cover the gap from the counter up to the roll.
        for s in (-1, 1):
            bridge = (abs(x)<18) & (s*y>32) & (z>53) & (z<66) & (c[:,3]<.89)
            self.assertGreater(bridge.sum(), 12)


    def test_tapered_shin_and_folded_cuff(self):
        p,n,t,c = self.mesh('Shin')
        x,y,z = p.T
        self.assertAlmostEqual(z.min(),115,delta=8)
        self.assertTrue(537 < z.max() < 565)
        self.assertGreater(np.ptp(x[(z>330)&(z<400)]),np.ptp(x[z<152])+9)
        self.assertTrue(96 < np.ptp(y[z<152]) < 129)
        self.assertGreater(np.ptp(c[z<165,0]), .12)
        self.assertGreater(c[:,1].mean(), c[:,2].mean())
        self.assertTrue((n[z<128,2] < -.75).any())
        self.assertGreater(np.mean(n[z>540,2]),.4)
        self.assertGreater(np.std(x[(z>193)&(z<450)&(abs(y)<8)&(x>0)]),3)
        self.assertLess(len(t), 22000)


    def test_articulation_overlap_and_whole_budget(self):
        thigh,n,t,c = self.mesh('Thigh')
        shin,_,s,_ = self.mesh('Shin')
        shoe,_,f,_ = self.mesh('Shoe')
        self.assertLessEqual(len(t)+len(s)+len(f),80000)
        self.assertAlmostEqual(thigh[:,2].max(),930,delta=8)
        self.assertGreater(np.ptp(thigh[thigh[:,2]>800,1]),160)
        self.assertLess(thigh[:,2].min(),436)
        self.assertLess(n[thigh[:,2]<433,2].mean(),-.5)
        self.assertGreater(shoe[:,2].max()-shin[:,2].min(),100)
        self.assertGreater(shin[:,2].max()-thigh[:,2].min(),115)
        # Project only the knee bands: a horizontal plane through a flexed
        # leg cuts the distant thigh too, and is not the joint silhouette.
        thigh = thigh[np.abs(thigh[:,2]-490) < 32]
        shin = shin[np.abs(shin[:,2]-490) < 32]
        for deg in (0,15,30,50,65):
            a = np.deg2rad(deg)
            both = np.vstack([shin-[0,0,490],(thigh-[0,0,490]) @ np.array([
                [np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])])
            both = both[np.abs(both[:,2]) < 8,:2]
            for b in np.linspace(-np.pi,np.pi,36):
                dot = both @ np.array([np.cos(b), np.sin(b)])
                self.assertGreater(dot.max(),54)
                self.assertLess(dot.max(),86)


    def test_tileable_weave_pair(self):
        from PIL import Image
        for name in ('Weave', 'Normal'):
            path = self.out / f'T_Stride{name}.png'
            self.assertTrue(path.exists(), f'missing {name} texture')
            with Image.open(path) as im:
                self.assertEqual(im.mode,'RGB')
                self.assertEqual(im.size,(1024,1024))
                a = np.asarray(im, float)
            for axis in (0,1):
                seam = np.abs(a.take(0,axis)-a.take(-1,axis)).mean()
                self.assertLess(seam,np.abs(np.diff(a,axis=axis)).mean()*1.45)
            if name == 'Normal':
                self.assertGreater(a[:,:,2].min(),170)
                self.assertGreater(a[:,:,0].std(),12)
                self.assertTrue(np.allclose(np.linalg.norm(a/127.5-1,axis=2),1,atol=.008))
            else:
                self.assertLess(abs((((a/255+.055)/1.055)**2.4).mean()-.5),.035)
                self.assertGreater(a.std(),9)


    def test_upper_cut_returns_behind_camera_side_and_ankle_taper(self):
        p,n,t,c = self.mesh('Thigh')
        x,y,z = p.T
        top = z>929
        self.assertLess(x[top].max(),0)
        self.assertLess(c[top,0].mean(),c[(z>710)&(z<780),0].mean()*.55)
        calf,_,_,_ = self.mesh('Shin')
        x,y,z = calf.T
        ankle = np.ptp(y[(z>157)&(z<230)])
        widest = np.ptp(y[(z>296)&(z<367)])
        self.assertGreater(widest/ankle,1.19)


    def test_aglets_rest_against_quarter(self):
        from scipy.spatial import cKDTree
        p,n,t,c = self.mesh('Shoe')
        aglet = np.isclose(c[:,3], .51)
        fabric = np.isclose(c[:,3], .81)
        for sign in (-1, 1):
            end = p[aglet & (sign*p[:,1]>0)]
            dist = cKDTree(p[fabric]).query(end)[0]
            self.assertLess(dist.min(),1.8)
            self.assertLess(np.median(dist),4.6)


    def test_occluded_lace_and_moulded_worn_toe_band(self):
        p,n,t,c = self.mesh('Shoe')
        x,y,z = p.T
        lace = np.isclose(c[:,3], .895)
        shade = np.percentile(c[lace,0],[5,95])
        self.assertGreater(shade[1]-shade[0],.22)
        guard = (x>169) & (z<26) & (z>6) & (c[:,3]>.56) & (c[:,3]<.61)
        self.assertGreater(guard.sum(),400)
        self.assertGreater(np.ptp(c[guard,0]),.13)


    def test_sock_flex_insert_stays_inside_calf(self):
        from scipy.spatial import cKDTree
        shoe,n,t,c = self.mesh('Shoe')
        leg,_,_,_ = self.mesh('Shin')
        # Compare sock envelope to the surrounding garment surface at matched
        # azimuth and height. Do not compare to the inside of the folded hem.
        outer = leg[(leg[:,2]>151) & (leg[:,2]<260)]
        def cylindrical(pts):
            theta = np.arctan2(pts[:,1],pts[:,0])
            return np.c_[50*np.cos(theta),50*np.sin(theta),pts[:,2]]
        tree = cKDTree(cylindrical(outer))
        sock = shoe[np.isclose(c[:,3], .9)]
        for deg in (-18,-12,0,12,18):
            a = np.deg2rad(deg)
            r = [[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]
            q = (sock-[0,0,100]) @ r + [0,0,100]
            q = q[q[:,2]>154]
            local = outer[tree.query(cylindrical(q))[1]]
            gap = np.linalg.norm(local[:,:2],axis=1)-np.linalg.norm(q[:,:2],axis=1)
            self.assertGreater(gap.min(),1)
        self.assertTrue(np.any((shoe[:,2]>229) & (n[:,2]>.99)))


if __name__ == '__main__':
    unittest.main()
