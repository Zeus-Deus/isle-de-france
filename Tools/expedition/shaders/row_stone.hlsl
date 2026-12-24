// The street is above the last wet course. The cellars and the pavement
// here share mineral stock, not the tide mark of the pressure court.
float3 p=Point*.01-Station;
float2 plan=float2(-.92718385*p.x-.37460659*p.y,.37460659*p.x-.92718385*p.y);
float3 face=Parameters.TangentToWorld[2];
float3 mask=pow(abs(face),5.);
mask/=max(.001,mask.x+mask.y+mask.z);
float basalt=1.-step(.2,Family);
float clay=step(.4,Family);
float slip=step(.6,Family);
float lime=(1.-clay)*(1.-basalt);
float3 q=p*(.73+.39*(1.-basalt));
float2 a=q.zy*float2(-.87,1.08)+float2(.37,.54);
float2 b=q.xz*float2(1.02,-.94)+float2(.68,.21);
float2 c=q.xy*float2(.85,.96)+float2(.16,.44);
// One scan cannot repeat from block to block. Read it twice, the second
// time turned and at another scale, and let slow patches choose between them.
float2 where=float2(p.x*.31-p.y*.27+.19*p.z,p.z*.43+p.x*.11+p.y*.17);
float4 patchy=Texture2DSample(Flecks,FlecksSampler,where*.29+float2(.13,.71));
float other=smoothstep(.44,.56,patchy.g+.22*(patchy.r-.5));
float2 a2=float2(.819*a.x+.574*a.y,-.574*a.x+.819*a.y)*.637+float2(.29,.83);
float2 b2=float2(.819*b.x+.574*b.y,-.574*b.x+.819*b.y)*.637+float2(.29,.83);
float2 c2=float2(.819*c.x+.574*c.y,-.574*c.x+.819*c.y)*.637+float2(.29,.83);
float4 rock=lerp(Texture2DSample(Lava,LavaSampler,a)*mask.x+Texture2DSample(Lava,LavaSampler,b)*mask.y+Texture2DSample(Lava,LavaSampler,c)*mask.z,
                 Texture2DSample(Lava,LavaSampler,a2)*mask.x+Texture2DSample(Lava,LavaSampler,b2)*mask.y+Texture2DSample(Lava,LavaSampler,c2)*mask.z,other);
