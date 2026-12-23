"""Generate printed artwork with the game's own reference plates. Font binaries
and photographs do not need to be installed in the player or UE editor."""
from pathlib import Path
import hashlib,sys,requests
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
from functools import lru_cache
import numpy as np
import cv2

FONTS={
 'pencil':('kalam/Kalam-Regular.ttf','57cecb63d4608019371954274ae1d8c397764debd5b19d4a33c1efa4dc923c0b'),
 'type':('courierprime/CourierPrime-Regular.ttf','72f793376f8e2841656bf21d77a5de010f2929bd6956a22ee848ad0c7eb978af'),
 'bold':('courierprime/CourierPrime-Bold.ttf','ff1f38786c849d1c41fa8e447960abdb2bd75fdfb0cfcdeb524fad65a5af3638'),
 'hand':('caveat/Caveat%5Bwght%5D.ttf','0bdb6b660482d31531b3945849fba5916b3ef8695da7024a9e6b9ee3c4157988')}

def acquire(d):
    root=Path(d);root.mkdir(exist_ok=True,parents=True)
    for path,digest in FONTS.values():
        file=root/path.replace('/','_').replace('%5B','').replace('%5D','')
        if not file.exists():
            r=requests.get('https://raw.githubusercontent.com/google/fonts/main/ofl/'+path,timeout=25)
            r.raise_for_status();assert hashlib.sha256(r.content).hexdigest()==digest
            file.write_bytes(r.content)
        assert hashlib.sha256(file.read_bytes()).hexdigest()==digest
    return root

def balance(lines,font,width):
    """Fit the same type and line count, favouring phrase boundaries."""
    words=' '.join(lines).split();n=len(words)
    # Work backwards so a full line never strands the last word. Leave
    # feathering on the right; these are slips, not justified columns.
    @lru_cache(None)
    def wrap(i,rows):
        if not rows:return (0.,[]) if i==n else (float('inf'),[])
        best=(float('inf'),[])
        for j in range(i+1,n-rows+2):
            line=' '.join(words[i:j]);span=font.getlength(line)/width
            if span>1.:break
            cost,tail=wrap(j,rows-1)
            cost+=(1.-span)**2
            if j<n:
                if words[j-1].lower() in ('a','an','i','the','my','of','to','her','our'):cost+=.094
                if line.endswith(('.',',','?')):cost-=.067
            if cost<best[0]:best=(cost,[line,*tail])
        return best
    result=wrap(0,len(lines))[1]
    assert len(result)==len(lines) and ' '.join(result)==' '.join(lines)
    return result


