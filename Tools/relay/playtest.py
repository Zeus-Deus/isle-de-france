"""Start one local LEMURIA playtest. Stop with Ctrl-C or a 'stop' file in the run directory.

The installed PlayRelay owns the Compose broker. Its adapter, human and
spectator roles remain separate. Only the HTML page is exposed on loopback.
"""
from pathlib import Path
import argparse, base64, fcntl, io, json, os, re, secrets, signal, socket, subprocess, sys, time
import urllib.request

TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parents[1]

def valid_slot(name):
    return re.fullmatch('[a-zA-Z0-9-]{1,24}',name) is not None

def checked_port(value):
    port=int(value)
    if not 1024<=port<=65535:raise ValueError('Use a non-privileged TCP port')
    return port

def probe_port(port):
    # Match the station's ThreadingHTTPServer: a closed connection in
    # TIME_WAIT must not prevent a restart. Never share a live listener.
    with socket.socket() as test:
        test.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        test.bind(('127.0.0.1',port))
        test.listen(1)

def admitted(log):
    return ('LEMURIA stream prewarm complete 1' in log and 'LEMURIA live admission' in log
            and 'pending=0 clean=24 nonblocking=0' in log
            and 'Ray Tracing PSO is not ready' not in log.split('LEMURIA live admission')[-1]
            and not re.search('LEMURIA late work|Failed to compile Material|Default Material will be used|'
                              'Ensure condition failed|Fatal error:|VK_ERROR_DEVICE_LOST|GPU timeout|'
                              'Failed to allocate Device Memory|Out of video memory|Out of memory on Vulkan|'
                              'LogMaterial: Error:|LogShaderCompilers: Error:|LogCore: Error:|GPU Crashed',log,re.I))

def can_reopen(log,code,stopping,replacements):
    # Never retry a crash or restore an input/plan. The broker and the
    # browser can outlive one game; only the earned field book persists.
    return not stopping and replacements==0 and code==0 and 'LogExit: Exiting.' in log and admitted(log)

def store_space(path):
    if not path.is_absolute() or path!=path.resolve() or path.is_relative_to(ROOT):
        raise ValueError('Use an absolute, private cache outside the project')
    path.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.stat().st_uid!=os.getuid() or path.stat().st_mode & 0o077:
        raise ValueError('The store must be private to this user')
    lock=(path/'active.lock').open('ab')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for key in ('Saved','Intermediate','ddc','uploads','home','home/config','home/run','home/tmp'):
        target=path/key
        if target.resolve()!=target:raise ValueError('Do not link a private store elsewhere')
        target.mkdir(mode=0o700,exist_ok=True)
    return lock

