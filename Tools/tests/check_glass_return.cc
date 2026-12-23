// Interrupted walks from both sides of the old inlet. A position in the
// market must not pick up a return through the tunnel on the other side.
#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

int main(int argc,char** argv)
{
    assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    FLaunchHull Hull;const auto B=FWeir::Berth();Hull.X=B.X;Hull.Y=B.Y;
    using Row=FGlassRow;
    int Trips=0;
    for(int Rate:{15,37,60,101})for(bool Drained:{false,true})
    {
        Map.Branch={true,Drained,true,true,true};
        const double H=float(1./Rate);
        auto Join=[&](double X,double Y,bool Home,bool Rescue=false)
        {
            FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
            Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
            FSwimmer S;S.Active=S.Equipped=true;const double Gas=Rescue?.21:.73;S.Reserve=Gas;
            const auto Place=FWeir::World(X,Y);S.X=Place.X;S.Y=Place.Y;
            S.Z=FWeir::Level+Map.WalkEye(X,Y,-1.90);
            auto At=[&](){return FWeir::Local(S.X,S.Y);};
            auto Eye=[&](){return S.Z-FWeir::Level;};
            assert(Map.Free(At().X,At().Y,Eye(),true,Court.Gate));
            auto Rejoin=[&]()
            {
                Court.Laden=true;assert(!Court.Guide(S,Home,Map.Branch));Court.Laden=false;
                assert(Court.Guide(S,Home,Map.Branch));
                if(Home && At().Y>4.58 && At().X<=101.82)
                    assert(Court.Target==FRefuge::Last-1 && "back on the old quay");
                else assert(Court.Target>FRefuge::Last && "the inland street is not the tide tunnel");
                assert(Court.TurnCount<=int(sizeof(Court.Turns)/sizeof(Court.Turns[0])));
                for(int N=0;N<Court.TurnCount;++N)
                {
                    const auto M=Court.Turns[N];
                    assert(Map.Free(M.X,M.Y,M.Z,true,Court.Gate));
                }
            };
            if(!Rescue)Rejoin();
            bool Sill=false,Flight=false,Crossed=false;
            int Quiet=0;
            for(int I=0;I<Rate*221;++I)
            {
                const auto Old=S;
                const bool Cut=!Rescue && (I==Rate || I==Rate*8 || I==Rate*19 || I==Rate*53 || I==Rate*91);
                const auto View=Court.Step(S,Map,C,Waves,Hull,I*H,H,Cut?.13:0.,0.,false,false,true,true);
                assert(Court.Inside && Court.Standing() && !Court.Resealing && !S.Wet && S.Reserve==Gas);
                assert(std::isfinite(View.Pitch+View.Yaw) && std::abs(S.Z-Old.Z)<H*.61);
                const double Travel=std::hypot(S.X-Old.X,S.Y-Old.Y);
                assert(Travel<H*1.08 && S.Clear>1.36 && S.Clear<1.88);
                const auto A=At();
                assert(Map.Free(A.X,A.Y,Eye(),true,Court.Gate));
                if(A.Y> -10.50 && A.Y< -10.30 && Eye()<0.)Sill=true;
                if(A.Y>1. && A.X>108.85)Flight=true;
                if(A.X>102.2 && A.X<102.9 && A.Y> -8.)
                {
                    assert(std::abs(A.Y-(Drained?-2.:-6.32))<.32);Crossed=true;
                }
                if(Home && A.X<90. && A.Y>4.58)
                {
                    assert(Crossed && Flight && (Sill || Y> -10.5) && Eye()>1.82 && Court.Following());
                    ++Trips;return;
                }
                if(!Home && !Court.Following() && !Cut)
                {
                    assert(std::hypot(A.X-Row::Junction,A.Y-Row::Street)<.11 && Eye()>1.82);
                    ++Trips;return;
                }
                if(Cut)
                {
                    assert(!Court.Following());
                    if(!Home && std::hypot(A.X-Row::Junction,A.Y-Row::Street)<.11){++Trips;return;}
                    Rejoin();
                }
                Quiet=Travel<.000001?Quiet+1:0;
                if(Quiet>5*Rate)break;
            }
            const auto A=At();
            std::fprintf(stderr,"%d Hz from %.4f,%.4f stopped at %.5f,%.5f (%.4f), goal %d\n",Rate,X,Y,A.X,A.Y,Eye(),Court.Target);
            assert(false && "guided walk stalled");
        };
        Join(23.61,-11.85,true);Join(40.,-10.10,true,true);
        for(double X:{27.39,28.18,29.03,32.75,52.8,55.19,56.9})
            for(double Y:{-13.99,-11.72,-10.22,-9.99})Join(X,Y,true);
        for(double X:{75.81,77.09,80.22,81.92,83.03,97.16,98.05})
            for(double Y:{-13.63,-15.52})Join(X,Y,true);
        for(double X:{Row::Kitchen,Row::DryWest,Row::DryEast})
            for(double D:{-.23,.23})Join(X+D,-12.83,true);
        for(bool Back:{false,true})
        {
            Join(104.7,-9.97,Back);Join(104.5,-11.18,Back);
            Join(109.53,-13.36,Back);Join(109.87,-13.22,Back);
            Join(101.34,-13.33,Back);
            for(double D:{-.136,.136})
            {
                for(double X=104.51;X<=109.85;X+=.44)Join(X,Row::Out+D,Back);
                for(double X=100.91;X<=109.85;X+=.44)Join(X,Row::In+D,Back);
            }
        }
        Join(105.06,-2.22,false);
        std::printf("%d Hz %s: %d cumulative rejoined walks and rescues\n",Rate,Drained?"low":"upper",Trips);
    }
    assert(Trips>1200);
}
