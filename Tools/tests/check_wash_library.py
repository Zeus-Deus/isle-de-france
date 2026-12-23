"""Read the complete, joined coast, not the washhouse fitting in isolation."""
from pathlib import Path
import json,struct,sys

art=Path(sys.argv[1])
plan=json.loads((art/'manifest.json').read_bytes())

def unique(name):
    rows=plan[name];by_name={v['name']:v for v in rows}
    assert len(by_name)==len(rows),name
    return by_name

figures,parts,materials,images=map(unique,('figures','meshes','materials','textures'))
assert set(figures)=={'SK_Senn','SK_Neri','SK_Oren','SK_Iri'},'the full household is missing from the joined coast'
assert (art/'placement.json').is_file() and {'SM_Beach','SM_MeasureStreet','SM_Undercroft','SM_FreightHatch'}<=parts.keys()
for figure in figures.values():
    name=figure['name'][3:];surface='M_'+name
    assert figure['rig']=='Rig_'+name and figure['mat']==surface and materials[surface]['skeletal']
    block,=materials[surface]['blocks']
    assert block['inputs']['Dye']=='T_'+name and 'T_'+name in images
    with (art/figure['file']).open('rb') as f:magic,v,t,b=struct.unpack('<4sIII',f.read(16))
    assert magic==b'WRK1' and b==61 and 10000<v<=200000 and 20000<t<=400000
    assert (art/figure['file']).stat().st_size==16+48*b+60*v+12*t
for part in ('Post','Dryer','Horse','Linen'):
    record=parts['SM_Freight'+part]
    assert record['mat']==('M_WardLinen' if part=='Linen' else 'M_SurveyMetal')
    assert record['mat'] in materials and not record['nanite'] and not record['collision']
    assert (art/record['file']).is_file()
cloth,=materials['M_WardLinen']['blocks']
assert cloth['inputs']=={'Linen':'T_WardLinen','Weft':'T_WardWeft','Chart':'UV'}
assert images['T_WardLinen']['mode']=='color' and images['T_WardWeft']['mode']=='data'
print('Upper crew, Oren, listening rail, sliding clothes horse, copper frame and two cloth charts joined.')
