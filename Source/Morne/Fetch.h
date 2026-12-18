#pragma once
#include <cmath>
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace Lemuria
{
// Low-frequency displacement at the keel in world metres. Phases, crest
// envelope and wind steering follow waves.hlsl + depth.hlsl. The hull spans
// many capillaries. Leave centimetric wind noise, foam and its own wake out
// of the forcing; never use delayed GPU readbacks to steer the boat.
struct FFetch
{
    static constexpr int West=-800,South=-1056,Width=1088,Height=1120;
    const unsigned char* Map=nullptr;
    bool Bind(const unsigned char* Bytes,std::size_t Count)
    {
        Map=nullptr;
        constexpr std::int32_t Header[]={West,South,Width,Height};
        if(!Bytes || Count!=20+2*Width*Height || std::memcmp(Bytes,"CAP1",4) || std::memcmp(Bytes+4,Header,16))return false;
        Map=Bytes+20;return true;
    }
    static double Sat(double V){return std::clamp(V,0.,1.);}
    static double Ease(double A,double B,double V)
    {
        const double U=Sat((V-A)/(B-A));return U*U*(3.-2.*U);
    }
    static double Coast(double X)
    {
        using std::sin;using std::cos;
        const double U=sin(.009*X);
        return .64*sin(.163*X)+.29*sin(.39*X)+1.4*sin(.048*X)+.28*(cos(.071*X)-1.)+8.*U*U+.00019*X*X;
    }
    void Exposure(double X,double Y,double& Deep,double& Crest) const
    {
        const double U=X-West-.5,V=Y-South-.5;
        if(!Map || !(U>=0. && V>=0. && U<Width-1 && V<Height-1)){Deep=1.;Crest=0.;return;}
        const int I=int(U),J=int(V);const auto* P=Map+2*(J*Width+I);
        const auto Sample=[&](int K)
        {
            auto Pair=[&](int N){return P[N]+(P[N+2]-P[N])*(U-I);};
            const double A=Pair(K);
            return (A+(Pair(K+2*Width)-A)*(V-J))/255.;
        };
        const double R=Sample(0);Crest=Sample(1);Deep=Ease(11.9,27.,29.*R*R);
    }
    double operator()(double X,double Y,double T) const
    {
        using std::sin;using std::cos;
        const double CoastY=Coast(X);
        // Fixed point of y = along + coast(x)*(1-smooth(280,860,-along)).
        double Edge=Y-CoastY;
        if(Y<-200.)for(int I=0;I<5;++I)Edge=Y-CoastY*(1.-Ease(280.,860.,-Edge));
        Edge+=Ease(67.,197.,std::abs(X))*std::min(0.,-125.-Edge);
        const double Open=Ease(29.,101.,-Edge);
        double Deep=0.,Crest=0.;if(Open>0.)Exposure(X,Y,Deep,Crest);
        const double Bar=222.+16.*sin(.014*X)+32.*sin(.0035*X)+5.2*sin(.05*X);
        const double Front=(1.-Open)*(Bar+Edge)+Open*(37.-125.*Deep);
        const double Breaker=(1.-Open)*std::exp(-.0068*Front*Front)+Open*Crest;
        const double Offshore=(1.-Open)*(1.-Ease(-28.,-3.,Front))+Open*Deep;
        const double Veer=.71*sin(.324*Y+.251*X+.471*T)+.49*cos(.601*X-.12*Y-.63*T);
        const double Chop=.019*sin(.39*X+1.48*Y-3.46*T+.47*Veer)+.010*sin(-.88*X+2.71*Y-3.09*T-.72*Veer)
            +.006*sin(1.88*X+3.65*Y-4.43*T+.86*Veer)+.026*sin(-.153*X+.689*Y-2.08*T);
        double Z=(1.+1.91*Offshore)*Chop;
        if(Breaker>.0001)
        {
            const double Phase=.591*Front-1.94*T+.071*X+1.38*sin(.16*X+.19*T)+.24*Veer;
            const double Set=.58+.22*sin(.113*X+.47*T)+.2*cos(.25*X-.32*T);
            const double Interval=.317*X+.083*Front+.89*sin(.055*X-.219*T)-.42*T;
            const double Opening=.51+.29*sin(Interval)+.25*sin(.913*X-.122*Front+.73*T+.41*Veer)+.154*cos(.15*X+.14*Front-.515*T)+.14*(Set-.58);
            const double Breaking=Ease(.369,.78,Opening);
            const double Notch=.48+.31*sin(.14*X+.57*sin(.071*X)+.026*Front)+.245*cos(.373*X+.134*sin(.102*X)-.052*Front)+.092*sin(.88*X-.12*Front);
            const double Lip=Ease(.204,.53,Notch+.073*(Breaking-.5));
            Z+=Breaker*(.96+2.31*Breaking)*(.24+.76*Lip)*Chop;
            const double Cusp=.5+.5*sin(Phase);
            Z+=Breaker*(.13+.34*Set)*(Cusp*Cusp*Cusp*Cusp-.15)*(.527+1.04*Breaking)*(.23+.77*Lip);
            const double Head=.51+.29*sin(.187*X+.177*Front-.437*T+.48*Veer)+.235*cos(.524*X-.104*Front+.47*T)+.136*sin(.065*X+.74*T);
            const double Ridge=Ease(.19,.796,Head+.18*(Notch-.58));
            const double Roller=Breaker*Lip*Ease(.213,.89,Opening+.20*(Set-.5))*(.24+.995*Ridge);
            const double U=.5+.5*sin(Phase-.24-.193*sin(.362*X+.233*T)+.119*Veer),Lobe=U*U*U;
            Z+=Roller*(.476*Lobe*Lobe*(.72+.28*Set)-.085);
        }
        if(Front<0.)Z+=Ease(0.,19.,-Front)*(1.-Ease(545.,1140.,-Edge))*(
            .218*sin(.028*X+.062*Y-.816926*T)+.107*sin(-.079*X+.024*Y-.89998*T)+.116*sin(.011*X+.096*Y-.973613*T));
        if(Edge> -9.)
        {
            const double Reach=.65*sin(.58*X+.27*sin(X*1.1)+.93*T)+.31*sin(.82*X-1.42*T);
            const double Phase=T*1.62-.122*X+.49*sin(.283*X)+.16*Reach;
            const double Run=.064*sin(Phase)+.021*sin(1.79*Phase+.18*X)+.009*Reach;
            Z+=(Run-.828*Z)*Ease(-9.,-4.8,Edge);
        }
        if(Edge>-241.)
        {
            const double Shear=.47*sin(.206*X-.078*Y-.37*T)+.22*cos(-.063*X+.523*Y+.19*T);
            const double Weave=.51*Veer+.92*Shear;
            const double Packet=.021*sin(1.149*X+.421*Y-3.05595*T+.42*Shear+.67)
                +.017*sin(-.918*X+.665*Y-2.87992*T+.71*Weave+1.24)+.023*sin(-.344*X+1.9*Y-4.19184*T-.39*Veer+2.17);
            Z+=Packet*(.95-.26*Shear)*Ease(.058,.29,Z-.083*Edge)*Ease(.64,3.8,-Edge)*(1.-Ease(102.,241.,-Edge));
        }
        return Z;
    }
};
}
