"""The cuff follows the ankle at the air/water interface. Check the
runtime-derived surface height against the independent 24s chart, current
immersion depth and how much of a wet line remains when the boot comes up.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
from scipy.ndimage import map_coordinates
p,q=map(Path,sys.argv[1:]);m=json.loads((p/'take.json').read_text());assert m['route']=='wade' and m['frames']>120
legs=list(csv.DictReader((p/'footing.csv').open()));r=list(csv.DictReader((p/'route.csv').open()));assert 'surface' in legs[0] and 'damp' in legs[0],'no runtime wash line on shoe'
t=np.repeat([float(f['world']) for f in r],2)
x,y,z,damp,h=np.array([[float(a[k]) for k in ('x','y','z','damp','surface')]for a in legs]).T*.01
field=cv2.imread(str(q/'T_Channels.png'),-1);red=field.reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)[:,:,:,2]
assert np.max(abs(x))<12 and y.min()>-4 and y.max()<1
level=(map_coordinates(red,np.array((t/24.*512.,(y+5.25)*16.-.5,(x+16.)*16.-.5)),order=1,mode='grid-wrap',output='f')/255.-.5)*.5
err=abs(level-h);immersion=np.maximum(0,h-z);remain=damp-immersion
print('CPU/shader mean-surface error mm P50 P95 P99, depth P10/50/90 cm, retained wet height above free surface P50/95 cm',np.round(np.r_[1000*np.percentile(err,[50,95,99]),100*np.percentile(immersion,[10,50,90]),100*np.percentile(remain,[50,95])],3))
assert np.percentile(err,99)<.007 and np.median(err)<.0017,'unregistered wave or phase'
assert .10<np.median(immersion)<.23 and np.ptp(h)>.075 and np.median(remain)>.014 and np.max(damp)<.45 and np.min(remain)>-.001,'no wetting history or out of domain'
