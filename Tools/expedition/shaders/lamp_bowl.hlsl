// Glass under a flame. Each lamp hangs around the light it stands for; lit by
// that it is only a white shape. So nothing here answers to a light: what
// leaves the surface is written out, on the same scale as flame.hlsl.
// Part.x: nearness of a wick, 0 to .45. Part.y: height, foot to lip.
float3 n=normalize(Out);
float3 eye=normalize(Look);
float face=saturate(abs(dot(n,eye)));
float oil=step(Tint.b,.6);
float up=saturate(Part.y);
float near=saturate(Part.x/.45);
// Clear amber: the longer the way through the wall and the oil, the deeper
// and redder. Oil stands a little over half way up, with a bright meniscus.
float wet=1.-smoothstep(.60,.64,up);
float path=(.95+.75*wet)/(.30+.70*face);
float3 through=exp(-path*float3(.10,.62,2.10));
float line1=exp(-pow((up-.625)/.022,2.));
float3 amber=through*(20.+30.*up+46.*near*(.35+.65*up))+float3(30.,15.,3.5)*line1;
// Opal scatters: it is lit all through, most by the flames, least at the
// foot. Deep milk turns blue, so it darkens in colour and not to grey.
float3 opal=lerp(float3(.56,.80,1.),float3(.95,.99,1.),smoothstep(0.,.8,up))*(27.+14.*up+48.*near*(.22+.78*up))*(.68+.32*face);
float3 body=lerp(opal,amber,oil);
// Polished outside. It shows the dim hall and the next lamp either way along.
float3 back=reflect(-eye,n);
float along=abs(dot(back,normalize(float3(-.92718385,-.37460659,.06))));
float other=abs(dot(back,normalize(float3(-.92718385,-.37460659,-.06))));
float glint=pow(max(along,other),900.);
float sheen=.05*pow(max(along,other),40.);
float fres=.04+.96*pow(1.-face,5.);
// The hall in an amber wall comes back amber.
Glow=body*(1.-.6*fres)+lerp(float3(9.,8.,6.5),float3(9.,4.,.9),oil)*fres+float3(1.,.93,.80)*lerp(38.,120.,oil)*glint
    +lerp(float3(1.,.95,.86),float3(1.,.42,.07),oil)*120.*sheen;
Rough=.22;
Spec=.30;
return float3(.012,.011,.010);
