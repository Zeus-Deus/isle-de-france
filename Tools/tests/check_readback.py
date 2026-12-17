"""Check the EXTERNAL receipt of a fresh Unreal editor reopening the saved scene."""
from pathlib import Path
import sys,json,collections
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());m=collections.Counter()
for item in plan['stands']:m[item['mesh']]+=len(item['poses'])
assert (p/'reopen.json').exists(),'missing new-process readback'
r=json.loads((p/'reopen.json').read_text());assert r['map']=='/Game/LeMorne/WestShore.WestShore' and r['counts']==m
assert sorted(r['singles'])==sorted(plan['solids']+['SM_Contact','SM_Sea','SM_Beach','SM_Dome'])
assert r['lights']==[1,1,1,1] and r['loaded']>80
print('Fresh MCP session:',r['map'],len(m),'instanced mesh types,',sum(m.values()),'placements,',len(r['singles']),'fixed meshes, sun, sky, haze and unbound post-process.')
