"""Two independent tabs: opening the station must not invalidate an idle visitor.
Only issue a visit to a second tab when the first one has left or gone stale.
Run with an isolated station instance and no player; no takeover required.
"""
import urllib.request,urllib.error,json,sys,time
u='http://127.0.0.1:'+str(int(sys.argv[1]))
def invoke(path,data={},token=None,expect=200):
 h={'Origin':u,'Content-Type':'application/json','Sec-Fetch-Site':'same-origin','X-Lemuria':'visit'}
 if token:h['Authorization']='Bearer '+token
 req=urllib.request.Request(u+'/'+path,json.dumps(data).encode(),headers=h)
 try:r=urllib.request.urlopen(req,timeout=6)
 except urllib.error.HTTPError as error:r=error
 with r:
  assert r.status==expect,(path,r.status,expect)
  if expect==200:return json.load(r)
a=invoke('visit')['invite']
invoke('visit',expect=409)
s=invoke('open',token=a)['session']
invoke('visit',expect=409);invoke('open',token=a,expect=403)
invoke('leave',token='expired',expect=403);invoke('leave',{'seq':8},token=s,expect=400)
invoke('visit',expect=409);invoke('leave',token=s)
b=invoke('visit')['invite'];t=invoke('open',token=b)['session'];assert s!=t
invoke('leave',token=s,expect=403);invoke('visit',expect=409)
time.sleep(5.1)
c=invoke('visit')['invite'];z=invoke('open',token=c)['session'];assert z!=t
invoke('leave',token=t,expect=403);invoke('leave',token=z)
print('Station tab handback, replay denial, active reservation and abandoned-tab recovery OK')
