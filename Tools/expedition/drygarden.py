"""The cut beside the return. Author on top of the saved tide court.

With no parent manifest, emit only the incremental packages (the opened
return, garden surfaces and their new material). With a coast library,
build the adjoining pressure works as well so all references close.
"""
from pathlib import Path
import sys
from assets import Assets, block
import cistern, invert, measure, seedhouse, spillway


def build(lib):
    shader=(Path(__file__).parent/'shaders'/'drygarden.hlsl').read_text(encoding='ascii')
    lib.material('M_DryGarden',block('Seed pans / broken water / brine fringe',shader,
        'Albedo Nrm Rough Spec Cavity',Point='Original',Source='Vertex',Tag='Alpha',
        Seat='UV',Clock='Time',Station='V:-544,-785,-12.5',Pores='T_Patch',Grit='T_SandN',
        Flow='S:0',Salt='S:0'))
    seedhouse.build(lib)
    invert.toggle(lib,'SM_DryGardenHandle')
    measure.build(lib)


if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('usage: drygarden.py OUTPUT [EXISTING_MANIFEST_DIR]')
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=len(sys.argv)==3)
    lib=Assets(out)
    if len(sys.argv)==3:
        lib.join(Path(sys.argv[2]))
        spillway.build(lib)
    else:
        cistern.return_wall(lib)
    build(lib);lib.commit()
