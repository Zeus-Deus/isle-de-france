"""PlayRelay field seat. One human, on this machine, no remote web accounts.
PlayRelay's Host/Origin checks, viewer token, POST framing, lease, watchdog
and JPEG transport remain authoritative. The browser never has a broker role.
"""
from pathlib import Path
import argparse, base64, os, sys, time, secrets, signal, threading

WEB=Path(__file__).with_name('web')
STATIC={'/':('coast.html','text/html; charset=utf-8'),'/field.css':('field.css','text/css'),
        '/field.js':('field.js','text/javascript'),'/sound.js':('sound.js','text/javascript'),
        '/badge.svg':('badge.svg','image/svg+xml')}

def waiting(admission):
    return admission is not None and not (admission/'open').is_file()

def serve(code,ticket,port,admission=None):
    sys.path.insert(0,str(code.resolve()))
    from playrelay.client import Client, RelayError
    from playrelay.viewer import _Server, _Handler
    from protocol.operations import MAX_CURSOR


    class Shore(_Server):
        def __init__(self):
            super().__init__(Client(ticket),port,discover=True)
            if self.client.role!='human':raise ValueError('Use a human ticket only')
            self.RequestHandlerClass=Handler
            # The stock viewer opens from a one-off URL. This local station
            # instead mints its first invitation on an authenticated origin.
            self.invite='';self.expires=0.;self.view_until=0.
        def describe(self):
            if waiting(admission):
                # The last game is gone. Keep this browser session but
                # invalidate any drive generation before announcing a new one.
                with self.lock:
                    if self.features is not None or self.grant:
                        self.lease=self.grant=None
                        self.reset()
                return 503,None
            return super().describe()
        def control(self,path,data):
            if path in ('/warm','/input','/takeover') and waiting(admission):return 503,None
            if path=='/warm':
                if data:return 400,None
                try:
                    state=self.client.call('observe')
                    return 200,{'pending':state['pending'],'rendering':state['rendering'],'tick':state['tick']}
                except Exception:return 503,None
            # Stock transport owns input validation, first-person deltas,
            # audio cursors and the attachment guard on every takeover.
            return super().control(path,data)

    class Handler(_Handler):
        def frame(self,data):
            # PlayRelay 0.5.0's default viewer also drops the *control*
            # grant on a single missing JPEG. Its media transport can
            # restart without detaching the game. Keep these reads neutral:
            # neither refresh the input deadline nor replay an old frame.
            if waiting(admission):return self.reply(503)
            s=self.server;epoch=s.epoch;after=data.get('after',-1)
            if (data.keys()-{'after','epoch'} or type(after) is not int or
                not -1<=after<=MAX_CURSOR or type(data.get('epoch',epoch)) is not int):
                return self.reply(400)
            if data.get('epoch',epoch)!=epoch:return self.reply(409)
            try:
                packet=s.client.call('frame');number=packet['number']
                if type(number) is not int or not 0<=number<=MAX_CURSOR:raise ValueError
                if number>after:
                    image=base64.b64decode(packet['jpeg'],validate=True)
                    if not image.startswith(b'\xff\xd8') or not image.endswith(b'\xff\xd9'):raise ValueError
            except Exception as error:
                if epoch!=s.epoch:return self.reply(409)
                if isinstance(error,RelayError) and error.code in ('not_ready','busy'):
                    return self.reply(202)
                with s.lock:
                    if epoch!=s.epoch:return self.reply(409)
                    status=501 if getattr(error,'code',None)=='unsupported' else s.failure(error)
                    if s.grant:s.reset()
                return self.reply(status)
            if epoch!=s.epoch:return self.reply(409)
            if number<after:
                with s.lock:
                    if epoch==s.epoch:s.reset()
                return self.reply(409)
            if number==after:return self.reply(204)
            return self.reply(200,image,number=number)

        def matches(self,secret):
            if not super().matches(secret):return False
            s=self.server
            # _Handler already holds the lock for /open. Never extend the
            # human grant here: only actual inputs may refresh that lease.
            if self.path!='/open':
                with s.lock:
                    if secret!=s.session:return False
                    s.view_until=time.monotonic()+4.5
            return True
        def send_header(self,keyword,value):
            if keyword=='Content-Security-Policy':value=value.replace('img-src blob:',"img-src 'self' blob:")
            return super().send_header(keyword,value)
        # Listen only on loopback. A same-origin top-level page can request a
        # fresh invitation while the seat is free. Another idle tab must
        # not invalidate a viewer between its warm check and Enter.
        # No tokens in the URL, cookies, HTML, page logs or local storage.
        def do_GET(self):
            if self.headers.get_all('Host')!=[self.server.host] or self.headers.get_all('Origin') not in (None,[self.server.origin]):return self.reply(403)
            if self.path not in STATIC:return self.reply(404)
            name,mime=STATIC[self.path]
            self.reply(200,(WEB/name).read_bytes(),mime=mime)
        def do_POST(self):
            s=self.server
            if self.path not in ('/visit','/leave'):return super().do_POST()
            guards={'Host':s.host,'Origin':s.origin,'Content-Type':'application/json','Sec-Fetch-Site':'same-origin','X-Lemuria':'visit'}
            if any(self.headers.get_all(k)!=[v] for k,v in guards.items()):return self.reply(403)
            try:
                if self.read_object():return self.reply(400)
            except (ValueError,RecursionError):return self.reply(400)
            with s.lock:
                s.expire()
                if self.path=='/leave':
                    if not super().matches(s.session):return self.reply(403)
                    if s.grant:return self.reply(409)
                    s.session=None;s.view_until=0.
                    return self.reply(200)
                if s.grant or s.stopped.is_set():return self.reply(409)
                now=time.monotonic()
                if (s.invite and now<s.expires) or (s.session and now<s.view_until):return self.reply(409)
                s.session=None;s.seq=0
                s.invite=secrets.token_urlsafe(32);s.expires=s.view_until=now+4.5
                return self.reply(200,{'invite':s.invite})

    with Shore() as server:
        def close(signum,frame):
            threading.Thread(target=server.shutdown,daemon=True).start()
        for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,close)
        server.run(lambda _url:print('PlayRelay ·',server.origin,flush=True))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('code',type=Path);p.add_argument('ticket',type=Path);p.add_argument('--port',type=int,required=True)
    a=p.parse_args();serve(a.code,a.ticket,a.port,Path('/admission') if os.getenv('SUPERVISED')=='1' else None)
