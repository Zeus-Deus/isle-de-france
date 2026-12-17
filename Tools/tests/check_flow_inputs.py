"""A new physical field must reach the complete surface, wet film, stone
and runtime diagnostic. Check original recipes and optional MCP readback.
"""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in m['materials']}
assert any(t['name']=='T_Channels'and t['mode']=='field'for t in m['textures']),'no swash channel data'
for k in ('M_IndianOcean','M_Calcite','M_Basalt','M_Reef','M_Ledge'):
    for b in mats[k]['blocks']:
        assert b['inputs']['Channels']=='T_Channels' and b['inputs']['Crossflow']=='S:1'
        assert 'Texture2DSampleLevel(Channels,ChannelsSampler' in b['code'] and 'tideChart' in b['code'] and '512.' in b['code']
        if k=='M_IndianOcean' and 'Bend' not in b['outputs']:
            assert 'shearUV' in b['code'] and 'eddyTrail' in b['code']
if '--reopen' in sys.argv:
    r=json.loads((p/'package-scan.json').read_text());a=r['textures']['T_Channels']
    assert (a['w'],a['h'])==(8192,4096) and not a['srgb'] and a['exact'] and a['resident'],a
print('The two velocity components and free surface feed waves, foreshore and intertidal surfaces')
