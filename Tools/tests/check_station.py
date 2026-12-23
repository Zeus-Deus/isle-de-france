"""Local web-seat transport and denial checks against a running PlayRelay broker."""
import sys,json,urllib.request,urllib.error,base64,struct,statistics,time
u='http://127.0.0.1:'+str(int(sys.argv[1]))
def invoke(path,obj,status=200,*,auth='',origin=u,site='same-origin'):
    headers={'Origin':origin,'Content-type':'application/json','Sec-Fetch-Site':site,'X-Lemuria':'visit'}
    if auth:headers['Authorization']='Bearer '+auth
    req=urllib.request.Request(u+'/'+path,data=json.dumps(obj).encode(),headers=headers)
    try:r=urllib.request.urlopen(req,timeout=6)
    except urllib.error.HTTPError as e:r=e
    with r:
        assert r.status==status,(path,r.status,status)
        if 'jpeg' in r.headers.get('Content-Type',''):return r.headers['X-Frame-Number'],r.read()
        if 'octet-stream' in r.headers.get('Content-Type',''):
            assert r.headers['X-Audio-Rate']=='48000'
            return int(r.headers['X-Audio-Number']),r.read()
        return json.load(r)
invoke('visit',{},403,site='cross-site');invoke('visit',{},403,origin='http://example.org');invoke('frame',{},403)
a=invoke('visit',{})['invite'];session=invoke('open',{},auth=a)['session'];invoke('open',{},403,auth=a)
def call(path,obj,status=200):return invoke(path,obj,status,auth=session)
features=call('features',{});epoch=features['epoch']
assert set(features['capabilities'])=={'first_person','frame','takeover','audio'}
call('takeover',dict(seq=1),409);call('takeover',dict(seq=1,epoch=epoch+1),409)
call('audio',dict(epoch=epoch+1,after=0),409);call('frame',dict(epoch=epoch+1,after=0),409)
# Nobody steers by a picture they were never shown.
call('takeover',dict(seq=1,epoch=epoch),412);call('takeover',dict(seq=1,epoch=epoch,presented=10**9),412)
def picture(after=-1):
    for _ in range(80):
        try:return int(call('frame',dict(epoch=epoch,after=after))[0])
        except (AssertionError,ValueError):time.sleep(.03)
    raise SystemExit('no live picture')
seen=picture()
g=call('takeover',dict(seq=1,epoch=epoch,presented=seen))['grant'];invoke('visit',{},409)
req=dict(seq=2,grant=g,keys=[],dx=0,dy=0,aux=0,presented=seen)
call('input',req|dict(audio=0),400)
call('input',req|dict(keys=['bad']),400);call('input',req|dict(seq=1),409);call('input',req|dict(aux=65536),400)
call('input',req|dict(grant='expired'),409)
assert call('input',req)=={}
call('input',req,409)
levels=[];number=0
for i in range(7):
    time.sleep(.045);assert call('input',dict(req,seq=3+i))=={}
    n,b=call('audio',dict(epoch=epoch,after=number));assert n>number and 0<len(b)<=24000 and len(b)%4==0
    number=n
    levels.append(statistics.pstdev(x[0] for x in struct.iter_unpack('<h',b)))
assert min(levels)>10
call('release',dict(seq=10,grant=g));call('input',dict(req,seq=11),409)
call('leave',{})
print('Local Origin, CSRF, replay, role, keys, expiry-generation controls OK. PCM deviation',round(min(levels)),round(max(levels)))
