"""A 27-frame waterproof survey outfit. The origin of the tripod is the
centre of its foot print. The body and glazed exit pupil belong at 1.36 m.
"""
from pathlib import Path
import numpy as np
from assets import block,mesh
from hardware import Kit

nickel=('999a8d',.29,.87,.31)
steel=('51575b',.34,.83,.3)
brass=('bc9554',.37,.82,.4)
rubber=('232522',.76,.045,.58)
sage=('50594e',.69,.06,.99)
coal=('303637',.34,.60,.33)
paint=('b4532c',.48,.14,.53)
cream=('e2d7b8',.72,0.,.39)
black=('131713',.73,.02,.28)
root=Path(__file__).parent

def metals(lib):
    lib.material('M_SurveyMetal',block('Salt bloom, worn corners and bead blast',(root/'shaders/metal.hlsl').read_text(),'Albedo Nrm Rough Spec Metal',TUV='UV',Finish='UV1',Tone='Vertex',Weave='Alpha',Grain='T_Patch',Cloth='T_StrideNormal'),instance=True)

def tripod(lib):
    k=Kit();z0=np.array([0.,0.,1.215]);R=np.random.default_rng(413)
    for i,angle in enumerate([4.,124.,244.]):
        a=np.deg2rad(angle);out=np.array([np.cos(a),np.sin(a),0]);across=np.array([-np.sin(a),np.cos(a),0]);up=np.array([0.,0.,1.])
        head=z0+out*.047;toe=out*.488-up*.193
        def along(t):return head*(1.-t)+toe*t
        k.shaft(toe,along(.905),.018,rubber,.022)
        k.shaft(along(.931),along(.497),.0137,nickel,n=24)
        k.shaft(along(.712),along(.208),.0165,coal,n=24)
        for side in (-1,1):
            v=side*across*.018
            k.shaft(along(.004)+v,along(.465)+v,.014,steel,.012,n=23)
            k.shaft(along(.036)+v,along(.043)+v,.0149,brass)
        for j,t in enumerate([.453,.706,.010]):
            o=along(t)
            b=len(k.parts);k.box(o,(.045,.074 if j!=1 else .043,.053),.007,rubber)
            k.box(o+out*.0215,(.011,.029,.041),.004,paint if j==0 else coal)
            k.turn(o,[0,17,angle],b)
            k.shaft(o-.041*across,o+.041*across,.007,steel)
            k.shaft(o+.039*across,o+.044*across,.008,nickel)
            k.shaft(o+out*.031,o+out*.037,.004,nickel)
        k.shaft(along(.245),[0,0,.84],.008,steel)
        k.shaft(along(.108),along(.139),.033,paint,n=32)
        k.shaft(along(.125),along(.129),.034,cream,n=32)
        # Two scuffed feet, and soil sunk through each rubber ferrule.
        for t in (.818,.842,.903):k.shaft(along(t),along(t+.004),.015,steel)
    k.shaft([0,0,.807],[0,0,1.323],.017,steel,n=31)
    k.shaft([0,0,.818],[0,0,.871],.025,rubber,n=37)
    for z,r,h,col in [(1.165,.039,.011,steel),(1.177,.056,.044,coal),(1.222,.041,.046,steel),(1.271,.037,.021,rubber),(1.291,.036,.007,paint),(1.298,.033,.011,brass)]:
        k.shaft([0,0,z],[0,0,z+h],r,col,n=80,grip=.03)
    k.box((0,0,1.315),(.072,.101,.017),.004,coal)
    k.shaft([0,-.076,1.254],[0,-.014,1.254],.005,nickel)
    k.shaft([0,-.078,1.254],[0,-.049,1.254],.014,black,n=60,grip=.067)
    # Plumb strap, salt-bleached canvas with two eyelets.
    k.cord([[.035,.04,1.182],[.036,.025,1.117],[.023,.065,1.045],[-.016,.087,.966],[-.028,.127,.919],[-.031,.134,.865]],.0062,paint,width=.29)
    for z in [1.223,1.238,1.262]:k.shaft([0,0,z],[0,0,z+.0008],.042,brass)
    k.write(lib,'SM_PhotoStand')

