#include "Crew.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>

// Last two wet treads need more time than the dry inboard step. Measure
// the waist at the cylinder anchor using the actual driven crew phase.
int main(int argc,char** argv)
{
    using namespace Lemuria;
    assert(argc==4);
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);assert(F);return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});};
    auto Bed=File(argv[1]),Water=File(argv[2]),Stone=File(argv[3]);
    FPilotChart C;FFetch Waves;assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()) && Waves.Bind(Water.data(),Water.size()));
    auto Datum=[](double T)
    {
        const auto Seat=FChannel::Seat(T);
        const double A=FBoarding::Lean(T)*3.14159265358979/180.;
        return FBoarding::FToe{Seat.HipY-26.7*std::cos(A)-29.*std::sin(A),Seat.HipZ+26.7*std::sin(A)-29.*std::cos(A)};
    };
    for(int Rate:{15,24,28,40,60,90})
    {
        double Peak=0.,At=0.;
        FCrew P;P.Hull.X=-414.;P.Hull.Y=-568.;P.Hull.Yaw=-2.2;
        P.State=FCrew::EState::Deck;P.Hull.Rider=1.;P.Kit.Time=P.Kit.Aim=FOutfit::Length;
        P.X=-52.;P.Y=-30.;P.Z=16.5;assert(P.Leave(C));
        double T=0.;
        while(P.On() && T<8.)
        {
            const double Last=P.Tread;const auto A=Datum(Last);
            P.Tick(C,Waves,T,1./Rate,0.,0.,true);T+=1./Rate;
            const auto B=Datum(P.Tread);assert(P.Tread<=Last);
            if(Last<2.)
            {
                const double Pace=Rate*std::hypot(A.Y-B.Y,A.Z-B.Z);
                if(Pace>Peak){Peak=Pace;At=P.Tread;}
            }
        }
        std::printf("%d Hz, wet peak %.3f cm/s on tread %.3f at %.3f s\n",Rate,Peak,At,T);
        assert(!P.On() && P.Tread==0. && T>5.5 && T<6. && Peak<137.);
    }
}
