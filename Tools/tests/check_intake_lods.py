"""Heavy off-camera pieces must opt in to a light resident render model.
Check actual render data again with check_field_lods on a fresh reopening.
"""
import json,sys,struct,re
from pathlib import Path
root=Path(__file__).resolve().parents[2];art=Path(sys.argv[1])
workshop=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
gate=workshop.split('const bool Equipment=',1)[1].split(';',1)[0]
large=[]
for m in json.loads((art/'manifest.json').read_text())['meshes']:
    if m['nanite'] or m['collision']:continue
    with (art/m['file']).open('rb') as f:header,n,t,_=struct.unpack('<4I',f.read(16))
    assert header==0x314d5349
    if t<32000:continue
    name=m['name'];large.append((name,t))
    assert 'Name==TEXT("'+name+'")' in gate or any(name.startswith(p) for p in re.findall(r'Name.StartsWith\(TEXT\("(\w+)"\)\)',gate)),('no coarse distance model',name,t)
assert any(k=='SM_MeasureStreet' for k,n in large)
print('Planned distant models:',large)
