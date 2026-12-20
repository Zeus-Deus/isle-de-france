"""Translate stand data into static level instances via Epic's Python toolset."""
import json,struct
from assemble import HEADER

INSTANCES='''
items=payload['poses']
trs=[]
for p in items:
    t=U.Transform()
    t.translation=V(*p[:3])
    t.rotation=R(yaw=p[3],pitch=p[4],roll=p[5]).quaternion()
    t.scale3d=V(*p[6:9])
    trs.append(t)
mesh=U.load_asset('/Game/LeMorne/Meshes/'+payload['mesh'])
assert mesh,payload['mesh']
stand=A.spawn_actor_from_class(U.ShoreStand,V(0,0,0),R())
stand.set_actor_label(payload['mesh'][3:]+' | '+str(len(items)))
stand.set_folder_path(payload['folder'])
count=stand.plant(mesh,trs,payload['cull'],payload['shadow'],payload['trace'],payload['collision'])
assert count == len(items)
await asyncio.sleep(0)
count
'''


def read_plan(e):
    """Reject an unusable field before connecting or replacing any actors."""
    path=e.art/'placement.json'
    try:plan=json.loads(path.read_bytes())
    except (OSError,ValueError) as err:
        raise ValueError(f'Cannot read {path}; use --stage assets for packages only') from err
    if (not isinstance(plan,dict) or not isinstance(plan.get('stands'),list) or
            not plan['stands'] or not isinstance(plan.get('solids'),list)):
        raise ValueError('Incomplete placement.json: expected stands and solids')
    meshes={item['name'] for item in e.m.get('meshes',[])}
    def known(name):
        return isinstance(name,str) and name.startswith('SM_') and name.isidentifier() and name in meshes
    def valid_cull(value):
        if type(value) not in (int,float) or not 0<=value<2**31:return False
        # Plant takes a float: rounding can reach 2**31 before the int32 cast.
        distance,=struct.unpack('<f',struct.pack('<f',value))
        return distance<2**31
    solids=plan['solids']
    if not all(map(known,solids)) or len(set(solids))!=len(solids):
        raise ValueError('Unknown or duplicate solid in placement.json')
    groups=set()
    for i,row in enumerate(plan['stands']):
        if (not isinstance(row,dict) or not known(row.get('mesh')) or
                not isinstance(row.get('folder'),str) or not row['folder'].strip() or
                not valid_cull(row.get('cull')) or
                any(type(row.get(k)) is not bool for k in ('shadow','trace','collision')) or
                not isinstance(row.get('poses'),list) or not row['poses']):
            raise ValueError(f'Invalid stand {i} in placement.json')
        poses=row['poses']
        for p in poses:
            if (not isinstance(p,list) or len(p)!=9 or
                    not all(type(v) in (int,float) and abs(v)<=3.4e38 for v in p) or min(p[6:])<=0):
                raise ValueError(f'Invalid pose in placement.json stand {i}')
        # The reopened seating check must be able to identify each batch.
        for j in range(0,len(poses),800):
            key=(row['mesh'],min(800,len(poses)-j),round(poses[j][0]),round(poses[j][1]))
            if key in groups:raise ValueError(f'Ambiguous placement.json group: {key}')
            groups.add(key)
    return plan


def plant(e,plan=None):
    if plan is None:plan=read_plan(e)
    for key in ['ShoreStand','Transform','Rotator.quaternion','HierarchicalInstancedStaticMeshComponent.get_instance_count']:e.lookup(key)
    totals={}
    for item in plan['stands']:
        length=len(item['poses']);name=item['mesh']
        for i in range(0,length,800):
            args={**item,'poses':item['poses'][i:i+800]}
            count=int(e.py(HEADER+'payload='+repr(args)+'\n'+INSTANCES))
            totals[name]=totals.get(name,0)+count
        print('Placed',name,length,flush=True)
    for name in plan['solids']:
        result=e.py(HEADER+f'''mesh=U.load_asset('/Game/LeMorne/Meshes/{name}')
assert mesh
obj=A.spawn_actor_from_class(U.StaticMeshActor,V(0,0,0),R())
assert obj.static_mesh_component.set_static_mesh(mesh)
obj.static_mesh_component.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
obj.set_actor_label({name!r})
obj.set_folder_path('Massif')
obj.get_path_name()''')
        print('Placed',name,result,flush=True)
    e.py(HEADER+'''A.set_selected_level_actors([])
unreal.ShoreWorkshop.drain()''')
    return totals


def verify(e,totals):
    script='''counts={}
for a in A.get_all_level_actors():
    if isinstance(a,U.ShoreStand):
        c=a.get_editor_property('plants')
        k=c.get_editor_property('static_mesh').get_name()
        counts[k]=counts.get(k,0)+c.get_instance_count()
{'map':W.get_path_name(),'counts':counts}'''
    result=json.loads(e.py(HEADER+script))
    (e.art/'readback.json').write_text(json.dumps(result,indent=2))
    if totals is not None:assert result['counts']==totals,(result,totals)
    print('Verified',len(result['counts']),'mesh types;',sum(result['counts'].values()),'instances',flush=True)


