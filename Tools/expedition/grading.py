"""The ground uses the same survey frame and keeps all texture references local."""
from pathlib import Path
import sys
from assets import Assets,block

root=Path(__file__).parent

def terrain(lib):
    maps={}
    for key,name in [('Loam','Laterite'),('Lapilli','Cinders'),('Duff','Humus'),('Wash','Gully'),('Bed','Dolerite'),('Split','Seam')]:
        maps[key]='T_'+name;maps[key+'N']='T_'+name+'N'
    lib.material('M_SpurBed',block('Earth / detritus / oxidised basalt',(root/'shaders/laterite.hlsl').read_text(),
                 'Albedo Nrm Rough Spec Cavity',Grading='UV1',P='Original',Tone='Vertex',Vein='Alpha',Field='T_Patch',Sand='T_Sand',**maps),nanite=True)

if __name__=='__main__':
    out=Assets(sys.argv[1]);terrain(out)
    if len(sys.argv)>2:out.join(Path(sys.argv[2]))
    out.commit()
