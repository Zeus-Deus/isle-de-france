"""One owned, private shore only. Interrupt real player MCP with a separate human client."""
from pathlib import Path
import sys,asyncio,time,math
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'relay'),str(Path(sys.argv[1]).resolve())]
from playrelay.client import Client,RelayError
from control import player

async def test(code,seat):
    human=Client(Path((seat/'location').read_text()).with_name('human.json'))
    assert human.role=='human'
    async def drive(op,**args):return await asyncio.to_thread(human.call,op,**args)
    def gap(a,b):return math.dist([a['self'][i] for i in 'xyz'],[b['self'][i] for i in 'xyz'])
    async with player(code,seat) as call:
        async def see():
            v=await call('observe');assert v['pending']==0 and v['rendering'];return v
        first=await see();assert first['driver']=='agent' and not first['goal'] and first['gi'] and not first['swim']
        initial=first['lease'];await call('act',action='return',lease=initial);await asyncio.sleep(.8)
        q=await see();assert q['driver']=='agent' and q['gi'] and not q['ui']['menu']
        steps=[dict(action='walk',target='forward'),dict(action='light')]
        plan=await call('plan',lease=initial,steps=steps,timeout_ms=6500)
        timeout=time.monotonic()+3.
        while time.monotonic()<timeout:
            mid=await see()
            if mid['goal']=='forward' and gap(mid,q)>8.:break
            await asyncio.sleep(.045)
        assert mid['goal']=='forward' and gap(mid,q)>8.
        wait=asyncio.create_task(call('wait',after=mid['seq'],timeout_ms=3400))
        pending=asyncio.create_task(call('progress',id=plan['id'],timeout_ms=3400))
        await asyncio.sleep(.085);assert not pending.done() and not wait.done()
        t=time.monotonic();grant=await drive('takeover')
        try:
            wake,stop=await asyncio.wait_for(asyncio.gather(wait,pending),2.8)
            elapsed=time.monotonic()-t
            assert any(e['kind']=='handoff' for e in wake['events'])
            assert stop['state']=='cancelled' and stop['reason'] in ('takeover','handoff') and stop['completed']==0
            stand=await see();assert stand['driver']=='human' and not stand.get('lease') and not stand['goal']
            await asyncio.sleep(.8);a=await see();await asyncio.sleep(.47);b=await see()
            assert b['tick']>a['tick'] and not b['goal'] and gap(a,b)<1.6 and b['gi']
            button=await drive('input',lease=grant['lease'],keys=['right'],aux=4,dx=153,dy=21)
            expired=await drive('wait',after=button['seq'],timeout_ms=2500)
            assert any(e['kind']=='input_expired' for e in expired['events'])
            await asyncio.sleep(.80);still=await see();await asyncio.sleep(.75);last=await see()
            assert gap(b,still)>9. and abs(b['yaw']-still['yaw'])>10. and gap(still,last)<1.6
            assert last['gi'] and last['driver']=='human' and not last['goal']
            print('Interrupted in motion %.1f cm, event and plan awake after %.3f s; expiry after %.1f cm, residual %.2f cm'%(
                gap(q,mid),elapsed,gap(b,still),gap(still,last)))
        finally:
            await drive('release',lease=grant['lease'])
        try:await drive('input',lease=grant['lease'],keys=['up'])
        except RelayError as exc:assert exc.code=='stale_lease'
        else:raise AssertionError('old human accepted')
        assert (await call('act',True,action='light',lease=initial))['code']=='stale_lease'
        next_turn=await see();fresh=next_turn['lease'];assert fresh!=initial and next_turn['gi'] and not next_turn['goal']
        await call('act',action='return',lease=fresh);await asyncio.sleep(.8)
        assert gap(q,await see())<.2
        trial=await call('plan',lease=fresh,steps=steps,timeout_ms=6600)
        until=time.monotonic()+3.
        while time.monotonic()<until:
            moving=await see()
            if moving['goal']=='forward' and gap(q,moving)>5.:break
        assert moving['goal']=='forward';await call('cancel',lease=fresh)
        result=await call('progress',id=trial['id'],timeout_ms=1000)
        assert result['state']=='cancelled' and not result['completed']
        await asyncio.sleep(.9);end=await see();assert end['gi'] and not end['goal']
        await call('act',action='return',lease=fresh);await asyncio.sleep(.8);end=await see()
        assert gap(q,end)<.2 and end['observations']==first['observations'] and not end['goal'] and end['driver']=='agent'
        print('Both expired owners refused, GI unchanged, explicit cancellation and fresh handback verified.')

if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
