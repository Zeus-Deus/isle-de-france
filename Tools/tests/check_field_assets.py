"""Independent portable geometry, seating, artwork and family checks before UE import."""
from pathlib import Path
import sys, json, re, numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());meshes={v['name']:v for v in m['meshes']};tex={v['name']:v for v in m['textures']};mat={v['name']:v for v in m['materials']}
for group,items in zip(('textures','materials','meshes'),(tex,mat,meshes)):assert len(m[group])==len(items)
# A cold NullRHI reopen compares graph bytes but cannot compile the SM6
# post-process permutation. Catch conflicting outer declarations early;
# the final proof still needs the Vulkan shader log and a submerged draw.
for name,material in mat.items():
    if material['kind']!='waterlens':continue
    for block in material['blocks']:
        depth=0;names={}
        for line,raw in enumerate(block['code'].splitlines(),1):
            code=raw.partition('//')[0]
            if not depth:
                declaration=re.match(r'\s*(?:const\s+)?(?:float|int|uint|half|bool)(?:[1-4](?:x[1-4])?)?\s+(\w+)\b',code)
                if declaration:
                    key=declaration[1]
                    assert key not in names,(name,'repeated shader local',key,names.get(key),line)
                    names[key]=line
            depth+=code.count('{')-code.count('}')
            assert depth>=0,(name,line)
        assert depth==0,name
for v in tex.values():
    with Image.open(p/v['file']) as image:
        image.load();assert image.width>=512 and image.height>=512 and image.width & (image.width-1)==image.height & (image.height-1)==0
        assert not image.getexif() and not image.text
for k,v in meshes.items():
    a,t=load(p/v['file']);assert np.isfinite(a).all() and t.max()<len(a)
    assert np.abs((a[:,3:6]**2).sum(1)-1.).max()<.002 and np.abs((a[:,6:9]**2).sum(1)-1.).max()<.002
    assert np.max(abs(a[:,14:]))<=1. and np.min(a[:,14:])>=0.
    assert v['mat'] in mat or (Path(__file__).resolve().parents[2]/'Content/LeMorne/Materials'/(v['mat']+'.uasset')).exists()
    if k=='SM_FieldPacket':
        width=a[:,1].ptp() if hasattr(a[:,1],'ptp') else np.ptp(a[:,1]);height=np.ptp(a[:,2]);thick=np.ptp(a[:,0]);assert .24<width<.39 and .15<height<.25 and .009<thick<.060
        assert len(t)>2700 and (a[:,3]<-.7).sum()>170
    if k=='SM_PhotoStand':
        assert 1.0<a[:,2].max()<1.74 and a[:,2].min()<0 and len(t)>6000
    if k=='SM_TransitSight':assert .09<np.ptp(a[:,1])<.24 and len(t)>5000
if '--kit' in sys.argv:
    assert {'SM_FieldPacket','SM_PhotoStand','SM_TransitSight','SM_PacketHand'}<=set(meshes)
    assert {'T_FieldLetters','T_CameraTrim'}<=set(tex)
    assert all(v['kind']=='surface' and 'Albedo' in v['blocks'][0]['outputs'] for v in mat.values())
    for k in ('T_FieldLetters','T_CameraTrim'):
        q=np.array(Image.open(p/tex[k]['file']).convert('L'));assert np.std(q)>27 and np.percentile(q,98)>158
    print('Handheld and planted kit checked')
print('Source meshes',len(meshes),'textures',len(tex),'materials',len(mat))
