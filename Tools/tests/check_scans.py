"""Visible asset set required by the shore materials."""
from pathlib import Path
import sys
from PIL import Image
p=Path(sys.argv[1])
for f in ['Ground092A/Color.jpg','Ground092A/NormalDX.jpg','coast_sand_03/Diffuse.jpg','coast_sand_03/nor_dx.jpg','damp_beach_sand_02/Diffuse.jpg','damp_beach_sand_02/nor_dx.jpg']:
    assert (p/f).exists(),f
    im=Image.open(p/f);im.load(); assert im.width>=2048
for k in ['coast_rocks_03','coast_land_rocks_02','fern_02','shrub_01','shrub_04','periwinkle_plant']:
    assert (p/k/(k+'.gltf')).is_file() and (p/k/(k+'.bin')).stat().st_size>10000,k
    assert (p/k/'Diffuse.jpg').is_file(),k
assert (p/'kloppenheim_06_puresky/hdri.hdr').stat().st_size>1000000
print('Coastal texture and scan inventory OK')