def validate(code,engine):
    from importlib.metadata import version
    version('mcp');version('Pillow')
    for f in (engine/'Engine/Binaries/Linux/UnrealEditor',ROOT/'Binaries/Linux/libUnrealEditor-Morne.so',
              ROOT/'Plugins/PlayRelay/Binaries/Linux/libUnrealEditor-PlayRelay.so',
              ROOT/'Content/LeMorne/WestShore.umap',ROOT/'Content/Field/Swash.pcm'):
        if not f.is_file() or f.stat().st_size<=1024:raise SystemExit('Pull Git LFS and build the development editor first: '+f.name)
    for script in ('prepare.py','../tests/check_field_extension.py'):
        subprocess.run([sys.executable,'-IB',TOOLS/script,code],check=True,cwd=ROOT)
    for service in ('station','game'):
        config=(TOOLS/(service+'.yaml')).read_text()
        image=re.search(r'^    image: (\S+@sha256:[a-f0-9]{64})$',config,re.M)[1]
        if subprocess.run(['docker','image','inspect',image],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            raise SystemExit('Missing pinned local '+service+' image: '+image)
    subprocess.run(['docker','compose','version'],check=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('installation',type=Path,help='installed PlayRelay directory')
    ap.add_argument('--store',type=Path,help='private save, shader cache and logs directory, mode 0700')
    ap.add_argument('--engine',type=Path,default=os.getenv('UE_ROOT'),help='UE 5.9 root (or set UE_ROOT)')
    ap.add_argument('--port',type=checked_port,default=8080)
    ap.add_argument('--slot',default='walk',help='persistent field book, up to 24 letters, numbers or hyphens')
    ap.add_argument('--scale',type=int,default=66,help='live internal resolution ceiling, 48–100 percent')
    ap.add_argument('--check',action='store_true',help='check pre-built inputs only; no session or game')
    args=ap.parse_args()
    if not args.engine or not valid_slot(args.slot) or not 48<=args.scale<=100:
        ap.error('Check the UE_ROOT, slot and requested scale')
    if not args.check and args.store is None:ap.error('Specify --store')
    if not __debug__:ap.error('Do not use python -O')
    os.umask(0o077)
    code=args.installation.resolve(strict=True);engine=args.engine.resolve(strict=True)
    validate(code,engine)
    if args.check:return
    from PIL import Image,ImageStat
    sys.path.insert(0,str(code))
    from playrelay.client import Client,RelayError
    probe_port(args.port)
    store=args.store
    with store_space(store):
        name='lemuria-'+secrets.token_hex(6)
        run=store/name;run.mkdir(mode=0o700)
        seat=run/'seat';stop=run/'stop';gate=run/'admission';gate.mkdir(mode=0o700)
        ready=gate/'open'
        env={k:v for k,v in os.environ.items() if k in ('USER','PATH','LANG','LC_ALL')}
        env.update(HOME=str(run),TMPDIR=str(run),RELAY_UID=str(os.getuid()),RELAY_GID=str(os.getgid()),
                   PROJECT=str(ROOT),UE_ROOT=str(engine),STORE=str(store),RELAY_CODE=str(code),
                   PORT=str(args.port),SLOT=args.slot,SCALE=str(args.scale),ADMISSION_DIR=str(gate),SUPERVISED='1')
        print('Private run:',run,flush=True)
        subprocess.run(['bash',ROOT/'Tools/linux/build-uploads.sh',store/'uploads'],env=env,cwd=ROOT,check=True)
        def compose(service,*cmd):
            return ['docker','compose','--env-file','/dev/null','-p',name+'-'+service,'-f',TOOLS/(service+'.yaml'),*cmd]
        def start(label,cmd):
            with (run/(label+'.log')).open('xb') as log:
                return subprocess.Popen(cmd,env=env,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        def stopped(*_):stop.touch()
        signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped)
        def ensure(proc,label):
            if proc.poll() is not None:raise RuntimeError(label+' stopped; inspect its private log')
        def wait_until(callback,budget,label):
            until=time.monotonic()+budget
            while time.monotonic()<until:
                if stop.exists():raise InterruptedError('Cancelled')
                ensure(broker,'Broker')
                if game:ensure(game,'Game')
                if callback():return
                time.sleep(.1)
            raise TimeoutError('Timed out waiting for '+label)
        web=False;game=None;replacements=0
        broker=start('broker',[sys.executable,'-IB','-u',TOOLS/'control.py',code,seat,'start'])
        try:
            location=seat/'location'
            wait_until(lambda:location.exists() and location.stat().st_size,65,'Compose broker')
            adapter=Path(location.read_text());human=adapter.with_name('human.json')
            spectator=Client(adapter.with_name('spectator.json'))
            if spectator.role!='spectator' or not human.is_file():raise RuntimeError('Missing role')
            env.update(ADAPTER=str(adapter),HUMAN=str(human))
            command=compose('game','run','--rm','--no-deps','--pull','never','-T','--name',name,'game')
            game=start('game',command)
            frames=[]
            def warm():
                try:
                    frame=spectator.call('frame');obs=spectator.call('observe')
                except RelayError as exc:
                    if exc.code not in ('no_game','not_ready','unsupported','unavailable','busy'):raise
                    frames.clear();return False
                if 'lease' in obs or obs['driver']!='agent':raise RuntimeError('Unexpected authority')
                if obs['pending'] or not obs['rendering']:
                    frames.clear();return False
                if frames and frame['number']==frames[-1][0]:return False
                if frames and frame['number']<frames[-1][0]:raise RuntimeError('Regressing viewport')
                img=Image.open(io.BytesIO(base64.b64decode(frame['jpeg'],validate=True)));img.load()
                if img.size!=(1440,810) or ImageStat.Stat(img.convert('L')).stddev[0]<=9.:
                    frames.clear();return False
                frames.append((frame['number'],obs['tick']))
                return len(frames)>=12 and frames[-1][1]>frames[0][1]
            def log_text():return (run/('replacement.log' if replacements else 'game.log')).read_text(errors='replace')
            def admit():
                frames.clear()
                wait_until(warm,900,'Unreal viewport')
                subprocess.run([sys.executable,'-IB',TOOLS/'../tests/check_field_extension.py',code,seat],cwd=ROOT,env=env,check=True,timeout=30)
                if not admitted(log_text()):raise RuntimeError('Rendering error; inspect the private game log')
                ensure(game,'Game')
                if stop.exists():raise InterruptedError('Cancelled')
                ready.touch(exist_ok=False)
            admit()
            web=True
            subprocess.run(compose('station','up','-d','--no-build','--pull','never'),env=env,cwd=ROOT,check=True,timeout=45)
            url='http://127.0.0.1:'+str(args.port)+'/'
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def page():
                try:
                    with opener.open(url,timeout=2) as res:return res.status==200 and res.read()==(TOOLS/'web/coast.html').read_bytes()
                except OSError:return False
            wait_until(page,15,'field station')
            def announce():
                current=run/'ready.json'
                draft=current.with_suffix('.tmp')
                draft.write_text(json.dumps({'port':args.port,'frames':frames,'slot':args.slot,'replacements':replacements}))
                draft.replace(current)
                print('Play LEMURIA:',url,flush=True)
            announce()
            while not stop.exists():
                ensure(broker,'Broker')
                if game.poll() is None:
                    time.sleep(.5);continue
                ready.unlink(missing_ok=True)
                if not can_reopen(log_text(),game.returncode,stop.exists(),replacements):
                    raise RuntimeError('Unreal stopped; inspect its private log')
                (run/'ready.json').rename(run/'first.json')
                try:spectator.call('observe')
                except RelayError as exc:
                    if exc.code!='no_game':raise
                else:raise RuntimeError('Another game attached')
                if stop.exists():break
                print('Game detached. Reopening at the grove with the saved field book; choose Resume when ready.',flush=True)
                replacements+=1
                game=start('replacement',command)
                admit();announce()
        finally:
            ready.unlink(missing_ok=True)
            try:
                if web:subprocess.run(compose('station','down','--timeout','5'),env=env,cwd=ROOT,check=True,timeout=30)
            finally:
                if seat.is_dir():(seat/'stop').touch()
                try:
                    broker.wait(timeout=35)
                except subprocess.TimeoutExpired:
                    broker.terminate();broker.wait(timeout=12)
                if game:
                    try:game.wait(timeout=60)
                    except subprocess.TimeoutExpired:
                        # Only address this run's unique game, never other UE instances.
                        group=subprocess.check_output(['docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',name],env=env,text=True).strip()
                        if group!=name+'-game':raise RuntimeError('Game ownership changed')
                        subprocess.run(['docker','stop','-t','10',name],env=env,check=True,timeout=25)
                        game.wait(timeout=15)
                (run/'closed.json').write_text(json.dumps({'broker':broker.returncode,'game':game.returncode if game else None,'replacements':replacements}))
        if broker.returncode or game.returncode:raise RuntimeError('Unclean shutdown')
        if not admitted(log_text()) or 'LogExit: Exiting.' not in log_text():raise RuntimeError('Unclean renderer log')
        print('Closed this playtest.',flush=True)

if __name__=='__main__':main()
