"""Exercise the local station with a real, reserved PlayRelay game. No user tab.

Inject *only* missed video reads, not a second game, made-up observations,
leases or audio. A missing JPEG is not a change of attachment. Reading
frames must not keep a controller alive after its inputs stop.
"""
from pathlib import Path
import sys,threading,time,json,urllib.request,urllib.error
code,seat=map(Path,sys.argv[1:]);sys.path[:0]=[str(code),str(Path(__file__).resolve().parents[1]/'relay')]
from playrelay.client import Client,RelayError
from playrelay.viewer import _Server
from station import serve

ticket=Path((seat/'location').read_text().strip()).with_name('human.json')
monitor=Client(ticket.with_name('spectator.json'));assert monitor.role=='spectator'
q=monitor.call('observe');assert q['driver']=='agent' and not q['goal'] and not q['pending']
real=Client.call;original=_Server.run;miss='';injected=0;good=0

def delay(self,op,**args):
    global injected,good
    if self.role=='human' and op=='frame' and miss:
        injected+=1
        raise RelayError(miss)
    value=real(self,op,**args)
    if op=='frame':good+=1
    return value

opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def run(server,ready):
    global miss
    session='';url=server.origin
    def post(path,status,**data):
        h={'Origin':url,'Sec-Fetch-Site':'same-origin','Content-Type':'application/json','Authorization':'Bearer '+session,'X-Lemuria':'visit'}
        req=urllib.request.Request(url+'/'+path,headers=h,data=json.dumps(data).encode())
        try:r=opener.open(req,timeout=8)
        except urllib.error.HTTPError as e:r=e
        with r:
            assert r.status==status,(path,r.status,status)
            if status!=200:return
            if path in ('audio','frame'):return r.read()
            return json.load(r)
    t=threading.Thread(target=original,args=(server,lambda _:None));t.start()
    try:
        session=post('visit',200)['invite'];session=post('open',200)['session']
        epoch=post('features',200)['epoch'];grant=post('takeover',200,seq=1,epoch=epoch)['grant']
        assert monitor.call('observe')['driver']=='human'
        control=dict(keys=[],grant=grant,aux=0,dx=0,dy=0)
        post('input',200,seq=2,**control);deadline=server.deadline
        post('frame',400,epoch=epoch,after=True);post('frame',409,epoch=epoch+1,after=0)
        for miss in ('not_ready','busy'):
            post('frame',202,epoch=epoch,after=0)
            assert server.epoch==epoch and server.deadline==deadline and server.grant==grant, 'transient frame dropped or extended seat'
        miss='';post('input',200,seq=3,**control)
        pcm=post('audio',200,epoch=epoch,after=0);assert 0<len(pcm)<=24000 and len(pcm)%4==0 and any(pcm)
        assert post('features',200)['epoch']==epoch
        until=time.monotonic()+2.8
        while time.monotonic()<until:
            try:r=post('frame',200,epoch=epoch,after=0)
            except AssertionError as e:
                if e.args[0]!=('frame',202,200):raise
                time.sleep(.025);continue
            assert r[:2]==b'\xff\xd8' and r[-2:]==b'\xff\xd9';break
        assert good and injected==2
        post('input',200,seq=4,**control);miss='not_ready';deadline=server.deadline
        while server.grant and time.monotonic()<deadline+.65:
            post('frame',202,epoch=epoch,after=0);assert server.deadline==deadline
            time.sleep(.11)
        miss='';assert not server.grant and monitor.call('observe')['driver']=='agent'
        post('input',409,seq=5,**control)
        print('Transient not_ready/busy retained driving and stereo; media could not refresh the input watchdog. Recovered JPEG; old grant denied.')
    finally:
        server.shutdown();t.join(8);assert not t.is_alive()

try:
    Client.call=delay;_Server.run=run
    serve(code,ticket,0)
finally:
    _Server.run=original;Client.call=real
    assert monitor.call('observe')['driver']=='agent'
