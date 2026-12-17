"""Run: python test_massif.py /absolute/path/to/asset-cache"""

import sys
import unittest
from pathlib import Path

import numpy as np

CACHE = Path(sys.argv.pop(1))
if Path(__file__).with_name("generate.py").exists():
    import generate as terrain
else:
    terrain = None


class Massif(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dem = terrain.load_dem(CACHE)
        cls.block = terrain.layout(cls.dem)
        cls.model = (terrain.erode(cls.block[0]), *cls.block[1:])

    def test_dem_source_orientation(self):
        self.assertTrue(hasattr(terrain, "load_dem"), "no georeferenced surface")
        dem = terrain.load_dem(CACHE)
        z = dem(np.array([105.0, 0.0, 200.0, 100.0]), np.array([1174.0, -300.0, 710.0, 1530.0]))
        self.assertAlmostEqual(z[0], 532.79, delta=0.25)
        self.assertAlmostEqual(z[1], 0, delta=0.1)
        self.assertTrue(235 < z[2] < 300)
        self.assertTrue(20 < z[3] < 320)

    def test_coastal_blockout(self):
        self.assertTrue(hasattr(terrain, "layout"), "missing terrain layout")
        p, t, regional = self.block
        x, y, _z = p.T
        self.assertTrue((y > 100).all() and (np.hypot(x, y) > 180).all())
        self.assertTrue(
            (np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])[:, 2] > 0).all()
        )
        self.assertTrue(800000 < len(t) < 1300000, len(t))
        self.assertTrue(40000 < regional.sum() < 500000, regional.sum())
        far = p[t[regional]].mean(1)
        self.assertTrue(far[:, 0].min() < -3000 and far[:, 0].max() > 9000)
        self.assertGreater(far[:, 2].max(), 630)
        self.assertGreater(np.hypot(far[:, 0], far[:, 1]).min(), 2350)
        close = p[t[~regional]].mean(1)
        self.assertTrue(545 < close[:, 2].max() < 565, close[:, 2].max())
        skyline = np.rad2deg(np.arctan2(close[:, 2] - 1.60, np.hypot(close[:, 0], close[:, 1])))
        self.assertTrue(23 < skyline.max() < 29, skyline.max())

    def test_sculpted_cliff(self):
        p, t, _far = self.model
        x, y, z = p.T
        sub = (x > -180) & (x < 620) & (y < 1300)
        self.assertTrue(550 < z[sub].max() < 565, z[sub].max())
        e = np.degrees(np.arctan2(z - 1.6, np.hypot(x, y)))
        a = np.degrees(np.arctan2(-x, y))
        self.assertTrue(25 < e.max() < 29.5, e.max())
        sky = np.array([e[np.abs(a - az) < 0.16].max() for az in np.arange(-26, 5, 0.25)])
        self.assertGreater(np.std(np.diff(sky, 2)), 0.095, "crest still lacks broken ledges")
        wall = (x > -55) & (x < 440) & (y < 920) & (z > 155) & (z < 423)
        m = t[wall[t].all(axis=1)]
        face = np.cross(p[m[:, 1]] - p[m[:, 0]], p[m[:, 2]] - p[m[:, 0]])
        normals = face / np.linalg.norm(face, axis=1, keepdims=True)
        self.assertGreater((normals[:, 2] < 0.25).mean(), 0.30, "escarpment too rounded")
        self.assertGreater(normals[:, 0].std(), 0.45, "no lateral fluting")
        self.assertGreater((normals[:, 1] < 0).mean(), 0.80, "fractures turned inside out")

    def test_southern_buttress_silhouette(self):
        x, y, z = self.model[0].T
        a = np.degrees(np.arctan2(-x, y))
        e = np.degrees(np.arctan2(z - 1.6, np.hypot(x, y)))
        # Right bastion lower than central crown, descending in broken steps
        # over a wooded projecting shoulder, not a second equal tower.
        bastion = e[(a >= 0) & (a <= 5)].max()
        self.assertTrue(24.6 < bastion < 26.65, bastion)
        for az, lower in [(10, 13), (15, 10), (19, 7)]:
            el = e[np.abs(a - az) < 0.35].max()
            self.assertGreater(el, lower, (az, el))

    def test_weathering(self):
        self.assertTrue(hasattr(terrain, "surface"), "unpainted lava and woodland")
        p, t, _far = self.model
        n, c, uv, plants = terrain.surface(p, t)
        idx = np.unique(t)
        self.assertTrue(np.allclose(np.linalg.norm(n[idx], axis=1), 1, atol=0.0002))
        self.assertTrue(np.isfinite(uv).all())
        self.assertTrue(np.all((c > 0) & (c < 1)))
        self.assertTrue(c[:, 3].min() > 0.63 and np.ptp(c[:, 3]) > 0.1)
        x, y, z = p.T
        front = (y < 1060) & (abs(x) < 500)
        forest = front & (z > 25) & (z < 114) & (n[:, 2] > 0.5)
        cliff = front & (z > 170) & (z < 445) & (n[:, 2] < 0.27)
        shelf = front & (z > 170) & (z < 445) & (n[:, 2] > 0.72)
        self.assertGreater((plants[forest] > 0.62).mean(), 0.84)
        self.assertGreater((plants[shelf] > 0.45).mean(), 0.30)
        self.assertGreater((plants[cliff] < 0.45).mean(), 0.68)
        self.assertGreater(c[forest, 1].mean() / c[forest, 0].mean(), 1.24)
        self.assertLess(c[cliff, :3].mean() * 0.48, 0.092)
        self.assertGreater(c[cliff, 0].std(), 0.027)

    def test_rooted_canopy(self):
        self.assertTrue(hasattr(terrain, "thickets"), "missing physical canopy")
        p, t, _far = self.model
        _n, c, _uv, plants = terrain.surface(p, t)
        crowns = terrain.thickets(p, t, c, plants)
        v, faces = crowns["p"], crowns["t"]
        self.assertTrue(300000 < len(faces) < 1500000 - len(t))
        self.assertGreater(v[:, 1].min(), 250)
        self.assertGreater((v[:, 2] < 150).mean(), 0.60)
        self.assertGreater((v[:, 2] > 265).sum(), 3000)
        self.assertTrue((crowns["c"][:, 1] > crowns["c"][:, 0]).mean() > 0.87)
        tri = v[faces]
        f = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        aligned = np.einsum("ij,ij->i", f, crowns["n"][faces].mean(1))
        self.assertGreater(aligned.min(), 0.0)

    def test_rock_and_foliage_atlas(self):
        self.assertTrue(hasattr(terrain, "atlas"), "no shaded texel detail")
        p, t, _far = self.model
        _, _, uv, plants = terrain.surface(p, t)
        colour, normal = terrain.atlas(CACHE, uv, plants)
        for img in (colour, normal):
            self.assertEqual(img.shape, (4096, 4096, 3))
            self.assertEqual(img.dtype, np.uint8)
        self.assertTrue(0.41 < np.mean((colour[::4, ::4] / 255) ** 2.2) < 0.54)
        self.assertGreater(colour[:, 50:300, 1].std(), 17.0)
        self.assertGreater(colour[500:1900, 1500:3100, 1].std(), 17.0)
        length = np.linalg.norm(normal[::2, ::2] / 127.5 - 1, axis=2)
        self.assertTrue(np.allclose(length, 1, atol=0.009))
        self.assertTrue(normal[:, :, 2].min() > 155)
        self.assertGreater(normal[:, :, 1].std(), 10.0)

    def test_delivery(self):
        import subprocess
        from tempfile import TemporaryDirectory

        from PIL import Image

        names = ["SM_BrabantNorth", "SM_BrabantSouth", "SM_BrabantCanopy", "SM_BlackRiverRanges"]
        textures = ["T_Brabant_D.png", "T_Brabant_N.png"]
        with TemporaryDirectory(dir=CACHE) as out:
            path = Path(out)
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).with_name("generate.py")), "--out", out],
                check=True,
            )
            self.assertEqual(
                {i.name for i in path.iterdir()}, {n + ".npz" for n in names} | set(textures)
            )
            total = 0
            for name in names:
                with np.load(path / (name + ".npz"), allow_pickle=False) as data:
                    p, t, n, c, uv = (data[key] for key in ("p", "t", "n", "c", "uv"))
                for a, dtype, width in [
                    (p, "f", 3),
                    (t, "i", 3),
                    (n, "f", 3),
                    (c, "f", 4),
                    (uv, "f", 2),
                ]:
                    self.assertEqual(a.dtype, np.dtype(dtype))
                    self.assertEqual(a.shape, (len(t) if a is t else len(p), width))
                    self.assertTrue(np.all(np.isfinite(a)))
                self.assertGreater(len(t), 40000)
                self.assertLessEqual(len(t), 500000)
                total += len(t)
                self.assertTrue(np.array_equal(np.unique(t), np.arange(len(p))))
                self.assertTrue(np.allclose(np.linalg.norm(n, axis=1), 1, atol=0.0002))
                self.assertTrue(np.all((c > 0) & (c < 1)))
                self.assertTrue(p[:, 1].min() > 180.0)
                f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
                self.assertGreater(np.linalg.norm(f, axis=1).min(), 0.0001)
                self.assertGreater(np.einsum("ij,ij->i", f, n[t].mean(axis=1)).min(), 0.0, name)
                a, b = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
                self.assertGreater(
                    np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).min(), 1.0e-10, name
                )
            self.assertLessEqual(total, 1500000)
            for name in textures:
                with Image.open(path / name) as img:
                    self.assertEqual(img.size, (4096, 4096))
                    self.assertEqual(img.mode, "RGB")
                    img.verify()

    def test_volcanic_cornice(self):
        p, t, _ = self.model
        x, y, z = p.T
        angle = np.degrees(np.arctan2(-x, y))
        sky = np.degrees(np.arctan2(z - 1.6, np.hypot(x, y)))
        self.assertGreater(sky[abs(angle + 27) < 0.30].max(), 24.0, "north cornice still rounded")
        self.assertGreater(sky[abs(angle + 21) < 0.30].max(), 25.0, "broad summit missing")
        front = (x > -80) & (x < 520) & (y < 985) & (z > 194) & (z < 451)
        wall = t[front[t].all(axis=1)]
        normal = np.cross(p[wall[:, 1]] - p[wall[:, 0]], p[wall[:, 2]] - p[wall[:, 0]])
        steep = normal[:, 2] / np.linalg.norm(normal, axis=1) < 0.15
        self.assertGreater(steep.mean(), 0.265, steep.mean())

    def test_crown_structure(self):
        p, t, _ = self.model
        _, c, _, plants = terrain.surface(p, t)
        lobes = terrain.thickets(p, t, c, plants)["p"].reshape(-1, 12, 3)
        forest = lobes[lobes[:, :, 2].mean(1) < 145]
        spread = np.ptp(forest, axis=1)
        # Avoid an even distribution of equal-sized, spherical umbrella trees.
        self.assertGreater((spread.std(0) / spread.mean(0)).min(), 0.45)
        self.assertGreater((spread[:, 2] > 1.65 * spread[:, 1]).mean(), 0.09)
        self.assertLess(np.percentile(spread[:, 2], 99), 18.0)

    def test_headwall_hues(self):
        p, t, _ = self.model
        n, c, _, plants = terrain.surface(p, t)
        x, y, z = p.T
        front = (y < 960) & (z > 178) & (z < 490)
        cl = front & (x > -100) & (x < 506) & (n[:, 2] < 0.25) & (plants < 0.22)
        red, green, blue = c[cl, :3].T
        self.assertGreater((red > green * 1.3).mean(), 0.14, "few oxidised plates")
        self.assertGreater((blue > red * 1.05).mean(), 0.25, "little cool lava")

        def grove(a, b):
            return plants[front & (x > a) & (x < b)].mean()

        self.assertGreater(grove(-126, 87) - grove(245, 451), 0.18, "right spur remains bare")

    def test_coastal_continuity(self):
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import connected_components

        p, t, far = self.model
        # All terrain islands must touch water; keep the mainland coherent
        # instead of punching holes where a low coastal bench meets sea level.
        for tiles in (t[far], t[~far]):
            used, m = np.unique(tiles.ravel(), return_inverse=True)
            n = len(used)
            links = csr_matrix(
                (np.ones(m.size), (m, np.roll(m.reshape(-1, 3), 1, axis=1).ravel())), shape=(n, n)
            )
            count, groups = connected_components(links, directed=False)
            minima = np.full(count, np.inf)
            np.minimum.at(minima, groups, p[used, 2])
            self.assertLessEqual(minima.max(), 0.0)
        self.assertLessEqual(count, 3, "low peninsula in fragments")

    def test_apron_glades(self):
        p, t, _ = self.model
        n, _c, _, plants = terrain.surface(p, t)
        x, y, z = p.T
        apron = (abs(x) < 500) & (y < 845) & (z > 39) & (z < 106) & (n[:, 2] > 0.5)
        gap = (plants[apron] < 0.46).mean()
        self.assertTrue(0.032 < gap < 0.13, gap)
        # Ecotones tens of metres across, not isolated random dots.
        edge = t[apron[t].all(axis=1)]
        patch = plants[edge] < 0.56
        self.assertGreater((patch.all(axis=1)).sum(), 0.54 * patch.any(axis=1).sum())


if __name__ == "__main__":
    unittest.main(verbosity=2)
