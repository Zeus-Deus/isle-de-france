"""One short oblique family reaches the water normals and the irradiated
sand through the same coordinates. Preserve the old entering/surface
readers, phase closure and a bounded packet envelope over the lagoon.
"""
from pathlib import Path
import sys,json,re,hashlib,math,cv2,numpy as np
base=Path(sys.argv[1]);plan=json.loads((base/'manifest.json').read_text())
blocks={n['name']:n['blocks'][0]['code'] for n in plan['materials']}
sea,bed=blocks['M_IndianOcean'],blocks['M_Calcite']
assert all('float2 bankSlope=' in s for s in (sea,bed)), 'no crossing packet in near-shore optical transfer'
assert 'bankSlope' in sea.split('float2 seaState=')[1].split('float sandbar')[0]
assert 'bankSlope' in bed.split('float2 beamWarp=')[1].split('entering+=beamWarp')[0]
assert 'bankSlope' not in blocks['M_Brabant'] and 'bankSlope' not in blocks['M_Filao']
for src,landing in ((sea,'xy'),(bed,'solarEntryXY')):
 assert 'mul(bankHeading,'+landing+'+' in src and 'BladesSampler,bankA' in src and 'BladesSampler,bankB' in src
 assert 'frac(bankTime)' in src and 'fmod(floor(bankTime)' in src and '240./4096.' in src
coords=[s[s.index('float2x2 bankHeading='):s.index('// End bank train')].replace('solarEntryXY','xy') for s in (sea,bed)];assert coords[0]==coords[1]
a=coords[0];matrix=np.fromstring(re.search(r'bankHeading=float2x2\(([^)]+)\)',a)[1],sep=',').reshape(2,2)
assert np.max(abs(matrix.T@matrix-np.eye(2)))<.00001 and np.linalg.det(matrix)>.9999
rate=float(re.search(r'bankTime=frac\(([0-9.]+)\*Clock',a)[1]);scale=float(re.search(r'bankScale=([0-9.]+);',a)[1]);direction=np.array([.342,.94])@matrix
assert 1.17<scale<1.73 and .98<8*rate/math.sqrt(scale)<1.02 and abs(direction[0])>.90
src=cv2.imread(str(base/'T_Blades.png'),-1);tiles=src.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)[:,8:248,8:248]
slopes=(tiles[::7,::3,::3,2:0:-1].reshape(-1,2).astype('f')/255.-.5)*.76;turned=slopes@matrix
assert np.std(turned[:,0])>np.std(turned[:,1])*1.15 and np.max(np.abs(turned.mean(0)))<.001
if '--reopen' in sys.argv:
 scan=json.loads((base/'package-scan.json').read_text())['materials']
 for name in ('M_Calcite','M_IndianOcean'):assert scan[name]['shader_digests'][0].lower()==hashlib.md5(blocks[name].encode('ascii')).hexdigest()
print('Oblique packet: angle to shore axis (degrees), repeat (s), RMS slopes',np.round([math.degrees(math.atan2(*direction[::-1])),1/rate,*np.std(turned,axis=0)],5))
