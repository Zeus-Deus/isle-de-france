"""The review page needs a deterministic source-relative file list and a real
sign-off run for each independent control. This writes data only, never calls Unreal."""
from pathlib import Path
import hashlib,sys,csv,json,datetime,os

def digest(f):
    with f.open('rb') as raw:return hashlib.file_digest(raw,'sha256').hexdigest()

def receipt(p,out):
    suffixes=('view_*.bgra','view_*.png','linear_*.rgba16f')
    meta=json.loads((p/'take.json').read_text());files=sorted(f for ext in suffixes for f in p.glob(ext));n=meta['frames'];assert n>0
    assert (p.parent/(p.name+'.rc')).read_text().strip()=='0'
    assert meta['pending']==0 and meta['body']
    counts={ext:len(list(p.glob(ext))) for ext in suffixes}
    if meta['bench']:assert not files
    else:assert counts[suffixes[1]]==n and counts[suffixes[0]] in (0,n) and (not meta['working_hdr'] or counts[suffixes[2]]==n)
    files+=[f for f in sorted(p.iterdir()) if f.suffix in ('.csv','.wav','.json','.jsonl')]
    result={'engine':meta['engine'],'map':meta['map'],'route':meta['route'],'width':meta['w'],'height':meta['h'],'packaged':meta['packaged'],'end_draws':n,'inputs':counts,'source_range_inclusive':[0,n-1],'rate':None if meta['bench'] else meta['rate'],'hashes':{f.name:digest(f) for f in files}}
    assert not out.exists();out.write_text(json.dumps(result,indent=2));print(p.name,len(files),'source hashes',digest(out))

if __name__=='__main__':receipt(Path(sys.argv[1]),Path(sys.argv[2]))