// Dolerite is a seamless cut face, darker than the shore flows. Bring its
// mean to the pigment these blocks were balanced on and open the contrast.
rock.rgb=max(0.,float3(.093,.0665,.0371)+(rock.rgb-float3(.0436,.0345,.0255))*float3(3.4,3.1,2.3));
float2 nx=2.*Texture2DSample(LavaN,LavaNSampler,a).rg-1.;
float2 nxt=2.*Texture2DSample(LavaN,LavaNSampler,a2).rg-1.;
nx=lerp(nx,float2(.819*nxt.x-.574*nxt.y,.574*nxt.x+.819*nxt.y),other);
float2 ny=2.*Texture2DSample(LavaN,LavaNSampler,b).rg-1.;
float2 nyt=2.*Texture2DSample(LavaN,LavaNSampler,b2).rg-1.;
ny=lerp(ny,float2(.819*nyt.x-.574*nyt.y,.574*nyt.x+.819*nyt.y),other);
float2 nz=2.*Texture2DSample(LavaN,LavaNSampler,c).rg-1.;
float2 nzt=2.*Texture2DSample(LavaN,LavaNSampler,c2).rg-1.;
nz=lerp(nz,float2(.819*nzt.x-.574*nzt.y,.574*nzt.x+.819*nzt.y),other);
// Some courses were dressed better than others.
float struck=lerp(.42,1.,smoothstep(.36,.62,patchy.b));
float3 relief=mask.x*float3(0.,nx.y,-nx.x)+mask.y*float3(ny.x,0.,-ny.y)+mask.z*float3(nz,0.);
float2 slope=float2(dot(relief,Parameters.TangentToWorld[0]),dot(relief,Parameters.TangentToWorld[1]));
float4 pore=Texture2DSample(Flecks,FlecksSampler,Seat*float2(3.21,4.33));
float4 ash=Texture2DSample(Flecks,FlecksSampler,float2(.096*plan.x+.073*plan.y,.22*p.z+.11*plan.y));
float4 mark=Texture2DSample(Flecks,FlecksSampler,float2(.86*plan.x+.45*plan.y,.14*p.z)+ash.gb*.088);
float2 grain=Texture2DSample(SandN,SandNSampler,Seat*4.63).rg*2.-1.;
float traffic=min(abs(plan.y+11.85),lerp(2.,abs(plan.y+13.54),1.-smoothstep(56.,58.,plan.x)));
float crossRoute=min(abs(plan.x-34.63),abs(plan.x-46.19));
float threshold=min(abs(plan.x-79.48),abs(plan.x-97.74));
traffic=min(traffic,min(crossRoute,threshold+max(0.,plan.y+11.85)));
float wear=(1.-smoothstep(.19,.81,traffic+.17*(ash.g-.5)))*saturate(face.z)*saturate(2.-3.*p.z);
float glazed=saturate(clay+slip);
// Water finds the bed joints. It leaves iron or lime there and carries a
// little down the block below, so a stain has a source and a direction.
// These are the courses wall() lays, in hall metres.
float upright=saturate(1.-1.6*abs(face.z));
float2 normal2=float2(-.92718385*face.x-.37460659*face.y,.37460659*face.x-.92718385*face.y);
float run=abs(normal2.y)>abs(normal2.x)?plan.x:plan.y+31.7;
float bed=p.z<.63?.63:p.z<1.065?1.065:p.z<1.211?1.211:p.z<1.77?1.77:p.z<2.38?2.38:2.705;
float below=max(0.,bed-p.z);
float4 spring=Texture2DSample(Flecks,FlecksSampler,float2(run*.113+bed*.371,bed*.617+.21));
float4 thread=Texture2DSample(Flecks,FlecksSampler,float2(run*1.31+.018*(ash.g-.5)+bed*.53,.09*p.z+bed*.29));
float4 hair=Texture2DSample(Flecks,FlecksSampler,float2(run*4.7+.05*(pore.r-.5),.21*p.z+bed*.83));
float wet=smoothstep(.55,.70,spring.r)*step(p.z,2.705);
float reach=.045+.50*smoothstep(.42,.72,thread.r)*smoothstep(.5,.8,spring.g+.25*spring.r);
float trail=smoothstep(.36,.62,.62*thread.g+.38*hair.r)*exp(-pow(below/reach,1.4));
float ferric=saturate(wet*(trail*.92+.55*exp(-below/.016))*(.72+.56*pore.b))*upright;
float crust=saturate(smoothstep(.61,.76,spring.b)*(1.-wet)*exp(-below/(.012+.10*smoothstep(.35,.8,thread.b)))*(.35+.6*hair.g+.4*pore.g))*step(p.z,2.705)*upright;
// Damp climbs out of the ground, further in some places than others, and
// leaves its salts where it dries. The market's island counters stay drier.
float above=p.z-.32;
float island=step(-11.3,plan.y)*step(plan.y,-10.6)*step(26.7,plan.x)*step(plan.x,57.6);
float4 soak=Texture2DSample(Flecks,FlecksSampler,float2(run*.089+.37,.058*p.z+.61));
float4 tide=Texture2DSample(Flecks,FlecksSampler,float2(run,p.z)*.55+float2(.23,.47));
// The lowest course is dark stone and hides it, so the edge has to stand on
// the pale blocks over that course for most of the wall.
float climb=(.50+.36*smoothstep(.34,.66,soak.r)+.14*(spring.g-.5))*(1.-.7*island);
// It gets further along a bed joint than through the block over it.
float seam=exp(-min(abs(p.z-.63),abs(p.z-1.065))/.03);
float edge=above+.20*(tide.r-.5)+.17*(tide.g-.5)+.10*(pore.g-.5)-.07*seam;
float damp=(1.-smoothstep(climb-.13,climb+.03,edge))*(.74+.26*exp(-above/.30))*upright*(1.-.8*glazed);
// Each drying leaves a thin brown line at the limit it reached.
float limit=exp(-pow(abs(edge-climb+.02)/.022,2.))*smoothstep(.36,.60,tide.b+.3*(pore.r-.5))*upright*(1.-glazed);
// The flags drink from the same ground. Follow the hall's two faces, then
// the narrower street's.
float inside=step(26.7,plan.x)*step(plan.x,57.6);
float near=min(plan.y-lerp(-12.934,-15.46,inside),lerp(-10.79,-9.489,inside)-plan.y);
float skirt=(1.-smoothstep(.02,.16+.34*soak.b+.20*(tide.r-.5),near+.12*(tide.g-.5)))*saturate(face.z)*step(p.z,.36);
// The porter carries water along the middle of the hall (PorterTask.h) and
// not all of it arrives. It gathers where the flags are worn low, with a
// damp margin round it. Out here a lamp can be seen in it; at the wall none can.
// market_spill.py bakes the hollows and closes the joints from the same map.
float pond=Texture2DSample(Spill,SpillSampler,clamp((plan-float2(42.,-14.5))/float2(13.,4.7),0.,.9999)).r;
float4 lap=Texture2DSample(Flecks,FlecksSampler,plan*1.7+float2(.41,.09));
float lane=step(42.,plan.x)*step(plan.x,55.)*step(-14.5,plan.y)*step(plan.y,-9.8)*step(.2,face.z)*step(p.z,.36);
// Metres in from the waterline, and out from it below nothing.
float shore=.24*(pond-.5)+.022*(lap.r-.5);
float spill=smoothstep(0.,.004,shore)*lane;
// The stone drinks a hand's breadth round it and dries in from the outside.
float margin=smoothstep(-.085,-.008,shore+.06*(pore.g-.5)+.05*(lap.g-.5))*lane;
damp=max(damp,max(.85*skirt,.62*margin));
// Water climbs the stone where it ends. That narrow bend is what catches a
// lamp from any side and draws the waterline. It leans in toward the pool.
float2 texel=float2(1./1024.,1./512.);
float2 seat=clamp((plan-float2(42.,-14.5))/float2(13.,4.7),0.,.9999);
float2 rise=float2(Texture2DSample(Spill,SpillSampler,seat+float2(texel.x,0.)).r-Texture2DSample(Spill,SpillSampler,seat-float2(texel.x,0.)).r,
                       Texture2DSample(Spill,SpillSampler,seat+float2(0.,texel.y)).r-Texture2DSample(Spill,SpillSampler,seat-float2(0.,texel.y)).r)/(2.*texel*float2(13.,4.7));
