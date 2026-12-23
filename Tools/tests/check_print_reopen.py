"""An intact custom node can still be bypassed. Require its saved output connections."""
from pathlib import Path
import sys,json,hashlib
import numpy as np

root=Path(__file__).resolve().parents[2]
inspector=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text().split('UShoreWorkshop::InspectSource',1)[1]
assert 'UMaterialExpressionThinTranslucentMaterialOutput' in inspector,'no witness for the reopened silver layer'
for key in ('MSM_ThinTranslucent','SurfaceCoverage.OutputIndex','TransmittanceColor.OutputIndex',
            'MP_Opacity','GetExpressionInputForProperty','MTP_BeforeDOF','TLM_SurfacePerPixelLighting',
            'UMaterialExpressionTextureObject','silver_layer','silver_ports','proof_uv'):
    assert key in inspector,key
if len(sys.argv)>1:
    p=Path(sys.argv[1]);report=json.loads((p/'package-scan.json').read_text())
    m=report['materials']['M_ProofGlass']
    assert m['silver_layer'] and m['silver_ports'] and m['double'] and not m['mask'],m
    assert all('silver_layer' not in v for k,v in report['materials'].items() if k!='M_ProofGlass')
    for key in ('SM_ProofRub','SM_ProofGlass'):
        f=p/(key+'.bin');magic,n,_,flags=map(int,np.fromfile(f,'<u4',4));assert magic==0x314d5349 and not flags
        uv=np.memmap(f,'<f4','r',offset=16,shape=(n,18))[:,10:12]
        assert report['meshes'][key]['proof_uv'].lower()==hashlib.md5(uv.tobytes()).hexdigest(),key
    print('Reopened emulsion, coverage, texture, pass and both face registration channels.')
