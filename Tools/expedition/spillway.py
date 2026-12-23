"""Submerged street and pressure court. Common local metres; no relocation in the cook."""
from pathlib import Path
import sys
from assets import Assets, block


def surface(lib):
    body=(Path(__file__).parent/'shaders'/'spillway.hlsl').read_text(encoding='ascii')
    lib.material('M_Spillway',block('Quarried stone / clay replacements / shelf wash',body,
        'Albedo Nrm Rough Spec Cavity',Source='Vertex',Family='Alpha',Point='Original',Seat='UV',
        Flecks='T_Patch',Lava='T_Dolerite',LavaN='T_DoleriteN',SandN='T_SandN',Station='V:-544,-785,-12.5'))


def build(lib):
    import invert,raceway,cistern
    surface(lib)
    for module in (invert,raceway,cistern):module.build(lib)


if __name__=='__main__':
    library=Assets(Path(sys.argv[1]));build(library);library.commit()
