"""Both optical surfaces must be driven by the very same dispersive data.
The unpacked resident atlas needs linear interpolation, space and time wrap
and border texels to protect the derivative filter over cell boundaries."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={v['name']:v for v in m['materials']}
for section in (q['M_Calcite']['blocks']+q['M_IndianOcean']['blocks']):
 assert section['inputs'].get('Blades')=='T_Blades' and section['inputs'].get('Dispersion')=='S:1', 'no wind cascade in '+section['label']
 text=section['code'];assert 'Texture2DSampleLevel(Blades,BladesSampler' in text and 'capillaryUV' in text
assert 'sunProjection' in q['M_Calcite']['blocks'][0]['code'] and 'spectralSlope' in q['M_IndianOcean']['blocks'][0]['code']
s=json.loads((p/'package-scan.json').read_text());t=s['textures'].get('T_Blades')
assert t and t['w']==t['h']==4096 and not t['srgb'] and t['resident'] and t.get('raw_mips'),t
print('Wave geometry, transmitted lighting and reflecting normal share one resident RGBA field')
