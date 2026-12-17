"""The sky and sunbank must use one projection. The effect belongs to the
real sun rather than a cliff overlay. Verify semantic source and persisted UE asset."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={d['name']:d for d in m['materials']};assert 'M_Cumulus' in q,'missing direct-light visibility function'
assert q['M_Cumulus']['kind']=='sunbank' and len(q['M_Cumulus']['blocks'])==1
s=q['M_Cumulus']['blocks'][0];assert s['outputs']==['Glow'] and s['inputs']['Receiver']=='Original' and s['inputs']['Sunward'].startswith('V:')
for k in ('M_Cumulus','M_Sky'):
 b=q[k]['blocks'][0];assert b['inputs']['CloudTime']=='Time';assert 'cloudRay' in b['code'] and 'bankOptics' in b['code'];assert 'SceneTexture' not in b['code']
assert 'cloudRay' not in q['M_Brabant']['blocks'][0]['code']
print('Static cliff, cloud optical depth on the moving directional light and sky')
if '--reopen' in sys.argv:
 a=json.loads((p/'reopen.json').read_text());assert a.get('sun_function')=='M_Cumulus','unbound solar visibility'
 b=json.loads((p/'package-scan.json').read_text());assert b['materials']['M_Cumulus']['sun_domain']
 print('Solar function verified on reopened 5.9 light component and MD_LightFunction graph')
