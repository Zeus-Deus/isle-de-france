"""The mesh and its reference skeleton travel together; old manifests still open."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from author import planned

base=dict(textures=[],materials=[],meshes=[dict(name='SM_Garden0')])
assert planned(base,'assets',None)=={'meshes':base['meshes']}
q={**base,'figures':[dict(name='SK_Senn',rig='Rig_Senn'),dict(name='SK_Neri',rig='Rig_Neri')]}
assert list(planned(q,'assets',None))==['meshes','figures'],'actors never reach their importer'
assert planned(q,'assets',['SK_Neri'])=={'figures':[q['figures'][1]]}
assert planned(q,'figures',None)=={'figures':q['figures']}
for selection in (['Rig_Senn'],['SK_Senn','SK_Senn'],['SK_Missing'],[]):
    try:planned(q,'assets',selection)
    except ValueError:pass
    else:raise AssertionError(selection)
print('Rigid manifests, coupled rigs and selected figure imports passed.')
