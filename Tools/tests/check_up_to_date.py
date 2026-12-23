"""Verify native material inputs and static mesh topologies via Epic's MCP server.
Refuse to accept log messages as proof of the saved data after an interrupted edit."""
from pathlib import Path
import sys,json,struct,hashlib
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());assert (p/'package-scan.json').exists(),'no opened package readback'
r=json.loads((p/'package-scan.json').read_text());by_name={i['name']:i for i in m['meshes']};assert set(r['meshes'])==set(by_name)
assert r.get('world')=='/Game/LeMorne/WestShore.WestShore' and r['engine'].startswith('5.9.')
for k,row in r['meshes'].items():
 with (p/by_name[k]['file']).open('rb') as f:_,v,t,_=struct.unpack('<4I',f.read(16))
 assert row['triangles']==t and row['nanite']==by_name[k]['nanite'] and row['material']==by_name[k]['mat'],(k,row,t)
assert set(r['materials'])=={j['name'] for j in m['materials']}
for mat in m['materials']:
 o=r['materials'][mat['name']];expected=len(mat['blocks'])+sum(len(b['inputs']) for b in mat['blocks'])+int(mat['kind'] in ('water','silver'))
 assert o['expressions']==expected,(mat['name'],expected,o['expressions'])
 assert o['mask']==mat['mask'] and o['double']==mat['double'],mat['name']
 digests=[hashlib.md5(b['code'].encode('ascii')).hexdigest() for b in mat['blocks']]
 assert [s.lower() for s in o['shader_digests']]==digests,(mat['name'],digests,o['shader_digests'])
assert set(r['textures'])=={j['name'] for j in m['textures']}
for t in m['textures']:
 item=r['textures'][t['name']];assert item['srgb']==(t['mode'] in ('color','leaves'))
 assert item['w']>=64 and item['h']>=64
print('Reloaded native sources via Unreal MCP',len(by_name),'meshes,',sum(n['triangles'] for n in r['meshes'].values()),'triangles,',len(r['materials']),'graphs,',len(r['textures']),'textures')
