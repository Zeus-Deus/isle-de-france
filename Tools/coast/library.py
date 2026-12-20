"""Compile an artist-readable inventory and HLSL graph specifications for UShoreWorkshop."""
from pathlib import Path
import json,sys

HERE=Path(__file__).parent

def shader(k):
    body=(HERE/'shaders'/(k+'.hlsl')).read_text()
    if '// @solarBundle' in body:
        body=body.replace('// @solarBundle',(HERE/'shaders/sunbeam.hlsl').read_text())
    if '// @foamFlow' in body:
        body=body.replace('// @foamFlow',(HERE/'shaders/swirl.hlsl').read_text())
    # The crossing swell acts at the entry point of the ray, not at a
    # fixed offset in world space. Keep the two readers phase-aligned.
    if '// @crossingTrain' in body:
        at={'sand':'solarEntryXY','lagoon':'xy'}[k]
        body=body.replace('// @crossingTrain',shader('crosswind').replace('WaveXY',at).rstrip())
    return body


def block(label,code,outputs,**inputs):
    return dict(label=label,code=code,outputs=outputs.split(),inputs=inputs)


class Library:
    def __init__(self,d):
        self.d=d
        self.textures={};self.materials={};self.meshes={};self.figures={}
    def texture(self,n,mode='color',file=None):
        filename=file or (n+('.hdr' if mode=='hdr' else '.png'))
        self.textures[n]=dict(name=n,file=filename,mode=mode)
    def material(self,n,*blocks,kind='surface',mask=False,double=False,instance=False,nanite=False,world_normal=False):
        self.materials[n]=dict(name=n,blocks=blocks,kind=kind,mask=mask,double=double,instance=instance,nanite=nanite,world_normal=world_normal)
    def mesh(self,n,mat,nanite=False,collision=False):
        self.meshes[n]=dict(name=n,file=n+'.bin',mat=mat,nanite=nanite,collision=collision)
    def commit(self):
        groups=['textures','materials','meshes']
        if self.figures:groups.append('figures')
        self.d.joinpath('manifest.json').write_text(json.dumps({k:list(getattr(self,k).values()) for k in groups},indent=2))


def coast(lib):
    for key in ['Sand','Damp','Coral','Rubble']:
        lib.texture('T_'+key);lib.texture('T_'+key+'N','normal')
    for key in ['Patch','Chop','Caustic','Froth','Rafts','Footfalls','Rand','Drift']:
        lib.texture('T_'+key,'cascade' if key=='Caustic' else 'data')
    lib.texture('T_Sky','hdr')
    lib.texture('T_Swash','field')
    lib.texture('T_Channels','field')
    lib.texture('T_FilmFlow','field')
    lib.texture('T_WetLace','data')
    lib.texture('T_WetRim','cascade')
    lib.texture('T_FootingWater','cascade')
    lib.texture('T_StoneBed','cascade')
    lib.texture('T_Blades','cascade')
    lib.texture('T_Thatch','data')
    lib.texture('T_Crumble','cascade')
    skyParams=dict(Sunward='V:-0.06838,-0.9779,0.19766',CloudTime='Time',Daylight='T_Sky')
    skyEye='float3 cloudEye=Observer*.01;\nfloat3 cloudRay=normalize(-Look);\n'
    sunlight='float3 cloudEye=Receiver*.01;\nfloat3 cloudRay=normalize(Sunward);\n'
    lib.material('M_Sky',block('Measured sky / moving disc',skyEye+shader('cloud')+shader('sky'),'Glow',Look='Eye',Observer='CameraOrigin',Radiance='S:2300',**skyParams),kind='sky',double=True)
    lib.material('M_Cumulus',block('Optical depth along the solar ray',sunlight+shader('cloud')+'\nreturn exp(-bankOptics*1.29).xxx;','Glow',Receiver='Original',**skyParams),kind='sunbank')
    wave=shader('channels')+shader('waves')
    common=dict(WorldCm='Original',Clock='Time',Shore='UV1',Swash='T_Swash',BoreMix='S:1',Blades='T_Blades',Dispersion='S:1',Channels='T_Channels',Crossflow='S:1')
    lib.material('M_Calcite',block('Carbonate beach / wet film / submerged caustic',wave+shader('sand'),'Albedo Nrm Rough Spec Cavity Glow',**common,Incidence='S:0.19896753',Thatch='T_Thatch',
        Crumble='T_Crumble',Lodgement='T_StoneBed',LeeGain='S:1',LeftPlant='V:0,0,-12',RightPlant='V:0,0,-12',SoleAzimuth='V:0,0,0',
        StepSea='Dynamic:T_Patch',StepOrigin='V:0,0,0',CuffFocus='S:1',
        Splotch='T_Patch',Grain='T_Sand',GrainN='T_SandN',Chips='T_Coral',ChipsN='T_CoralN',Tidal='T_Damp',TidalN='T_DampN',Shard='T_Rubble',ShardN='T_RubbleN',Focus='T_Caustic',OldPrint='T_Footfalls',SolarGain='S:1',FocusAmount='S:1',Impressions='Dynamic:T_Patch',LiveGround='S:0',Sole='T_Rand',Drift='T_Drift',WetHistory='S:1'),nanite=True)
    ankles=dict(AnkleL='V:0,0,-200',AnkleR='V:0,0,-200',MotionL='V:0,0,0',MotionR='V:0,0,0',StepSea='Dynamic:T_Patch',StepOrigin='V:0,0,0')
    # One common wave field, followed by surface-only ankle displacement in
    # both the position and the shading stages. The sand must not move.
    surface=wave+'// Foam follows the displaced interface.\n'+shader('ankle')
    lib.material('M_IndianOcean',block('Wave facets / lace / column optics',surface+shader('lagoon'),'Albedo Nrm Rough Spec Alpha Parallax Scatter Absorb Phase Bottom Glow',**common,**ankles,Observer='CameraOrigin',Incidence='S:0.19896753',
        SolarGain='S:1',Chop='T_Chop',Films='T_Froth',Rafts='T_Rafts',FilmFlow='T_FilmFlow',Membranes='T_WetLace',NearRock='T_WetRim',AirCap='S:1',BendRay='S:1',CuffFocus='S:1',Drift='T_Drift',Ripple='V:0,0,-200',RippleB='V:0,0,-200',RippleC='V:0,0,-200',RippleD='V:0,0,-200'),block('Shallow surge',surface+'\nreturn float3(0.,0.,100.*waveZ);','Bend',**common,**ankles),kind='water',world_normal=True)
    lib.mesh('SM_Beach','M_Calcite',True,True)
    if (lib.d/'SM_Contact.bin').exists(): lib.mesh('SM_Contact','M_Calcite',False,True)
    lib.mesh('SM_Sea','M_IndianOcean')
    lib.mesh('SM_Dome','M_Sky')

if __name__=='__main__':
    lib=Library(Path(sys.argv[1]));coast(lib)
    if (lib.d/'SM_Fern0.bin').exists():
        from scrub import materials
        materials(lib)
    if (lib.d/'SM_Palmwood0.bin').exists():
        import coconut
        coconut.materials(lib)
    if (lib.d/'SM_FilaoABark.bin').exists():
        import ensemble
        ensemble.materials(lib)
    if (lib.d/'T_Venation.png').is_file():
        import liane
        liane.materials(lib)
    lib.commit()
