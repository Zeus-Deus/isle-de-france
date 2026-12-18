#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Passage.h"
#if __has_include("Fetch.h")
#include "Fetch.h"
#endif
using namespace Lemuria;
int main(int argc,char** argv)
{
#if !__has_include("Fetch.h")
    (void)argc;(void)argv;std::fputs("boat has no matching wave sampler\n",stderr);return 1;
#else
    assert(argc>=3);std::ifstream File(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(File)),{}),Bands((std::istreambuf_iterator<char>(Sea)),{});
    FPilotChart C;assert(C.Bind(Bytes.data(),Bytes.size()));
    FFetch Wave;assert(!Wave.Bind(Bands.data(),Bands.size()-1));assert(Wave.Bind(Bands.data(),Bands.size()));
    for(int Rate:{15,24,28,60})for(int Day:{0,1,2})
    {
        FLaunchHull H;H.Rider=1.;H.AtX=-.085;H.AtY=.292;
        FPassage P; const double D=1./Rate;
        double Closest=10.,Arrive=-1.,Begin=0.,Home=-1.,Low=20.,High=-20.,Peak=0.,Heel=0.,Swell=0.,Sided=0.;
        for(int I=0;I<Rate*420;++I)
        {
            double T=I*D,Time=T+373.227*Day;
            if(I==Rate*3)P.Follow(H,true);
            if(Arrive>0. && Begin==0. && T-Arrive>4.){P.Follow(H,false);Begin=T;}
            if(I>=Rate*3)P.Step(H,C,D,Time,0.,0.);
            H.Float(Wave,Time,D);
            const double Gap=P.Clearance(H,C);Closest=std::min(Gap,Closest);
            Peak=std::max(Peak,std::abs(H.Pitch));Heel=std::max(Heel,std::abs(H.Roll));
            if(Gap<.012 || P.Struck){std::printf("contact %.4f at %.3f %.3f t=%.3f\n",Gap,H.X,H.Y,T);return 1;}
            if(T>1. && T<3.){Low=std::min(Low,H.Z);High=std::max(High,H.Z);}
            if(H.Y<-670.)Swell=std::max(Swell,std::abs(H.Z));
            const double Port=Wave(H.X-std::sin(H.Yaw)*.87,H.Y+std::cos(H.Yaw)*.87,Time);
            Sided=std::max(Sided,Port-H.Z-.87*H.Roll);
            assert(std::isfinite(H.Heave) && std::abs(H.Z)<.92 && std::abs(H.Roll)<.55 && std::abs(H.Pitch)<.42);
            if(!P.Guided && Arrive<0. && T>48.){Arrive=T;assert(std::hypot(H.X-FPassage::CutX,H.Y-FPassage::CutY)<4.4);}
            if(Begin>0 && !P.Guided){Home=T;break;}
        }
        std::printf("%dHz %d: out %.2f back %.2f, gap %.3f, shore stroke %.4f offing %.3f Max pitch %.3f heel %.3f reach %.3f\n",Rate,Day,Arrive,Home-Begin,Closest,High-Low,Swell,Peak,Heel,Sided);
        assert(Arrive>90 && Arrive<205 && Home>0. && Swell>.165 && High-Low>.004 && High-Low<.18 && Sided<.52);
        assert(std::hypot(H.X-41.,H.Y+12.)<2.1 && std::abs(H.Surge)<.44);
    }
#endif
}
