"""Reach, board and leave the reef skiff via the public PlayRelay player MCP."""
from pathlib import Path
import sys,asyncio,time,math,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player
async def test(code,out,record,goal):
    start=time.monotonic();record.mkdir(exist_ok=False)
    async with player(code,out)as call:
        d=await call('describe');assert d['game']=='LEMURIA' and 'checkpoint' not in d['capabilities']
        q=await call('observe');lease=q['lease'];assert q['launch']=='foot'
        async def look():
            v=await call('observe');assert v.pop('lease')==lease;assert not v['pending'] and v['rendering']
            v['time']=time.monotonic()-start
            with(record/'mcp.jsonl').open('a')as f:f.write(json.dumps(v)+'\n')
            return v
        async def act(name,t=None,deny=''):
            v=await call('act',bool(deny),action=name,lease=lease,**({'target':t}if t else {}))
            if deny:assert v['code']==deny,(v['code'],deny)
            return v
        async def wait(label,fn,limit=9):
            end=time.monotonic()+limit
            while time.monotonic()<end:
                r=await look()
                if fn(r):
                    print(label, round(r['time'],1),r['launch'],r['goal'],[round(r['self'][k],2)for k in 'xyz'],round(r['yaw'],2),round(r['pitch'],2),flush=True);return r
                await asyncio.sleep(.13)
            raise AssertionError((label,r['launch'],r['goal'],r['self'],r['yaw'],r['pitch']))
        if goal=='fresh':
            assert not q['observations'] and not q['by_boat'] and not q['goal']
            await act('follow','wheel','invalid_target');await act('use',deny='out_of_reach')
            assert (await act('follow','boat'))['kind']=='started'
            await asyncio.sleep(1.38);r=await look();assert r['goal']=='boat' and r['steps']>q['steps']
            await act('look','feet');await asyncio.sleep(.84);r=await look();assert r['goal']=='boat'
            q=await wait('at launch',lambda w:not w['goal'],69);assert q['by_boat']
        elif goal=='here':assert q['by_boat']
        if goal=='port':return
        await act('look','-108:-10');await asyncio.sleep(1.16)
        await act('use');await wait('loading',lambda w:w['launch']=='boarding');await act('use',deny='under_load')
        await wait('deck',lambda w:w['launch']=='deck');await act('follow','case');await wait('by case',lambda w:not w['goal'] and w['deck_x']>110.)
        await act('use');await act('use',deny='busy');await wait('opened',lambda w:w['lid']>.9999);await asyncio.sleep(.26);await act('use');d=await wait('plate',lambda w:w['dial']>.999)
        assert d['charted']==(d['observations']==2);await asyncio.sleep(1.);await act('use');await wait('packed',lambda w:w['lid']==0);await asyncio.sleep(1.)
        await act('follow','wheel');await wait('helm',lambda w:not w['goal'] and w['deck_y']>28.);await act('use');await wait('engine',lambda w:w['launch']=='helm')
        await act('walk','forward');await wait('moving',lambda w:w['way']>.8);await act('follow','pass');await wait('guided',lambda w:w['course'] and w['boat_distance']>8.)
        await act('walk','left');await wait('steering',lambda w:not w['course'] and w['rudder']<-.19)
        await act('follow','pass');await wait('offing',lambda w:w['boat_y']<-68.,54)
        await act('use');await wait('dead slow',lambda w:w['launch']=='stop');await wait('ladder',lambda w:w['launch']=='deck' and w['fold']==0);
        assert not (await look())['goal'];print('Same lease: field, ladder, inspection, helm, steer, resume, stop; no debug move.',flush=True)
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]))