def seating(e):
    """Compare each saved HISM transform with the prepared field, in world space.
    Sort by mesh, chunk size and first location rather than editor enumeration
    order. Validate scalar scale, position and both equivalent quaternion signs.
    Keep the response small even for a walk with tens of thousands of objects.
    """
    e.lookup('InstancedStaticMeshComponent.get_instance_transform')
    script=HEADER+'plan_path='+repr(str(e.art/'placement.json'))+'''\nimport json,hashlib
with open(plan_path,'rb') as f:raw=f.read()
planned={}
for row in json.loads(raw)['stands']:
    for i in range(0,len(row['poses']),800):
        poses=row['poses'][i:i+800]
        key=(row['mesh'],len(poses),round(poses[0][0]),round(poses[0][1]))
        assert key not in planned, ('Ambiguous group',key)
        planned[key]=poses
count=groups=0
position=scale=angle=0.
for a in A.get_all_level_actors():
    if not isinstance(a,U.ShoreStand):continue
    c=a.get_editor_property('plants')
    name=c.get_editor_property('static_mesh').get_name()
    start=c.get_instance_transform(0,world_space=True).translation
    key=(name,c.get_instance_count(),round(start.x),round(start.y))
    poses=planned.pop(key)
    groups+=1
    for i,p in enumerate(poses):
        t=c.get_instance_transform(i,world_space=True)
        v=t.translation
        s=t.scale3d
        r=t.rotation
        q=R(yaw=p[3],pitch=p[4],roll=p[5]).quaternion()
        sign=1. if r.x*q.x+r.y*q.y+r.z*q.z+r.w*q.w>=0. else -1.
        position=max(position,abs(v.x-p[0]),abs(v.y-p[1]),abs(v.z-p[2]))
        scale=max(scale,abs(s.x-p[6]),abs(s.y-p[7]),abs(s.z-p[8]))
        angle=max(angle,abs(r.x-sign*q.x),abs(r.y-sign*q.y),abs(r.z-sign*q.z),abs(r.w-sign*q.w))
        count+=1
    if groups%10==0:await asyncio.sleep(0)
assert not planned
{'plan_sha256':hashlib.sha256(raw).hexdigest(),'poses':count,'groups':groups,'max_position_cm':position,'max_scale':scale,'max_quaternion':angle}'''
    return json.loads(e.py(script))


def reopen(e):
    from assemble import MAP
    read_plan(e)
    for k in ['LevelEditorSubsystem.load_level','EditorActorSubsystem.get_all_level_actors','EditorAssetLibrary.list_assets','HierarchicalInstancedStaticMeshComponent.get_instance_count']: e.lookup(k)
    if not json.loads(e.py(HEADER+'[W.get_path_name()]'))[0].startswith(MAP+'.'):
        assert e.py(HEADER+f'L.load_level({MAP!r})')=='true'
    script='''counts={}
fixed=[]
actors=A.get_all_level_actors()
for a in actors:
    if isinstance(a,U.ShoreStand):
        c=a.get_editor_property('plants')
        k=c.get_editor_property('static_mesh').get_name()
        counts[k]=counts.get(k,0)+c.get_instance_count()
    if isinstance(a,U.StaticMeshActor):fixed.append(a.static_mesh_component.get_editor_property('static_mesh').get_name())
lights=[sum(isinstance(a,kind) for a in actors) for kind in (U.DirectionalLight,U.SkyLight,U.ExponentialHeightFog,U.PostProcessVolume)]
saved=U.EditorAssetLibrary.list_assets('/Game/LeMorne',True,False)
solar=next(a for a in actors if isinstance(a,U.DirectionalLight)).get_component_by_class(U.DirectionalLightComponent)
projector=solar.get_editor_property('light_function_material')
sky=next(a for a in actors if isinstance(a,U.SkyLight)).get_component_by_class(U.SkyLightComponent)
fog=next(a for a in actors if isinstance(a,U.ExponentialHeightFog)).get_component_by_class(U.ExponentialHeightFogComponent)
layer=fog.get_editor_property('second_fog_data')
air=[layer.get_editor_property(name) for name in ('fog_density','fog_height_falloff','fog_height_offset')]
{'map':W.get_path_name(),'counts':counts,'lights':lights,'singles':fixed,'loaded':len(saved),'marine_layer':air,'sun_function':projector.get_name() if projector else '', 'live_sky':sky.get_editor_property('real_time_capture'), 'cube_resolution':sky.get_editor_property('cubemap_resolution')}'''
    result=json.loads(e.py(HEADER+script))
    result['seating']=seating(e)
    (e.art/'reopen.json').write_text(json.dumps(result,indent=2))
    print('Reopened',result['map'],sum(result['counts'].values()),'instances;',result['loaded'],'packages')
    # Query the editor-owned assets, including original source LOD rather than
    # the runtime proxy. Chunk the result to respect the MCP response limit.
    e.lookup('ShoreWorkshop.inspect_source')
    scan={'engine':json.loads(e.py('[unreal.SystemLibrary.get_engine_version()]'))[0],
          'world':result['map']}
    for kind in ('textures','materials','meshes','figures'):
        names=[item['name'] for item in e.m.get(kind,[])]
        data={}
        for i in range(0,len(names),12):
            chunk=names[i:i+12]
            expr=HEADER+f'''import json
assets=[U.load_asset('/Game/LeMorne/{kind.capitalize()}/'+name) for name in {chunk!r}]
assert all(assets)
U.ShoreWorkshop.drain()
rows=[json.loads(U.ShoreWorkshop.inspect_source(asset)) for asset in assets]
await asyncio.sleep(0)
rows'''
            rows=json.loads(e.py(expr))
            assert [r['name'] for r in rows]==chunk
            data.update((r['name'],r) for r in rows)
        print('Read back',len(data),kind,flush=True)
        scan[kind]=data
    (e.art/'package-scan.json').write_text(json.dumps(scan,indent=2))
