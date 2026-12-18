"""Verify native coral and turtle bindings and the actual little-endian planting table."""
from pathlib import Path
import sys,hashlib,struct,math
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
q=root/'Content/Field/Swim.reef';assert q.is_file(),'the reef exists only in the workshop'
raw=q.read_bytes();tag,n=struct.unpack_from('<4sI',raw);assert tag==b'RF01' and len(raw)==8+n*32
assert hashlib.sha256(raw).hexdigest()=='b5bbfb0ad295b62b91fae0abe9c90be92b3ca08b3c3a9e55b86382b423a2115d'
rows=[0]*6
for kind,x,y,z,pitch,yaw,roll,scale in struct.iter_unpack('<I7f',raw[8:]):
    assert kind<6 and .7<scale<1.3 and -475<x< -386 and -643<y< -530 and -18<z< -1.9
    assert all(map(math.isfinite,(pitch,yaw,roll)));rows[kind]+=1
assert rows==[435,526,205,238,448,14]
assert (s/'Reef.cpp').exists() and (s/'Visitors.h').exists(),'no reef runtime'
code=(s/'Reef.cpp').read_text();passage=(s/'Skiff.cpp').read_text();crew=(s/'Skiff.h').read_text()
for tag in ('SM_Garden','SM_Chelonia','SM_CheloniaPort','SM_CheloniaStarboard','SM_Shoal','Swim.reef','Swarm','Stroke','->Plant(','Chart.Depth(','Tick('):assert tag in code,tag
for tag in ('PrepareReef(','ReefPose('):assert tag in passage and tag in crew
print('Six anchored species meshes',rows,'and live swimmers wired. Verify positions and appearance in game.')
