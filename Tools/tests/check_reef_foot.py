"""Admit the six instancers, their exact placement data and the existing protective envelopes."""
from pathlib import Path
import hashlib,sys,struct
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';code=(s/'Reef.cpp').read_text()
assert 'Field/Apron.foot' in code and 'SM_Apron' in code and 'FApron' in code,'no connected reef relief'
def rows(file,mark,count):
    data=(p/'Content/Field'/file).read_bytes();assert struct.unpack_from('<4sI',data)==(mark,count) and len(data)==8+count*32
    return list(struct.iter_unpack('<I7f',data[8:]))
hosts={v[1:4]:v for v in rows('Swim.reef',b'RF01',1866)}
attached=rows('Apron.foot',b'FOOT',490)
assert len({v[1:4]for v in attached})==len(attached)
assert all(hosts[v[1:4]][0]<5 and 0<=v[0]<6 and .38<v[7]<1.35 for v in attached)
assert hashlib.sha256((p/'Content/Field/Apron.foot').read_bytes()).hexdigest()=='7bc16bb2e92df1c120541e86e5cdba6aed043e186e8eb7f7012df754006703cb'
for j in range(6):
    file=p/'Content/LeMorne/Meshes'/('SM_Apron%d.uasset'%j)
    with file.open('rb') as f:assert f.read(4)==b'\xc1\x83*\x9e',file
print('All buried relief pivots registered. Inspect the joins in the water.')
