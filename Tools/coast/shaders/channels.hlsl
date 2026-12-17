// Local two-dimensional flow is a field in metres, not pictures. Read two
// cell-centred samples on neighbouring time slices. Clamp the bilinear footprint
// to the inside of a rectangle, even for derivatives and backwards traces.
struct FShoreChannel
{
    float Weight(float2 localXY)
    {
        return (1.-smoothstep(12.45,15.77,abs(localXY.x)))
            *smoothstep(-5.09,-2.62,localXY.y)*(1.-smoothstep(2.2,2.67,localXY.y));
    }
    float4 At(Texture2D Channels, SamplerState ChannelsSampler, float2 localXY, float seconds)
    {
        float phaseIndex=frac(seconds/24.)*512.;
        float2 bins=fmod(floor(phaseIndex)+float2(0.,1.),512.);
        float2 pixel=clamp((localXY+float2(16.,5.25))*16.,.501,float2(511.499,127.499));
        float2 pa=(float2(fmod(bins.x,16.),floor(bins.x/16.))*float2(512.,128.)+pixel)/float2(8192.,4096.);
        float2 pb=(float2(fmod(bins.y,16.),floor(bins.y/16.))*float2(512.,128.)+pixel)/float2(8192.,4096.);
        float4 a=Texture2DSampleLevel(Channels,ChannelsSampler,pa,0.);
        float4 b=Texture2DSampleLevel(Channels,ChannelsSampler,pb,0.);
        float4 reading=lerp(a,b,frac(phaseIndex));
        return float4((reading.r-.5)*.5,(reading.gb-.5)*4.,reading.a);
    }
};
FShoreChannel tideChart;
