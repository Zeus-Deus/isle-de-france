"""Build the playable level via the 5.9 EditorToolset. Only target this generator's map."""
from pathlib import Path
import json

MAP='/Game/LeMorne/WestShore'
HEADER='''U=unreal
V=unreal.Vector
R=unreal.Rotator
A=U.get_editor_subsystem(U.EditorActorSubsystem)
L=U.get_editor_subsystem(U.LevelEditorSubsystem)
E=U.get_editor_subsystem(U.UnrealEditorSubsystem)
W=E.get_editor_world()
'''

LIGHTS='''def setp(obj,**attrs):
    for key,value in attrs.items(): obj.set_editor_property(key,value)

def spawn(cls,label,pos=(0,0,0),yaw=0,pitch=0,folder='Atmosphere'):
    actor=A.spawn_actor_from_class(cls,V(*pos),R(pitch=pitch,yaw=yaw,roll=0))
    assert actor
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor

for label,mesh,shadow in [('Shell sand | stepped lagoon floor','SM_Beach',True),('Contact | walking surface','SM_Contact',False),('Indian Ocean | shelf and run-up','SM_Sea',False),('Upper hemisphere | sky radiance','SM_Dome',False)]:
    obj=U.load_asset('/Game/LeMorne/Meshes/'+mesh)
    assert obj,mesh
    a=spawn(U.StaticMeshActor,label,folder='Coast')
    c=a.static_mesh_component
    assert c.set_static_mesh(obj)
    if not shadow:
        setp(c,cast_shadow=False,affect_distance_field_lighting=False,affect_dynamic_indirect_lighting=False,visible_in_ray_tracing=False,receives_decals=False)
        c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    if mesh=='SM_Sea':setp(c,bounds_scale=1.05)
    if mesh=='SM_Beach':
        # A low sun and kilometre-scale VSM proxy gave false triangular self-shadows
        # under the lagoon. Receive moving, masked and actor shadows; do not cast this proxy.
        setp(c,cast_shadow=False)
        c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    if mesh=='SM_Contact':
        setp(c,visible=False,hidden_in_game=True,render_in_main_pass=False,render_in_depth_pass=False)
        c.set_collision_profile_name('BlockAll')
        c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
    a.set_actor_location(V(0,0,0),False,True)

sun=spawn(U.DirectionalLight,'Afternoon | west',(680,1180,650),86.,-11.4)
s=sun.get_component_by_class(U.DirectionalLightComponent)
s.set_mobility(U.ComponentMobility.MOVABLE)
solar=U.load_asset('/Game/LeMorne/Materials/M_Cumulus')
assert solar
setp(s,light_function_material=solar,light_function_fade_distance=475000.,disabled_brightness=1.)
assert s.get_editor_property('light_function_material')==solar
setp(s,intensity=48000.,light_source_angle=.58,light_source_soft_angle=.075,use_temperature=True,temperature=4020.,atmosphere_sun_light=True,contact_shadow_length=.022,dynamic_shadow_distance_movable_light=40000.,volumetric_scattering_intensity=.85)

fog=spawn(U.ExponentialHeightFog,'Marine haze',(400,1080,0))
f=fog.get_component_by_class(U.ExponentialHeightFogComponent)
setp(f,fog_density=.00185,fog_height_falloff=.09,fog_max_opacity=.62,fog_cutoff_distance=1050000.,start_distance=750.,fog_inscattering_luminance=U.LinearColor(1130,1620,2000,1),directional_inscattering_luminance=U.LinearColor(.035,.024,.016,1),directional_inscattering_exponent=13.,enable_volumetric_fog=True,volumetric_fog_distance=7600.,volumetric_fog_extinction_scale=.65)
mist=f.get_editor_property('second_fog_data')
setp(mist,fog_density=.01255,fog_height_falloff=.492,fog_height_offset=55.)
f.set_editor_property('second_fog_data',mist)

ambient=spawn(U.SkyLight,'Hemispherical fill',(390,1160,450))
sky=ambient.get_component_by_class(U.SkyLightComponent)
sky.set_mobility(U.ComponentMobility.MOVABLE)
setp(sky,intensity=1.13,real_time_capture=True,sky_distance_threshold=350000.,lower_hemisphere_is_black=True,lower_hemisphere_color=U.LinearColor(50,46,40,1),cubemap_resolution=512)

pp=spawn(U.PostProcessVolume,'Optics | adapt to highlights',(555,1080,260))
setp(pp,unbound=True,priority=1.)
film=pp.get_editor_property('settings')
for k,v in dict(auto_exposure_min_brightness=12.4,auto_exposure_max_brightness=13.7,auto_exposure_bias=.20,auto_exposure_speed_up=3.0,auto_exposure_speed_down=1.3,film_toe=.417,local_exposure_highlight_contrast_scale=.905,local_exposure_shadow_contrast_scale=.747,bloom_intensity=.22,lens_flare_intensity=.025,motion_blur_amount=.075,vignette_intensity=.25,lumen_final_gather_quality=2.0,lumen_scene_lighting_quality=1.7,lumen_scene_detail=1.5,lumen_reflection_quality=1.65,lumen_scene_view_distance=24000.).items():
    film.set_editor_property('override_'+k,True)
    film.set_editor_property(k,v)
pp.set_editor_property('settings',film)
spawn(U.PlayerStart,'Walk in | west',(0,300,146),-68,-5,'Arrival')
A.set_selected_level_actors([])
E.set_level_viewport_camera_info(V(0,300,185),R(pitch=-5,yaw=-68,roll=0))
[W.get_path_name(),len(A.get_all_level_actors()),s.get_editor_property('intensity'),sky.get_editor_property('intensity')]
'''

def build(e):
    for k in ['LevelEditorSubsystem.new_level','LevelEditorSubsystem.load_level','LevelEditorSubsystem.save_current_level','UnrealEditorSubsystem.set_level_viewport_camera_info','EditorActorSubsystem.spawn_actor_from_class','PostProcessSettings','ExponentialHeightFogComponent','DirectionalLightComponent','SkyLightComponent']:e.lookup(k)
    path=e.project.parent/'Content/LeMorne/WestShore.umap'
    current=json.loads(e.py(HEADER+'[W.get_path_name()]'))[0]
    if not path.is_file():
        assert e.py(HEADER+f'L.new_level({MAP!r})')=='true'
    elif not current.startswith(MAP+'.'):
        assert e.py(HEADER+f'L.load_level({MAP!r})')=='true'
    e.py(HEADER+f'''assert W.get_path_name().startswith({(MAP+'.')!r})
old=A.get_all_level_actors()
assert all(str(a.get_folder_path()) in ('Atmosphere','Coast','Arrival','Plants','Wrack','Massif','Body','None') for a in old), 'Preserve non-generated actors'
if old: assert A.destroy_actors(old)
''')
    print('Lighting',e.py(HEADER+LIGHTS),flush=True)
    totals=None
    if (e.art/'placement.json').exists():
        import populate
        totals=populate.plant(e)
    print('Save',e.py(HEADER+'assert L.save_current_level()\n[W.get_path_name(),len(A.get_all_level_actors())]'),flush=True)
    if totals is not None: populate.verify(e,totals)
