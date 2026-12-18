"""Procedural placement data is independent from third-party source files.
Validate the scan response against the selected public release before using it.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,sys,json
from PIL import Image
from assets import Assets
import acquire

# Diffuse, normal (DirectX), packed occlusion / roughness / metallic, height.
FIELDS=('Diffuse','nor_dx','arm','Displacement')
SCANS={
    'Laterite': ('red_laterite_soil_stones','4ad08edd225b77462fca6f4329e96cb1 5f608f15b83cabb7856644769d95268d 7816376370def0b720fa6272b50d85a1 2a574cb1d355f3b1ef9b210ba559809c'),
    'Humus': ('forrest_ground_03','605bfa541b0d406bcf88a16a8c82b821 2dcfa9e2052c8f6063f9af85ce6d0793 905e52f65336525f23a64529d42b5018 9f4313598fa4a11a988607cd7c2b34f5'),
    'Cinders': ('forest_ground_04','f6ce9c8af4316c2627a4b3fbab8ad944 68719db3282217192dda41342258e035 c688030cc91fbaab71cbc71fc6b280fe 2d342b36619dc1a4e4afcd3bfc256dfe'),
    'Gully': ('rocky_trail','7327bf7d48d33688fb12465222ee3f22 fd65fe18c72f4d66cd75cd9ed4703686 97daa9ca7cc355d7fe3389a1b555a407 a284765925e99896b088b791e4b1b0ad'),
    'Dolerite': ('dark_rock_02','492ae574844fa49cba63aee89ef226d1 f3602096dcaa42da594b307072501e86 97fb8a2c3fcef2e1679c709c386311ca c99ac5efd7bf25184a024f92cb4cccb2'),
    'Seam': ('rock_boulder_cracked','91b7d0b3d18b1d7b7705cd493149c969 5f9d305a1fa6daf77fe78cb6a81d3b16 5d45570c35652255441c2d5760c329f6 77f538457b86a5f02ebe8214be5a54c4')}

def source(base,k):
    name,digests=SCANS[k];path=Path(base)/name
    acquire.poly(Path(base),name,'2k',' '.join(FIELDS))
    for key,digest in zip(FIELDS,digests.split(),strict=True):
        assert hashlib.md5((path/(key+'.jpg')).read_bytes()).hexdigest()==digest,(name,key)
    return path

def make(lib,base):
    def pack(k):
        path=source(base,k)
        colour,norm,arm,disp=[Image.open(path/(key+'.jpg')).convert('RGB') for key in FIELDS]
        # Put packed roughness into color alpha. Geometric relief is
        # sampled offline from the corresponding height data in metres.
        colour.putalpha(arm.getchannel('G'))
        colour.save(lib.d/('T_'+k+'.png'),compress_level=2)
        norm.save(lib.d/('T_'+k+'N.png'),compress_level=2)
    with ThreadPoolExecutor(3) as pool:list(pool.map(pack,SCANS))
    for k in SCANS:
        lib.texture('T_'+k);lib.texture('T_'+k+'N','normal')

if __name__=='__main__':
    out=Assets(sys.argv[1]);make(out,sys.argv[2]);out.commit()
