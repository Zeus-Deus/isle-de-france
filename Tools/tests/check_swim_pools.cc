// Everywhere a swimmer can get to around the launch, the ladder can still be
// reached. Not "can move a metre": a pool among the rocks passes that and holds
// you all the same (it did, twice, on Dec 22).
// usage: check_swim_pools SLIP CAP ROCKS
#include "Swimmer.h"
#include "Tow.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;
static std::vector<unsigned char> Read(const char* P)
{
    std::ifstream F(P,std::ios::binary);return {std::istreambuf_iterator<char>(F),{}};
}
static bool Wade(FTow::FPoint P)
{
    const double X=P.X*100.,Y=P.Y*100.;
    if(X< -273. || X>405. || std::abs(Y)>155.)return true;
    if(X< -199.)return std::abs(Y)>52.;
    const double U=std::clamp((X-116.)/287.,0.,1.),Width=121.-U*U*94.;
    return std::abs(Y)>Width && !(Y<0. && std::abs(X+52.)<58. && Y> -150.);
}

int main(int argc,char** argv)
{
    assert(argc==4);
    const auto Bed=Read(argv[1]),Cap=Read(argv[2]),Rock=Read(argv[3]);
    FPilotChart C;const bool A=C.Bind(Bed.data(),Bed.size()),B=C.BindRocks(Rock.data(),Rock.size());assert(A && B);
    const double X0=24.,Y0=-24.,G=.05;const int W=560,H=420;
    bool Fine=true;
    for(double Turn:{0.,-.12,.12})for(double Slide:{0.,-.4,.4})
    {
        FLaunchHull Hull;Hull.X=41.+Slide;Hull.Y=-12.+.5*Slide;Hull.Yaw=2.827433+Turn;
        const auto At=[&](int I){return FTow::FPoint{X0+G*(I%W),Y0+G*(I/W)};};
        const auto Go=[&](int I,int J)
        {
            const auto P=At(I),Q=At(J);
            return FTow::Open(Hull,P.X,P.Y,Q.X,Q.Y) && Wade(FTow::Local(Hull,Q.X,Q.Y)) && C.SwimDepth(P.X,P.Y,Q.X,Q.Y,false)>.55;
        };
        std::vector<char> Reach(W*H,0),Home(W*H,0);std::vector<int> Q;
        const auto Fill=[&](std::vector<char>& Seen,bool Back)
        {
            for(std::size_t K=0;K<Q.size();++K)
                for(int DY=-1;DY<=1;++DY)for(int DX=-1;DX<=1;++DX)
                {
                    const int X=Q[K]%W+DX,Y=Q[K]/W+DY;if(X<0 || Y<0 || X>=W || Y>=H)continue;
                    const int J=Y*W+X;if(Seen[J] || !(Back?Go(J,Q[K]):Go(Q[K],J)))continue;
                    Seen[J]=1;Q.push_back(J);
                }
        };
        int Starts=0;
        for(int I=0;I<W*H;++I)
        {
            const auto P=At(I);const double D=C.Depth(P.X,P.Y);
            if(D<1.071 || D>=1.26 || !Wade(FTow::Local(Hull,P.X,P.Y)))continue;
            ++Starts;Reach[I]=1;Q.push_back(I);
        }
        Fill(Reach,false);Q.clear();
        for(int I=0;I<W*H;++I)
        {
            const auto L=FTow::Local(Hull,At(I).X,At(I).Y);
            if(std::hypot(L.X-FTow::Port.X,L.Y-FTow::Port.Y)<.2 && C.Depth(At(I).X,At(I).Y)>.55){Home[I]=1;Q.push_back(I);}
        }
        assert(!Q.empty());Fill(Home,true);
        int All=0,Held=0;FTow::FPoint Last{};
        for(int I=0;I<W*H;++I)if(Reach[I]){++All;if(!Home[I]){++Held;Last=At(I);}}
        std::printf("yaw %+.2f shift %+.1f: %d float off, %d places reached, %d cut off from the ladder (%.2f %.2f)\n",Turn,Slide,Starts,All,Held,Last.X,Last.Y);
        if(Turn==0. && Slide==0.)
        {
            const int I=int(std::lround((37.32-X0)/G))+W*int(std::lround((-10.06-Y0)/G));
            std::printf("  where I was held: reached %d, ladder %d\n",Reach[I],Home[I]);
        }
        Fine&=Starts>1000 && !Held;
    }
    // A grid can turn corners a swimmer cannot. Swim it: launch and rock at once,
    // with the real stroke, from every quarter metre around the hull.
    FFetch Waves;const bool Sea=Waves.Bind(Cap.data(),Cap.size());assert(Sea);
    FLaunchHull Hull;Hull.X=41.;Hull.Y=-12.;Hull.Yaw=2.827433;
    const auto Away=[&](double X,double Y,bool Dive)
    {
        double Best=0.;
        for(int K=0;K<16 && Best<2.;++K)
        {
            FSwimmer S;const double Way=K*.39269908169872414;
            if(!S.Enter(X,Y,.18,C.Depth(X,Y),false))return -1.;
            for(int I=0;I<60*5 && S.Active;++I)
            {
                S.ShoreFooting=C.Sand(S.X,S.Y)<.92;
                S.Move([&](double PX,double PY,double)
                {
                    if(!FTow::Open(Hull,S.X,S.Y,PX,PY) || !Wade(FTow::Local(Hull,PX,PY)))return -1.;
                    return C.SwimDepth(S.X,S.Y,PX,PY,S.Wet);
                },Waves,I/60.,1./60.,std::cos(Way),std::sin(Way),Dive && I<50?1.:0.,0.,true);
                assert(C.Depth(S.X,S.Y)>.55 && S.Z+C.Depth(S.X,S.Y)>.308 && "through a rock");
            }
            Best=std::max(Best,S.Active?std::hypot(S.X-X,S.Y-Y):2.);
        }
        return Best;
    };
    int Swum=0,Tight=0;double Least=9.;
    for(double Y=-17.;Y<-6.;Y+=.25)for(double X=33.;X<48.;X+=.25)
    {
        if(C.Depth(X,Y)<.97 || !Wade(FTow::Local(Hull,X,Y)))continue;
        for(bool Dive:{false,true}){const double Far=Away(X,Y,Dive);Least=std::min(Least,Far);++Swum;Tight+=Far<1.5;}
    }
    std::printf("swum from %d places around the launch, least way out %.2f m, %d held\n",Swum,Least,Tight);
    // Where the live game held me, to the centimetre.
    std::printf("from 37.312 -10.066: %.2f m\n",Away(37.312,-10.066,false));
    assert(Fine && "penned in");
    assert(Swum>2000 && !Tight && Away(37.312,-10.066,false)>1.5 && "held against the launch");
}
