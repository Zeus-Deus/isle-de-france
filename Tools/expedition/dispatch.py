"""Clipped field telex, read in the hands. Each menu/response is a single printed tile."""
from pathlib import Path
import json,re,sys
from PIL import Image,ImageDraw
from assets import Assets,block
from hardware import Kit
import tripod,paper

root=Path(__file__).resolve().parent

def conversations():
    text=(root.parents[1]/'Source/Morne/Dispatch.h').read_text()
    rows=[json.loads('['+line+']') for line in re.findall(r'^    \{(".*")\},?$',text,re.M)]
    assert 0<len(rows)<=21 and len(rows)==text.count('    {"')
    return rows

def slip(artist,row,choice):
    _,slot,incoming,first,second,answer,other=row
    background='#d7deca';ink='#182721';faded='#455947'
    card=Image.new('RGB',(800,1000),background);d=ImageDraw.Draw(card);artist.d=d
    d.rectangle((0,0,800,102),fill=ink)
    artist.line(38,33,'NOÉMIE',54,'bold',background)
    artist.line(758,44,'SURVEY   /   %02d'%(slot+1),32,'bold',background,'rt')
    def fitted(text,rows,width,maximum):
        for size in range(maximum,35,-1):
            lines=[''];f=artist.font('bold',size)
            for word in text.split():
                candidate=(lines[-1]+' '+word).lstrip()
                if f.getlength(candidate)>width:lines.append(word)
                else:lines[-1]=candidate
            if len(lines)<=rows:
                # Preserve the type set on the original plates.
                return (paper.balance(lines,f,width) if slot>=9 else lines),size
        raise ValueError('Unprintable field message: '+text)
    def message(text,y,rows,height):
        lines,size=fitted(text,rows,720,54)
        for j,s in enumerate(lines):artist.line(39,y+int(j*min(size*1.27,height/len(lines))),s,size,'bold',ink)
    if choice:
        artist.line(38,145,'YOU  /  '+(first if choice==1 else second),40,'bold',faded,fit=714)
        artist.rule(39,209,755,faded,3)
        message(answer if choice==1 else other,264,9,534)
        artist.rule(40,828,756,faded,3)
        artist.line(39,876,'E  BOOK       N  FOLD',44,'bold',ink)
    else:
        message(incoming,164,7,445)
        for i,(key,label) in enumerate([('E',first),('J',second)]):
            y=653+117*i
            d.rounded_rectangle((40,y,110,y+72),radius=8,fill=ink)
            artist.line(75,y+15,key,55,'bold',background,'mt')
            artist.line(129,y+15,label,47,'bold',ink,fit=612)
        artist.rule(40,896,756,faded,3)
        artist.line(40,920,'N  LEAVE UNSENT',36,'bold',faded)
    return card.resize((512,512),Image.Resampling.LANCZOS)

def build(lib,artist):
    tex=Image.new('RGB',(4096,4096),'#d7deca')
    for i,entry in enumerate(conversations()):
        for choice in range(3):
            j=3*i+choice;tex.paste(slip(artist,entry,choice),(512*(j%8),512*(j//8)))
    tex.save(lib.d/'T_Dispatches.png',compress_level=3);lib.texture('T_Dispatches')
    lib.material('M_FieldSet',block('Duplex field set / reflective slip',(root/'shaders/dispatch.hlsl').read_text(),
                 'Albedo Nrm Rough Spec Metal Cavity',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',
                 Grain='T_Patch',Telegram='T_Dispatches',Slip='S:0'))
    k=Kit();shell=('414b43',.64,.27,.39);seal=('171d1c',.74,.01,.28);cord=('bd6538',.63,.02,.26)
    # The right thumb owns the outer 22 mm. Keep the rim inboard of it.
    k.box((-.009,.076,.002),(.0095,.133,.188),.0042,seal)
    k.box((-.012,.076,.002),(.006,.129,.185),.0025,shell)
    k.box((-.015,.076,.005),(.002,.121,.156),.0008,tripod.coal)
    k.sheet(lambda u,v:(-.0161,.0175+u*.117,.080-v*.150),(12,17),('e1e3cc',.43,0.,2.))
    for y in (.016,.136):
        for z in (-.084,.089):
            k.shaft((-.014,y,z),(-.0156,y,z),.0023,tripod.nickel,n=16)
            k.box((-.01564,y,z),(.00023,.0036,.0005),.0001,seal,turn=[17,0,0],N=2)
    for i in range(9):k.box((-.0152,.057+i*.0048,-.082),(.0018,.0018,.005),.00062,seal,N=3)
    for y in (.036,.114):
        k.box((-.0153,y,-.082),(.0022,.016,.009),.001,tripod.rubber)
        k.box((-.0165,y,-.082),(.0004,.009,.001),.00018,tripod.cream,N=2)
    for z in (-.039,.044):
        k.shaft((-.011,.010,z-.017),(-.011,.010,z+.017),.0032,tripod.brass)
        for off in (-.012,.011):k.shaft((-.011,.010,z+off),(-.011,.010,z+off+.0033),.0035,seal)
    k.cord([(-.010,.136,.085),(-.009,.148,.098),(-.005,.149,.106),(-.008,.140,.101),(-.011,.134,.09)],.00125,cord)
    k.write(lib,'SM_FieldSet','M_FieldSet')

if __name__=='__main__':
    import kit
    out,fonts,photos=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True)
    lib=Assets(out);artist=paper.Paper(fonts);kit.letters(lib,artist,photos);build(lib,artist);lib.commit()
