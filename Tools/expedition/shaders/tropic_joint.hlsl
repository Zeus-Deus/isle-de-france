// Signed UV tract. Stroke: humerus, wrist, pronation (radians).
// Bearing: bank, gaze down, paired display. Wake: flutter, effort, beat.
// The two expressions use the same local rotations, including normals.
int tract = (int)round(abs(Rig.y));
float side = sign(Rig.y);
float reach = Rig.x;
float3 pivot = float3(0.,0.,0.);
float3 hinge = float3(0.,0.,0.);
float lift = 0., fold = 0., twist = 0., slew = 0.;
if(tract==5 || tract==6 || tract==9)
{
    pivot = float3(.6,3.8*side,1.3);
    hinge = float3(4.,22.*side,2.1);
    float hand = smoothstep(18.,26.,reach);
    lift = side*Stroke.x+.042*Bearing.x;
    fold = side*hand*Stroke.y;
    twist = hand*Stroke.z;
    slew = side*hand*max(0.,-Stroke.z)*.77;
}
else if(tract<=3)
{
    pivot = hinge = float3(7.5,0.,2.);
    lift = reach*.72*Bearing.x;
    twist = -reach*Bearing.y;
    slew = reach*(.29*Bearing.x+.028*sin(Wake.x));
}
else if(tract>=7)
{
    pivot = hinge = float3(-12.,0.,1.);
    float trail = tract==7 ? reach : .08*reach;
    float wave = Wake.x-5.8*trail+.28*side;
    lift = .22*Bearing.x+.17*trail*sin(wave);
    twist = .055+.15*Bearing.z+trail*(.062*sin(wave)+.038*Wake.y*sin(Wake.z-3.8*trail));
    slew = -.14*Bearing.x+trail*(.047*cos(wave)+.017*side);
}
float2 az = float2(cos(slew),sin(slew));
float2 ax = float2(cos(lift),sin(lift));
float2 wx = float2(cos(fold),sin(fold));
float2 wy = float2(cos(twist),sin(twist));
