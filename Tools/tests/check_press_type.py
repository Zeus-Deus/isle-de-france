"""The choice must still be readable after focusing on the little patches.
A single-letter orphan should not take the entire last line of a reply.
"""
from pathlib import Path
import sys,re
import numpy as np
from PIL import Image


def bands(ink):
    start=np.flatnonzero(np.diff(np.r_[0,ink.any(axis=1),0])==1)
    end=np.flatnonzero(np.diff(np.r_[0,ink.any(axis=1),0])==-1)
    return [(int(a),int(b)) for a,b in zip(start,end) if b-a>4]


def check(block,tag):
    rows=bands(block)
    assert rows,tag
    a,b=rows[-1];w=np.ptp(np.nonzero(block[a:b])[1]);assert w>.24*block.shape[1],('orphan',tag,w)


with Image.open(Path(sys.argv[1])/'T_RunSlips.png')as image:
    page=np.asarray(image.convert('L'))
    choice=page[611:667,3072+42:4047]<145
    a,b=bands(choice)[0]
    assert b-a>=27 and a>1 and b<55,('small or clipped instructions',a,b)
    text=(Path(__file__).resolve().parents[2]/'Source/Morne/Ledger.h').read_text()
    count=len(re.findall(r'^    \{"',text,re.M));assert 20<=count<=24
    for i in range(count):
        x,y=(i%4)*1024,(i//4)*672
        check(page[y+121:y+510,x+36:x+983]<110,('roll',i))
with Image.open(Path(sys.argv[2])/'T_Dispatches.png')as image:
    for i in range(42,51):
        x,y=(i%8)*512,(i//8)*512
        card=np.asarray(image.crop((x,y,x+512,y+512)).resize((800,1000)).convert('L'))
        check(card[264:813,32:767]<91 if i%3 else card[154:639,32:767]<91,('shore',i))
print('Legible confirmation instruction and substantial last lines on the return set and pressure roll.')
