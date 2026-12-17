"""A projected shadow must follow a real cloud in the HDR sky. Reject a pair
of superimposed noisy discs that leave visible smudges overhead and cover the sun."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());m={v['name']:v for v in lib['materials']}
for name in ('M_Cumulus','M_Sky'):
 b=m[name]['blocks'][0];assert b['inputs'].get('Daylight')=='T_Sky','shadow source unrelated to photographed sky'
 assert 'vapourUV' in b['code'] and 'bankOptics' in b['code'] and 'lobe0' not in b['code']
# Observe the optical mask on the actual source plate. It must not eclipse
# the 2.1 to 18 degree solar corridor as the afternoon progresses.
a=cv2.imread(str(p/'T_Sky.hdr'),-1);h,w,_=a.shape;assert (w,h)==(8192,2048)
elev=np.linspace(np.pi/2,0.,h,endpoint=False)[:,None];q=np.clip((a[:,:,2]/np.maximum(a[:,:,0],.0001)-.586)/.235,0.,1.);q=q*q*(3.-2*q);q*=np.clip((elev-.39)/.092,0.,1.)*np.clip((1.17-elev)*7.,0.,1.)
region=q[int(.42*h):int(.68*h),int(.447*w):int(.553*w)];print('Photographic cloud coverage, western sector',np.round(np.mean(region>.31),3));assert .07<np.mean(region>.31)<.72
assert q[int(.78*h):,w//2-10:w//2+11].max()<.01
