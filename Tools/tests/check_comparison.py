"""Qualified linear snapshots must compare identical poses across changes in GI."""
from pathlib import Path
import sys,numpy as np,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p=Path(sys.argv[1]);q=Path(sys.argv[2]); a=json.loads((p/'take.json').read_text());b=json.loads((q/'take.json').read_text())
assert a['global_illumination']==1 and b['global_illumination']==0
assert a['postprocess_gi']==1 and b['postprocess_gi']==0 and a['rt_lumen_active'] and not b['gi_active']
assert a['instances']==b['instances'] and a['reflection']==b['reflection'] and a['surface_shadows']==b['surface_shadows']==1
assert a['route']==b['route']
img=[scene(k)[0]@np.array([.212639,.715169,.072192],dtype='f') for k in (p,q)]
# At this fixed reverse camera the upper left contains the shadowed tree canopy; the
# sandy mid-foreground is a second witness. No extra light sources or changed framing.
regions={'canopy':(0.,0.,.265,.50),'sand':(.36,.7,.62,.97),'full':(0.,0.,1.,1.)}
stats={}
for key,(l,t,r,d) in regions.items():
    sl=np.s_[int(t*a['h']):int(d*a['h']),int(l*a['w']):int(r*a['w'])];x,y=[v[sl] for v in img]
    stats[key]={'lumen_median':float(np.median(x)),'off_median':float(np.median(y)),'mean_abs_delta':float(np.abs(x-y).mean()),'lumen_mean':float(x.mean()),'off_mean':float(y.mean())}
assert stats['canopy']['mean_abs_delta']>10 and stats['sand']['mean_abs_delta']>10
print(json.dumps(stats,indent=2));(p/'gi.json').write_text(json.dumps(stats,indent=2))
