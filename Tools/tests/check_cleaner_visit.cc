// Read the actual motions rather than a phase flag. On the old shoal,
// no small fish ever ranges along a posed surgeonfish's upper flank.
#include "Visitors.h"
#include "Garden.h"
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;
using P=FVisitors::FPoint;
using S=FVisitors::FSighting;

// Keep this test runnable against the original public shoal too.
template<class T> auto Extra(const T& V,int) -> decltype(&V.Station.Cleaner) { return &V.Station.Cleaner; }
template<class T> const S* Extra(const T&,long) { return nullptr; }
static P Centre(const S& A) { return {A.X,A.Y,A.Z}; }
static P Local(const S& A,P W)
{
    const double Rad=.017453292519943295;
    P Q=W-Centre(A);
    for (double Angle : {-A.Yaw*Rad,A.Pitch*Rad,A.Roll*Rad})
    {
        const double C=std::cos(Angle),D=std::sin(Angle);
        Q={Q.Z,Q.X*C-Q.Y*D,Q.X*D+Q.Y*C};
    }
    return Q*(1./(.17*A.Scale));
}
int main(int argc,char** argv)
{
    if (argc!=4) return 2;
    auto Read=[](const char* File)
    {
        std::ifstream F(File,std::ios::binary);
        return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});
    };
    const auto Bed=Read(argv[1]),Plants=Read(argv[2]),Stone=Read(argv[3]);
    FPilotChart Chart;
    FGarden Garden;
    if (!Chart.Bind(Bed.data(),Bed.size()) || !Chart.BindRocks(Stone.data(),Stone.size()) ||
        !Garden.Load(Plants.data(),Plants.size(),Chart)) return 2;
    for (int Hz : {15,30,60,120})
    {
        FVisitors V;
        double Longest=0.,Hold=0.,Lo=1.,Hi=-1.;
        for (int Frame=0;Frame<Hz*90;++Frame)
        {
            V.Tick(Chart,1./Hz,{}, {-414.,-568.,0.},false);
            bool Seen=false;
            for (int I=V.School;I<V.Turtle;++I)
            {
                const S& A=V.Swarm[I];
                if (A.Pitch<12.) continue;
                for (int J=0;J<=V.School;++J)
                {
                    const S* B=J<V.School ? &V.Swarm[J] : Extra(V,0);
                    if (!B || (Centre(*B)-Centre(A)).Sq()>.12*.12) continue;
                    const double Pitch=B->Pitch*.017453292519943295,Yaw=B->Yaw*.017453292519943295;
                    const P Axis{std::cos(Pitch)*std::cos(Yaw),std::cos(Pitch)*std::sin(Yaw),std::sin(Pitch)};
                    const P Tip=Local(A,Centre(*B)+Axis*((J<V.School ? .13 : .041)*B->Scale));
                    if (Tip.X<.074 || Tip.X>.245 || Tip.Z<.039 || Tip.Z>.121 || Tip.Y<.066 || Tip.Y>.12) continue;
                    Seen=true;
                    Lo=std::min(Lo,Tip.X); Hi=std::max(Hi,Tip.X);
                }
            }
            Hold=Seen ? Hold+1./Hz : 0.;
            Longest=std::max(Longest,Hold);
        }
        std::printf("%d Hz: continuous inspection %.3fs, upper flank span %.4f client lengths\n",Hz,Longest,std::max(0.,Hi-Lo));
        if (Longest<1.6 || Hi-Lo<.074) return 1;
    }
}
