// Feed the same convex areas to both the walkers and the art clearance test.
#include "RowPath.h"
#include "Overhang.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

int main(int argc,char** argv)
{
    assert(argc==5);
    using G=FGlassRow;
    using P=FRowPath::FPlace;
    std::ifstream File(argv[1],std::ios::binary);
    std::vector<unsigned char> Bytes(std::istreambuf_iterator<char>(File),{});
    FOverhang Map;FSluice Gate;
    assert(Map.Bind(Bytes.data(),Bytes.size()));
    const auto Clear=[&](P V){return Map.Free(V.X,V.Y,G::EyeAt(V.X,V.Y),true,Gate);};
    FRowPath Walk;
    assert(!Walk.Find({32.,-11.},FRowPath::Entry) && !Walk.Size);
    assert(!Walk.Find({97.74,-14.35},{105.,G::Divider}) && !Walk.Size);
    assert(!Walk.Find(FRowPath::Sill,{NAN,-12.}) && !Walk.Size);
    int N=0,Trips=0;
    for(auto Rect:G::Strips)
    {
        std::printf("area %.8f %.8f %.8f %.8f\n",Rect.Left,Rect.Right,Rect.Low,Rect.High);
        for(double X:{Rect.Left,(Rect.Left+Rect.Right)*.5,Rect.Right})
        for(double Y:{Rect.Low,(Rect.Low+Rect.High)*.5,Rect.High})
        {
            for(int Missing:{0,1,2,3,4})
            {
                Map.Branch={Missing!=1,false,Missing!=2,Missing!=3,Missing!=4};
                // The north tip of the sill lies in the existing washhouse.
                if(Y<FFreightStair::SouthEnd || X<102.22)assert(Clear({X,Y})==!Missing);
            }
            Map.Branch={true,false,true,true,true};
            assert(Clear({X,Y}));
            for(auto Goal:FRowPath::Doors)
            {
                P At{X,Y};
                assert(Walk.Find(At,Goal) && Walk.Size>0 && Walk.Size<=FRowPath::Count+1);
                for(int I=0;I<Walk.Size;++I)
                {
                    const auto End=Walk.Stops[I];
                    assert(At.Areas()&End.Areas());
                    const int Cuts=1+int(At.Distance(End)/.05);
                    for(int J=1;J<Cuts;++J)
                    {
                        const double T=double(J)/Cuts;
                        assert(Clear({At.X+T*(End.X-At.X),At.Y+T*(End.Y-At.Y)}));
                    }
                    At=End;
                }
                assert(At.Distance(Goal)<.00001);
                ++Trips;
            }
            ++N;
        }
    }
    assert(N==180 && Trips==3780);
    std::printf("%d origins, %d paths through shared doors\n",N,Trips);
}