def camera(lib):
    k=Kit()
    k.box((0,.005,-.001),(.053,.151,.074),.009,rubber)
    k.box((.012,.063,-.004),(.082,.036,.069),.011,black)
    k.box((-.003,0.,.031),(.058,.142,.017),.005,steel)
    k.box((-.003,0.,-.032),(.058,.142,.014),.004,coal)
    k.box((0,-.008,.041),(.049,.058,.027),.007,coal)
    # Viewfinder, smoked glass, raised rubber cup and polished bevels.
    for x,w,h,r,c in [(-.03,.044,.035,.005,coal),(-.035,.05,.038,.007,black),(-.039,.042,.030,.006,rubber),(-.043,.031,.019,.002,steel),(-.046,.028,.016,.002,('152933',.118,.57,.18))]:
        k.box((x,-.008,.039),(.007,w,h),r,c)
    k.box((-.029,-.007,-.008),(.008,.102,.051),.003,coal)
    k.box((-.034,-.007,-.008),(.003,.084,.043),.001,black)
    k.box((-.0355,-.007,-.008),(.002,.079,.04),.001,('273a3f',.141,.51,.06))
    # Shutter and exposure dials with distinct ribs, a worn witness mark.
    for i,(x,y,z,r,h) in enumerate([(-.006,-.051,.039,.014,.013),(0,.045,.039,.015,.008),(.026,.061,.029,.009,.009)]):
        k.shaft([x,y,z],[x,y,z+h],r,rubber if i==0 else nickel,n=100,grip=.047)
        k.shaft([x,y,z+h],[x,y,z+h+.0012],r*.83,steel if i!=2 else paint,n=41)
        if i==2:continue
        for a in range(20):
            d=np.pi*.1*a;v=np.array([np.sin(d),np.cos(d),0]);o=np.array([x,y,z+h+.0014]);
            k.shaft(o+v*r*.49,o+v*r*(.84 if not a%4 else .94),.00031,cream if a else paint,n=7)
    for s in (-1,1):
        k.shaft([0,s*.077,.018],[0,s*.084,.018],.0042,nickel)
        k.cord([[.002,s*.08,.018],[-.008,s*.086,.008],[-.004,s*.082,-.006],[-.003,s*.081,-.057],[.003,s*.085,-.136],[.016,s*.063,-.225],[.016,0,-.258]],.0054,sage,width=.22)
        for z in (-.032,.03):k.shaft([-.032,s*.058,z],[-.033,s*.058,z],.0017,nickel)
    for i in range(4):
        k.shaft([-.027,.061,.016-i*.011],[-.031,.061,.016-i*.011],.0035,coal if i else paint,n=15)
    # Telescoping barrel; blackened helicoid and brass witness stripe.
    for i,(x,r,h,col) in enumerate([(.022,.038,.011,steel),(.033,.035,.008,nickel),(.041,.037,.021,black),(.062,.036,.013,coal),(.075,.035,.002,brass),(.077,.037,.036,rubber),(.113,.036,.007,coal),(.12,.037,.002,paint),(.122,.038,.013,black)]):
        k.shaft([x,-.008,0],[x+h,-.008,0],r,col,n=184,grip=.028 if i in (2,5) else .0)
    k.lathe([0,-.008,0],[1,0,0],[(.133,.033),(.137,.033),(.139,.031),(.139,.029),(.135,.028),(.135,.025)],steel,72)
    k.lathe([0,-.008,0],[1,0,0],[(.136,.027),(.137,.02),(.138,.009),(.1382,.00001)],('294348',.105,.62,.045),80)
    k.write(lib,'SM_TransitSight')
