"""One look at how the rock collar fills. Project the pressure from the
actual wet cells rather than centring the response on the boulder, where
there is no fluid velocity. Check the nonlocal effect on the entire loop
and the registration of all three native stone surfaces.
"""
from pathlib import Path
import sys,numpy as np,cv2,json
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in plan['materials']}
for mat in ('M_Basalt','M_Reef','M_Ledge'):
 b=mats[mat]['blocks'][0];assert b['inputs'].get('WetContact')=='T_FootingWater' and 'breakerMass' in b['code'],'no transfer from displaced wet cells'
assert (p/'T_FootingWater.png').is_file()
quad=cv2.imread(str(p/'T_FootingWater.png'),-1);assert quad.shape==(1024,4096,4)
vel=cv2.imread(str(p/'T_Channels.png'),-1).reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)
chart=np.load(p/'channel-profile.npz');x,y=chart['x'],chart['y'];bed=chart['bed'];sand=chart['ground'];rocks=((bed-sand>.096)&(bed>.013)&(sand<.153)&(abs(x)<15.6));row,col=np.where(rocks)
pixels=quad[(row*8+4),(col*8+4)][:,[2,1,0,3]].astype('f')
disp=(pixels[:,:2]-128.)*.0078125;cells=np.round(disp/.0625).astype('i');i,j=(row+cells[:,1]).clip(0,127),(col+cells[:,0]).clip(0,511)
def rms(y,x):return np.sqrt(np.mean(np.sum(((vel[:,y,x,0:2].astype('f')-127.5)*4./255.)**2,axis=2),axis=0))
a,b=rms(row,col),rms(i,j);print('Cells, fraction lifted to a wet toe, median velocities before and after transfer',len(row),np.mean(b>a+.09),np.median(a),np.median(b));assert np.median(b)>.15 and np.mean(b>a+.09)>.63 and np.median(b)>2*np.median(a)
assert np.mean(pixels[:,3]>0)>.8 and np.max(np.linalg.norm(disp,axis=1))<1.38 and np.mean(quad[:,:,3]>0)<.31
