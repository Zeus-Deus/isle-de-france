"""A per-view wet optical path, in the same HDR space as physical lighting."""
from pathlib import Path
import sys,hashlib,json
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
graph=(root/'Source/MorneWorkshop/ShoreGraph.cpp').read_text();read=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
assert 'MD_PostProcess' in graph and 'BL_SceneColorBeforeDOF' in graph,'no HDR water path before the display curve'
assert 'PPI_SceneDepth' in graph and 'PPI_PostProcessInput0'in graph and 'bDisablePreExposureScale' in graph
assert 'wet_domain' in read and 'pre_exposed' in read
if len(sys.argv)>2:
 a=json.loads((Path(sys.argv[2])/'manifest.json').read_text());m=next(t for t in a['materials']if t['name']=='M_WetPlate')
 assert m['kind']=='waterlens' and not m['mask'] and not m['double']
 b,=m['blocks'];assert b['outputs']==['Glow'];w=b['inputs'];s=b['code']
 assert w['Air']=='SceneInput' and w['RangeZ']=='Depth' and w['Clock']=='Time'
 for k in ('Air.rgb','RangeZ.r','exp(','Sunward','Optical','transmit','veiling','Snell','WakeLevel','suspended','caustic','View.PreExposure','GetViewportUV(Parameters)'):
    assert k in s,k
 assert 'EyeTint' not in s and 'saturate(Air.rgb)' not in s
 if len(sys.argv)>3:
    item=json.loads(Path(sys.argv[3]).read_text())[m['name']];assert item['wet_domain'] and item['pre_exposed']
    assert item['expressions']==len(w)+1 and item['shader_digests'][0].lower()==hashlib.md5(s.encode('ascii')).hexdigest()
print('HDR light, path length and explicit optical controls bound; inspect the actual transition.')
