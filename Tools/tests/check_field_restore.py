"""One observation earns the fold-out, including after process restart."""
from pathlib import Path
import sys,asyncio
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player
async def test(code,out,n):
    async with player(code,out) as call:
        state=await call('observe');lease=state.get('lease')
        assert lease and state['observations']==n and not state['station'] and not state['ui']['menu'] and not state['goal']
        for i in range(2):
            await call('act',action='read',lease=lease);await asyncio.sleep(.96)
            q=await call('observe');assert q['observations']==n and q['ui']['menu']==(i==0)
            # Two pages are available before the first exposure. The first
            # accepted plate restores the third page; the second restores four.
            if i==0:assert q['page']==(n+2 if n else 1)
        print('Restore count',n,'pages and dismissal passed. UI closed, no head start.')
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3])))
