"""Flexible LP reach without scaling the fittings or valve."""
from pathlib import Path
from assets import block
import tripod


def build(lib):
    # The material matches the stock deck hardware. In body coordinates the
    # isolated swivel and the exhaust stop moving well outside the flex zone.
    metal=block('Salt bloom, worn corners and bead blast',(tripod.root/'shaders/metal.hlsl').read_text(),
        'Albedo Nrm Rough Spec Metal',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',Grain='T_Patch',Cloth='T_StrideNormal')
    flex=block('Mouth follows the head, supply fixed behind the shoulder',
        (Path(__file__).parent/'shaders/loop.hlsl').read_text(),'Bend',
        Unbent='Original',Swivel='V:0,0,0',SocketShift='V:0,0,0')
    lib.material('M_Demand',metal,flex,kind='surface')
