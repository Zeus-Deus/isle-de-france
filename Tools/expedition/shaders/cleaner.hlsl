// Dielectric skin. The sheen is reflected scene light, not emission.
float3 pigment = Tissue.rgb;
Rough = Film;
Spec = .355+.095*(1.-saturate(Film*2.));
Nrm = float3(0.,0.,1.);
float2 footprint = fwidth(float2(62.*Rig.x,71.*Chart.y/2.88));
if (abs(Rig.y)<.5)
{
    float s = Rig.x;
    float z = (Chart.y-.5)/2.88;
    float mid = .016*smoothstep(.0,.09,s)-.014*smoothstep(.14,.55,s);
    float width = .009+.011*smoothstep(.0,.11,s)+.014*smoothstep(.27,.79,s);
    float border = abs(z-mid)-width+.00043*sin(132.*s+93.*z)+.00031*sin(209.*s-51.*z);
    float ink = 1.-smoothstep(-.0018,.0018,border);
    float blue = smoothstep(.08,.75,s);
    pigment = lerp(pigment,float3(.061,.48,.95),blue*(1.-smoothstep(.0,.016,border)));
    pigment = lerp(pigment,float3(.005,.011,.021),ink);
    // Scallops disappear before they alias. Relief stays in tangent space.
    float2 tile = float2(62.*s,71.*(z-.32*mid));
    float grain = saturate(1.-2.*max(footprint.x,footprint.y));
    tile.x += .5*floor(tile.y);
    float row = 2.*frac(tile.y)-1.;
    float arc = frac(tile.x+.31*row*row);
    float lip = smoothstep(.41,.78,arc)*(1.-smoothstep(.78,.97,arc));
    float amp = grain*smoothstep(.21,.25,s)*(1.-smoothstep(.75,.85,s));
    float tint = .65+.21*sin(tile.x*1.52+row*.14)+.14*sin(26.*z-19.*s);
    pigment *= 1.+amp*(lip-.34)*.112*tint;
    Rough -= .052*amp*lip;
    Nrm = normalize(float3((arc-.48)*.128*amp,row*.052*amp,1.));
    float lid = s-.207+.026*(z/.05)*(z/.05);
    pigment *= 1.-.41*(1.-smoothstep(.0,.004,abs(lid)))*(1.-smoothstep(.04,.056,abs(z)));
    float nostril = length(float2(s-.054,z-.021));
    pigment *= .42+.58*smoothstep(.0012,.0038,nostril);
    float jaw = z+.008*(1.-exp(-s/.021));
    float cleft = (1.-smoothstep(.0005,.0029,abs(jaw)))*(1.-smoothstep(.012,.065,s));
    return lerp(pigment,float3(.024,.012,.018),cleft);
}
return pigment;
