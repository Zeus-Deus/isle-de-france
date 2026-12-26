"""Check the live player and the shared art path, not only the flight solver."""
from pathlib import Path
project=Path(__file__).resolve().parents[2]
root=project/'Source/Morne'
s=(root/'Spur.cpp').read_text();header=(root/'Spur.h').read_text()
assert 'MountSky();' in s, 'birds absent at planting'
assert 'SkyFlight' not in s.split('void FSpur::Reset()')[1].split('void FSpur::Cancel()')[0]
assert 'TickSky(double Dt,bool Rehearsal)' in header and 'AddSkySight(TArray<TSharedPtr<FJsonValue>>& Entities) const' in header
source=(root/'TropicLife.cpp').read_text()
mount,tick=source.split('void FSpur::TickSky(');tick,sight=tick.split('void FSpur::AddSkySight(')
for v in ('M_Tropicbird','SM_Tropicbird','CreateDynamicMaterialInstance','SetEvaluateWorldPositionOffsetInRayTracing','SetBoundsScale','DestroyComponent'):
 assert v in mount, v
assert tick.count('SkyFlight.Tick(')==1 and tick.index('SkyFlight.Tick(')<tick.index('W.Eye')
assert 'W.View' not in tick and 'Rehearsal' in tick
for v in ('W.InFrame(Point)','bHiddenInGame','GetComponentLocation','LineTraceTestByChannel','ECC_Visibility','W.Eye','white_tailed_tropicbird'):
 assert v in sight, v
assert 'Notes' not in source and 'W.Place' not in source
walk=(root/'BeachWalker.cpp').read_text().split('void ABeachWalker::Tick(')[1].split('\n}')[0]
assert walk.count('Spur->TickSky(')==1
assert walk.index('Launch->Pose(')<walk.index('Spur->TickSky(Dt,Rehearsal ||')<walk.index('Lens->SetWorldLocation')
field=(root/'Fieldwork.cpp').read_text()
assert 'if(W.Spur && !AtRest())W.Spur->AddSkySight(Entities);' in field
build=(project/'Tools/rebuild.py').read_text()
for tag in ('expedition/tropicbird','tests/check_tropicbird_assets','tests/check_tropicbird_player'):
    assert tag in build,tag
print('Tropicbird: mount, off-clock gate, pose after craft, visible individuals and art rebuild wired.')
