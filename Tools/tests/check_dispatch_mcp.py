"""Exercise the player's field set. Use a fresh private slot, then restart it with --resume."""
import asyncio, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player

async def test(code,seat,resume):
    async with player(code,seat) as call:
        info=await call('describe'); assert info['game']=='LEMURIA'
        actions={a['name']:a for a in info['actions']}
        assert 'signal' in actions,'The field book has no two-way channel'
        assert set(actions['signal']['choices'])=={'open','first','second','close'}
        start=await call('observe');lease=start['lease']
        assert start['observations']==0 and not start['ui']['menu'] and not start['goal']
        assert not start['dispatch'] and 'message' not in start
        async def see():
            s=await call('observe');assert s['lease']==lease;return s
        async def act(op,target=None,reason=None):
            r=await call('act',reason is not None,action=op,lease=lease,**({'target':target} if target else {}))
            if reason:assert r['code']==reason,(r['code'],reason)
            else:assert r['kind']=='applied',op
        async def wait(predicate):
            end=time.monotonic()+5
            while time.monotonic()<end:
                s=await see()
                if predicate(s):return s
                await asyncio.sleep(.075)
            raise AssertionError('no matching field set transition')
        await act('signal','open','book_closed')
        await act('read');await wait(lambda s:s.get('signal_ready'))
        await act('signal','first','set_closed')
        await act('signal','open');q=await wait(lambda s:s['dispatch'] and s.get('signal_ready'))
        assert q['companion']=='noemie_remote' and q['page']==1
        if not resume:
            assert len(q['replies'])==2 and q['dispatch']=='proof'
            assert 'flare' in q['replies'][0].lower()
            await act('read');q=await wait(lambda s:not s['dispatch'] and not s['ui']['menu'])
            await act('read');await wait(lambda s:s.get('signal_ready'))
            await act('signal','open');await wait(lambda s:s['dispatch'] and s.get('signal_ready'))
            await act('signal','first')
            sending=await see()
            if not sending['signal_ready']:
                assert not sending['dispatch'] and 'message' not in sending and 'replies' not in sending
            q=await wait(lambda s:s.get('signal_ready') and not s['replies'])
        assert q['dispatch']=='proof' and not q['replies'] and 'print' in q['message']
        await act('signal','second','already_sent')
        assert (await see())['message']==q['message']
        await act('signal','close');await wait(lambda s:not s['dispatch'] and s.get('signal_ready'))
        await act('use');await wait(lambda s:s['page']==2)
        await act('read');q=await wait(lambda s:not s['ui']['menu'])
        assert q['observations']==0 and not q['station'] and not q['dispatch'] and 'message' not in q
        print('Reopened' if resume else 'Answered','Noémie on the book, respected withdrawal, replay guard and normal page turn.')

if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),'--resume' in sys.argv))
