"""One pawn and one wet deck. Never place the static and working versions together."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
w=(s/'BeachWalker.cpp').read_text();f=(s/'Fieldwork.cpp').read_text();r=(s/'SurveyRelay.cpp').read_text()
assert 'Launch->Step(' in w and 'Launch->Pose(' in w,'no real hull/body path from the walker'
assert 'Launch->Use(' in f and 'Launch->Follow(' in f and 'Launch->Suspend(' in r
assert 'Launch->Prewarm(' in (s/'StreamWarmup.cpp').read_text()
boat='\n'.join((s/name).read_text()for name in ['Skiff.cpp','Shipboard.cpp'])
for m in ['SM_Launch','SM_LaunchWheel','SM_LaunchRack','SM_LaunchReg','SM_LaunchBottle','SM_LaunchLift','SM_RailHand','SM_HelmHand','SM_LaunchLagoonGear','SM_LaunchScrew','SM_CaseDisk','SM_RecoveredCamera','SM_RunningBoard','SM_Telltale','SM_LegCard']:
    assert '"'+m+'"' in boat and (root/('Content/LeMorne/Meshes/'+m+'.uasset')).is_file(),m
assert '"SM_LaunchCase"' not in boat and '"SM_LaunchFit"' not in boat
assert 'VesselOrigin' in boat and 'VesselSea' in boat
assert 'LoadMap' not in boat and 'OpenLevel' not in boat and 'SetViewTarget' not in boat
print('Continuous skiff hook and package check; not a boarding or render test.')
