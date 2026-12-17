import unittest, tempfile, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image


class Filao(unittest.TestCase):
    def build(self, *args):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        generator = Path(__file__).with_name('generate.py')
        if generator.exists():
            r = subprocess.run([sys.executable, '-B', str(generator), '--out', str(out), *args])
            self.assertEqual(r.returncode, 0, f'generator failed to provide {args}')
        return out

    def test_bark(self):
        out = self.build('--only', 'bark')
        albedo, normal = [out/f'T_FilaoBark{x}.png' for x in ('', 'N')]
        self.assertTrue(albedo.exists() and normal.exists(), 'missing tileable photo and DX relief')
        a, b = [np.asarray(Image.open(path), dtype=np.float32) for path in (albedo, normal)]
        self.assertEqual(a.shape, (2048, 2048, 3))
        self.assertEqual(a.shape, b.shape)
        self.assertTrue(59 < a.mean() < 116 and a.std() > 15, (a.mean(), a.std()))
        self.assertTrue(b[:,:,2].mean() > 206 and b[:,:,1].std() > 9)
        for axis in (0,1):
            self.assertLess(np.abs(a.take(0,axis)-a.take(-1,axis)).mean(), 2.3*np.abs(np.diff(a,axis=axis)).mean())

    def test_sprays(self):
        out = self.build('--only', 'sprays')
        p = out/'T_FilaoSprays.png'
        self.assertTrue(p.exists(), 'need fine branchlet atlas')
        a = np.asarray(Image.open(p))
        self.assertEqual(a.shape, (4096,4096,4))
        self.assertGreater(a[:,:,:3].min(), 0, 'black halo')
        for row in np.vsplit(a,2):
            for tile in np.hsplit(row,4):
                alpha = tile[:,:,3]
                self.assertEqual(max(alpha[:6].max(), alpha[-6:].max(), alpha[:,:6].max(), alpha[:,-6:].max()),0)
                self.assertTrue(.125 < np.mean(alpha>95) < .49, np.mean(alpha>95))
                self.assertTrue(alpha[:80,490:534].max() > 200)
                self.assertGreater(np.mean((alpha>16) & (alpha<235)), .025)
                self.assertGreater(np.count_nonzero(np.diff((alpha[1200]>90).astype(int))), 40)
                self.assertGreater(tile[:,:,1][alpha>127].std(),12)

    def mesh(self, p):
        self.assertTrue(p.exists(), f'missing {p.name}')
        with np.load(p, allow_pickle=False) as data:
            a = dict(data)
        n = len(a['p'])
        for key, width in [('p',3),('t',3),('n',3),('uv',2),('c',4)]:
            v = a[key]
            self.assertEqual(v.dtype, np.int32 if key == 't' else np.float32)
            self.assertTrue(np.isfinite(v).all())
            self.assertEqual(v.shape,(len(v) if key == 't' else n,width))
        self.assertTrue(np.all((a['c'] >= 0) & (a['c'] <= 1)))
        self.assertTrue((np.ptp(a['c'], axis=0)>.19).all())
        self.assertTrue(np.allclose(np.linalg.norm(a['n'],axis=1),1.,atol=.0001))
        t = a['t']
        self.assertTrue(t.max() < n and t.min() >= 0)
        xyz = a['p'][t]
        normal = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        self.assertTrue(np.linalg.norm(normal,axis=1).min()>1e-10)
        self.assertTrue(np.mean((normal * a['n'][t].mean(axis=1)).sum(axis=1)>0)>.992)
        return a

    def test_scaffold(self):
        root = self.build('--only', 'wood')
        a = self.mesh(root/'SM_FilaoABark.npz')
        p = a['p']
        self.assertTrue(-.9 < p[:,2].min() < -.1)
        self.assertTrue(9 < p[:,2].max() < 15)
        self.assertTrue(-5.4 < p[p[:,2].argmax(),1] < -2.7)
        self.assertTrue(np.ptp(p[p[:,2]<.25], axis=0)[:2].min()>3.3)
        self.assertGreater(np.ptp(a['uv'][:,1]), 8)
        self.assertLess(len(a['t']), 65000)
        self.assertGreater(len(p[(p[:,2]>.5)&(p[:,2]<2)]),1000)

    def test_continuous_bole(self):
        from wood import Tree,A
        t = Tree(2937)
        t.scaffold(A)
        p,n,uv,c,_ = t.bark.parts[0]
        self.assertGreater(np.ptp(p[:,2]),11, 'spurious join in centre of trunk')
        self.assertGreater(np.ptp(uv[:,1]),10)
        self.assertLess(np.linalg.norm(p[0]-p[56]),1e-6)

    def test_overhang(self):
        root = self.build('--only', 'A')
        wood = self.mesh(root/'SM_FilaoABark.npz')
        needles = self.mesh(root/'SM_FilaoALeaf.npz')
        self.assertLess(len(wood['t'])+len(needles['t']), 140000)
        self.assertGreater(len(needles['t']), 22000)
        p = needles['p']
        self.assertGreater(p[:,2].min(), 2.08)
        self.assertLess(p[:,2].min(), 3.8)
        self.assertLess(p[:,1].min(), -7.5)
        self.assertGreater(np.ptp(p[:,0]), 8.)
        self.assertGreater(p[:,2].max(), 10)
        self.assertGreater(wood['p'][wood['p'][:,2] > 4].shape[0],13000)
        uv = needles['uv']
        self.assertTrue(np.all((uv >= 0) & (uv <= 1)))
        cells = (uv*[4,2]).astype(int)
        self.assertEqual(len(np.unique(cells, axis=0)),8)
        self.assertTrue(np.all(np.ptp(cells[needles['t']],axis=1)==0))
        xyz = p[needles['t']]
        area = np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=-1).sum()*.5
        self.assertTrue(550 < area < 2800, area)

    def test_strand_spacing(self):
        from sprays import spray
        for seed in range(8):
            alpha = spray(seed)[:,:,3]
            coverage = np.mean(alpha>95)
            self.assertTrue(.146 < coverage < .255, (seed,coverage))
            self.assertGreater(np.mean(alpha[480:-180]>245),.045)

    def test_porous_crown(self):
        root = self.build('--only', 'A')
        a = self.mesh(root/'SM_FilaoALeaf.npz')
        p = a['p'][a['t']]
        f = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        self.assertTrue(290 < np.abs(f[:,0]).sum()/2 < 540, np.abs(f[:,0]).sum()/2)
        self.assertLess(np.abs(f[:,2]).sum()/np.abs(f[:,0]).sum(),.64)
        self.assertGreater((f * a['n'][a['t']].mean(axis=1)).sum(axis=1).min(),0)

    def test_integrated_base(self):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        root = self.build('--only', 'A')
        a = self.mesh(root/'SM_FilaoABark.npz')
        p, remap = np.unique(a['p'].round(5),axis=0,return_inverse=True)
        t = remap.ravel()[a['t']]
        i,j = t.ravel(),np.roll(t,1,axis=1).ravel()
        _, labels = connected_components(coo_matrix((np.ones(len(i)),(i,j)),shape=(len(p),len(p))),directed=False)
        base = p[labels == labels[np.argmin(np.linalg.norm(p,axis=1))]]
        self.assertGreater(np.ptp(base[base[:,2]<.33],axis=0)[:2].min(), 3.25, 'roots disconnected from bole')
        self.assertGreater(np.ptp(base[base[:,2]>2.5],axis=0)[0],1.6, 'fork disconnected from bole')
        self.assertGreater(base[:,2].max(),4.62)
        self.assertLess(np.ptp(a['uv'][a['t']],axis=1).max(),1.15)

    def test_collection(self):
        root = self.build()
        labels = ['A','B','C','D','Far']
        expected = {f'SM_Filao{x}{k}.npz' for x in labels for k in ('Bark','Leaf')}
        expected |= {f'T_Filao{k}.png' for k in ('Bark','BarkN','Sprays')}
        self.assertEqual(expected,{p.name for p in root.iterdir()})
        heights = []
        for name in labels:
            with self.subTest(name=name):
                b,l = [self.mesh(root/f'SM_Filao{name}{kind}.npz') for kind in ('Bark','Leaf')]
                self.assertLessEqual(len(b['t'])+len(l['t']),25000 if name=='Far' else 139999)
                height = max(b['p'][:,2].max(), l['p'][:,2].max())
                high = l['p'][l['p'][:,2] > height-1.6]
                self.assertTrue(-6.7 < np.median(high[:,1]) < -2.55, np.median(high[:,1]))
                self.assertTrue(10 < height < 18.3, height)
                self.assertGreater(l['p'][:,2].min(), 2.)
                self.assertLess(np.ptp(l['p'][:,0]),18)
                self.assertLess(np.ptp(l['p'][:,1]),18)
                self.assertTrue(-.78 < b['p'][:,2].min() < -.1)
                self.assertGreater(np.ptp(b['p'][b['p'][:,2]<.35],axis=0)[:2].min(), 3.)
                self.assertTrue(np.all((l['uv']>=0)&(l['uv']<=1)))
                if name!='Far': heights.append(height)
        self.assertGreater(np.ptp(heights),3.7)

    def test_surface_orientation(self):
        root = self.build()
        for path in sorted(root.glob('*.npz')):
            with self.subTest(asset=path.name):
                a = self.mesh(path)
                idx = a['t']
                q = a['p'][idx]
                cross = np.cross(q[:,1]-q[:,0], q[:,2]-q[:,0])
                alignment = (a['n'][idx].mean(axis=1)*cross).sum(axis=1)
                self.assertGreater(alignment.min(),0,'face normal opposes smoothed normal')
                u,v = [a['uv'][idx[:,k]]-a['uv'][idx[:,0]] for k in (1,2)]
                self.assertGreater(np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).min(),1e-10)

    def test_loose_hanging_filaments(self):
        root = self.build('--only', 'A')
        a = self.mesh(root/'SM_FilaoALeaf.npz')
        xyz = a['p'][a['t']]
        spread = np.ptp(a['uv'][a['t']],axis=1).max(axis=1)
        strands = xyz[spread < .003]
        self.assertGreater(len(strands),3000,'insufficient near-field detail')
        self.assertLess(strands[:,:,2].min(),4.3)
        self.assertTrue(np.all(np.linalg.norm(strands[:,1]-strands[:,0],axis=1)<.25))
        step = np.linalg.norm(np.diff(strands[:,[0,1,2,0]],axis=1),axis=2).min(axis=1)
        self.assertLess(np.median(step),.0025)
        cards = xyz[spread > .01]
        self.assertGreater(len(cards),22000)
        f = np.cross(cards[:,1]-cards[:,0],cards[:,2]-cards[:,0])
        self.assertLess(np.abs(f[:,2]).sum()/np.abs(f[:,0]).sum(),.51)

    def test_far_pegs(self):
        root = self.build('--only', 'Far')
        leaves = self.mesh(root/'SM_FilaoFarLeaf.npz')
        uv = leaves['uv']*[4,2]%1
        pegs = (np.abs(uv[:,0]-.5)<.001)&(uv[:,1]<.011)
        self.assertGreater(np.count_nonzero(pegs),900,'too few centred branch attachments')
        self.assertGreater(len(leaves['t']),7200)
        self.assertLessEqual(len(leaves['t'])+len(self.mesh(root/'SM_FilaoFarBark.npz')['t']),25000)

    def test_splintered_wounds(self):
        from wood import Tree,A,unit
        tr = Tree(2937)
        tr.scaffold(A)
        crowns = []
        for start,path,sides,kind in tr.strokes:
            if kind != 'snag': continue
            origin = path[-1,:3]
            along = unit(path[-1,:3]-path[-2,:3])
            end,n,uv,c,t = tr.bark.parts[start+1]
            profile = (end-origin)@along/path[-1,3]
            depth = profile[c[:,1]<.3].min()
            self.assertLess(depth,-.5)
            crowns.append(profile.max())
        self.assertGreater(max(crowns),1.05,'no separated splinters')
        self.assertGreater(np.ptp(crowns),.6,'breaks all at same height')

    def test_irregular_silhouettes(self):
        from sprays import spray
        tiles = [spray(i) for i in range(8)]
        a = np.array([tile[:,:,3]>95 for tile in tiles])
        balance = a[:,:,:512].mean((1,2))/a[:,:,512:].mean((1,2))
        self.assertGreater(balance.max(),1.72)
        self.assertLess(balance.min(),.65)
        self.assertGreater(np.ptp(a[:,1408:1792,:].mean((1,2))), .16)
        self.assertGreater(np.ptp(a[:,256:640,:].mean((1,2))), .13)
        self.assertGreater(tiles[0][:,:,2][a[0]].mean(),52.)
        # Filament UVs must remain on actual pigmented strands after an atlas revision.
        root = self.build('--only','A')
        leaves = self.mesh(root/'SM_FilaoALeaf.npz')
        uv = leaves['uv'][leaves['t']]
        points = uv[np.ptp(uv,axis=1).max(axis=1)<.003].reshape(-1,2)
        i,j = (points*4096).astype(int).T
        occupied = a[(j//2048)*4+i//1024, j%2048, i%1024]
        self.assertTrue(occupied.all())

    def test_twig_growth(self):
        from crown import Crown,Tree,unit
        tr = Tree(2937)
        artist = Crown(tr)
        for seg in [3,6,9]:
            lines = [artist.grow(np.zeros(4),np.array([.6,-.4,.85]),.85,.012,seg,4,.13,.11)
                     for i in range(90)]
            tangents = unit(np.diff(np.array(lines)[:,:,:3],axis=1))
            angles = np.degrees(np.arccos((tangents[:,1:]*tangents[:,:-1]).sum(axis=2)))
            self.assertLess(np.percentile(angles,95),32.,'twig elbows too angular')
            self.assertGreater(np.median(angles),5.)
            self.assertGreater(np.min(np.array(lines)[:,-1,3]),.0024)


if __name__ == '__main__':
    unittest.main()
