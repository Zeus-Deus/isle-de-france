"""Visit the first gate by ordinary movement. No follow, teleport or save edits.
On an empty slot run once and then --resume after a cold launch.
"""
import asyncio,math,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player


async def test(code,seat,resume=False):
    async with player(code,seat) as call:
        d=await call('describe');actions={a['name'] for a in d['actions']}
        assert d['game']=='LEMURIA' and {'walk','look','use','read','crouch','signal'}<=actions
        assert 'teleport' not in actions and 'checkpoint' not in d['capabilities']
        start=await call('observe');lease=start['lease'];tick=start['tick']
        assert start['observations']==0 and not start['goal'] and not start['ui']['menu']
        assert start.get('field_note')==('ant' if resume else None)
        assert start['companion']==('noemie_remote' if resume else 'noemie_packet')
        await call('discover')
        def animal(q):return next((e for e in q['entities'] if e['id']=='ornata'),None)
        assert not animal(start)
        async def see():
            nonlocal tick
            q=await call('observe')
            assert q['driver']=='agent' and q.get('lease')==lease and q['tick']>=tick
            assert not q['pending'] and not q['observations'] and not q['station']
            tick=q['tick'];return q
        async def act(name,t='',deny=''):
            r=await call('act',bool(deny),action=name,lease=lease,**({'target':t} if t else {}))
            if deny:assert r['code']==deny,(name,r['code'],deny)
            else:assert r['kind']==('started' if name in ('walk','look') else 'applied')
        async def until(predicate,seconds=5.):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                s=await see()
                if predicate(s):return s
                await asyncio.sleep(.075)
            raise AssertionError((tick,s['self'],s['yaw'],s['pitch'],s['goal'],s['dispatch']))
        async def look(yaw,pitch):
            await act('look','%.3f:%.3f'%(yaw,pitch))
            await until(lambda v:abs(math.remainder(v['yaw']-yaw,360))<.8 and abs(v['pitch']-pitch)<.8)
        async def move(x,y,radius):
            for _ in range(10):
                s=await see();p=s['self'];dist=math.hypot(x-p['x'],y-p['y'])
                if dist<radius:return
                await look(math.degrees(math.atan2(y-p['y'],x-p['x'])),-8.)
                await act('walk','forward')
                await asyncio.sleep(min(2.22,dist/(65 if s['eye_height']<120 else 133)))
                await call('cancel',lease=lease);await asyncio.sleep(.38)
            raise AssertionError(('walk stopped short',x,y,p))
        # Measured joints either side of the tree and a clear spot on the
        # approach side of the cross-member. Never stop the animal's clock.
        for x,y,r in [(-265,1260,24),(-128,1665,24),(-18,2269,17)]:await move(x,y,r)
        await act('crouch');await until(lambda s:s['eye_height']<111)
        await move(-113,2308,12)
        # Cancelling the walk also releases the crouch toggle.
        await until(lambda s:s['eye_height']>157)
        # Looking away must lose it; standing near the back of a camera is
        # not enough to cause a sighting or to put words into an open book.
        await look(-30,-6);await asyncio.sleep(.6);s=await see()
        assert not animal(s) and s['steps']>start['steps']
        await act('use',deny='out_of_reach');assert not (await see())['ui']['menu']
        await act('crouch');await until(lambda s:s['eye_height']<110)
        await asyncio.sleep(.35);base=(await see())['self']
        print('Walked independently to the gate and looked away.',base,flush=True)
        seen=set();span=[]
        async def watch(hunt):
            target=(-176.67,2396.31,218.5);stop=time.monotonic()+(154 if hunt else 69);count=0
            while time.monotonic()<stop:
                s=await see();p=s['self'];a=animal(s)
                if a:
                    assert a['kind']=='day_gecko' and a['distance']<405
                    target=tuple(a[k] for k in 'xyz');seen.add(a['activity']);span.append(a['x']);count+=1
                    if a['in_range'] and (not hunt or a.get('caught_ant')) and (hunt or resume or not a.get('caught_ant')):
                        print('Watched',count,'visible samples.',sorted(seen),'meal',bool(a.get('caught_ant')),flush=True);return
                else:target=(-176.67,2396.31,218.5)
                dx=target[0]-p['x'];dy=target[1]-p['y']
                yaw=math.degrees(math.atan2(dy,dx))
                pitch=math.degrees(math.atan2(target[2]-p['z']-s['eye_height'],max(10.,math.hypot(dx,dy)-30.)))
                if abs(math.remainder(s['yaw']-yaw,360))>1.8 or abs(s['pitch']-pitch)>1.8:
                    await look(yaw,pitch)
                await asyncio.sleep(.11)
            raise AssertionError(('watch timed out',hunt,count,seen,base,s['yaw'],s['pitch']))
        async def aside(kind,reply):
            await act('use');v=await until(lambda s:s['dispatch'] and s['signal_ready'])
            assert v['dispatch']==kind and v['ui']['menu'] and not animal(v) and v['page']==1
            if reply:
                assert len(v['replies'])==2
                await act('signal',reply);v=await until(lambda s:s['signal_ready'] and not s['replies'])
            assert v['dispatch']==kind and not v['replies']
            assert v['companion']=='noemie_remote' and v['companion_cue']==v['message']
            await act('signal','second','already_sent')
            await act('read');await asyncio.sleep(.85);s=await see();assert not s['ui']['menu'] and 'message' not in s
            assert math.hypot(base['x']-s['self']['x'],base['y']-s['self']['y'])<2.
            assert s['companion']=='noemie_remote' and s['chapter']=='shore'
            print('Set closed:',kind,v['message'],flush=True)
            return v
        if not resume:
            await watch(False);answer=await aside('fold','first');assert 'gap' in answer['message']
            await watch(True)
            assert max(span)-min(span)>4.
        else:await watch(False)
        answer=await aside('pencil','' if resume else 'second')
        assert 'lunch' in answer['message'] and answer['field_note']=='ant'
        await act('read');await until(lambda s:s['signal_ready']);await act('signal','open')
        main=await until(lambda s:s['signal_ready'] and s['dispatch'])
        assert main['dispatch']=='proof' and len(main['replies'])==2 and main['chapter']=='shore'
        await act('read');await asyncio.sleep(.73)
        print('Separate survey remains unanswered, both photographs still to take.',flush=True)


if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),'--resume' in sys.argv))
