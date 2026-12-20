"""Check a standalone or merged expedition art directory; no Unreal dependency."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'expedition'))
from assets import load


def inspect(folder):
    book = json.loads((folder/'manifest.json').read_text())

    def one(section, name):
        rows = [r for r in book[section] if r['name'] == name]
        assert len(rows) == 1, (section, name, len(rows))
        return rows[0]

    shape = one('meshes', 'SM_Ornata')
    assert shape['mat'] == 'M_Ornata' and not shape['nanite'] and not shape['collision']
    mat = one('materials', 'M_Ornata')
    assert mat['kind'] == 'surface' and not any(mat[k] for k in ('world_normal','double','mask','nanite'))
    skin, bend = mat['blocks']
    assert skin['outputs'] == 'Albedo Nrm Rough Spec Cavity'.split() and bend['outputs'] == ['Bend']
    assert bend['inputs'] == dict(Rig='UV1', Breath='S:0', Lookout='S:0', Cycle='S:0', Stride='S:0', Strike='S:0'), 'muzzle cannot lower to the prey plane'
    assert skin['inputs'] == dict(Chart='UV', Rig='UV1', Axis='Vertex', Access='Alpha',
                                  Pigment='T_Ornata', Relief='T_OrnataRelief', Lookout='S:0', Strike='S:0'), 'light stays on the raised head during a strike'
    assert all('.241' in b['code'] and '.255' in b['code'] for b in (skin,bend))
    assert 'TangentToWorld' in skin['code'] and 'GetLocalToWorld3x3(Parameters)' in skin['code']
    for node in mat['blocks']:
        assert all(k in node['code'] for k in node['inputs']) and 'return ' in node['code']
    assert all(k in bend['code'] for k in ('GetLocalToWorld3x3(Parameters)', 'PositionPrimitiveSpace', 'frac('))
    for name, mode in [('T_Ornata','color'), ('T_OrnataRelief','data')]:
        tex = one('textures', name)
        assert tex['mode'] == mode
        with Image.open(folder/tex['file']) as image:
            assert image.mode == 'RGB' and image.size == (2048,1024) and not image.info
            r,g,b = np.asarray(image).astype(float).transpose(2,0,1)
            if mode == 'color':
                assert ((r > 140) & (r > 1.65*g)).sum() > 9000, 'dorsal markings'
                assert ((g > 110) & (b > 100) & (r < .75*g)).sum() > 90000, 'blue-green scales'
            else:
                assert min(r.std(),g.std()) > 4 and 22 <= b.min() < 55 and b.max() > 135
    v,t = load(folder/shape['file'])
    assert len(t) <= 35000 and np.isfinite(v).all() and len(np.unique(t)) == len(v)
    p = v[:,:3].astype(float)*1000
    n,u = v[:,3:6],v[:,6:9]
    assert np.allclose(np.linalg.norm(n,axis=1),1) and np.allclose(np.linalg.norm(u,axis=1),1)
    assert abs((n*u).sum(1)).max() < 1e-4 and (abs(v[:,9]) == 1).all()
    assert np.all((v[:,10:12] > 0) & (v[:,10:12] < 1)) and np.all((v[:,14:] >= 0) & (v[:,14:] <= 1))
    # Local +Z expressed as an axial vector in this exact tangent frame.
    flip = v[:,9]
    axis = np.column_stack((u[:,2]*flip,np.cross(n,u)[:,2],n[:,2]*flip))
    assert np.allclose(v[:,14:17]*2-1,axis,atol=2e-5), 'normal correction frame'
    a,b,c = p[t].transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    assert (np.linalg.norm(cross,axis=1) > 1e-6).all()
    assert ((cross*n[t].mean(axis=1)).sum(1) > 0).all(), 'folded surface'
    # Weld the UV cuts; every patch must be a closed, consistently wound solid.
    _, weld = np.unique(p,axis=0,return_inverse=True)
    faces = weld.reshape(-1)[t]
    edges = np.concatenate([faces[:,[i,(i+1)%3]] for i in range(3)])
    assert len(np.unique(edges,axis=0)) == len(edges) == 2*len(np.unique(np.sort(edges,axis=1),axis=0))
    # A consistently inverted island also passes the edge test if its normals
    # flip with it. Require positive signed volume for every individual solid.
    graph = coo_matrix((np.ones(len(edges)),edges.T),shape=(faces.max()+1,)*2)
    count,labels = connected_components(graph,directed=False)
    volume = np.bincount(labels[faces[:,0]],weights=(a*cross).sum(1)/6)
    assert count == 1+2+4+20 and np.all(volume > 0), 'missing or inverted anatomical island'
    x,y,z = p.T
    drive,tag = v[:,12:14].T
    assert set(tag) == set(range(9)) and abs(drive).max() <= 1
    # The frontal pole and the return around the cornea need finite texel
    # density. Cylindrical mapping here gives visible radiating streaks.
    close = ((x[t].min(1) > 31.12) & (tag[t[:,0]] == 0)) | (tag[t[:,0]] == 1)
    st = v[:,10:12]*[2048,1024]
    uv = (st[t[close,1:]]-st[t[close,0:1]])
    surface = p[t[close,1:]]-p[t[close,0:1]]
    assert np.min(abs(np.linalg.det(uv))) > 1e-6, 'collapsed facial UV'
    scale = np.linalg.svd(np.linalg.solve(uv,surface),compute_uv=False)
    assert np.max(scale[:,0]/scale[:,1]) < 8 and scale.max() < .095, 'stretched facial UV'
    assert 105 < np.ptp(x) < 115 and 29 < x.max() < 34 and 31 < np.ptp(y) < 50
    assert z.min() >= -1e-5 and 9 < z.max() < 16
    assert 10 < np.ptp(y[(tag == 0) & (abs(x) < 2)]) < 16
    assert np.ptp(y[(tag == 0) & (x < -75)]) < 5
    contacts = []
    for side in (-1,1):
        eye = (tag == 1) & (side*y > 0)
        assert 21 < x[eye].mean() < 26 and 3.8 < np.ptp(x[eye]) < 7 and z[eye].mean() > 6
        for pair in (-1,1):
            limb = (y*side > 0) & (x*pair > 0)
            arm = limb & (tag == (2 if pair == 1 else 3))
            assert (abs(drive[arm]).min() < .1 and abs(drive[arm]).max() == 1)
            pads = []
            for i in range(4,9):
                toe = limb & (tag == i)
                assert (drive[toe] == side*pair).all() and z[toe].max() > .35
                pad = p[toe & (z < .001),:2]
                assert len(pad) >= 5 and abs(pad[:,1]).min() > 9, 'unplanted toe'
                sole = toe[t[:,0]] & (z[t].max(1) < .001)
                assert -cross[sole,2].sum()*.5 > .1, 'no adhesive surface'
                pads.append(pad.mean(0))
            d = np.asarray(pads)
            assert np.min(np.linalg.norm(d[:,None]-d,axis=2) + 99*np.eye(5)) > 1.35
            assert np.ptp(d,axis=0).max() > 6
            contacts.extend(pads)
    print(f'Ornata: {len(v)} vertices, {len(t)} triangles, {len(contacts)} pads; mm bounds',
          p.min(0).round(2),p.max(0).round(2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art',type=Path)
    inspect(parser.parse_args().art)
