// Linear dry pigment is sculpted into the work. Alpha is a categorical
// tag, not porosity; do not blur adjacent stone and glaze into one finish.
float basalt=1.-step(.2,Family);
float ceramic=step(.4,Family)*(1.-step(.8,Family));
float slip=step(.6,Family)*ceramic;
float sand=step(.8,Family);
float3 p=Point*.01-Station;
float chain=-.92718385*p.x-.37460659*p.y;
float lateral=.37460659*p.x-.92718385*p.y;
float3 face=Parameters.TangentToWorld[2];
float3 blend=pow(abs(face),5.);
blend/=max(.001,blend.x+blend.y+blend.z);
// Broken trachytic grain across all block joints, plus a finer, local
// scratch field in the UV chart that stays put when a leaf is drawn.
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
float4 rock=lerp(Texture2DSample(Lava,LavaSampler,a)*blend.x+Texture2DSample(Lava,LavaSampler,b)*blend.y+Texture2DSample(Lava,LavaSampler,c)*blend.z,
                 Texture2DSample(Lava,LavaSampler,a2)*blend.x+Texture2DSample(Lava,LavaSampler,b2)*blend.y+Texture2DSample(Lava,LavaSampler,c2)*blend.z,other);
// Dolerite is a seamless cut face, darker than the shore flows. Bring its
// mean to the pigment these blocks were balanced on and open the contrast.
rock.rgb=max(0.,float3(.093,.0665,.0371)+(rock.rgb-float3(.0436,.0345,.0255))*float3(3.4,3.1,2.3));
float2 n1=2.*Texture2DSample(LavaN,LavaNSampler,a).rg-1.;
float2 n1t=2.*Texture2DSample(LavaN,LavaNSampler,a2).rg-1.;
n1=lerp(n1,float2(.819*n1t.x-.574*n1t.y,.574*n1t.x+.819*n1t.y),other);
float2 n2=2.*Texture2DSample(LavaN,LavaNSampler,b).rg-1.;
float2 n2t=2.*Texture2DSample(LavaN,LavaNSampler,b2).rg-1.;
n2=lerp(n2,float2(.819*n2t.x-.574*n2t.y,.574*n2t.x+.819*n2t.y),other);
float2 n3=2.*Texture2DSample(LavaN,LavaNSampler,c).rg-1.;
float2 n3t=2.*Texture2DSample(LavaN,LavaNSampler,c2).rg-1.;
n3=lerp(n3,float2(.819*n3t.x-.574*n3t.y,.574*n3t.x+.819*n3t.y),other);
// Some courses were dressed better than others.
float struck=lerp(.42,1.,smoothstep(.36,.62,patchy.b));
float3 dents=blend.x*float3(0.,n1.y,-n1.x)+blend.y*float3(n2.x,0.,-n2.y)+blend.z*float3(n3,0.);
float2 slope=float2(dot(dents,Parameters.TangentToWorld[0]),dot(dents,Parameters.TangentToWorld[1]));
float2 transport=float2(chain+.41*lateral-.71*p.z,lateral+.73*p.z);
float4 strata=Texture2DSample(Flecks,FlecksSampler,transport*.136);
float4 pits=Texture2DSample(Flecks,FlecksSampler,.54*transport+strata.bg*.009);
float4 fine=Texture2DSample(Flecks,FlecksSampler,Seat*float2(2.44,4.87));
// Runoff follows gravity on the piers. The cut faces weather differently
// to both the glazed liners and the long unworked flows at the mouth.
float dressed=(1.-basalt)*(1.-sand)*(1.-ceramic);
float2 washUV=float2(.74*chain+.85*lateral,p.z);
float4 rust=Texture2DSample(Flecks,FlecksSampler,washUV*float2(.37,.067)+.047*pits.gr);
float seep=smoothstep(.43,.64,.54*rust.g+.29*pits.r+.17*fine.g)*(1.-abs(face.z));
float breakUp=smoothstep(.33,.69,.32*strata.r+.45*pits.b+.23*rust.r);
float pockets=smoothstep(.51,.68,fine.r*.61+rust.b*.24+pits.r*.15);
float2 pores=2.*Texture2DSample(SandN,SandNSampler,Seat*3.82).rg-1.;
float polish=saturate(.34*ceramic+.43*slip+.13*face.z+.21*(fine.r-.5));
float ceiling=smoothstep(.15,.83,-face.z);
float deposition=smoothstep(.39,.71,face.z*.33+strata.g*.45+pits.b*.32)*(.35+.65*sand);
float waterMark=p.z-.19+.097*(pits.r-.5)+.047*(fine.r-.5);
float court=smoothstep(70.9,72.3,chain);
float soaked=lerp(1.,1.-smoothstep(-.095,.128,waterMark),court);
float splashes=smoothstep(.47,.73,.47*strata.b+.49*pits.g+.04*fine.r)*(1.-ceiling);
float wet=saturate(.2+.58*soaked+.38*splashes-.15*sand);
// Below the old chalk rim a film survives along the last few centimetres
// of the drawdown. It breaks first on the projecting, rougher grains.
float wickLine=p.z-.112+.048*(pits.r-.5)+.028*(fine.b-.5)+.026*(strata.g-.5);
float receding=court*(1.-smoothstep(85.91,86.23,chain))*smoothstep(-.095,-.018,p.z)*
               (1.-smoothstep(-.033,.048,wickLine))*(.69+.31*pits.g)*(1.-.75*sand)*(1.-ceiling);
float relief=(.79+.41*basalt)*(1.-.78*ceramic)*(1.-.77*sand);
float fresh=clamp(.65+3.1*dot(rock.rgb,float3(.3,.52,.18)),.64,1.57);
float3 core=Source.rgb*lerp(1.,fresh,.22+.52*basalt-.15*ceramic);
float3 oxide=lerp(float3(.81,.94,.96),float3(1.18,1.,.79),smoothstep(.26,.64,strata.r+.18*(pits.b-.5)));
float chalk=exp(-abs(waterMark)*37.)*court*(.22+.78*pits.g);
core*=lerp(oxide,1.,ceramic*.78)*(.87+.22*pits.r+.11*fine.g);
// Quarried faces vary from block to block; inside one block the bed is quiet.
core*=lerp(1.,lerp(.61,.87,dressed)+lerp(.82,.27,dressed)*breakUp,dressed+.63*basalt);
core*=1.-pockets*(.13*dressed+.24*basalt);
core*=lerp(1.,float3(.82,.56,.38),seep*(.38*basalt+.32*dressed));
core=lerp(core,float3(.46,.382,.246),.135*deposition+.28*chalk);
float cut=smoothstep(.56,.83,.62*pits.g+.38*fine.b);
float2 drySlope=slope*struck*relief+pores*(.17+.17*sand+.12*basalt)*(1.-polish*.76)+(fine.rg-.5)*(.08+.18*dressed);
Nrm=normalize(float3(drySlope*(1.-.35*receding),1.));
float wornRough=clamp(.66+.19*(rock.a-.51)+.14*sand-.26*wet-.19*polish+.11*cut+.13*(fine.b-.5)-.12*seep,.134,.93);
Rough=lerp(wornRough,.117+.056*cut,receding);
Spec=lerp(clamp(.29+.085*wet+.08*slip-.04*sand,.24,.49),.269,receding);
Cavity=clamp(.92+.15*(pits.g-.5)-.14*cut-.13*ceiling-.22*pockets*dressed,.48,1.);
return clamp(core*(1.-wet*(.21-.11*ceramic))*(.97+.08*fine.r)*(1.-receding*(.40-.17*ceramic)),.003,.82);
