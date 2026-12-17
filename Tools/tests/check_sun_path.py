"""Reproject the higher anti-reflection faces of shell and wave without
changing the frozen camera. Test the same polar lobe in a direct-sun view.
Keep glints small, local, and many times brighter than grey sand in true HDR.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['w']==1920 and m['route']=='shade' and m['working_hdr'] and m['rt_lumen_active']
s,i=scene(p);c=cv2.imread(str(p/'view_00000.png'))[:,:,::-1];glitter=s[430:604,20:721]@np.float32([.213,.715,.072]);day=s[806:918,975:1638]@np.float32([.213,.715,.072]);spark=c[430:604,20:721].min(2);proj=c[430:604,865:1341].min(2);glint=glitter>np.median(day)*9.5;
print('linear glitter p50 / 99 / 99.9 / max',np.round(np.percentile(glitter,[50,99,99.9,100])),'sand',np.median(day),'coverage, SDR clip',np.round([glint.mean(),np.mean(spark>246),np.mean(proj>244)],4))
assert glint.mean()>.004 and np.max(glitter)>np.median(day)*60 and np.median(day)>50, 'lost the actual sun path'
assert np.mean(spark>246)<.098 and np.mean(proj>244)<.009 and np.median(proj)>82,'smeared or wrongly directed sun stripe'
