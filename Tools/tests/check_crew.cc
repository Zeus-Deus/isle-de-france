#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#if __has_include("Crew.h")
#include "Crew.h"
#endif
int main(int argc,char** argv)
{
#if !__has_include("Crew.h")
    (void)argc;(void)argv;std::fputs("the skiff has no passenger or safe handback\n",stderr);return 1;
#else
    using namespace Lemuria;using E=FCrew::EState;
    assert(argc==3);std::ifstream File(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(File)),{}),Bands((std::istreambuf_iterator<char>(Sea)),{});
    FPilotChart C;assert(C.Bind(Bytes.data(),Bytes.size()));FFetch Waves;assert(Waves.Bind(Bands.data(),Bands.size()));
    for(int Rate:{15,24,28,60})for(int Plates:{0,2})
    {
        double T=0.,D=1./Rate;FCrew P;auto& H=P.Hull;
        auto Run=[&](double Seconds,double Forward=0.,double Right=0.,bool Here=true)
        {
            for(int I=0;I<std::round(Seconds*Rate);++I)
            {
                P.Tick(C,Waves,T,D,Forward,Right,Here);T+=D;
                assert(std::isfinite(P.X) && std::isfinite(P.Y) && !P.Pass.Struck);
                if(P.State!=E::Helm)assert(std::abs(H.Throttle)<.025);
                if(P.State==E::Deck)assert(FBoarding::Inside(P.X,P.Y));
                assert(std::abs(H.Roll)<.39 && std::abs(H.Pitch)<.24);
                if(P.Fold<.999)assert(std::abs(H.Prop)<.001 || !P.Running());
            }
        };
        Run(2.);assert(!P.On() && !P.Start() && !P.ReadCase(Plates) && !P.Guide(true));
        assert(!P.Board(0.,-180.,-75.) && !P.Board(-52.,-190.,-125.) && P.Board(-54.,-185.,-77.));
        Run(2.);assert(P.State==E::Ladder && H.Rider>.65 && H.Roll>0.);
        assert(!P.Start() && !P.ReadCase(Plates));Run(4.5);assert(P.State==E::Deck && !P.Running());
        assert(!P.ReadCase(Plates));Run(1.0,0.,-1.);assert(P.Y>=-39.);
        assert(P.Seek(FCrew::EStop::Case));Run(5.);assert(!P.Walking() && P.X>100. && P.Y< -18.);
        assert(P.ReadCase(Plates));assert(!P.ReadCase(Plates));Run(2.5);
        assert(P.Lid>.999 && P.Latches>.999 && P.Draw<.001 && !P.Bearing);
        assert(P.ReadCase(Plates));Run(2.5);assert(P.Draw>.999 && P.Bearing==(Plates==2));
        assert(P.ReadCase(Plates));Run(2.5);assert(P.Lid<.001 && P.Latches<.001 && P.Draw<.001);
        assert(P.Seek(FCrew::EStop::Wheel));Run(1.,-.6,0.);assert(!P.Walking());
        assert(P.Seek(FCrew::EStop::Wheel));Run(4.);assert(!P.Walking() && std::hypot(P.X+8.5,P.Y-29.2)<.1);
        assert(P.Start());Run(.9,1.);assert(H.Distance==0. && P.Fold<1.);
        Run(2.);assert(P.Running() && P.Fold>.999 && !P.Ashore(C));
        Run(2.8,1.,.15);assert(H.Distance>2. && H.Surge>1.);
        if(!Plates)
        {
            P.Suspend();Run(1.,1.,.7,false);assert(!P.Pass.Guided && H.Throttle==0.);
            Run(.6);assert(!P.Pass.Guided && H.Throttle==0.);assert(P.Stop());Run(6.);
            assert(P.State==E::Deck && !P.Running() && P.Fold==0.);continue;
        }
        assert(P.Guide(true));Run(9.);assert(P.Pass.Guided);Run(.5,0.,-.47);assert(!P.Pass.Guided);
        assert(P.Guide(true));Run(5.);P.Suspend();const double At=H.Distance;Run(1.8,1.,-1.,false);
        assert(H.Distance==At && !P.Pass.Guided && H.Throttle==0. && H.Wheel==0.);
        Run(.8);assert(H.Throttle==0. && !P.Pass.Guided);assert(P.Guide(true));
        double Max=0.;for(int i=0;i<Rate*212 && P.Pass.Guided;++i){Run(D);Max=std::max(Max,H.Surge);}
        assert(!P.Pass.Guided && std::hypot(H.X+445.,H.Y+761.)<4.4 && Max>8.);
        assert(P.Stop());Run(5.);assert(P.State==E::Deck && !P.Ashore(C));
        assert(P.Start());Run(3.);assert(P.Guide(false));
        for(int i=0;i<Rate*232 && P.Pass.Guided;++i)Run(D);
        assert(!P.Pass.Guided && std::hypot(H.X-41.,H.Y+12.)<2.1);
        assert(P.Stop());Run(5.);assert(P.State==E::Deck && P.Fold==0.);
        assert(P.Seek(FCrew::EStop::Rail));Run(3.);assert(!P.Walking() && P.Ashore(C));
        Run(6.);assert(!P.On() && H.Rider==0. && P.Bearing && H.Distance>1700.);
        std::printf("%dHz both ways %.2fm, %.1fs, helm %.2fm/s, ladder %.3fm\n",Rate,H.Distance,T,Max,-P.Sand*.01);
    }
#endif
}
