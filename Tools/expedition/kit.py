"""Compile the field kit, log, label on the camera back and optical ring."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
from assets import Assets,block
from hardware import Kit
import tripod,grip,paper

root=Path(__file__).parent

def letters(lib,artist,photos):
    pages=Image.new('RGB',(4096,4096));plates=[Image.open(photos/(str(i)+'.jpg')) for i in range(4)]
    for i in range(4):
        leaf=artist.spread(i,plates).resize((2048,2048),Image.Resampling.BICUBIC)
        pages.paste(leaf,(2048*(i%2),2048*(i//2)))
    pages.save(lib.d/'T_FieldLetters.png',compress_level=2);lib.texture('T_FieldLetters')

def packet(lib,fonts,photos):
    import dispatch
    artist=paper.Paper(fonts)
    letters(lib,artist,photos)
    dispatch.build(lib,artist)
    lib.material('M_Emulsion',block('Ragbook / surface and changing leaves',(root/'shaders/print.hlsl').read_text(),'Albedo Nrm Rough Spec Metal Cavity',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',Grain='T_Patch',Cloth='T_StrideWeave',ClothN='T_StrideNormal',Letters='T_FieldLetters',Folio='S:0',Previous='S:0',Turning='S:0',Backlight='S:1'))
    book=Kit()
    cover=('3f524b',.79,.02,.99);lip=('7e4f33',.62,0.,.61);rag=('ddceb2',.81,0.,.3)
    for side in (-1,1):
        book.box((.008,side*.0845,0),(.004,.1684,.211),.0014,cover)
        for j in range(4):
            book.box((.00555-j*.0014,side*(.083+np.sin(j*.93)*.00046),.00027*np.sin(j)),(.0017,.163-.00038*np.cos(j),.2038+.00047*np.sin(j)),.00042,rag if j%2==0 else ('b5a992',.81,0.,.26))
    book.box((.006,0.,0),(.011,.013,.21),.003,lip)
    # Worn doubled fore-edges, shadow in gutter and binding thread along the spine.
    def face(u,v):
        q=u*2.-1.;curl=np.exp(-np.abs(q)*23)*.0071
        height=.0016+.00165*np.sin(3.2*np.abs(q))-.00106*q+.0016*q*q*np.cos(v*3.47+q)
        return (-height+curl,.16467*q,.10155*(1.-2.*v)+.0004*q*np.cos(4.*v))
    book.sheet(face,(125,57),('f7f1dc',.80,0.,2.))
    for j in range(13):
        z=.09-j*.013
        book.cord([(-.0003,-.0012,z),(-.0014,-.00015,z-.0015),(-.0014,.0002,z-.005),(-.0003,.0013,z-.007)],.00052,('a89573',.7,0.,.36),n=7,s=3)
    # A bent brass clip and a small rust-coloured cloth marker.
    book.cord([(.008,-.161,.066),(.011,-.161,.101),(.001,-.157,.106),(-.005,-.157,.099),(-.004,-.158,.074),(-.004,-.153,.069),(-.005,-.150,.077),(-.005,-.151,.10),(.003,-.151,.106),(.011,-.15,.098),(.008,-.15,.082)],.00075,tripod.brass)
    book.box((.006,.077,-.108),(.0013,.012,.042),.00054,tripod.paint,turn=[8,0,0])
    book.write(lib,'SM_FieldPacket','M_Emulsion')
    # A thin, gently buckled leaf rotates about the binding. Its two sides
    # carry distinct half-spreads; the right page underneath is already new.
    leaf=Kit()
    def curl(x,y):
        return (-.0016*np.sin(np.pi*x)+.00077*x*np.cos(y*5.+x),.16435*x,.1014*(1.-2.*y))
    leaf.sheet(curl,(47,29),('f7f1dc',.80,0.,4.),(.501,0.,.999,1.))
    def back(x,y):
        X,Y,Z=curl(x,y)
        return (X+.00024,Y,Z)
    leaf.sheet(back,(47,29),('f7f1dc',.79,0.,3.),(.499,0.,.001,1.),orient=-1)
    leaf.write(lib,'SM_CurlLeaf','M_Emulsion')
    # The tripod's back is not a digital screen. Make the old identification
    # card large enough to read when kneeling, with a matching plate on B.
    image=Image.new('RGB',(1024,1024),'#d9cdb1');artist.page=image;artist.d=d=ImageDraw.Draw(image)
    for j,name in enumerate(('WATERLINE','SPUR')):
        y=j*512;d.rectangle((11,y+10,1011,y+501),outline='#314642',width=7)
        d.rectangle((19,y+18,1004,y+125),fill='#b4512d')
        artist.line(61,y+42,'PHOTO STATION   /   '+('A','B')[j],75,'bold','#fff6db',fit=917)
        artist.line(65,y+174,name,116,'bold')
        artist.rule(68,y+312,956,w=4)
        artist.line(69,y+350,('17    /    28 mm','25    /    85 mm')[j],73,'type',paper.INK)
        for a in [38,981]:
            for b in [34,473]:d.ellipse((a-9,y+b-9,a+9,y+b+9),fill='#52514a')
    image=artist.weather(image);image.save(lib.d/'T_CameraTrim.png',compress_level=2);lib.texture('T_CameraTrim')
    body=(root/'shaders/label.hlsl').read_text().replace('clamp(TUV,.001,.999)','float2(TUV.x,(TUV.y+Spur)*.5)')
    lib.material('M_PlateID',block('Identification / A and B',body,'Albedo Nrm Rough Spec',TUV='UV',Grain='T_Patch',Spur='S:0',ScalePlate='T_CameraTrim'))
    label=Kit();label.sheet(lambda u,v:(-.0376-.00065*np.sin(np.pi*u),-.046+.078*u,.011-.038*v),(15,11),u=(.001,.001,.999,.999))
    label.write(lib,'SM_PlateID','M_PlateID')

def label_gear(lib):
    k=Kit();v=np.array([1.,0.,0.]);lens=('1d211e',.60,.14,.12)
    # The ring at the eye has no glass polygon or secondary render target:
    # its opening frames the real camera, without drawing a false survey.
    k.lathe([0,0,0],v,[(-.021,.151),(-.009,.152),(.020,.135),(.025,.11),(.015,.092),(.010,.09),(.005,.093),(-.009,.114),(-.018,.14),(-.021,.151)],lens,152)
    for r,x,c in [(.102,-.001,tripod.steel),(.098,.001,tripod.black),(.115,-.009,tripod.black),(.124,-.013,tripod.rubber)]:
        k.lathe([0,0,0],v,[(x-.001,r+.002),(x+.002,r+.004),(x+.003,r-.001),(x-.001,r-.002),(x-.001,r+.002)],c,128)
    k.write(lib,'SM_Eyecup')
    # Alignment wires in the finder. The two gaps bracket a point on the
    # horizon. No painted pass indicator, electronic display or duplicate view.
    wire=Kit();ink=('242321',.62,.06,.05)
    for sign in (-1,1):
        wire.shaft((0,sign*.074,0),(0,sign*.043,0),.000186,ink,n=8)
        wire.shaft((0,sign*.043,-.004),(0,sign*.043,.004),.000187,ink,n=8)
        for row in (-1,1):
            wire.shaft((0,sign*.016,row*.011),(0,sign*.009,row*.011),.000134,ink,n=8)
            wire.shaft((0,sign*.016,row*.011),(0,sign*.016,row*.006),.000134,ink,n=8)
    wire.write(lib,'SM_Alignment')
    # Near occlusion during eye relief and the brief shutter stroke. The
    # annulus closes mechanically around the sight rather than fading the map.
    blades=Kit();blades.lathe([0,0,0],v,[(-.0001,.012),(-.0001,.30),(.0001,.30),(.0001,.012)],('080908',.87,.0,.06),128)
    blades.write(lib,'SM_Stop')

if __name__=='__main__':
    lib=Assets(Path(sys.argv[1]));fonts=Path(sys.argv[2]);photos=Path(sys.argv[3]);tripod.metals(lib)
    tripod.tripod(lib);tripod.camera(lib);packet(lib,fonts,photos);grip.grip(lib);label_gear(lib);lib.commit()
