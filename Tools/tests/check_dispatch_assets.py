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
with Image.open(p/'T_Dispatches.png') as atlas:
    tex=atlas.convert('L');assert tex.size==(4096,4096)
for i in range(len(cards)*3):
    x,y=512*(i%8),512*(i//8)
    q=tex.crop((x+15,y+20,x+497,y+488));assert ImageStat.Stat(q).stddev[0]>34
    assert np.mean(np.asarray(q)<96)>.065,('blank tile',i)
with Image.open(p/'T_FieldLetters.png') as first:
    assert first.size==(4096,4096)
    # A quiet invitation to wait, below the photograph on the second spread.
    # Don't reveal the animal or overwrite a station number with the cue.
    page=first.crop((2048,0,4096,2048)).resize((2048,1280)).convert('L')
    note=np.array(page.crop((120,1162,924,1246)))<105
    assert note.sum()>1400 and not note[:3].any() and not note[-3:].any(), 'missing or clipped note at the gate'
    # A printed key, not another floating marker. Keep it separate from ink.
    assert not note[:,122:140].any() and note[:,:122].sum()>220 and note[:,140:].sum()>2200, 'missing field-note key'
    if len(sys.argv)>2:
        with Image.open(sys.argv[2]) as old:
            delta=ImageChops.difference(first,old)
            changed=delta.getbbox()
            assert changed and 2168<=changed[0]<changed[2]<=2972 and 1859<=changed[1]<changed[3]<=1994,changed
print('Fitted field set,',len(cards),'exchanges,',len(cards)*3,'printed messages; margin cue clear.')
