"""Build native packages using Epic's HTTP MCP in a dedicated editor instance.
Example: python Tools/editor/author.py ./ArtCache/compiled --port "$MCP_PORT" --stage textures
"""
from pathlib import Path
import sys,os,json,argparse,time
from mcp import connect,invoke,call,PY

def planned(manifest,stage,only):
    groups=('textures','materials','meshes','figures')
    if stage not in (*groups,'assets','all'):
        if only is not None and stage!='inspect':raise ValueError(f'--only is not applicable to {stage}')
        return {}
    valid=groups if stage in ('all','assets') else (stage,)
    names={item['name'] for k in valid for item in manifest.get(k,[])}
    if only is not None:
        if not only or len(only)!=len(set(only)) or set(only)-names:
            raise ValueError(f'Empty, duplicate or unrecognized {stage} selection: {only!r}')
        names=set(only)
    order={k:[i for i in manifest.get(k,[]) if i['name'] in names] for k in valid}
    return {k:v for k,v in order.items() if v}

class Editor:
    def __init__(self,a):
        self.project=Path(__file__).resolve().parents[2]/'Morne.uproject'
        self.art=a.art.resolve()
        self.m=json.loads((self.art/'manifest.json').read_text())
        self.plan=planned(self.m,a.stage,a.only)
        if a.stage in ('all','scene','verify'):
            import populate
            populate.read_plan(self)
        self.c=connect(Path(a.root),a.port)
        self.a=a
        self.log={}
        invoke(self.c,'read_me',{})
        for k in ['ShoreWorkshop','Paths.get_project_file_path','EditorAssetLibrary.save_loaded_asset']:
            self.lookup(k)
        info=json.loads(self.py('[unreal.SystemLibrary.get_engine_version(),unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())]'))
        if Path(info[1]).resolve()!=self.project:raise RuntimeError('Refusing to edit a different project: '+str(info[1]))
        print(info,flush=True)
    def lookup(self,name):
        if name not in self.log: self.log[name]=json.loads(invoke(self.c,'get_symbol',{'name':name}))['returnValue']
        return self.log[name]
    def py(self,code):
        result=json.loads(invoke(self.c,'execute_python',{'script':{'language':'Python','content':code}}))
        return result['returnValue']
    def build(self,kind):
        items=self.plan[kind]
        if not items:raise ValueError((kind,self.a.only))
        for item in items:
            t=time.monotonic();name=item['name']
            target={'textures':'Textures','materials':'Materials','meshes':'Meshes','figures':'Figures'}[kind]
            path='/Game/LeMorne/'+target+'/'+name
            directory=self.project.parent/'Content'/'LeMorne'/target
            present=(directory/(name+'.uasset')).exists()
            if kind=='figures':
                # The converter takes a *new* mesh. Never delete or reparent
                # an old skeleton in a piecemeal refresh of the coast.
                if item['rig']!='Rig_'+name[3:] or not name.startswith('SK_'):raise ValueError(name)
                if (directory/(item['rig']+'.uasset')).exists()!=present:raise RuntimeError('Incomplete figure: '+name)
                if present and not self.a.missing:raise RuntimeError('Rebuild figures in a fresh copy without the old pair: '+name)
            if self.a.missing and present:continue
            print('Authoring',path,flush=True)
            extra=''
            if kind=='textures':
                expr=f"unreal.ShoreWorkshop.build_texture({name!r},{str(self.art/item['file'])!r},{item['mode']!r})"
            elif kind=='materials':
                expr=f"unreal.ShoreWorkshop.build_material({json.dumps(item)!r})"
            elif kind=='figures':
                mp='/Game/LeMorne/Materials/'+item['mat']
                expr=f"unreal.ShoreWorkshop.build_worker({name!r},{str(self.art/item['file'])!r},unreal.load_asset({mp!r}))"
                rig='/Game/LeMorne/Figures/'+item['rig']
                extra=f'''s=o.get_editor_property('skeleton')
assert s and s.get_path_name()=={(rig+'.'+item['rig'])!r}
unreal.ShoreWorkshop.drain()
assert unreal.EditorAssetLibrary.save_loaded_asset(s,False)
assert unreal.EditorAssetLibrary.does_asset_exist({rig!r})'''
            else:
                mp='/Game/LeMorne/Materials/'+item['mat']
                expr=f"unreal.ShoreWorkshop.build_mesh({name!r},{str(self.art/item['file'])!r},unreal.load_asset({mp!r}),{item['nanite']!r},{item['collision']!r})"
            value=self.py(f'''o={expr}
assert o is not None, 'No asset: {name}'
{extra}
await asyncio.sleep(0)
assert unreal.EditorAssetLibrary.save_loaded_asset(o,False), 'Save failed: {name}'
[o.get_path_name(),unreal.EditorAssetLibrary.does_asset_exist({path!r})]''')
            if json.loads(value)!=[path+'.'+name,True]:raise RuntimeError(value)
            print('OK',name,round(time.monotonic()-t,2),flush=True)
        print('drain:',self.py('unreal.ShoreWorkshop.drain()'),flush=True)
    def close(self): self.c.close()


def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('art',type=Path);p.add_argument('--port',type=int,required=True)
    p.add_argument('--root',default=os.getenv('UE_ROOT',str(Path.home()/'Downloads/UnrealEngine-5.9.0')))
    p.add_argument('--stage',choices=['textures','materials','meshes','figures','assets','scene','inspect','verify','close','all'],default='all')
    p.add_argument('--only',nargs='*');p.add_argument('--missing',action='store_true')
    return p.parse_args()

if __name__=='__main__':
    a=args();e=Editor(a)
    try:
        for k in e.plan: e.build(k)
        if a.stage in ('scene','all'):
            import assemble
            assemble.build(e)
        if a.stage=='inspect':
            for k in a.only or ['ShoreWorkshop']:print(e.lookup(k))
        if a.stage=='verify':
            import populate
            populate.reopen(e)
        if a.stage=='close':
            e.lookup('SystemLibrary.quit_editor')
            try: print(e.py('unreal.SystemLibrary.quit_editor()'))
            except RuntimeError as err:
                if str(err)!='Canceled':raise
                print('Quit requested: editor closed MCP; verify process exit separately.')
    finally:e.close()
