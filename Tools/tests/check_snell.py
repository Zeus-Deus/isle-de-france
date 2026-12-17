"""Fail if the saved water graph regresses to the full-frame, resolution-scaled
IOR displacement. Surface Fresnel remains dielectric; bend only the underwater path.
"""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());m=next(t for t in lib['materials'] if t['name']=='M_IndianOcean');b=m['blocks'][0]
assert 'Parallax' in b['outputs'] and 'Ior' not in b['outputs'],'legacy fixed full-window displacement'
assert b['inputs']['Observer']=='CameraOrigin' and all(s in b['code']for s in ('refract(','ViewResolutionFraction','TransformWorldVectorToView','bedHit','surfaceHit'))
assert m['kind']=='water' and m['world_normal']
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert scan['materials']['M_IndianOcean']['refraction_uv'], 'wrong 5.9 refraction mode persisted'
print('Projected bottom offset independent of window size; verify actual matched ray results with resolution/parallax.')
