"""Check cold bird WPO bounds and the path from the flock to the player's eye."""
from pathlib import Path
import argparse,json,re
import numpy as np

root=Path(__file__).resolve().parents[2]


def bounds(art,reopened):
    workshop=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
    name='SM_PicPic'
    data=(art/(name+'.bin')).read_bytes()
    count=int.from_bytes(data[4:8],'little')
    rest=np.frombuffer(data,'<f4',count*18,16).reshape(count,18)
    pos=rest[:,:3].astype(float)*100.
    box=re.search(r'if\s*\(Name==TEXT\("SM_PicPic"\)\)\s*\{([^}]+)\}',workshop)
    def addition(side):
        if not box:return np.zeros(3)
        size=re.search('Set'+side+r'BoundsExtension\(FVector\(([^)]+)\)\)',box[1])
        return np.array([float(i) for i in size[1].split(',')])
    low,high=pos.min(0)-addition('Negative'),pos.max(0)+addition('Positive')
    # The transfer stores the unfurled wing in UV0 and UV1.x, in cm.
    # At full spread it must fit even before the shoulder rotates.
    wing=rest[np.abs(rest[:,13])==7,10:13]
    assert len(wing)>100 and np.all(wing>=low) and np.all(wing<=high),'open wing outside rest box'
    # In check_picpic_pose the rotating envelope is measured about the foot.
    assert np.all(low<=-12.) and np.all(high>=12.) and np.all(high-low<35.),(low,high)
    if reopened:
        scan=json.loads((art/'package-scan.json').read_text())['meshes']
        saved=np.asarray(scan[name]['flight_bounds_cm']).reshape(2,3)
        assert np.allclose([low,high],saved,atol=.01,rtol=0.)
        assert 'flight_bounds_cm' not in scan['SM_PicPicSpray']
    print('Local flight bounds cm:',np.round(low,2),np.round(high,2))


def player():
    runtime=root/'Source/Morne'
    planting=(runtime/'Spur.cpp').read_text()
    assert 'MountCanopy();' in planting,'no flocks in planted forest'
    reset=planting.split('void FSpur::Reset()')[1].split('void FSpur::Cancel()')[0]
    assert 'CanopyLive=false' in reset and not re.search(r'\b(?:Canopy|Flock)\b',reset)
    walk=(runtime/'BeachWalker.cpp').read_text().split('void ABeachWalker::Tick(')[1].split('\n}')[0]
    assert walk.count('Spur->TickCanopy(')==1
    assert walk.index('Launch->Pose(')<walk.index('Spur->TickCanopy(')<walk.index('Lens->SetWorldLocation')
    source=(runtime/'Canopy.cpp').read_text()
    mount,tick=source.split('void FSpur::TickCanopy(');tick,sight=tick.split('void FSpur::AddCanopySight(')
    for key in ('SM_PicPicSpray','M_PicPicSpray','SM_PicPic','M_PicPic','CreateDynamicMaterialInstance',
                'DestroyComponent','SetVisibleInRayTracing(false)','SetGenerateOverlapEvents(false)'):
        assert key in mount,key
    assert tick.count('.advance(')==1 and tick.index('.advance(')<tick.index('DistSquared(')
    assert 'W.Eye' in tick and 'Rehearsal' in tick and 'W.View' not in tick
    for key in ('Wing','Neck','Fan'):
        assert 'SetVectorParameterValue(TEXT("'+key+'")' in tick
    assert tick.index('SetWorldLocationAndRotation(')<tick.index('Bird->SetHiddenInGame(false)')
    assert 'AddCanopySight(Entities)' in (runtime/'Fieldwork.cpp').read_text()
    mixer=(runtime/'ShoreSound.cpp').read_text()
    assert 'FCanopyAudio CanopySound' in (runtime/'ShoreSound.h').read_text(),'missing canopy bus'
    assert mixer.count('CanopySound.Next()')==1
    assert mixer.index('CanopySound.Next()')<mixer.index('L+=C==0?Calls.L:Calls.R;')<mixer.index('L+=Wet.Value*')
    assert 'CanopySound.Track(' in mount and 'CanopySound.Leave()' in mount
    assert tick.index('.advance(')<tick.index('HearCanopy();') and 'CanopySound' not in sight
    for key in ('W.InFrame(','LineTraceTestByChannel','bHiddenInGame','InCourt()','SurfaceAt(','mauritius_grey_white_eye'):
        assert key in sight,key
    build=(root/'Tools/rebuild.py').read_text()
    for key in ('expedition/picpic','tests/check_canopy','tests/check_picpic_assets'):assert key in build
    print('Two wild stands, culling independent of time, sight and rebuild connected.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('library',type=Path);cli.add_argument('--reopened',action='store_true')
    args=cli.parse_args();bounds(args.library,args.reopened);player()
