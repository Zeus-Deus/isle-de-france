"""Read the return letter on the actual field set, not in the save file.

Use a private slot after meeting someone and starting a fresh game. Read once
without answering, then send a reply. Restart again with --resume to verify it.
"""
import argparse
import asyncio
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player


async def test(code,seat,card,answer,resume):
    endings={'knock':('darkroom','boot print'),'seal':('No names','group portrait'),
             'names':('on the china','Three rungs')}
    async with player(code,seat) as call:
        contract=await call('describe')
        assert contract['game']=='LEMURIA' and 'checkpoint' not in contract['capabilities']
        choices,=[a['choices'] for a in contract['actions'] if a['name']=='signal']
        assert set(choices)=={'open','close','first','second'}
        start=await call('observe');lease=start['lease']
        await call('discover')
        assert start['observations']==2 and start['chapter']=='lemuria'
        assert not start['ui']['menu'] and not start['goal'] and not start['station']
        assert not start['dispatch'] and 'message' not in start and not start.get('intake')
        assert not start.get('equipped') and not start.get('swim')

        async def watch(predicate):
            end=time.monotonic()+7.
            while time.monotonic()<end:
                q=await call('observe')
                assert q['driver']=='agent' and q['lease']==lease and not q['pending']
                assert q['steps']==start['steps'] and q['observations']==2 and q['chapter']=='lemuria'
                if predicate(q):return q
                await asyncio.sleep(.072)
            raise AssertionError(('reader stalled',card,q['tick'],q['dispatch']))

        async def act(target=None,deny=''):
            op='signal' if target else 'read'
            r=await call('act',bool(deny),action=op,lease=lease,**({'target':target} if target else {}))
            if deny:assert r['code']==deny
            else:assert r['kind']=='applied'

        async def read():
            await act();await watch(lambda q:q['signal_ready'] and q['ui']['menu'])
            await act('open');q=await watch(lambda q:q['signal_ready'] and q['dispatch'])
            assert q['dispatch']==card and q['companion']=='noemie_remote' and q['page']==4
            return q

        async def fold():
            await act();q=await watch(lambda s:not s['dispatch'] and not s['ui']['menu'])
            assert 'message' not in q and 'replies' not in q

        await act('open','book_closed')
        letter=await read()
        if not resume:
            assert len(letter['replies'])==2
            await fold()
            again=await read()
            assert letter['message']==again['message'] and letter['replies']==again['replies']
            await act(answer);letter=await watch(lambda q:q['signal_ready'] and q['dispatch'] and not q['replies'])
        assert letter['dispatch']==card and not letter['replies']
        assert endings[card][answer=='second'] in letter['message']
        await act('first' if answer=='second' else 'second','already_sent')
        q=await watch(lambda s:s['signal_ready'])
        assert q['message']==letter['message'] and q['dispatch']==card
        await fold()
        print('Reopened' if resume else 'Answered',card,answer,letter['message'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('seat',type=Path)
    p.add_argument('card',choices=['knock','seal','names']);p.add_argument('answer',choices=['first','second'])
    p.add_argument('--resume',action='store_true')
    asyncio.run(test(**vars(p.parse_args())))
