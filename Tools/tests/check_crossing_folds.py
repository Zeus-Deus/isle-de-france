"""Two different families should occasionally reinforce and cancel, not
simply cross-fade into dull grey. Sample the matched source planes at
separate orientations in a periodic receiver. Check flux before artistic
remapping. These numbers do not replace the camera-space tests.
"""
from pathlib import Path
import sys,cv2,hashlib,json,re,numpy as np
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());mats={q['name']:q['blocks'][0]['code'] for q in lib['materials']};s=mats['M_Calcite']
assert 'beamOverlap' in s and 'longFlux' in s and 'bankFlux' in s,'independent fields merely averaged; no intersecting folds'
assert 'beamOverlap' in s.split('float focusing=')[1].split('float concentrated=')[0] and 'beamOverlap' not in mats['M_IndianOcean']
coeff=float(re.search(r'float fluxShare=([0-9.]+)\*',s)[1]);gain=float(re.search(r'float beamOverlap=([0-9.]+)\*',s)[1]);rate=float(re.search(r'float bankTime=frac\(([0-9.]+)\*',s)[1]);scale=float(re.search(r'float bankScale=([0-9.]+);',s)[1]);assert 0<gain<.65
assert 'longFlux*bankFlux' in s and 'bankRadius' in s and 'frac(bankTime)' in s
mat=np.fromstring(s.split('float2x2 bankHeading=float2x2(')[1].split(')')[0],sep=',').reshape(2,2)
a,b=[cv2.imread(str(p/k),-1).reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)[:,8:248,8:248] for k in ('T_Blades.png','T_Caustic.png')]
x,y=np.meshgrid(np.linspace(0,3,240,endpoint=False,dtype='f'),np.linspace(0,3,240,endpoint=False,dtype='f'));dx,dy=mat@np.array([x.ravel()+1.46,y.ravel()+3.98]);uv=np.stack((dx,dy),axis=1).reshape(240,240,2).astype('f')*(80.*scale)
res=[]
for j in range(0,256,7):
 cycle=(rate*j/32.+.791)%1.*256;idx=int(cycle);frac=cycle%1;T=(b[idx,:,:,1].astype('f')*(3.25/255.))**2;U=(b[(idx+1)%256,:,:,1].astype('f')*(3.25/255.))**2
 cross=cv2.remap(T*(1.-frac)+U*frac,uv,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
 long=(a[j,:,:,3].astype('f')*(2.9/255.))**2;original=(1.-coeff)*long+coeff*cross;coupled=original*(1.-gain)+gain*long*cross
 res.append([coupled.mean(),coupled.std()/original.std(),np.percentile(coupled,98)/np.percentile(original,98),np.mean(coupled>10),np.mean(coupled<.19)-np.mean(original<.19)])
r=np.array(res);print('Flux, contrast change, bright ratio, area over 10x, additional quiet share',np.percentile(r,[5,50,95],axis=0).round(5));assert .97<r[:,0].mean()<1.03 and np.max(abs(r[:,0]-1.))<.055
assert 1.17<np.median(r[:,1])<1.53 and np.median(r[:,2])>1.17 and np.max(r[:,3])<.009 and np.median(r[:,4])>.05
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert scan['materials']['M_Calcite']['shader_digests'][0].lower()==hashlib.md5(s.encode('ascii')).hexdigest()
