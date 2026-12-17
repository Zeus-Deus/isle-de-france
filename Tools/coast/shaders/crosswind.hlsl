// The longer, oblique group has a different dispersion time. It obscures
// the regular tile without translating the reflected sky over the water.
float2x2 crosswind=float2x2(.8628,.5056,-.5056,.8628);
float secondCycle=frac(.08293*Clock+.31)*256.;
float2 altP=fmod(floor(secondCycle)+float2(0.,1.),256.);
float2 offset=frac(mul(crosswind,WaveXY+float2(2.84,.981))*.1512)*(240./4096.);
float2 secondA=(float2(fmod(altP.x,16.),floor(altP.x/16.))*256.+8.)/4096.+offset;
float2 secondB=(float2(fmod(altP.y,16.),floor(altP.y/16.))*256.+8.)/4096.+offset;
float2 slA=Texture2DSampleLevel(Blades,BladesSampler,secondA,max(slopeLOD-.86,0.)).rg;
float2 slB=Texture2DSampleLevel(Blades,BladesSampler,secondB,max(slopeLOD-.86,0.)).rg;
float2 swellSlope=mul((lerp(slA,slB,frac(secondCycle))-.5)*.76,crosswind);
// Short diffracted waves running across the longer crests above the bank.
// This is below the bathymetry grid; carry *slope*, not another water
// mesh. The receiver queries the solar entry, not its own vertical foot.
// The fast component uses the gravity-wave approximation to dispersion.
float2x2 bankHeading=float2x2(.469472,-.882948,.882948,.469472);
float bankScale=1.38;
float bankTime=frac(.1468418*Clock+.791)*256.;
float2 bankPair=fmod(floor(bankTime)+float2(0.,1.),256.);
float2 bankXY=mul(bankHeading,WaveXY+float2(1.46,3.98));
float2 bankCurve=.047*sin(float2(.944*bankXY.y-1.42*bankXY.x,1.08*bankXY.x+.26*bankXY.y)+float2(.26,-.33)*Clock);
float2 bankUV=frac((bankXY+bankCurve)*(bankScale/3.))*(240./4096.);
float2 bankA=(float2(fmod(bankPair.x,16.),floor(bankPair.x/16.))*256.+8.)/4096.+bankUV;
float2 bankB=(float2(fmod(bankPair.y,16.),floor(bankPair.y/16.))*256.+8.)/4096.+bankUV;
float bankFoot=min(2.84,slopeLOD+.47);
float2 bankFirst=Texture2DSampleLevel(Blades,BladesSampler,bankA,bankFoot).rg;
float2 bankLast=Texture2DSampleLevel(Blades,BladesSampler,bankB,bankFoot).rg;
float2 bankSlope=mul((lerp(bankFirst,bankLast,frac(bankTime))-.5)*.76,bankHeading);
float fanWeight=smoothstep(.04,.21,packetDepth)*smoothstep(.65,2.38,-edge)*(1.-smoothstep(8.,19.,-edge));
float comb=smoothstep(-.42,.59,.63*sin(1.68*bankXY.x+1.23*bankXY.y-.71*Clock)+.47*cos(2.09*bankXY.y-.64*bankXY.x+.54*Clock));
float bankMix=fanWeight*(.52+.48*comb);
// End bank train