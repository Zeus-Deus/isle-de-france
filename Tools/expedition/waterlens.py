"""One moving viewpoint, HDR image formation inside the water column."""
from pathlib import Path
import sys
from assets import Assets, block


def build(lib):
    body=(Path(__file__).parent/'shaders'/'wetplate.hlsl').read_text(encoding='ascii')
    lib.material('M_WetPlate',block('Under the moving surface / backscatter and transmission',body,'Glow',
        Air='SceneInput',RangeZ='Depth',Clock='Time',Sunward='V:-0.06838,-0.9779,0.19766',SkyPower='S:1',
        LensPosition='V:0,0,2',WakeLevel='V:0,0,0',Optical='V:0,0,0',LampRay='V:0,0,0',LampStart='V:0,0,0',
        Enclosure='V:0,0,0',
        Blades='T_Blades',Focus='T_Caustic',Daylight='T_Sky',Granules='T_Patch',Rafts='T_Rafts',
        FilmFlow='T_FilmFlow',Chart='T_Sounding'),kind='waterlens')


if __name__=='__main__':
    output=Assets(sys.argv[1]);build(output);output.commit()
