"""K must save actual before-DOF radiance and the matching beauty frame.
Check the G off/on flow in the same take, and the dimensions and transfer
in the files read from disk. No fake HDR made from inverse-graded PNGs."""
from pathlib import Path
import sys, json, numpy as np, cv2, csv, OpenEXR
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());rr=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='switch' and m['working_hdr']
shots=sorted((p/'LightStudies').glob('*/Light.json'));assert len(shots)==3, 'K did not produce the three matched light studies'
ordered=sorted((json.loads(f.read_text())['frame'],f)for f in shots)
assert len(set(i for i,f in ordered))==3
for expected,(i,f) in zip((1,0,1),ordered,strict=True):
 data=json.loads(f.read_text());row=rr[i];d=f.parent;info=json.loads((p/'linear.jsonl').read_text().splitlines()[i]);print('Export frame',i,'GI',data['gi'],'exposure',data['pre_exposure'])
 assert row['gi']==str(expected) and data['gi']==expected and data['hit_mode']==int(row['lighting'])
 assert abs(data['pre_exposure']-info['pre_exposure'])<1.e-9 and abs(data['sun_deg']-float(row['sun']))<.0002
 assert data['linear_width']==m['w'] and data['linear_height']==m['h']
 assert 'linear' in data['space'] and data['stage']=='before DOF' and data['map'].endswith('WestShore')
 assert np.max(np.abs(np.array(data['eye_cm'])-[float(row[c])for c in ('eyex','eyey','eyez')]))<.002
 a=cv2.imread(str(d/'View.png'));b=cv2.imread(str(p/f'view_{i:05d}.png'));assert a.shape==b.shape and np.array_equal(a,b),'main viewport and K are not the same draw'
 with OpenEXR.File(str(d/'Scene.exr')) as layer:
  c=layer.channels();img=c['RGBA' if 'RGBA'in c else 'RGB'].pixels[:,:,:3]
  assert img.dtype==np.float32 and img.shape==a.shape and np.isfinite(img).all()
  ref=np.fromfile(p/f'linear_{i:05d}.rgba16f','<f2').reshape(m['h'],m['w'],4)[:,:,:3].astype('f')/info['pre_exposure']
  assert np.max(np.abs(img-ref)/np.maximum(1.,np.abs(ref)))<.000003,'not original scene linear values'
  assert img.max()>np.median(img)*9 and np.percentile(img,99)>1200
  print('RGB, median / peak',np.round([np.median(img),img.max()],2))
print('Verified three unique K exports across a real GI toggle. Pixels match the separate recording.')
