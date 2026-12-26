"""Exercise the installed PlayRelay player MCP over stdio. Do not log leases or ticket contents."""
import asyncio, json, os, sys, subprocess
from pathlib import Path
from contextlib import asynccontextmanager
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

@asynccontextmanager
async def endpoint(code,*args):
    env={k:os.environ[k] for k in ('HOME','TMPDIR','PATH','LANG') if k in os.environ}
    server=StdioServerParameters(command=sys.executable,args=['-IB',str(code),*map(str,args)],env=env)
    async with stdio_client(server) as (read,write), ClientSession(read,write) as session:
        hello=await session.initialize()
        assert hello.serverInfo.name=='PlayRelay'
        tools={t.name:t for t in (await session.list_tools()).tools}
        assert {'relay_act','relay_plan','relay_discover','relay_pursue','relay_explore','relay_progress'}<=tools.keys()
        assert not {'relay_input','relay_takeover','relay_tune','relay_inspect','relay_audio'} & tools.keys()
        async def call(op,expect_error=False,**fields):
            name='relay_'+op
            result=await session.call_tool(name,arguments=fields)
            data=result.structuredContent
            if data is not None and json.loads(result.content[0].text)!=data:raise RuntimeError('Conflicting MCP results')
            data=data if data is not None else json.loads(result.content[0].text)
            if bool(result.isError)!=expect_error:raise RuntimeError(f'{op}: unexpected result: {data.get("code","denial")}')
            return data
        yield call

async def broker(code,out,check=False):
    # A direct game Compose launch does not sync. Refuse an obsolete
    # broker or a mixed adapter instead of quietly starting the old stack.
    command=[sys.executable,'-IB',str(Path(__file__).with_name('prepare.py')),str(code)]
    subprocess.run(command,check=True)
    release=subprocess.check_output([sys.executable,'-IB',str(code),'--version'],text=True).strip()
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    async with endpoint(code,'manage','--compose') as call:
        initial=await call('status');assert initial['backend']=='compose' and not initial['running'] and initial['framework']==release
        start=await call('start')
        seat=start['seat']
        try:
            assert start['running'] and not start['attached']
            assert start['framework']==release and start['backend']=='compose'
            print('PlayRelay MCP',start['framework'],start['backend'],'ready',flush=True)
            path=Path(start['adapter_ticket']);assert path.is_file()
            (out/'location').write_text(str(path))
            if not check:
                while not (out/'stop').exists():
                    await asyncio.sleep(.8)
                    if not path.is_file():raise RuntimeError('PlayRelay closed')
            else:
                status=await call('status',seat=seat)
                assert status['seat']==seat and status['running'] and not status['attached']
                assert (await call('observe',seat=seat,expect_error=True))['code']=='no_game'
        finally:
            status=await call('stop',seat=seat)
            assert status['seat']==seat and not status['running']
            print('Stopped',flush=True)

@asynccontextmanager
async def player(code,out):
    path=Path((out/'location').read_text()).with_name('player.json')
    async with endpoint(code,'mcp',path) as call:yield call

async def probe(code,out,op,*args):
    async with player(code,out) as call:
        if op in ('describe','discover','progress'):
            data=await call(op);print(json.dumps({k:v for k,v in data.items() if k not in ('lease','attachment')},ensure_ascii=False));return
        obs=await call('observe');lease=obs.pop('lease',None)
        if op=='observe':print(json.dumps(obs,ensure_ascii=False));return
        if not lease:raise RuntimeError('Human driving — no input')
        if op=='cancel':response=await call('cancel',lease=lease)
        else:response=await call('act',lease=lease,action=op,**({'target':args[0]} if args else {}))
        print(response)

if __name__=='__main__':
    os.umask(0o077)
    code=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();op=sys.argv[3]
    if op in ('start','check'):asyncio.run(broker(code,out,op=='check'))
    else:asyncio.run(probe(code,out,op,*sys.argv[4:]))
