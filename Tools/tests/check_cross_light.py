"""The receiver should vary focusing with the oblique family present on the
water above it. Use both temporal phases in the same texture slots. The
pulse in a strong packet must not turn every quiet patch into another lattice.
"""
from pathlib import Path
import hashlib,sys,json,numpy as np,cv2,re
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());library={m['name']:m['blocks'][0] for m in plan['materials']}
s=library['M_Calcite']['code'];water=library['M_IndianOcean']['code']
assert 'bankFirst' in s and 'bankLast' in s and 'bankTime' in s and 'bankMix' in water
assert 'float bankFlux=' in s,'missing second wave family at the receiver'
assert 'bankFlux' in s.split('float focusing=')[1].split(';')[0]
assert 'pocketA*pocketA' in s and 'pocketB*pocketB' in s and 'frac(bankTime)' in s
assert 'FocusSampler,bankA' in s and 'FocusSampler,bankB' in s and 'bankFirst,bankLast' in water
assert 'bankRadius' in s and 'planeWeights' in s and 'float3(.13,.30,.56)' in s and 'float3(.30,.56,.90)' in s
assert 'float lensGate=' in s and 'groupContrast' in s and 'float brightFork=' in s
assert s.count('BladesSampler,bankA')==1 and s.count('BladesSampler,bankB')==1
assert s.count('solarEntryXY')>=4 and 'BeamDensity' in s and 'irradianceRatio' in s
assert 'bankFlux' not in water and 'bankFlux' not in library['M_Brabant']['code']
# Test statistics with actual quantised data for two overlapping wave trains.
angle=np.fromstring(re.search(r'bankHeading=float2x2\(([^)]+)\)',s)[1],sep=',').reshape(2,2)
scale=float(re.search(r'bankScale=([0-9.]+);',s)[1]);rate=float(re.search(r'bankTime=frac\(([0-9.]+)\*Clock',s)[1]);coeff=float(re.search(r'float fluxShare=([0-9.]+)\*',s)[1]);assert .30<coeff<.80
a=cv2.imread(str(p/'T_Blades.png'),-1);alpha=a.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)[:,8:248,8:248,3];q=(alpha.astype('f')*(2.9/255.))**2
x,y=np.meshgrid(np.linspace(0,3,240,endpoint=False,dtype='f'),np.linspace(0,3,240,endpoint=False,dtype='f'));dx,dy=angle@np.array([x.ravel()+1.46,y.ravel()+3.98]);uv=np.stack((dx,dy),axis=1).reshape(240,240,2).astype('f')*(80.*scale)
# Evaluate the 30 cm plane from the reprojected source instead of
# pretending the gravity-wave packet turns the western sun with it.
a=cv2.imread(str(p/'T_Caustic.png'),-1);assert a.shape==(4096,4096,4)
second=(a.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)[:,8:248,8:248,1].astype('f')*(3.25/255.))**2
result=[]
for j in range(0,256,11):
 cycle=(rate*j/32.+.791)%1.*256;idx=int(cycle);secondary=cv2.remap(second[idx]*(1-(cycle%1))+second[(idx+1)%256]*(cycle%1),uv,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
 a0=q[j];b=a0*(1.-coeff)+secondary*coeff
 result.append([b.mean(),np.corrcoef(secondary.ravel(),a0.ravel())[0,1],np.mean(abs(b-a0)),np.percentile(b,99)])
stats=np.array(result);print('Average energy, cross-correlation, redistributed energy, p99:',np.median(stats,0).round(5));assert .97<np.mean(stats[:,0])<1.03 and np.max(abs(stats[:,1]))<.13 and np.median(stats[:,2])>.218 and np.min(stats[:,3])>2.12
if '--reopen' in sys.argv:
 data=json.loads((p/'package-scan.json').read_text())['materials']
 for name in ('M_Calcite','M_IndianOcean'):
  assert data[name]['shader_digests'][0].lower()==hashlib.md5(library[name]['code'].encode('ascii')).hexdigest()
