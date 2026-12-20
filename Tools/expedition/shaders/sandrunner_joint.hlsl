// UV1 is discrete per rigid element. Resolve the SAME rotations in both
// stages: WPO does not by itself move the shading normal. Units are mm.
int part = int(floor(Rig.y+.5));
float3 pivot = float3(0.,0.,0.);
float3 shift = float3(0.,0.,part==0 ? 0. : Heave);
float3 axis = float3(0.,0.,1.);
float angle = 0.;
float blade = 0.;
float3 hinge = float3(0.,0.,0.);
if (part>=2 && part<10)
{
    int leg = part-2;
    int pair = leg%4;
    float3 hip=0., knee=0., foot=0.;
    // @legs
    float side = leg<4 ? -1. : 1.;
    hip.x*=side; knee.x*=side; foot.x*=side;
    float3 reach=leg==0?Toe0.rgb:leg==1?Toe1.rgb:leg==2?Toe2.rgb:leg==3?Toe3.rgb:
                 leg==4?Toe4.rgb:leg==5?Toe5.rgb:leg==6?Toe6.rgb:Toe7.rgb;
    float3 lineOfPull=foot+reach-hip-shift;
    float span=length(lineOfPull);
    float3 along=lineOfPull/span;
    float3 thigh=knee-hip;
    float3 shin=foot-knee;
    float rise2=dot(thigh,thigh);
    float station=(span*span+rise2-dot(shin,shin))/(2.*span);
    float3 bow=normalize(thigh-along*dot(thigh,along));
    float3 bent=along*station+bow*sqrt(max(.001,rise2-station*station));
    bool distal=Rig.x>.5;
    float3 rest=normalize(distal ? shin : thigh);
    float3 now=normalize(distal ? lineOfPull-bent : bent);
    float3 turn=cross(rest,now);
    float sine=length(turn);
    axis=turn/max(1.e-7,sine);
    angle=atan2(sine,dot(rest,now));
    // Anchor distal plates at the planted tip even at extension limit.
    if (distal) { pivot=foot; shift=reach; }
    else pivot=hip;
}
else if (part==10 || part==11)
{
    float side=part==10 ? -1. : 1.;
    pivot=float3(4.*side,16.,22.);
    axis=float3(0.,1.,0.);
    angle=side*(.057*sin(Breath*.5+side)+.13*Rake-.054*Alert);
}
else if (part==12 || part==13)
{
    float side=part==12 ? -1. : 1.;
    pivot=float3(side,18.,21.);
    angle=side*(.26*sin(Breath*3.+side)+.2*Grip);
    if (Rig.x>.5)
    {
        // Paired mouth combs fan against the inner rim as the claw comes up.
        pivot=float3(4.6*side,18.3,17.);
        angle=side*(.056*sin(3.*Breath+side)-.24*Grip*(1.-Rake));
    }
}
else if (part>=14)
{
    bool minor=part>=16;
    hinge=minor?float3(-11.,24.,15.):float3(10.,24.,16.);
    blade=part==17 ? .233*Grip : (part==15 ? -.091*Grip : 0.);
    pivot=float3(minor?-12.:12.,10.,16.);
    axis=float3(1.,0.,0.);
    angle=minor ? -.68*Rake+.325*Grip*(1.-Rake) : .113*Alert+.04*sin(Breath);
    if (minor) shift.y-=4.15*Grip*(1.-Rake);
}
