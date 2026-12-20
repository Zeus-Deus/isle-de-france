"""The field-set display and player choices must come from the same authored conversations."""
from pathlib import Path
import sys,json,re
from PIL import Image,ImageChops,ImageStat
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
p=Path(sys.argv[1]); book=json.loads((p/'manifest.json').read_text())
meshes={m['name']:m for m in book['meshes']};mats={m['name']:m for m in book['materials']}
assert 'SM_FieldSet' in meshes and 'M_FieldSet' in mats,'No field set to hold'
assert meshes['SM_FieldSet']['mat']=='M_FieldSet'
block=mats['M_FieldSet']['blocks'][0]
assert block['inputs']['Slip']=='S:0' and block['inputs']['Telegram']=='T_Dispatches'
assert 'Texture2DSample' in block['code'] and 'Glow' not in block['outputs']
v,t=load(p/meshes['SM_FieldSet']['file']);face=v[v[:,13]>1.9]
assert len(t)>900 and len(face)>=20 and np.all(face[:,3]<-.95)
assert np.ptp(face[:,1])>.11 and np.ptp(face[:,2])>.14
assert v[:,0].max()<-.003 and v[:,1].min()>0 and v[:,1].max()<.163
cards=[json.loads('['+s+']') for s in re.findall(r'^    \{(".*")\},?$',(root/'Source/Morne/Dispatch.h').read_text(),re.M)]
assert 8<=len(cards)<=21 and len(set(row[0] for row in cards))==len(cards)
tex=Image.open(p/'T_Dispatches.png').convert('L');assert tex.size==(4096,4096)
for i in range(len(cards)*3):
    x,y=512*(i%8),512*(i//8)
    q=tex.crop((x+15,y+20,x+497,y+488));assert ImageStat.Stat(q).stddev[0]>34
    assert np.mean(np.asarray(q)<96)>.065,('blank tile',i)
first=Image.open(p/'T_FieldLetters.png');assert first.size==(4096,4096)
if len(sys.argv)>2:
    old=Image.open(sys.argv[2])
    changed=ImageChops.difference(first,old).getbbox()
    assert changed and changed[2]<=2048 and changed[3]<=2048
print('Fitted field set,',len(cards),'exchanges,',len(cards)*3,'printed messages; original unlocked pages retained.')