// Further off than a few metres it is finer than a pixel, and would crawl
// there as a dotted line. Spread it over the pixel and let it go. The stone
// holds the water higher in some places than in others.
float foot=fwidth(plan.x)+fwidth(plan.y);
float reachIn=max(.0066,1.2*foot);
float bend=exp(-pow((shore-.0062)/reachIn,2.))*(.0066/reachIn)*saturate(1.3-foot/.022)*lerp(.35,1.,smoothstep(.15,.85,.6*lap.b+.4*tide.g))*lane;
float2 inward=rise/max(length(rise),.001);
float2 lean=.24*bend*float2(-.92718385*inward.x+.37460659*inward.y,-.37460659*inward.x-.92718385*inward.y);
float salt=exp(-pow(abs(edge-climb-.065)/.062,2.))*smoothstep(.44,.60,.45*pore.b+.35*pore.g+.20*soak.g)*smoothstep(.45,.62,.6*soak.g+.4*tide.b)*upright*(1.-glazed);
float grime=max(exp(-max(0.,above)/(.022+.035*ash.g))*upright,.8*exp(-max(0.,near)/.03)*saturate(face.z)*step(p.z,.36));
// Point and chisel. One hand per course; the slow patches wear it away. The
// strokes come from a texture so they fade with distance and never shimmer.
float hand=frac(bed*7.31+.17)*2.-1.;
float2 blow=normalize(float2(.45+.35*hand,hand<0.?-1.:1.));
float2 onwall=float2(run,p.z)+.012*(ash.rg-.5);
// Short strokes, a hand long. Drawn out further they read as brushed fur.
float2 swing=float2(dot(onwall,blow)*.21,dot(onwall,float2(-blow.y,blow.x))*.92)+bed*float2(.31,.77);
float cutA=Texture2DSample(Flecks,FlecksSampler,swing).b;
float cutB=Texture2DSample(Flecks,FlecksSampler,swing+float2(0.,.0032)).b;
float2 tool=float2(cutA-.5,clamp((cutA-cutB)*3.4,-.5,.5));
float dressed=upright*(1.-glazed)*struck*(1.-.55*damp)*smoothstep(.20,.46,ash.b+.25*(patchy.r-.5));
float3 course=abs(normal2.y)>abs(normal2.x)?float3(-.92718385,-.37460659,0.):float3(.37460659,-.92718385,0.);
float3 across=course*-blow.y+float3(0.,0.,blow.x);
slope+=1.25*dressed*tool.y*float2(dot(across,Parameters.TangentToWorld[0]),dot(across,Parameters.TangentToWorld[1]));
// The same cut face again, close to, for somebody standing at the wall.
float close=dot(Texture2DSample(Lava,LavaSampler,float2(run,p.z)*4.3+bed).rgb,float3(.33,.34,.33))/.0345;
float rub=(1.-smoothstep(.04,.22,abs(p.z-1.168+.026*(pore.r-.5))))*clay;
float cracks=smoothstep(.58,.79,.43*mark.b+.57*pore.b);
float chipped=saturate(.89*cracks+.25*ash.r-.081);
float glaze=saturate((.27*clay+.59*slip+.19*rub)*(1.-.73*chipped));
float age=.80+.38*ash.b+.17*(pore.g-.5);
float3 clayFace=Source.rgb*age;
float3 pigment=lerp(clayFace,clayFace*clamp(.65+rock.rgb*2.9,.61,1.6),.61*basalt+.23*lime);
pigment*=lerp(float3(1.,1.,1.),float3(.88,.63,.39),ferric*(1.-.81*slip));
pigment=lerp(pigment,float3(.43,.40,.33),crust*.30*smoothstep(.45,.58,.6*pore.g+.4*tide.b)*(1.-slip));
pigment=lerp(pigment,float3(.358,.222,.134),.31*clay*chipped);
pigment*=lerp(1.,clamp(.55+.45*close,.62,1.42),.55*upright*(1.-glazed));
pigment*=1.+.20*dressed*tool.x;
pigment*=lerp(float3(1.,1.,1.),float3(.27,.29,.26),saturate(damp*1.05));
pigment*=lerp(float3(1.,1.,1.),float3(.66,.54,.42),limit*.7);
pigment=lerp(pigment,float3(.50,.48,.43),salt*.48);
pigment*=1.-.62*grime;
float flour=(1.-smoothstep(1.4,3.9,length(plan-float2(97.73,-14.45))))*saturate(face.z);
float dust=smoothstep(.44,.77,.56*ash.r+.44*pore.g)*flour;
pigment=lerp(pigment,float3(.60,.54,.39),dust*.21);
// Where the ground feeds it faster than it dries a film stands on the
// stone. It fills the grain and picks up the lamps, in broken patches.
float film=smoothstep(.42,.78,damp)*smoothstep(.36,.55,.55*soak.b+.45*tide.r+.10*(pore.g-.5))*(1.-salt);
// On the flags it lies in the low places along the wall, and lies level.
float pool=max(spill,smoothstep(.22,.55,skirt)*smoothstep(.47,.56,.60*soak.b+.30*tide.r+.10*pore.g));
film=max(film*(1.-saturate(face.z)),pool);
float lies=smoothstep(.2,.5,face.z);
float smoothness=(1.-.67*glaze-.28*wear)*(1.-lerp(.80,.985,lies)*film);
Nrm=normalize(float3((slope*struck*(.92-.58*lime-.74*clay)+.17*grain+.11*(pore.rg-.5))*smoothness,1.));
// Every flag is laid a little out of true. Standing water is not.
float3 level=float3(Parameters.TangentToWorld[0].z,Parameters.TangentToWorld[1].z,Parameters.TangentToWorld[2].z);
float3 brim=float3(dot(float3(lean,0.),Parameters.TangentToWorld[0]),dot(float3(lean,0.),Parameters.TangentToWorld[1]),0.);
Nrm=normalize(lerp(Nrm,level+float3(.004*(lap.rg-.5),0.)+brim,film*lies));
Rough=clamp(.75+.19*(rock.a-.52)+.088*(pore.b-.5)-.49*glaze-.188*wear-.083*rub+.071*dust-.30*damp+.06*salt,.147,.96);
Rough=lerp(Rough,lerp(.19,.022,lies),film);
Spec=clamp(.27+.13*glaze+.04*wear+.19*film,.24,.46);
// Standing water returns two parts in a hundred, half of what the wet wall
// does here. Any more lays the lit ceiling over the stone like mist.
Spec=lerp(Spec,.25,film*lies);
// The bend is no mirror: a lamp runs along it as a soft glint. Its image dies
// away over the last centimetre and a half instead of being torn off there.
Rough=max(Rough,.21*saturate(1.6*bend));
Rough=max(Rough,.16*(1.-smoothstep(.002,.016,shore))*film*lies*lane);
// Clear water is no darker than the soaked stone round it. Only the depth of
// a joint or a hollow takes a little more.
pigment*=1.-.10*film*lies;
Cavity=clamp(.93-.16*cracks-.063*max(-face.z,0.)+.075*(pore.g-.5),.55,1.);
return clamp(pigment*(1.-.085*wear-.18*cracks),.004,.76);
