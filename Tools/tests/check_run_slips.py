"""The two desks are ordinary, reachable pieces of the world, not floating text."""
from pathlib import Path
import sys,json,re
import numpy as np
from PIL import Image,ImageStat,ImageChops
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
art=Path(sys.argv[1]);plan=json.loads((art/'manifest.json').read_text())
meshes={v['name']:v for v in plan['meshes']};materials={v['name']:v for v in plan['materials']}
assert 'SM_Carbon' in meshes and 'SM_CarbonStand' in meshes,'neither worker has a legible way to answer'
assert meshes['SM_Carbon']['mat']=='M_Carbon' and meshes['SM_CarbonStand']['mat']=='M_SurveyMetal'
node,=materials['M_Carbon']['blocks'];kw=node['inputs']
for k in ('Leaf','LastLeaf','Feed','Select'):
    assert kw[k]=='S:0'
assert kw['PaperRoll']=='T_RunSlips' and 'Glow' not in node['outputs']
v,t=load(art/'SM_Carbon.bin');p=v[v[:,13]>1.9];assert len(p)>12
assert (p[:,3]<-.99).all() and np.ptp(p[:,0])<.002 and np.ptp(p[:,1])>.48 and np.ptp(p[:,2])>.31
assert np.corrcoef(p[:,1],p[:,10])[0,1]>.99 and np.corrcoef(p[:,2],p[:,11])[0,1]<-.99
# Local +Y is the reader's right. Standing across the channel, the page
# must not break into the throat, the counter or the reserved public path.
a=np.radians(22.);c,s=np.cos(a),np.sin(a)
stand,_=load(art/'SM_CarbonStand.bin')
for centre in (-4.,-1.43):
    p=v[:,:3].astype(float)@np.array([[c,0,-s],[0,1,0],[s,0,c]])+[105.64,centre,1.485]
    h=stand[:,:3]+[105.64,centre,1.485]
    assert p[:,0].min()>105.43 and p[:,0].max()<105.86 and h[:,0].min()>105.43
    assert p[:,1].min()>centre-.30 and p[:,1].max()<centre+.30 and p[:,2].min()>1.25
    assert h[:,2].min()<1.055 and h[:,2].max()>1.47
# A dark fail-state, addresses, alternatives and actual answers all need ink.
copy=(root/'Source/Morne/Ledger.h').read_text()
notes=[json.loads('['+line+']')for line in re.findall(r'^    \{(".*")\},?$',copy,re.M)]
assert 17<=len(notes)<=24 and any('two of you' in line[1] for line in notes)
with Image.open(art/'T_RunSlips.png')as image:
    assert image.mode=='RGB' and image.size==(4096,4096);a=image.convert('L')
    for i,entry in enumerate(notes):
        x,y=i%4*1024,i//4*672
        tile=np.asarray(a.crop((x,y,x+1024,y+672)))
        assert tile.min()<61 and tile.std()>31 and (tile[121:519,38:986]<91).mean()>.027,(entry[0],i)
        # Never fit a long reply by letting it run through a punched edge.
        assert not (tile[122:514,981:1000]<80).any(),('trim',i)
    for off in (49,535):assert (np.asarray(a)[545:629,3072+off:3072+off+394]<101).mean()>.09
if len(sys.argv)>2:
    with Image.open(art/'T_Dispatches.png')as after,Image.open(Path(sys.argv[2])/'T_Dispatches.png')as prior:
        diff=ImageChops.difference(after,prior)
        for k in range(64):
            x,y=k%8*512,k//8*512
            assert bool(diff.crop((x,y,x+512,y+512)).getbbox())==(42<=k<51),('letter changed',k)
print(len(notes),'exchanges on two fitted printers; both rows of the decision visible.')
