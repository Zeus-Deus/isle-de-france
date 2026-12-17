"""Check a real standalone Morne take directory. Not a mock or source-code test."""
from pathlib import Path
import csv, sys, json
from PIL import Image, ImageStat

def verify(folder):
    p=Path(folder)
    frames=list(sorted(p.glob('view_*.png')))
    assert frames, 'no viewport captures from the playable beach'
    session=json.loads((p/'take.json').read_text())
    assert session['engine'].startswith('5.9.') and session['map'].endswith('WestShore'), session
    assert session['global_illumination']==1 and session['reflection']==1, session
    assert session['format']==4 and session['pending']==0 and session['mesh_count']>0,session
    assert session['frames']==len(frames),session
    rows=list(csv.DictReader((p/'route.csv').open()))
    assert len(rows)==len(frames)
    for i, (f,row) in enumerate(zip(frames,rows)):
        assert int(row['frame'])==i and f.name=='view_%05d.png'%i and int(row['pending'])==0
        with Image.open(f) as im:
            im.load(); assert im.size==(session['w'],session['h'])
            if i%12==0:
                stats=ImageStat.Stat(im.convert('L'))
                assert 8<stats.mean[0]<249 and stats.stddev[0]>9,(i,stats.mean,stats.stddev)
    if len(frames)>1:
        import numpy as np
        def read(k): return np.array(Image.open(frames[k]).convert('RGB').resize((160,90)),dtype=float)
        assert np.mean(np.abs(read(0)-read(len(frames)//2)))>0.4,'frozen viewport'
    print(f'PASS {p.name}: {len(frames)} decoded frames, no pending compilation; {session}')
if __name__=='__main__': verify(sys.argv[1])
