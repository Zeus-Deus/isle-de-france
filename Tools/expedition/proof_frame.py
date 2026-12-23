"""Glass Row: a reversible copy over red paper, and a roll at the oven.

The spring carrier pivots on the local Z axis. Faces towards a visitor at
-X. The emulsion reads through the back at the right stop. Use the actual
pressed foot for both images; no destination, name or direction on the glass.
"""
from pathlib import Path
import json,re,sys
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw
from assets import Assets,block
from hardware import Kit
import tripod,paper,run_slips,bread_crumb

here=Path(__file__).parent
wood=('79472b',.64,.015,.69)
ink=('244344',.52,.11,.44)
edge=('b16e3d',.54,.07,.61)
black=('352b26',.53,.04,.74)


def pictures(lib,artist):
    rng=np.random.default_rng(815)
    t,s=np.mgrid[:1024,:1024].astype(float)
    u,v=(s-512.)/6.,(512.-t)/6.
    x,y=-.4*u-.916515*v,.916515*u-.4*v
    fibre=.42*np.cos(.36*x+.13*y)+.38*np.sin(.29*y-.17*x)+.06*rng.normal(size=x.shape)
    rim=np.minimum.reduce([s,t,1023-s,1023-t])
    r=np.hypot(x,y)+.62*fibre
    for n,now in (('T_ProofSilver',False),('T_ProofRest',True)):
        h,_,_=bread_crumb.impression(x,y,fibre,now)
        tone=np.clip(h*.489,0.,1.)
        if now:
            # Thin paper from a second pressing. The scar catches the softer
            # red chalk on both sheets. The glass itself has no such streak.
            salt=rng.normal(size=x.shape)
            fog=np.clip(.745+.23*fibre+.078*salt,0.,1.)
            strokes=rng.normal(size=(1024,1))*.036+.052*np.sin(.019*s+.04*t+.55*fibre)
            pressure=np.clip(.56+.37*fog+.12*salt+strokes,.1,1.)
            out=np.array([229.,210.,167.])-tone[:,:,None]*pressure[:,:,None]*[109.,177.,151.]
            out-=np.exp(-((r-73.)/1.1)**2)[:,:,None]*fog[:,:,None]*[32.,58.,61.]
            out+=((salt*5.2+fibre*4.5-27.*np.exp(-rim/47.))[:,:,None])
        else:
            # The glass positive is incomplete at the edges. Relief catches
            # the light on the upper bank in the older print. One edge number.
            relief=np.clip(np.gradient(h,axis=0)*1.41,-.25,.25)
            density=np.clip(.02+tone*.84+relief+.034*fibre+.018*rng.normal(size=t.shape),0.,1.)
            density+=.115*np.exp(-((r-72.)/1.9)**2)+.18*np.exp(-(rim/27.)**2)
            out=np.array([248.,253.,249.])-np.clip(density,0.,1.)[:,:,None]*[244.,222.,204.]
        im=Image.fromarray(np.uint8(np.clip(out,0.,255.)));artist.d=d=ImageDraw.Draw(im)
        if now:
            artist.line(49,43,'OVEN   /   SECOND PULL',41,'bold','#783523')
            artist.line(979,911,'today',67,'hand','#783523','rt')
            for i in range(18):
                x0=68+i*24;d.line((x0,953,x0,924 if i%5==0 else 939),fill='#714630',width=4)
        else:
            artist.line(962,41,'27',98,'bold','#132328','rt')
            d.line((816,134,954,134),fill='#1d3331',width=7)
            artist.line(51,842,'save both',67,'hand','#243733')
            for x0,y0 in ((74,158),(922,833)):
                d.arc((x0-18,y0-18,x0+18,y0+18),21,345,fill='#445652',width=4)
                d.line((x0-32,y0,x0+32,y0),fill='#445652',width=4)
        im.save(lib.d/(n+'.png'),compress_level=4);lib.texture(n)
    lib.material('M_ProofGlass',block('Single silvered copy / both faces',
        (here/'shaders/silver.hlsl').read_text(encoding='ascii'),
        'Albedo Nrm Rough Spec Alpha Transmit Coverage',TUV='UV',Silver='T_ProofSilver',Grain='T_Patch'),
        kind='silver',double=True)
    lib.material('M_ProofRub',block('Pressed paper / red chalk',
        (here/'shaders/rubbing.hlsl').read_text(encoding='ascii'),
        'Albedo Nrm Rough Spec',TUV='UV',Rubbing='T_ProofRest',Grain='T_Patch'))


