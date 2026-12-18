"""Per frame, account for both fingers and what they carry, including the draw."""
from pathlib import Path
import sys,csv,json

def grasp(p,swim):
    p=Path(p);file=p/'gauge.csv'
    if not file.exists():
        assert all(int(s['swim'])==int(s['scull']) for s in swim),'missing open hand'
        return [False]*len(swim),[False]*len(swim)
    with file.open() as f:gauge=list(csv.DictReader(f))
    assert len(gauge)==len(swim)
    court=json.loads((p/'take.json').read_text())['route']=='tideline'
    if court:
        with (p/'gate.csv').open() as f:gate=list(csv.DictReader(f))
        assert len(gate)==len(swim)
    worn=[];loaded=[]
    for i,(g,s) in enumerate(zip(gauge,swim)):
        assert int(g['frame'])==int(s['frame'])==i
        left,right,grip,torch,gear,slow,fast,beam=[int(g[k])for k in ('left_open','right_open','right_hold','torch','wrist','long_hand','short_hand','beam_on')]
        assert all(t in (0,1) for t in (left,right,grip,torch,gear,slow,fast,beam))
        other=shoes=0
        if court:
            row=gate[i];assert int(row['frame'])==i
            covering=0.<float(row['mask'])<1.
            other=int(row['crank'])+int(covering)
            if 'curl' in row:
                curl=int(row['curl']);assert 0<=curl<=4 and (curl==4)==bool(int(row['crank']))
                other+=int(0<curl<4)
            assert other in (0,1) and (not other or int(row['inside']))
            shoes=int(row['left_sole']);assert shoes==int(row['right_sole']) and int(row['loose_fins'])==2*shoes
            assert int(s['hands'])==2 if int(s['swim']) else not other and not shoes
        assert left+other==right+grip==int(s['swim'])==int(s['fins'])+shoes==gear==slow==fast,(i,'owner',left,right,grip,gear,slow,fast)
        assert left*right==int(s['scull']) and grip==torch and beam<=grip,(i,'mesh selection')
        assert beam==int(float(g['power'])>.0001) and abs(float(g['lumens'])-2140.*float(g['power']))<.002,(i,'source')
        if grip:assert float(g['palm_gap'])<.08 and float(g['light_gap'])<.06,(i,'lost grip or lens')
        if gear:assert float(g['mount'])<.02,(i,'hand registration')
        worn.append(bool(gear));loaded.append(bool(grip))
    return worn,loaded

if __name__=='__main__':
    p=Path(sys.argv[1]);assert (p/'gauge.csv').is_file(),'no physical instrument capture'
    with (p/'dive.csv').open() as f:worn,loaded=grasp(p,list(csv.DictReader(f)))
    assert any(loaded) and sum(worn)>sum(loaded)
    print('Both hands present: equipped',sum(worn),'loaded',sum(loaded))
