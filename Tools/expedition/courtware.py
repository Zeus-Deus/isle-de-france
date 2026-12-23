"""The turned stair and the street it actually opens onto.

The sealed lower room stays in the coast. Its open counterpart must travel
with the stair, lenses and occupied bays, not replace the safety copy.
"""
from pathlib import Path
from assets import block
import glass_turn,glass_row,gather_light,bread_oven,wind_line


def build(lib):
    if not {'M_Spillway','M_SurveyMetal'}<=lib.materials.keys() or 'SM_Undercroft' not in lib.meshes:
        raise ValueError('Fit the closed laundry and its ironwork before opening Glass Row')
    glass_turn.build(lib)
    glass_row.build(lib)
    body=(Path(__file__).parent/'shaders'/'opal.hlsl').read_text(encoding='ascii')
    lib.material('M_GatherLens',block('Milk glass under the silver',body,
        'Albedo Nrm Rough Spec Glow',Ivory='Vertex',Abrasion='Alpha',Bed='UV',
        Bubbles='T_Patch',Daylight='S:1.0'))
    gather_light.build(lib)
    bread_oven.build(lib)
    wind_line.build(lib)
