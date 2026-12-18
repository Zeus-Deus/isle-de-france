"""Black-box exercise of the real player (no lab roles)."""
from pathlib import Path
import sys,asyncio,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relay'))
from control import player
async def test(code,out):
    async with player(code,out) as call:
        d=await call('describe');print(d['engine'],d['game'],d['adapter_release']);assert d['game']=='LEMURIA' and 'checkpoint' not in d['capabilities']
        start=await call('observe');lease=start['lease'];assert (await call('act',True,lease=lease,action='teleport'))['code']=='unknown_action'
        def dist(p,q):return math.dist([p['self'][k] for k in 'xyz'],[q['self'][k] for k in 'xyz'])
        receipt=await call('act',lease=lease,action='walk',target='forward');assert receipt['kind']=='started'
        await asyncio.sleep(.8);mid=await call('observe');assert mid['tick']>start['tick'] and dist(mid,start)>18,(mid['self'],start['self'])
        await call('cancel',lease=lease);await asyncio.sleep(.5);end=await call('observe');await asyncio.sleep(.35);final=await call('observe');assert dist(end,final)<3
        await call('act',lease=lease,action='look',target='feet');await asyncio.sleep(1.7);down=await call('observe');assert down['pitch']<-75
        await call('act',lease=lease,action='crouch');await asyncio.sleep(.75);low=await call('observe');assert low['eye_height']<115
        await call('act',lease=lease,action='return');await asyncio.sleep(.7);back=await call('observe');assert dist(start,back)<1.
        print('MCP movement cm',round(dist(mid,start),3),'settled delta',dist(end,final),'look',down['pitch'],'height',low['eye_height'],'ticks',back['tick']-start['tick'])
if __name__=='__main__':asyncio.run(test(Path(sys.argv[1]),Path(sys.argv[2])))
