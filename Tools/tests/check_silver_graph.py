"""The plate sits in the light path: no sky pass, cutout or opaque blue paint."""
from pathlib import Path
import sys, json

root=Path(__file__).resolve().parents[2]
work=(root/'Source/MorneWorkshop/ShoreGraph.cpp').read_text()
assert 'UMaterialExpressionThinTranslucentMaterialOutput' in work,'no thin dyed plate in the workshop'
for key in ('MSM_ThinTranslucent','BLEND_Translucent','TLM_SurfacePerPixelLighting','MTP_BeforeDOF',
            '->TransmittanceColor','->SurfaceCoverage','TEXT("Transmit")','TEXT("Coverage")'):
    assert key in work,key
assert 'MSM_SingleLayerWater' in work and '->ScatteringCoefficients' in work
if len(sys.argv)>1:
    lib=json.loads((Path(sys.argv[1])/'manifest.json').read_text())
    m,=[s for s in lib['materials'] if s['name']=='M_ProofGlass']
    assert m['kind']=='silver' and m['double'] and not any(m[k] for k in ('mask','nanite','world_normal'))
    block,=m['blocks']
    assert block['outputs']==['Albedo','Nrm','Rough','Spec','Alpha','Transmit','Coverage']
    assert block['inputs']['Silver']=='T_ProofSilver' and 'T_Patch' in block['inputs'].values()
    assert 'SceneTexture' not in block['code'] and 'Glow' not in block['code']
print('Silvered print has a separate transmitted colour and print density; check the saved graph and draw too.')
