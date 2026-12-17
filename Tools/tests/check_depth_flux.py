"""Finite-depth focusing over the crossing wind family. Same rays as the
wave atlas, but the tilted world sun must not rotate along with the water.
Check the four depth planes, padding, temporal sequence and actual energy.
"""
from pathlib import Path
import hashlib,sys,json,math,cv2,numpy as np,re
p=Path(sys.argv[1]); manifest=json.loads((p/'manifest.json').read_text());mats={v['name']:v['blocks'][0] for v in manifest['materials']};s=mats['M_Calcite']['code']
src=cv2.imread(str(p/'T_Caustic.png'),cv2.IMREAD_UNCHANGED)
assert src is not None and src.shape==(4096,4096,4),'missing four-plane light field'
assert next(t for t in manifest['textures'] if t['name']=='T_Caustic')['mode']=='cascade'
assert mats['M_Calcite']['inputs']['Focus']=='T_Caustic'
assert all(h in s for h in ('FocusSampler,bankA','FocusSampler,bankB','bankMix','float bankFlux=','float lensGate=','float brightFork=','float3 planeWeights='))
assert 'bankFlux' in s.split('float focusing=')[1].split(';')[0] and 'bankFlux' not in mats['M_IndianOcean']['code']
assert 'float2 bankSlope=' in s and 'solarEntryXY' in s and 'BeamDensity' in s and 'sunProjection' in s
assert s.count('Texture2DSampleLevel(Focus,')==2
b=src.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)
assert np.array_equal(b[:,:8],b[:,240:248]) and np.array_equal(b[:,:,248:],b[:,:,8:16])
assert np.array_equal(b[:,248:],b[:,8:16]) and np.array_equal(b[:,:,:8],b[:,:,240:248])
M=b[:,8:248,8:248]; q=(M[::5,::2,::2,:].astype('f')*(3.25/255.))**2
av=q.mean((1,2));print('Four planes, energy and variation, BGRA:',np.round(av.mean(0),5),np.round(q.std((0,1,2)),4))
assert np.max(abs(av.mean(0)-1.))<.021 and np.max(abs(av-1))<.077 and np.max((q>10.55).mean((0,1,2)))<.009
seq=M[:,::4,::4,1].astype('f');changes=np.abs(seq-np.roll(seq,-1,0)).mean((1,2));assert .7<changes[-1]/np.median(changes)<1.36 and changes.min()>7
assert np.corrcoef(q[...,2].ravel(),q[...,0].ravel())[0,1]<.81
# Four time samples are regenerated from the original complex spectrum in a
# separate process from the first generation, not from quantized normals.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from capillary import spectrum,bank_planes
fn=spectrum()
for i in [3,67,133,244]:
 chart=bank_planes(*fn(i));assert chart.shape==(240,240,4) and chart.dtype==np.uint8
 assert np.array_equal(chart,M[i]),('bad depth transport',i)
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());t=scan['textures']['T_Caustic'];assert t['resident'] and t['raw_mips'] and t['w']==t['h']==4096 and not t['srgb']
 assert t['pixel_checksum'].lower()==hashlib.md5(src).hexdigest()
 assert scan['materials']['M_Calcite']['shader_digests'][0].lower()==hashlib.md5(s.encode('ascii')).hexdigest()
print('The depth-dependent crossing light field is present and bound to the receiver.')
