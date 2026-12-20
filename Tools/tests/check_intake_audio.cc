#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cmath>
#include <limits>
#if __has_include("IntakeAudio.h")
#include "IntakeAudio.h"
#endif

// Listen to the feed, the little struck reed and two different knockers.
// A short delivery does not sound the escape, a remote one is inaudible.
int main()
{
#if !__has_include("IntakeAudio.h")
    assert(false && "nothing carries through the two arches");
#else
    using namespace Lemuria;
    struct FRead {double L=0.,R=0.,Peak=0.,Early=0.,Middle=0.,Echo=0.,D=0.;int Cross=0;};
    auto Listen=[](float Distance,float Side,bool Flow,bool Drop,bool Bypass,int Printer)
    {
        FIntakeAudio A;
        FRead V;
        A.Aim(Distance,Side,Flow?1.:0.,Bypass);
        if(Drop)A.Land(Bypass);
        if(Printer>=0)A.Roll(Printer,Distance,Side);
        double Last=0.;
        for(int I=0;I<48000*2;++I)
        {
            auto P=A.Next();
            assert(std::isfinite(P.L+P.R) && std::max(std::abs(P.L),std::abs(P.R))<.43f);
            V.Peak=std::max(V.Peak,std::abs(double(P.L)));
            V.L+=P.L*P.L;V.R+=P.R*P.R;
            V.D=std::max(V.D,std::abs(Last-P.L));
            if(I<2400)V.Early+=P.L*P.L;
            if(I>6000 && I<11500)V.Middle+=P.L*P.L;
            if(I>9600 && I<18000)V.Echo+=P.L*P.L;
            if(Last<0. && P.L>=0. && I>2400 && I<9000)++V.Cross;
            Last=P.L;
        }
        A.Aim(100.,0.,0.,false);
        for(int I=0;I<48000*4;++I)A.Next();
        auto Tail=A.Next();assert(Tail.L==0.f && Tail.R==0.f);
        std::printf("intake stereo %.5f %.5f peak %.4f delta %.4f crossings %d late %.5f\n",V.L,V.R,V.Peak,V.D,V.Cross,V.Echo);
        return V;
    };
    const auto Far=Listen(42.,.4,true,true,true,0),Empty=Listen(.9,0.,false,false,false,-1);
    assert(!Empty.Peak && !Far.Peak);
    const auto Left=Listen(1.1,-.8,true,false,false,-1),Right=Listen(1.1,.8,true,false,false,-1);
    assert(Left.L>Right.L*2.7 && Right.R>Left.R*2.7 && Left.Peak>.008 && Left.D<.12);
    const auto Ward=Listen(1.,0.,false,true,true,-1),Brake=Listen(1.,0.,false,true,false,-1);
    assert(Ward.Early>.22 && Ward.Echo>.01 && Brake.Early>.22 && Brake.Echo>.01);
    assert(Ward.Cross>Brake.Cross+14 && Ward.D<.09 && Brake.D<.09);
    auto Quiet=Listen(10.,0.,false,true,true,-1);assert(Quiet.L>0. && Quiet.L<Ward.L*.14);
    auto Paper=Listen(.75,-.4,false,false,false,0),Carrier=Listen(.75,.4,false,false,false,1);
    assert(Paper.Early>.02 && Paper.Middle>.02 && Carrier.Early>.02 && Carrier.Middle>.02);
    assert(Paper.D<.13 && Carrier.D<.13 && Paper.L>Paper.R && Carrier.L<Carrier.R);
    auto Together=Listen(.27,-1.,true,true,false,0);assert(Together.D<.15);
    FIntakeAudio A;A.Aim(std::numeric_limits<float>::quiet_NaN(),.1f,.5f,true);A.Roll(0,-2.,.3f);A.Land(true);
    for(int I=0;I<9600;++I){auto S=A.Next();assert(!S.L && !S.R);}
#endif
}
