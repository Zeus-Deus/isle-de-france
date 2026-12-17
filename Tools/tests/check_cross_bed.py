"""The orbital bed is a strip of rippled sand with competing currents,
not repeated parallel grooves. Check the actual geometry under the water,
not the animated normal or the high-level recipe alone. Metres throughout.
"""
from pathlib import Path
import sys,numpy as np,cv2
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground

def measure(evaluate):
 stats=[]
 for start in (-36,-10,2,22):
  x=np.arange(start,start+10,.02)[:,None];off=np.arange(2.42,5.51,.02)[None,:];y=coast(x)-off
  s=evaluate(x,y);s-=gaussian_filter1d(s,5,axis=1);dx,dy=np.gradient(s,.02);r=abs(dx)/np.maximum(.00001,np.hypot(dx,dy))
  stats.append([s.std()*1000,dx.std(),dy.std(),np.mean(r>.54),*[np.mean(s[a:]*s[:-a])/np.mean(s*s)for a in (11,24,50)],np.mean(cv2.blur((s**2).astype('f'),(12,12))<.0000014)])
 return np.array(stats)

def check(t):
 print('RMS mm, lateral/normal slope, oblique, alignment at .22/.48/1 m, quiet fraction',t.round(5))
 assert np.min(t[:,3])>.128 and np.median(t[:,1]/t[:,2])>.259,'no deflection or secondary ripple train'
 assert np.max(t[:,4])<.56 and np.median(t[:,5])<.22 and np.min(t[:,4])>-.13 and np.max(t[:,3])<.42,'parallel rows or orthogonal engraving'
 assert np.min(t[:,0])>1.65 and np.max(t[:,0])<3.19 and np.min(t[:,7])>.119 and np.max(t[:,7])<.47,'bed too flat or evenly embossed'
if __name__=='__main__':check(measure(Ground(Path(sys.argv[1])).height))