def roll(lib,artist):
    text=(here.parents[1]/'Source/Morne/ProofVisit.h').read_text(encoding='ascii')
    notes=[json.loads('['+line+']')for line in re.findall(r'^    \{(".*")\},?$',text,re.M)]
    assert len(notes)==12
    sheet=Image.new('RGB',(4096,2048),'#ece1c7')
    for i,entry in enumerate(notes):
        tile=run_slips.leaf(artist,24+i,entry)
        if i==9:
            d=ImageDraw.Draw(tile);artist.d=d
            d.rectangle((39,526,982,658),fill='#ece1c7')
            for x,label in ((47,'LEAVE BLANK'),(533,'SEND TO MUM')):
                d.rounded_rectangle((x,530,x+441,610),radius=8,fill='#243739')
                artist.line(x+221,547,label,51,'bold','#f6eedc','mt')
            artist.line(512,621,'LOOK AT ONE   /   E TO PRESS',41,'bold','#783523','mt')
        sheet.paste(tile,(1024*(i%4),672*(i//4)))
    sheet.save(lib.d/'T_WatchCopies.png',compress_level=3);lib.texture('T_WatchCopies')
    code=(here/'shaders/carbon.hlsl').read_text(encoding='ascii')
    assert code.count('.1640625')==1 and code.count('23.);')==1
    code=code.replace('.1640625','.328125').replace('23.);','11.);')
    lib.material('M_WatchRoll',block('Window / perforated counterfoils',code,
        'Albedo Nrm Rough Spec Metal Cavity',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',
        Grain='T_Patch',PaperRoll='T_WatchCopies',Leaf='S:0',LastLeaf='S:0',Feed='S:0',Select='S:0'))


def bed(lib):
    k=Kit()
    # The feet are level on the uneven counter, unlike the raked back.
    for side in (-1,1):
        y=.224*side
        k.box((-.013,y,-.333),(.317,.063,.028),.006,black,N=3)
        k.box((-.013,y,-.317),(.286,.048,.009),.003,tripod.brass,N=3)
        for start,end in ((-.137,-.047),(.105,.068)):
            k.shaft((start,y,-.313),(end,y,-.047 if end<0 else .058),.014,wood,n=13)
        k.shaft((-.059,y,-.065),(.083,y,.058),.006,tripod.brass,n=10)
    k.box((-.003,0.,-.319),(.066,.453,.024),.005,wood,N=3)
    k.turn([0.,0.,0.],[0.,-32.,0.])
    # An old dark plank, two pale chamfered reveals, uneven pin repairs.
    k.box((.026,0.,0.),(.032,.602,.323),.008,wood)
    for side in (-1,1):
        k.box((.009,.143*side,0.),(.005,.251,.248),.001,tripod.cream,N=3)
        k.box((.006,.284*side,0.),(.018,.021,.292),.004,ink,N=3)
        k.box((.007,0.,.152*side),(.023,.583,.016),.002,edge,N=3)
        for y in (-.283,.283):
            z=.124*side
            k.shaft((-.005,y,z),(.004,y,z),.006,tripod.brass,n=12)
            k.box((-.0052,y,z),(.0006,.009,.001),.00013,black,turn=[32*side,0,0],N=2)
        # Two sockets, not a second plate. The shaft continues through them.
        z=.141*side
        k.box((.019,0.,z),(.052,.026,.008),.002,tripod.brass,N=3)
        k.shaft((0.,0.,z-.007),(0.,0.,z+.007),.009,tripod.brass,n=17)
        for i in range(3):
            k.box((.001,side*(.205+i*.011),.134),(.004,.003,.009),.0008,tripod.nickel,N=2)
    k.shaft((0.,0.,-.153),(0.,0.,.153),.003,tripod.steel,n=19)
    for s in (-1,1):
        # Two springs coaxial with the shaft. Gaps between coils at rest.
        a=np.linspace(0,8*np.pi,73)
        k.cord(np.c_[.0062*np.cos(a),.0062*np.sin(a),s*(.109+a*.00093)],.00093,tripod.brass,n=7,s=1)
    for z in (-.061,.061):
        k.shaft((.023,-.282,z),(.023,-.353,z),.011,tripod.steel,n=13)
        k.shaft((.023,-.353,z),(-.109,-.353,z-.075),.009,tripod.brass,n=13)
    k.write(lib,'SM_ProofBed')
    # An offset button keeps the left hand outside the travelling frame.
    k=Kit();k.box((.022,-.353,0.),(.037,.076,.172),.011,ink)
    k.box((.002,-.353,0.),(.006,.068,.071),.003,tripod.steel,N=3)
    k.shaft((.007,-.353,0.),(-.005,-.353,0.),.026,black,n=23)
    k.shaft((-.004,-.353,0.),(-.01266,-.353,0.),.019,tripod.brass,n=28,grip=.022)
    for z in (-.058,.058):k.shaft((.004,-.353,z),(0.,-.353,z),.005,tripod.nickel,n=13)
    k.write(lib,'SM_ProofLatch')


def leaf(lib):
    k=Kit()
    for s in (-1,1):
        k.box((0.,.143,.119*s),(.008,.248,.011),.002,ink,N=3)
        k.box((0.,.143+s*.119,0.),(.008,.011,.233),.002,ink,N=3)
        k.box((0.,.143,.114*s),(.004,.238,.003),.001,tripod.brass,N=3)
        z=.079*s
        k.box((0.,.014,z),(.006,.023,.021),.001,tripod.brass,N=3)
        k.lathe((0.,0.,z),(0.,0.,1.),[(-.013,.0032),(-.013,.005),(.013,.005),(.013,.0032),(-.013,.0032)],tripod.brass,17)
        for y in (.026,.260):
            for x in (-1,1):
                k.box((x*.0041,y,.118*s),(.0018,.011,.011),.0004,tripod.brass,N=2)
    k.write(lib,'SM_ProofLeaf')
    k=Kit()
    k.sheet(lambda u,v:(0.,.257-.228*u,.114-.228*v),(12,12),tripod.cream)
    k.write(lib,'SM_ProofGlass','M_ProofGlass')
    k=Kit()
    for s in (-1,1):
        k.sheet(lambda u,v:(.0062,.143*s+.228*(u-.5),.114-.228*v),(12,12),tripod.cream)
    k.write(lib,'SM_ProofRub','M_ProofRub')


def rail(lib):
    # The press stands to the left of the board and short of the hot lip.
    # Don't put a visitor between Iri and a load or seal the oven mouth.
    k=Kit()
    for side in (-1,1):
        y=-14.92+.19*side
        k.box((98.438,y,.342),(.184,.072,.047),.006,ink,N=3)
        k.shaft((98.45,y,.346),(98.45,y,1.485),.015,tripod.steel,n=18)
        for z,r in ((.364,.028),(.418,.022),(1.06,.021),(1.31,.023)):
            k.shaft((98.45,y,z),(98.45,y,z+.016),r,tripod.brass,n=16)
        k.shaft((98.45,y,1.09),(98.464,y,1.41),.008,wood,n=13)
        k.shaft((98.45,y-.016,1.47),(98.45,y+.016,1.47),.023,ink,n=16)
    k.box((98.45,-14.92,.516),(.043,.417,.044),.006,wood,N=3)
    k.cord([(98.45,-15.11,.394),(98.474,-15.072,.572),(98.483,-14.994,.809),
            (98.486,-14.913,1.027),(98.479,-14.828,1.246),(98.432,-14.762,1.455)],
           .005,tripod.rubber,n=9,s=7)
    k.write(lib,'SM_OvenRail')


def build(lib,artist):
    pictures(lib,artist);roll(lib,artist);bed(lib);leaf(lib);rail(lib)


if __name__=='__main__':
    out,fonts=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False)
    a=Assets(out);build(a,paper.Paper(fonts));a.commit()
