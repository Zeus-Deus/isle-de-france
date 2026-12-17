"""Verify shader-dependent game cues against matched negative controls using native
half-float data and unmodified pixel crops, not an arbitrary time-warped slideshow."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='water' and n.get('focus_light')==0 and m.get('focus_light')==1,'no focus lighting control'
assert m['frames']==n['frames'] and m['frames']>=65
l=[];a=[];b=[]
for j in range(0,m['frames'],2):
    rgb,ref=[scene(x,j)[0] for x in (p,q)];h,w=rgb.shape[:2];sl=np.s_[int(.65*h):int(.92*h),int(.39*w):int(.78*w)];y=np.array([.213,.715,.072],dtype='f');x0=rgb[sl]@y;x1=ref[sl]@y
    roi=np.clip((x0-x1)/np.maximum(x1,90),-.75,2.)
    a.append(np.median(x0));b.append(np.median(x1));l.append(cv2.resize(roi,(156,70),interpolation=cv2.INTER_AREA))
s=np.stack(l);stats={'on_median':float(np.median(a)),'off_median':float(np.median(b)),'p95_fractional_change':float(np.percentile(s,95)),'temporal_std':float(np.median(s.std(0))),'mean_spatial_std':float(np.mean(s.std((1,2))))}
print(stats); assert stats['p95_fractional_change']>.075 and stats['temporal_std']>.022 and stats['mean_spatial_std']>.035
(p/'caustic.json').write_text(json.dumps(stats,indent=2))
