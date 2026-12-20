"""At a partially unmounted lower room both sightlines must meet the real stop.
Use the actual street bores and the old sluice. Local units: metres.
"""
from pathlib import Path
import sys,re,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_brake_view import load,sees

src=Path(__file__).resolve().parents[2]/'Source/Morne'
art=Path(sys.argv[1])
script=(src/'FreightWorks.cpp').read_text().split('bool FFreightWorks::Seal(',1)[1].split('void FFreightWorks::Hide()',1)[0]
assert script.count('TEXT("SM_Sluice")')==2 and 'Clear();return false;' in script
pose=[np.fromstring(s,sep=',') for s in re.findall(r'FVector\(([\d.,-]+)\)',script)]
assert len(pose)==3 and 'FVector::YAxisVector,UE_DOUBLE_PI*.5' in script
p,t=load(art,'Sluice');u=p*pose[2]
door=p[t]+pose[0]*.01;plate=(u[:,[2,1,0]]*[1.,1.,-1.])[t]+pose[1]*.01
assert door[:,:,0].min()>107.80 and plate[:,:,2].max()<.316

def check(f,spots,aim):
    body=f,f.min(1),f.max(1)
    escaped=[(a,b)for a in spots for b in aim if sees(body,np.array(a),np.array(b))]
    print(len(spots)*len(aim),'rays;',len(escaped),'escaped',escaped[:1],flush=True)
    assert not escaped

# Sight from the last reachable line through the wall throat.
check(door,[(107.47,y,z)for y in (8.5,9.02,9.55)for z in (1.84,2.01)],
      [(108.51,y,z)for y in np.linspace(8.083,9.957,17)for z in np.linspace(.32,2.623,13)])
# A missing shaft cannot see through the floor. Do not rely on the absent
# undercroft for the inside cheek. Sample the full mortise, not just tray width.
check(plate,[(x,y,.33)for x in (105.865,106.14,106.415)for y in (5.66,6.292,6.92)],
      [(x,y,-.619)for x in np.linspace(105.856,106.425,13)for y in np.linspace(5.646,6.937,23)])
print('Missing freight is closed at the last bay and across the rope well.')
