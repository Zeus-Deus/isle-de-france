"""A tracked receiver light needs a local lamp path, separate from the solar entry path."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
lens=(root/'Tools/expedition/shaders/wetplate.hlsl').read_text(encoding='ascii');rig=(root/'Source/Morne/Below.cpp').read_text()
assert 'hit-LampStart.xyz'in lens and 'lampDistance'in lens,'handheld light incorrectly travels down from the surface'
assert 'lampShare'in lens and 'exp(-waterK*lampDistance)'in lens and 'LampRay'in lens
assert 'Optical.z' in lens and 'View.PreExposure'in lens and 'transmit'in lens
assert 'SetCastShadows(true)'in rig and 'Beam->SetWorldLocationAndRotation(Case.TransformPosition(LampLip),Case.GetRotation())' in rig
assert 'lampShare' in lens[lens.index('float3 fluxBed'):lens.index('// Look through')]
print('Light grazes receiver from the hand, not the sea surface. Inspect matching shadow, floor, open path and range.')
