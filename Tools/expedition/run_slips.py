"""A pair of repaired survey printers. Reuse Ada's stock, not an emissive HUD.

Each leaf has a reserved edge for the pins and one line for a reply. In the
fourth a visitor can signal on either of two separate patches of dark paper.
"""
from pathlib import Path
import sys,json,re
import numpy as np
from PIL import Image,ImageDraw
from assets import Assets,block
from hardware import Kit
import tripod,paper


root=Path(__file__).resolve().parent


def lines():
    text=(root.parents[1]/'Source/Morne/Ledger.h').read_text(encoding='ascii')
    notes=[json.loads('['+line+']')for line in re.findall(r'^    \{(".*")\},?$',text,re.M)]
    assert 0<len(notes)<=24 and len(notes)==text.count('    {"')
    return notes


def leaf(a,index,note):
    name,words,foot=note
    carrier=name in ('NERI','FILTER RUN')
    ink='#172c32';stamp='#794431'if not carrier else '#20565a';stock='#ece1c7'
    card=Image.new('RGB',(1024,672),stock);d=ImageDraw.Draw(card);a.d=d
    # The address is on a continuous, perforated band. Irregular missing
    # teeth on the take-up side belong to the stock, not the printer.
    for i in range(13):
        y=i*53+14
        for x in (11,1012):
            c='#393a32' if (i+index*3)%11 else '#87775d'
            d.rounded_rectangle((x-5,y-7,x+5,y+7),radius=4,fill=c)
    a.line(53,34,name,56,'bold',stamp)
    for j in range(4):
        x=927-36*j
        d.polygon([(x,32),(x+18,32),(x+10,68),(x-9,68)],fill=stamp if (j==2)==carrier else '#b49776')
    a.rule(45,99,974,stamp,5);a.rule(46,111,974,'#ad936f',2)
    for size in range(67,39,-1):
        font=a.font('bold',size);rows=['']
        for word in words.split():
            candidate=(rows[-1]+' '+word).lstrip()
            if font.getlength(candidate)>905:rows.append(word)
            else:rows[-1]=candidate
        leading=round(size*1.23)
        if leading*len(rows)<=381:
            rows=paper.balance(rows,font,905)
            break
    else:raise ValueError(words)
    y=134+(381-len(rows)*leading)//2
    for j,line in enumerate(rows):a.line(53,y+leading*j,line,size,'bold',ink)
    a.rule(45,518,974,stamp,3)
    if index==3:
        for x,label in [(47,'BOTH NAMES'),(533,'KEEP QUIET')]:
            d.rounded_rectangle((x,530,x+441,610),radius=8,fill=ink)
            a.line(x+221,548,label,50,'bold',stock,'mt')
        a.line(512,621,foot,48,'bold',ink,'mt')
    elif foot:
        a.line(54,565,foot,50,'bold',stamp,fit=910)
    else:
        for j in range(3):a.rule(45+j*38,590,70+j*38,stamp,6)
    # Fine, nearly dry horizontal traces of the larger pressure roller.
    image=np.asarray(card,dtype='f');rng=np.random.default_rng(952+index)
    image*=(1.+rng.normal(0,.016,(672,1,1))).astype('f')
    image+=rng.normal(0,2.4,(672,1024,1)).astype('f')
    return Image.fromarray(np.uint8(np.clip(image,0,255)))


def hardware(lib):
    k=Kit();shell=('414b43',.64,.27,.39);orange=('b95332',.61,.12,.43)
    k.box((.016,0.,0.),(.049,.548,.359),.013,shell)
    k.box((.045,0.,0.),(.042,.488,.321),.016,tripod.coal)
    k.box((-.009,0.,0.),(.009,.518,.334),.004,tripod.rubber)
    k.sheet(lambda u,v:(-.0152-.0011*np.sin(np.pi*v),-.251+.502*u,.163-.326*v),
            (19,29),('e8ebde',.57,0.,2.))
    for side in (-1,1):
        for j in range(3):
            y=side*.263;z=.153*(j-1)
            k.shaft((-.007,y,z),(-.012,y,z),.0057,tripod.nickel)
            k.box((-.0123,y,z),(.0007,.008,.0013),.0002,tripod.black,turn=[34.+17*j,0,0],N=2)
        k.shaft((-.003,-.257,.169*side),(-.003,.257,.169*side),.0105,tripod.steel,n=29)
        k.shaft((-.003,-.201,.169*side),(-.003,.201,.169*side),.0118,tripod.rubber,n=24)
        for sign in (-1,1):
            y=.229*sign
            for j in range(4):
                k.shaft((-.003,y-.004*j,.169*side),(-.003,y-.004*j+.0021,.169*side),.0123,
                        tripod.brass if j!=2 else orange,n=18)
    k.shaft((.012,.272,.098),(.012,.289,.098),.025,tripod.brass,n=33,grip=.022)
    k.box((-.011,.263,-.092),(.013,.015,.089),.004,orange)
    k.write(lib,'SM_Carbon','M_Carbon')
    k=Kit()
    for y in (-.189,.189):
        k.shaft((.047,y,-.479),(.047,y,.019),.019,tripod.steel,n=17)
        for z,r in [(-.453,.046),(-.42,.03),(-.115,.027),(-.081,.026)]:
            k.shaft((.047,y,z),(.047,y,z+.013),r,tripod.brass,n=20)
        k.shaft((.047,y,-.348),(.126,y,-.22),.008,tripod.steel,n=12)
        k.shaft((.126,y,-.22),(.074,y,0.),.009,tripod.brass,n=12)
        k.shaft((.048,y-.025,0.),(.048,y+.025,0.),.029,tripod.coal,n=20)
    # A saddle bridging the original gap in the rail, carried on its
    # own two uprights instead of a wire hanging in mid-air.
    k.box((.086,0.,-.438),(.208,1.017,.043),.011,tripod.sage)
    for side in (-1,1):
        k.shaft((.099,side*.457,-.681),(.099,side*.457,-.45),.013,tripod.steel,n=16)
        k.box((.079,side*.457,-.448),(.177,.065,.037),.005,tripod.brass)
    k.cord([(.053,.151,-.028),(.11,.102,-.289),(.124,-.01,-.398),(.127,-.101,-.427)],.0072,tripod.rubber)
    k.write(lib,'SM_CarbonStand')


def build(lib,artist):
    sheet=Image.new('RGB',(4096,4096),'#ece1c7')
    for i,entry in enumerate(lines()):sheet.paste(leaf(artist,i,entry),(1024*(i%4),672*(i//4)))
    sheet.save(lib.d/'T_RunSlips.png',compress_level=3);lib.texture('T_RunSlips')
    lib.material('M_Carbon',block('Pressure printer / buckled carbon', (root/'shaders/carbon.hlsl').read_text(),
                 'Albedo Nrm Rough Spec Metal Cavity',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',
                 Grain='T_Patch',PaperRoll='T_RunSlips',Leaf='S:0',LastLeaf='S:0',Feed='S:0',Select='S:0'))
    hardware(lib)


if __name__=='__main__':
    if len(sys.argv) not in (3,4):raise SystemExit('run_slips.py OUTPUT FONTS [EXISTING_LIBRARY]')
    out,fonts=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=len(sys.argv)==4)
    lib=Assets(out)
    if len(sys.argv)==4:lib.join(Path(sys.argv[3]))
    build(lib,paper.Paper(fonts));lib.commit()