INK='#23363d';RUST='#963a29';SOFT='#48545a';BLUE='#24455a'
class Paper:
    def __init__(self,dir):
        self.dir=acquire(dir);self.r=np.random.default_rng(413)
    @lru_cache(maxsize=42)
    def font(self,name,size):
        file=self.dir/FONTS[name][0].replace('/','_').replace('%5B','').replace('%5D','')
        font=ImageFont.truetype(str(file),size)
        if name=='hand':font.set_variation_by_axes([638])
        return font
    def line(self,x,y,text,size,face='pencil',color=INK,anchor='lt',fit=None):
        f=self.font(face,size)
        if fit is not None:
            while f.getlength(text)>fit:size-=1;f=self.font(face,size)
        self.d.text((x,y),text,font=f,anchor=anchor,fill=color)
    def rule(self,x,y,end,c=INK,w=2):self.d.line((x,y,end,y),fill=c,width=w)
    def scratch(self,coords,c=RUST,w=4):
        from scipy.interpolate import CubicSpline
        seq=CubicSpline(np.arange(len(coords)),coords)(np.linspace(0,len(coords)-1,len(coords)*15))
        self.d.line([tuple(x)for x in seq+self.r.normal(0,.63,seq.shape)],fill=c,width=w,joint='curve')
    def print(self,photo,x,y,w,h,angle,legend):
        from PIL import ImageOps
        plate=ImageOps.fit(photo.convert('RGB'),(w,h),method=Image.Resampling.LANCZOS)
        plate=ImageEnhance.Color(plate).enhance(.58)
        image=Image.new('RGB',(w+48,h+108),'#f4eedc');image.paste(plate,(24,24))
        d=ImageDraw.Draw(image);d.text((24,h+43),legend,font=self.font('bold',32),fill=SOFT)
        image=image.convert('RGBA').rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)
        mask=image.getchannel(3);shadow=mask.filter(ImageFilter.GaussianBlur(8)).point(lambda a:int(a*.34))
        self.page.paste('#483521',(x+5,y+6,x+5+mask.width,y+6+mask.height),shadow)
        self.page.paste(image,(x,y),mask)
    def spread(self,i,photo):
        self.page=Image.new('RGB',(2048,1280),'#e1d7bc');self.d=d=ImageDraw.Draw(self.page)
        d.rectangle((19,22,1016,1260),fill='#e8dfc7');d.rectangle((1030,22,2028,1260),fill='#e9e1ca')
        for x in range(1084,1998,39):d.line((x,40,x,1238),fill='#dcd7c2',width=2)
        for y in range(58,1250,39):d.line((1050,y,2014,y),fill='#d8d6bf',width=2)
        for x in (94,1116):
            self.rule(x,151,x+832,SOFT,3)
        self.line(96,85,'LE MORNE   /   FIELD FILE',43,'bold')
        self.line(922,84,f'0{i+1}',43,'bold',RUST,'rt')
        self.line(1116,84,['PRIVATE      /    N. L.','CONTROL  A   /    SHORE','TRANSECT     /    WEST','CONTROL  B   /    SPUR'][i],41,'bold')
        if i==0:
            self.print(photo[0],76,202,795,508,3.8,'06  /  ADA     •     WEST SHORE')
            self.line(148,888,'ADA   /   MISSING AT SEA',51,'bold',RUST,fit=792)
            self.line(153,987,'Three months. Still no word.',62,'pencil',INK,fit=785)
            self.line(153,1096,'LAB COPY     /     REJECT: FLARE',43,'bold',RUST,fit=778)
            # Keep the weathering stream stable across the other three spreads.
            d.line([(602,1154),(701,1145),(849,1147),(877,1148)],fill=RUST,width=6)
            rows=['You developed the last roll', 'your sister ever sent us.', 'Look at your red pencil.', 'You crossed out the clear one too.', '', 'Before I seal the archive,', 'recreate her two photographs.', 'Start at the orange tripod', 'by the water.']
            for j,text in enumerate(rows):self.line(1105+(j%3)*4,205+86*j,text,70,'hand',BLUE,fit=825 if j<5 else 756)
            self.scratch([(1437,534),(1587,529),(1747,532)],BLUE)
            self.line(1690,1010,'Noémie',82,'hand',BLUE,'rt')
        elif i==1:
            self.print(photo[1],80,200,807,490,-3,'A  /  REF 17      28 mm')
            self.line(223,920,'A    WATERLINE',58,'bold')
            self.line(272,1015,'The reef looks flat.',61,'pencil',INK,fit=687)
            self.line(274,1108,'No clear view from here.',61,'pencil',INK,fit=683)
            d.rounded_rectangle((167,1175,232,1234),radius=6,outline=SOFT,width=3)
            self.line(200,1189,'E',46,'bold',SOFT,'mt')
            self.line(277,1178,'Crouch at the gate. Watch the tin.',53,'hand',BLUE,fit=638)
            for j,text in enumerate(['Stand behind the camera.', 'Sight along the white water.', 'Hold the horizon level', 'and trip the shutter.', '', 'Then turn inland.', 'Look for the low gate', 'between the palms.']):self.line(1118,238+91*j,text,60,'pencil',INK,fit=804)
            self.line(1120,1045,'Bring both frames back.',69,'hand',RUST,fit=795)
        elif i==2:
            self.print(photo[2],71,220,820,519,1.8,'B  /  SPUR     •     FRAME  24')
            self.line(215,928,'Wait for the sand to part.',74,'hand',BLUE,fit=725)
            self.line(250,1054,'Then take the picture.',62,'pencil',INK,fit=692)
            # This is an equipment sketch, not a navigation map of the real site.
            self.route()
        else:
            self.print(photo[3],64,189,800,540,-2.8,'25    /    NEGATIVE    •    HOLD')
            self.line(243,930,'FLARE  /  REJECT',57,'bold',RUST)
            self.scratch([(87,999),(385,974),(671,930),(743,913)],RUST,8)
            self.line(284,1070,'I was wrong.',85,'hand',BLUE)
            for j,text in enumerate(['The sun moved.', 'The opening didn’t.', 'Foam went right over it.', '', 'She went back alone.', '', 'My wing is by the vane.', 'Find 26 on the launch.', 'What did she see?']):self.line(1110,222+92*j,text,63,'pencil',BLUE,fit=815 if j<7 else 722)
        for j in range(14):
            y=98+j*81;d.ellipse((1015,y,1032,y+22),fill='#765334');d.line((1023,y+1,1024,y+38),fill='#b38d58',width=7)
        self.rule(1110,1150,1953,SOFT,2)
        self.line(1110,1174,'J FIELD SET   E TURN PAGE   N FOLD',41,'bold',INK,fit=787)
        if i:self.line(1110,1217,['','A  /  LOW WATER','ROUTE  /  NOT TO SCALE','NEXT  /  SURVEY LAUNCH'][i],27,'bold',SOFT)
        return self.weather(self.page)
    def route(self):
        path=[(1398,973),(1519,866),(1432,777),(1387,682),(1524,603),(1447,495),(1527,420),(1463,336)]
        for k in range(5):
            self.scratch([(1100,941+24*k),(1269,951+23*k),(1401,992+23*k),(1669,930+21*k),(1970,979+26*k)],'#78887f',2)
        for j in range(8):
            self.scratch([(1104,352+27*j),(1245,324+29*j),(1409,295+25*j),(1562,312+22*j),(1712,257+25*j),(1949,258+17*j)],'#ad9974',2)
        self.scratch(path,RUST,6)
        for n,(x,y) in enumerate(path):
            if n in [0,2,4,5,7]:
                self.d.ellipse((x-11,y-11,x+11,y+11),fill=RUST)
                self.d.ellipse((x-6,y-6,x+6,y+6),fill='#ede2c5')
        for x,y,t in [(1486,965,'A   beach'),(1494,759,'gate'),(1560,564,'dry wash'),(1090,466,'three ropes'),(1507,344,'B   shoulder')]:self.line(x,y,t,67,'hand',INK)
        self.line(1115,205,'Follow the orange ties.',65,'hand',BLUE,fit=822)
    def weather(self,im):
        # Avoid procedural tea-staining. Only the exposed edges absorb spray.
        a=np.array(im,dtype='f');h,w=a.shape[:2];y,x=np.indices((h,w),dtype='f')
        def field(n):return cv2.resize(self.r.standard_normal((n,n*2),dtype='f'),(w,h),interpolation=cv2.INTER_CUBIC)
        seep=np.exp(-np.minimum.reduce([x,y,w-x,h-y])/67.)*(.92+.19*field(22))
        crease=np.exp(-abs(x-w*.5)/29.)*.22
        grain=field(17)*.009+field(54)*.007+self.r.normal(0,.018,(h,w)).astype('f')
        a*=1.-(seep*.17+crease-grain)[...,None]*[.74,.90,1.3]
        for j in range(4):
            x0=self.r.integers(10,w-10);y0=self.r.choice([self.r.integers(0,104),self.r.integers(h-100,h)])
            mark=np.exp(-((np.hypot(x-x0,y-y0)-self.r.integers(21,83)+field(27)*5.)/6.)**2)
            a-=mark[...,None]*np.array([6,9,16])
        return Image.fromarray(np.uint8(np.clip(a,0,254)))
