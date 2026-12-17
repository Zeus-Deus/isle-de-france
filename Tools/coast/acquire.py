"""Download project source scans through their authors' public APIs. No account required."""
from pathlib import Path
import concurrent.futures, json, zipfile, requests, hashlib, io, sys
HEADERS={'User-Agent':'MorneWorkshop/1.0 (environment art study; asset rebuild)'}

def fetch(url, dst, size=0, md5=''):
    def valid(raw):
        return (not size or len(raw)==size) and (not md5 or hashlib.md5(raw).hexdigest()==md5)
    if dst.exists() and valid(dst.read_bytes()): return dst
    for _ in range(3):
        try:
            r=requests.get(url, headers=HEADERS,timeout=140); r.raise_for_status()
            if not valid(r.content): raise ValueError(f'wrong length/checksum: {url}')
            dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(r.content); return dst
        except (requests.RequestException,ValueError) as e: err=e
    raise err

def poly(d,k,res,slots,mesh=False):
    p=d/k
    meta=json.loads(fetch('https://api.polyhaven.com/files/'+k,p/'files.json').read_bytes())
    def asset(a,name): return fetch(a['url'],p/name,a['size'],a['md5'])
    if mesh:
        model=meta['gltf']['2k']['gltf']; asset(model,k+'.gltf')
        for name,f in model['include'].items():
            if name.endswith('.bin'):
                assert name==k+'.bin'
                asset(f,name)
    for key in slots.split():
        ext='hdr' if key=='hdri' else 'jpg'
        asset(meta[key][res][ext],key+'.'+ext)
    print(k,res,'OK',flush=True)

def ambient(d,k,res):
    p=d/k; meta=json.loads(fetch('https://ambientcg.com/api/v2/full_json?id='+k+'&include=downloadData',p/'files.json').read_bytes())
    a=next(item for item in meta['foundAssets'] if item['assetId']==k)
    f=next(item for item in a['downloadFolders']['default']['downloadFiletypeCategories']['zip']['downloads'] if item['attribute']==res)
    with zipfile.ZipFile(fetch(f['downloadLink'],p/f['fileName'],f['size'])) as z:
        for key in 'NormalDX Color Roughness Displacement'.split():
            (p/(key+'.jpg')).write_bytes(z.read(k+'_'+res+'_'+key+'.jpg'))
    print(k,res,'OK',flush=True)

if __name__=='__main__':
    d=Path(sys.argv[1]); d.mkdir(exist_ok=True,parents=True)
    jobs=[(ambient,'Ground092A','4K-JPG'),(ambient,'Ground092B','2K-JPG'),(poly,'kloppenheim_06_puresky','8k','hdri'),(poly,'qwantani_late_afternoon_puresky','4k','hdri'),(poly,'coast_sand_03','4k','Diffuse nor_dx arm Displacement'),(poly,'damp_beach_sand_02','2k','Diffuse nor_dx arm'),(poly,'coral_gravel','2k','Diffuse nor_dx arm')]
    for name in ['coast_rocks_03','coast_land_rocks_02','coast_rocks_01','fern_02','shrub_01','shrub_04','periwinkle_plant']:
        jobs.append((poly,name,'4k' if name.startswith('coast_') else '2k','Diffuse nor_dx arm'+('' if name.startswith('coast_') else (' opacity' if 'periwinkle' in name else ' Alpha')),True))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        results=[pool.submit(func,d,*args) for func,*args in jobs]
        for f in results: f.result()
