"""Meet Oren before or after seeing the repair. Start at the return bars with
an earned entry and run --resume from that same book after a cold launch.
No story setter, scripted clock, alternate camera or teleport.
"""
from pathlib import Path
import argparse,asyncio,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_freight_mcp import Freight,player


class Washhouse(Freight):
    async def see(self):
        q=await super().see()
        if q.get('freight_level')!='laundry':
            assert not any(k.startswith(('linen_','ward_','oren_')) for k in q)
        else:
            assert q['ward_hits']>=0 and 0.<=q['ward_reach']<=1.
            assert not q['ward_answer'] or (q['ward_seen'] and q['ward_spoken'])
            assert not (q.get('oren_listening') and (q.get('oren_looks') or q['ward_ready']))
            if q.get('ward_words'):assert q['ward_feed']==1. and q['ward_from']
            if q.get('linen_mark'):assert q['linen_travel']>.758 and not q.get('ward_words')
        return q

    async def desk(self,word):
        await self.walk(105.45,1.38)
        q=await self.look(180.,-8.)
        assert 'ward_words' not in q and not q['ward_ready']
        await self.act('use',deny='out_of_reach')
        q=await self.look(0.,-37.)
        # Aim at the actual paper from this stance. The view leans forward
        # over the toes when you read the press.
        for _ in range(2):
            x=106.105-q['chain'];y=1.38-q['across']
            yaw=math.degrees(math.atan2(y,x))
            pitch=math.degrees(math.atan2(-2.355-(q['eye_z']*.01+12.5),math.hypot(x,y)))
            q=await self.look(yaw,pitch)
        p=await self.until('held paper',lambda v:word in v.get('ward_words',''))
        print(p['ward_from'],p['ward_words'],p['ward_foot'],flush=True)
        return p

    async def listen(self):
        await self.walk(104.95,2.38)
        await self.look(0.,-4.)
        q=await self.until('keeper in view',lambda s:'oren_listening' in s)
        start=q['tick'];hits=q['ward_hits']
        occupied=await self.until('feel the next arrival',lambda s:s.get('oren_listening') and s['tick']>start+3,72.,.089)
        assert not occupied['oren_looks'] and not occupied['ward_ready']
        free=await self.until('return to his duty',lambda s:s.get('oren_listening') is False,15.,.085)
        assert free['tick']>occupied['tick'] and hits==free['ward_hits']
        print('Watched a load reach Oren without knocking.',flush=True)

    async def ask(self,word,withdraw=False):
        q=await self.until('rope is quiet',lambda s:s['ward_ready'],13.)
        before=q['ward_hits'];old=q['ward_words']
        if withdraw:
            await self.act('use')
            start=await self.until('reach',lambda s:s['ward_busy'] and s['ward_reach']>.02,2.,.012)
            assert start['ward_hits']==before and start['ward_reach']<1.
            await self.look(-62.,-15.)
            back=await self.until('withdraw',lambda s:not s['ward_busy'])
            assert back['ward_hits']==before and back['ward_reach']==0. and 'ward_words' not in back
            await self.desk(old)
            await self.until('new approach',lambda s:s['ward_ready'],13.)
        await self.act('use')
        first=await self.until('hand before reply',lambda s:s['ward_busy'] and s['ward_reach']>0.,2.,.018)
        assert first['ward_hits']==before and first['ward_words']==old
        struck=await self.until('pad on screw',lambda s:s['ward_hits']>before,2.,.019)
        assert struck['ward_hits']==before+1 and 0.<=struck['ward_mm']<=.25 and struck['ward_spoken']
        assert struck['ward_reach']>.98 and not struck['ward_ready'] and not struck.get('ward_words')
        feed=await self.until('moving paper',lambda s:0.<s.get('ward_feed',0.)<1.,2.,.032)
        assert 'ward_words' not in feed
        p=await self.until('ink settled',lambda s:not s['ward_busy'] and word in s.get('ward_words',''))
        assert p['ward_from']=='OREN' and p['ward_reach']==0. and p['ward_hits']==before+1 and not p['ward_ready']
        print('Contact mm',p['ward_mm'],p['ward_words'],flush=True)
        return p

    async def hem(self):
        await self.walk(105.27,-4.84)
        q=await self.look(158.,-12.)
        assert 'linen_travel' not in q and not q['ward_seen']
        await self.act('use',deny='out_of_reach')
        # Look at the top rail during one opening: seeing the frame is not
        # the same thing as examining the darn low down on the hem.
        await self.look(-34.,-3.)
        shut=await self.until('rack seated',lambda s:s.get('linen_travel')==0.,62.,.08)
        moving=await self.until('laundry coming out',lambda s:.02<s.get('linen_travel',0.)<.72,62.,.065)
        open_=await self.until('slide stop',lambda s:s.get('linen_travel',0.)>.759,6.)
        assert shut['tick']<moving['tick']<open_['tick'] and not open_['ward_seen'] and not open_['linen_mark']
        at=await self.look(-34.6,-23.4)
        assert not at['ward_seen'] and at['linen_mark']
        done=await self.until('noticed both rows',lambda s:s['ward_seen'],3.,.045)
        assert done['linen_mark'] and not done['ward_answer'] and done['ward_hits']==q['ward_hits']
        assert done['ward_spoken']==q['ward_spoken']
        away=await self.look(175.,-9.)
        assert away['ward_seen'] and 'linen_mark' not in away
        print('Two rows of thread; no answer yet.',flush=True)

    async def visit_ward(self,route,entry,thread_first,resume):
        await self.open();await self.visit(route)
        await self.aisle(104.75,-5.60,route=='revisit')
        top=await self.see()
        assert top['entry']==entry and top['freight_available'] and not top['register_hits']
        await self.descend()
        p=await self.planted()
        assert not p['ward_hits'] and p['ward_spoken']==p['ward_seen']==p['ward_answer']==resume
        if resume:
            q=await self.desk('Glass Row')
            assert not q['ward_ready'] and q['ward_from']=='OREN' and q['ward_mm']<0.
            await self.until('not a second question',lambda s:s['tick']>q['tick']+90 and not s['ward_ready'])
        else:
            if not thread_first:
                await self.listen();await self.desk('rope')
                q=await self.ask('boot',True)
                assert not q['ward_answer'] and not q['ward_seen']
            await self.hem()
            q=await self.desk('pink thread')
            assert q['ward_from']=='MY NOTE' and q['ward_spoken']!=thread_first
            q=await self.ask('Glass Row',thread_first)
            assert q['ward_answer'] and q['ward_hits']==(1 if thread_first else 2)
        await self.climb()
        above=await self.planted()
        assert above['entry']==entry and not above['register_hits'] and above['steps']>top['steps']
        return above


async def test(options):
    async with player(options.code,options.seat)as call:
        await Washhouse(call).visit_ward(options.route,options.entry,options.thread_first,options.resume)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('seat',type=Path)
    p.add_argument('--route',choices=['high','revisit'],required=True)
    p.add_argument('--entry',choices=['names','sealed'],required=True)
    p.add_argument('--thread-first',action='store_true');p.add_argument('--resume',action='store_true')
    asyncio.run(test(p.parse_args()))
