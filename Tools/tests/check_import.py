"""Check real saved packages separately from the native game capture."""
from pathlib import Path
import struct,sys
p=Path(__file__).resolve().parents[2]/'Content'/'LeMorne'
for name in (sys.argv[1:] or ['WestShore.umap','Meshes/SM_Beach.uasset','Materials/M_Calcite.uasset','Textures/T_Sand.uasset']):
    path=p/name
    assert path.is_file(), f'missing saved Unreal package: {name}'
    with path.open('rb') as f: assert f.read(4)==struct.pack('<I',0x9E2A83C1), f'{name} not a UE asset'
    assert path.stat().st_size>512,name
print('Saved Unreal packages found; next verify in a fresh game launch')
