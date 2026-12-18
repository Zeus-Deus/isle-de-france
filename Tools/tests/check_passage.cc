#include <cassert>
#include <cstdio>
#include <cmath>
#include <fstream>
#include <vector>
#include "PilotChart.h"
#include "LaunchHull.h"
#if __has_include("Passage.h")
#include "Passage.h"
#endif
using namespace Lemuria;
int main(int argc,char** argv)
{
#if !__has_include("Passage.h")
    (void)argc;(void)argv;std::fputs("no navigable bearing or grounding protection\n",stderr);return 1;
#else
    assert(argc>=2);std::ifstream File(argv[1],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(File)),{});
    FPilotChart C;assert(C.Bind(Bytes.data(),Bytes.size()));
    for(int Rate:{15,20,24,28,40,60,90,120,165})for(int Variant:{0,1,2})
    {
        FLaunchHull H;H.Rider=1.;H.AtX=-.085;H.AtY=.292;
        FPassage P; const double D=1./Rate;
        double Closest=10.,Fastest=0.,Arrive=-1.,Begin=0.,Home=-1.;
        bool SawCurrent=false,Manual=false;
        for(int I=0;I<Rate*470;++I)
        {
            double T=I*D;
            if(I==0)P.Follow(H,true);
            if(Variant && I==Rate*37)P.Cancel();
            if(Variant && I==Rate*41)P.Follow(H,true);
            if(Arrive>0. && Home<0. && Begin==0. && T-Arrive>3.){P.Follow(H,false);Begin=T;}
            double Gas=0.,Wheel=0.;
            if(Variant && T>=37. && T<41.) {Gas=.88;Wheel=Variant==1?.81:-.72;Manual=true;assert(!P.Guided);}
            P.Step(H,C,D,T,Gas,Wheel);
            H.Float([](double,double,double){return 0.;},T,D);
            SawCurrent|=std::abs(P.CurrentY)>.028;
            assert(std::abs(H.Roll)<.23 && std::abs(H.Pitch)<.17 && H.Z<.2);
            const double Gap=P.Clearance(H,C);Closest=std::min(Gap,Closest);Fastest=std::max(Fastest,H.Surge);
            if(Gap<.012 || P.Struck){std::printf("contact %.4f at %.3f %.3f t=%.3f\n",Gap,H.X,H.Y,T);return 1;}
            if(argc>2 && Rate==28 && !Variant && I%5==0)std::printf("p %.2f %.3f %.3f %.4f %.3f %.3f %.3f %.3f %d\n",T,H.X,H.Y,H.Yaw,H.Surge,Gap,H.Z,H.Pitch,P.Leg);
            if(!P.Guided && Arrive<0. && T>48.)
            {
                Arrive=T;assert(std::hypot(H.X-FPassage::CutX,H.Y-FPassage::CutY)<4.4);
                assert(H.Distance>850. && H.Distance<1200. && std::abs(H.Surge)<.62);
            }
            if(Begin>0 && !P.Guided){Home=T;break;}
        }
        std::printf("%dHz %d: out %.2f, back %.2f, dist %.2f, speed %.2f, gap %.3f, mooring %.3f %.3f %.2f\n",Rate,Variant,Arrive,Home-Begin,H.Distance,Fastest,Closest,H.X,H.Y,H.Yaw*57.29578);
        assert(Arrive>90 && Arrive<199 && Home>0. && Fastest>7.5 && SawCurrent && (!Variant || Manual));
        assert(std::hypot(H.X-41.,H.Y+12.)<2.1 && std::abs(H.Surge)<.44);
        assert(std::cos(H.Yaw-2.827433388230814)>.88 && H.Distance>1700. && H.Distance<2290.);
        const double Port=C.Depth(H.X-.52*std::cos(H.Yaw)+1.69*std::sin(H.Yaw),H.Y-.52*std::sin(H.Yaw)-1.69*std::cos(H.Yaw));
        assert(Port>.56 && Port<.86);
    }
    FLaunchHull H;FPassage P;H.Yaw=1.57079633;
    for(int i=0;i<28*9;++i)P.Step(H,C,1./28,i/28.,1.,0.);
    assert(H.Y<-1.7 && P.Clearance(H,C)>.008 && std::abs(H.Surge)<.6);
    double A=H.Y;for(int i=0;i<28*6;++i)P.Step(H,C,1./28,i/28.,-1.,0.);
    assert(H.Y<A-2.5);
#endif
}
