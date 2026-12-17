"""Read and run Epic's own Unreal MCP via the 5.9 distribution's smoke client."""
from pathlib import Path
import argparse,sys,os,json

def connect(engine, port):
    sys.path.insert(0,str(engine/'Engine/Extras/AgentTools/mcp'))
    from mcp_smoke import Client
    c=Client(f'http://127.0.0.1:{port}/mcp',timeout=1500)
    info=c.initialize()['serverInfo']
    assert info['name']=='unreal-mcp' and info['version'].startswith('5.9.'),info
    return c

def call(c,tool,args):
    for attempt in range(90):
        result=c.call(tool,args)
        text='\n'.join(i.get('text','') for i in result['content'] if i['type']=='text')
        if not result.get('isError'): return text
        # Retry only the explicit pre-dispatch veto. Never replay a possibly applied write.
        if not text.startswith('Not run: the Unreal Editor is running a slow task'):raise RuntimeError(text)
        import time
        time.sleep(min(.5+attempt*.3,4))
    raise RuntimeError(text)

PY='editor_toolset.toolsets.python_scripting.PythonScriptingTools'

def invoke(c,op,params):
    return call(c,'call_tool',{'toolset_name':PY,'tool_name':op,'arguments':params})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,required=True)
    p.add_argument('--root',default=os.getenv('UE_ROOT',str(Path.home()/'Downloads/UnrealEngine-5.9.0')))
    p.add_argument('--out',type=Path)
    p.add_argument('op',choices=['list','schema','read','python','file','describe','tool','probe'])
    p.add_argument('args',nargs='*')
    a=p.parse_args(); c=connect(Path(a.root),a.port)
    try:
        if a.op=='list':s=call(c,'list_toolsets',{})
        elif a.op=='schema':s=call(c,'describe_toolsets',{'toolset_names':a.args or [PY],'include_schemas':True})
        elif a.op=='describe':s=call(c,'describe_tools',{'tool_names':a.args})
        elif a.op=='read':s=invoke(c,'read_me',{})
        elif a.op=='tool':
            owner,_,name=a.args[0].rpartition('.')
            s=call(c,'call_tool',{'toolset_name':owner,'tool_name':name,'arguments':json.loads(a.args[1])})
        else:
            if a.op=='file': code=Path(a.args[0]).read_text()
            elif a.op=='python':code=a.args[0]
            else: code='[unreal.SystemLibrary.get_engine_version(),unreal.Paths.get_project_file_path()]'
            s=invoke(c,'execute_python',{'script':{'content':code}})
        if a.out: a.out.write_text(s)
        else: print(s)
    finally: c.close()
