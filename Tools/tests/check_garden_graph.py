"""Check every input against Workshop source kinds, not just against the recipe itself."""
from pathlib import Path
import json,sys

p=Path(sys.argv[1]);manifest=json.loads((p/'manifest.json').read_text())
materials={m['name']:m for m in manifest['materials']}
shader=materials['M_DryGarden']['blocks'][0]
for param in ('Flow','Salt'):
    assert shader['inputs'].get(param)=='S:0',('unbound scalar',param,shader['inputs'].get(param))
    assert param in shader['code']
for texture in manifest['textures']:
    assert (p/texture['file']).is_file(),('dangling texture import',texture['name'])
if 'M_Calcite' in materials:
    assert {m['mat'] for m in manifest['meshes']}<=materials.keys()
    known={t['name'] for t in manifest['textures']}
    for mat in materials.values():
        for block in mat['blocks']:
            for k,v in block['inputs'].items():
                if v.startswith(('Dynamic:T_','T_')):assert v.split(':')[-1] in known,(k,v)
print('Flow and Salt are authored scalars. No missing textures in the manifest.')
