"""Probe actual irradiance, not just the present/visible state of a sky
actor. A cold load or fallback capture must never count as a calibrated view.
"""
from pathlib import Path
import sys,json,numpy as np
entries=[]
for src in sys.argv[1:]:
 p=Path(src);m=json.loads((p/'take.json').read_text());assert m['working_hdr'] and m['rt_lumen_active'] and m['gi_active']
 assert m.get('sky_measured',False) and 'sky_sh0' in m,'missing actual sky irradiance'
 x=np.array(m['sky_sh0']);print(p.name,m['sky_updates'],x)
 assert x.shape==(3,) and np.all(np.isfinite(x)) and np.min(x)>100 and np.max(x)<65000 and x[-1]>.58*x[0] and m['sky_updates']==1
 entries.append(x)
if len(entries)>1:assert np.max(np.ptp(entries,axis=0)/np.mean(entries,axis=0))<.055,'inconsistent sky SH at startup'
