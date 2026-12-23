"""Join the occupied intake to a prepared coast library, without editing a map.

Usage: intake.py NEW_DIR COAST FONTS PLATES FITTED
COAST is the prepared landscape incl drygarden, warmrail and cleaner. FITTED
holds the four clothed figures from tailor.py. The handheld kit is regenerated
from the same fonts and four measured plates used on the beach.
"""
from pathlib import Path
import sys,json
from assets import Assets
import kit,grip,tripod,paper,workers,run_slips,dipper,sling,hoist,checkpost,bearhand,hearth,nightdesk,courtware
import proof_frame
# The prepared coast also has a linen module, for the explorer's shirt.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from expedition import linen


def assemble(out,coast,fonts,plates,fitted):
    groups=json.loads((coast/'manifest.json').read_text())
    names={item['name'] for group in groups.values() for item in group}
    required={'SM_MeasureStreet','SM_Charge','SM_Clockwork','M_MeterWater',
              'SM_DryGardenBody','SM_Cleaner','SM_Ornata','M_Spillway','T_Patch','T_StrideNormal',
              'SM_Undercroft','SM_FreightStair'}
    if required-names:raise ValueError('Prepare the updated coast first: '+str(sorted(required-names)))
    figures={prefix+name for name in workers.CAST for prefix in ('SK_','T_','M_')}
    if names&(figures|{'M_SurveyMetal','SM_Carbon','M_WardLinen','T_Dispatches'}):
        raise ValueError('Use the landscape before fitting the field kit and figures')
    for who in workers.CAST:
        for path in (fitted/(who+'.npz'),fitted/('T_'+who+'.png')):
            if not path.is_file():raise ValueError('Missing fitting: '+path.name)
    out.mkdir(parents=True,exist_ok=False)
    lib=Assets(out);lib.join(coast)
    tripod.metals(lib);tripod.tripod(lib);tripod.camera(lib)
    kit.packet(lib,fonts,plates);grip.grip(lib);kit.label_gear(lib)
    run_slips.build(lib,paper.Paper(fonts))
    workers.build(lib,fitted)
    dipper.build(lib);sling.build(lib);hoist.build(lib)
    checkpost.build(lib);nightdesk.build(lib);linen.build(lib)
    # One ceramic and sling design serves both the lift and the visitor.
    hearth.build(lib);bearhand.build(lib)
    courtware.build(lib)
    proof_frame.build(lib,paper.Paper(fonts))
    lib.commit()


if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit(__doc__)
    assemble(*(Path(v).resolve() for v in sys.argv[1:]))
