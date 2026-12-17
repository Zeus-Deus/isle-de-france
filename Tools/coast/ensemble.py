"""Encode metre-space geometry and create matching UE material recipes for Le Morne."""
from pathlib import Path
import shutil,sys
from library import block,shader
import mesh
import cork

MASSIF=('SM_BrabantNorth','SM_BrabantSouth','SM_BlackRiverRanges','SM_BrabantCanopy')
COLLECTIONS=('filao','wrack','stride','massif')
TILES={'Coral':('Finger','Colony'),'Fibre':('Wood','Cone','Twig'),'Salt':('Grass','Sargassum','Needles','Shell')}

def build(root):
    out=root/'compiled';out.mkdir(exist_ok=True,parents=True)
    rock_texture(root)
    for key in COLLECTIONS:
        folder=root/key/'out'
        if not folder.is_dir():raise ValueError(f'Build {key} first.')
        for f in folder.glob('T_*.png'):shutil.copyfile(f,out/f.name)
        n=t=0
        for f in sorted(folder.glob('SM_*.npz')):
            native_bark=key=='filao' and f.stem in {'SM_Filao'+tag+'Bark' for tag in 'ABCD'}
            pack=cork.convert if native_bark else mesh.from_npz
            _,count=pack(f,out/(f.stem+'.bin'));n+=1;t+=count
            if key=='stride':
                _,count=mesh.from_npz(f,out/(f.stem+'Left.bin'),mirror=True);n+=1;t+=count
        print(key,n,'parts',t,'triangles',flush=True)


def rock_texture(root):
    from PIL import Image
    Image.open(root/'massif/rock_face_diff_2k.jpg').convert('RGB').save(root/'compiled/T_Oxide.png',compress_level=2)


def materials(lib):
    lib.texture('T_FilaoBark');lib.texture('T_FilaoBarkN','normal');lib.texture('T_FilaoSprays','leaves')
    lib.texture('T_Datum','field')
    wind=block('Coherent wind / terminal sprays',shader('gust'),'Bend',P='Original',Windage='Alpha',TimeSec='Time',Flex='S:3.85')
    lib.material('M_FilaoBark',block('Ironwood / rain-darkened furrows',shader('filao_bark'),'Albedo Nrm Rough Spec Cavity',TUV='UV',Crotch='UV1',Tint='Vertex',Cork='T_FilaoBark',GrainN='T_FilaoBarkN',P='Original',GroundDatum='T_Datum',Loam='T_Sand',Worn='T_Patch'),instance=True,nanite=True)
    lib.material('M_Filao',block('Segmented branchlets / transmission',shader('filao'),'Albedo LightThrough Cover Rough Spec Cavity',TUV='UV',Tint='Vertex',Foliage='T_FilaoSprays',P='Original'),wind,kind='leaves',mask=True,double=True,instance=True)
    for stem in ('A','B','C','D','Far'):
        lib.mesh(f'SM_Filao{stem}Bark','M_FilaoBark',stem!='Far',stem!='Far')
        lib.mesh(f'SM_Filao{stem}Leaf','M_Filao')
    lib.texture('T_Brabant_D');lib.texture('T_Brabant_N','normal')
    lib.texture('T_Oxide')
    lib.material('M_Brabant',block('West wall / flow units and talus',shader('massif'),'Albedo Nrm Rough Spec',TUV='UV',Drainage='UV1',Tone='Vertex',Matte='Alpha',Rock='T_Brabant_D',RockN='T_Brabant_N',Oxide='T_Oxide',Lava='T_Basalt',P='Original'),nanite=True)
    for name in MASSIF:lib.mesh(name,'M_Brabant',True)
    lib.texture('T_StrideWeave');lib.texture('T_StrideNormal','normal')
    grip=block('Passive wrist release and digit curl',shader('grip'),'Bend',Station='UV1',Seconds='Time')
    lib.material('M_Stride',block('Twill, canvas and gum rubber',shader('stride'),'Albedo Nrm Rough Spec',TUV='UV',Tailor='UV1',Tone='Vertex',Matte='Alpha',Weave='T_StrideWeave',ClothN='T_StrideNormal',P='World',Wick='V:-8,-1,-8',Dirt='T_Patch'),grip)
    if (lib.d/'SM_Shirt.bin').is_file():
        for piece in ['SM_Shirt','SM_ShadowBust','SM_ShadowArm']:lib.mesh(piece,'M_Stride')
    for side in ('','Left'):
        lib.mesh('SM_SoleBank'+side,'M_Calcite')
        for part in ('Shoe','Shin','Thigh'):lib.mesh(f'SM_{part}Stride{side}','M_Stride')
    for tile,parts in TILES.items():
        tex='T_Wrack'+tile;name='M_Wrack'+tile
        lib.texture(tex+'_M','data');lib.texture(tex+'_N','normal')
        lib.material(name,block('Strandline / '+tile,shader('wrack'),'Albedo Nrm Rough Spec Cavity',TUV='UV',P='World',Tone='Vertex',Matte='Alpha',Pores=tex+'_M',PoresN=tex+'_N'),instance=True)
        for part in parts:
            for f in sorted(lib.d.glob(f'SM_Wrack{part}[0-9]*.bin')):lib.mesh(f.stem,name)
    for k in range(9):lib.mesh('SM_Curl'+str(k),'M_WrackFibre')

if __name__=='__main__':build(Path(sys.argv[1]))
