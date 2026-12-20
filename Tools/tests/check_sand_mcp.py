"""Visit the wrack line on foot. Run again with --resume after a cold launch.

No navigation goals, equipment, developer actions or edits to the field book.
A second clean visitor can ignore the first message with --quiet. In a separate
copy missing the refuge, --missing checks the ordinary path and field set.
"""
from pathlib import Path
import asyncio,math,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player


def crab(q):
    seen=[a for a in q['entities'] if a['id']=='sandrunner']
    assert len(seen)<=1
    return seen[0] if seen else None


async def test(code,seat,resume=False,quiet=False,missing=False):
    assert not (missing and (resume or quiet))
    async with player(code,seat) as call:
        d=await call('describe');actions={a['name'] for a in d['actions']}
        assert d['game']=='LEMURIA' and {'walk','look','use','read','crouch','signal'}<=actions
        assert 'teleport' not in actions and 'checkpoint' not in d['capabilities']
        start=await call('observe');lease=start['lease'];tick=start['tick']
        assert not start['ui']['menu'] and not start['goal'] and not start['tour'] and not crab(start)
        assert start.get('strand_note')==('sifting' if resume else None)
        assert start['companion']==('noemie_remote' if resume else 'noemie_packet')
        await call('discover')

        async def see():
            nonlocal tick
            q=await call('observe')
            assert q['driver']=='agent' and q.get('lease')==lease and q['tick']>=tick
            assert not q['pending'] and not q['station'] and not q['observations'] and not q['tour']
            assert q['chapter']=='shore' and 'field_note' not in q
            tick=q['tick'];return q

        async def act(name,t='',deny=''):
            assert name in ('walk','look','use','read','crouch','signal')
            r=await call('act',bool(deny),action=name,lease=lease,**({'target':t} if t else {}))
            if deny:assert r['code']==deny,(name,r['code'],deny)
            else:assert r['kind']==('started' if name in ('walk','look') else 'applied')

        async def until(predicate,seconds=6.):
            stop=time.monotonic()+seconds
            while time.monotonic()<stop:
                s=await see()
                if predicate(s):return s
                await asyncio.sleep(.055)
            raise AssertionError(('no transition',tick,s['self'],s['yaw'],s['pitch'],s['eye_height'],s['dispatch']))

        async def look(yaw,pitch):
            await act('look','%.3f:%.3f'%(yaw,pitch))
            await until(lambda q:not q['goal'] and abs(math.remainder(q['yaw']-yaw,360))<.8 and abs(q['pitch']-pitch)<.8)

        async def move(x,y,radius):
            for _ in range(13):
                q=await see();p=q['self'];dist=math.hypot(x-p['x'],y-p['y'])
                if dist<radius:return
                await look(math.degrees(math.atan2(y-p['y'],x-p['x'])),-14.)
                await act('walk','forward')
                await asyncio.sleep(min(2.1,dist/(65 if q['eye_height']<120 else 133)))
                await call('cancel',lease=lease);await asyncio.sleep(.44)
            raise AssertionError(('no footing',p,x,y))

        # Pass on the west side of the tripod; stand inland of the curl.
        for x,y,r in [(-586,688,24),(-567,359,18),(-427,356,10)]:await move(x,y,r)
        await look(85.,-9.);s=await see()
        assert not crab(s) and s['steps']>start['steps'] and not s['ui']['menu']
        await act('use',deny='out_of_reach');await act('crouch')
        await until(lambda q:q['eye_height']<110)
        await look(-90.,-44.);await asyncio.sleep(.44)
        base=(await see())['self'];print('Walked around the tripod. Crouched at',base,flush=True)
        samples=[];strokes=set()

        async def wait_for_sift(feed):
            mark=time.monotonic();last=-1
            while time.monotonic()-mark<(19. if missing else 100.):
                q=await see();a=crab(q);p=q['self']
                assert not q['ui']['menu'] and math.hypot(p['x']-base['x'],p['y']-base['y'])<2.
                if q['tick']==last:
                    await asyncio.sleep(.07);continue
                last=q['tick']
                if missing:
                    assert not a and 'strand_note' not in q
                    await asyncio.sleep(.11);continue
                aim=(-427.,186.,25.)
                if a:
                    assert a['kind']=='shore_crab' and .0<a['distance']<321.
                    aim=tuple(a[k]for k in 'xyz');samples.append((q['tick'],a['x']));strokes.add(a['activity'])
                    if a['in_range'] and (bool(a.get('sifted'))==feed or resume):return q
                dx,dy=aim[0]-p['x'],aim[1]-p['y']
                az=math.degrees(math.atan2(dy,dx))
                el=math.degrees(math.atan2(aim[2]-p['z']-q['eye_height'],max(10.,math.hypot(dx,dy)-34.)))
                if abs(math.remainder(q['yaw']-az,360.))>2. or abs(q['pitch']-el)>2.:await look(az,el)
                await asyncio.sleep(.09)
            if not missing:raise AssertionError(('no sight',feed,len(samples),strokes,base))

        async def open_note(name,choice,word):
            await act('use');v=await until(lambda q:q['signal_ready'] and q['dispatch'])
            assert v['dispatch']==name and v['ui']['menu'] and not crab(v) and v['page']==1
            if not resume:assert len(v['replies'])==2
            if choice:
                await act('signal',choice);v=await until(lambda q:q['signal_ready'] and not q['replies'])
            assert v['dispatch']==name and v['message']==v['companion_cue'] and word in v['message']
            if choice or resume:
                assert not v['replies'];await act('signal','first','already_sent')
            await act('read');await asyncio.sleep(.87);q=await see()
            assert not q['ui']['menu'] and q['companion']=='noemie_remote' and 'message' not in q
            print('Set folded:',name,v['message'],flush=True)
            return v

        first=await wait_for_sift(False)
        if missing:
            await act('use',deny='out_of_reach');assert not (await see())['ui']['menu']
        else:
            assert first.get('strand_note')==start.get('strand_note')
            await look(98.,-4.);lost=await see();assert not crab(lost)
            await act('use',deny='out_of_reach');await look(-90.,-44.)
            await wait_for_sift(False)
            if not resume:
                m=await open_note('cuffs','' if quiet else 'second','shutter' if quiet else 'light for you')
                assert m['strand_note']=='crab'
                lifted=await wait_for_sift(True);assert crab(lifted)['sifted'] and lifted['strand_note']=='crab'
                assert max(x for _,x in samples)-min(x for _,x in samples)>5.
            q=await open_note('claw' if quiet else 'hour','' if resume else 'first','shirt' if quiet else 'partner')
            assert q['strand_note']=='sifting'
            print('Distinct observations',len(set(i for i,_ in samples)),sorted(strokes),flush=True)
        await act('read');await until(lambda s:s['signal_ready']);await act('signal','open')
        main=await until(lambda s:s['dispatch'] and s['signal_ready'])
        assert main['dispatch']=='proof' and len(main['replies'])==2
        await act('read');await asyncio.sleep(.73);final=await see()
        assert not final['ui']['menu'] and not final['goal'] and not final['observations']
        assert final.get('strand_note')==(None if missing else 'sifting')
        print('The original conversation and both plates remain open.',flush=True)


if __name__=='__main__':
    asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),'--resume' in sys.argv,'--quiet' in sys.argv,'--missing' in sys.argv))
