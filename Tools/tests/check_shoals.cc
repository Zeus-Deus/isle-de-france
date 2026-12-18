#include <cassert>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "Crew.h"
using namespace Lemuria;
int main(int argc,char** argv)
{
    assert(argc>=3 && argc<=5);std::ifstream File(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(File)),{}),Bands((std::istreambuf_iterator<char>(Sea)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(Bytes.data(),Bytes.size()) && Waves.Bind(Bands.data(),Bands.size()));
    // Both chart bindings are non-owning. Keep the rock field through the last turn.
    std::vector<unsigned char> Ridge;
    const bool Long=argc>3 && std::string(argv[argc-1])=="long";
    if(argc-int(Long)>3)
    {
        assert(argc-int(Long)==4);
        std::ifstream Rock(argv[3],std::ios::binary);
        Ridge.assign(std::istreambuf_iterator<char>(Rock),{});
        assert(C.BindRocks(Ridge.data(),Ridge.size()));
    }
    const int Rate=Long?24:28;int All=0,Bad=0;
    const std::vector<double> Turns=Long?std::vector<double>{-1.,-.76,-.55,-.35,-.18,-.045,.0,.08,.23,.47,.70,.9,1.}:std::vector<double>{-.9,-.31,0.,.15,.84};
    const std::vector<double> Pauses=Long?std::vector<double>{1.,2.,3.,4.,5.,6.,7.,8.}:std::vector<double>{0.,1.4,2.8,4.2,6.};
    for(double Steering:Turns)for(double Wait:Pauses){
        double T=0.,D=1./Rate;FCrew P;auto& H=P.Hull;
        P.State=FCrew::EState::Helm;P.Fold=1.;P.X=-8.5;P.Y=29.2;H.Rider=1.;
        double Min=1.e6;bool Struck=false,Auto=false;
        for(int I=0;I<Rate*85;++I)
        {
            T=I*D;
            if(!Auto && T>=Wait){P.Guide(true);Auto=true;}
            P.Tick(C,Waves,Long?T+333.421+3.1*Steering+Wait*3.911:T+28.6,D,Auto?0.:1.,Auto?0.:Steering,true);
            if(P.Pass.Struck && Auto)Struck=true;
            Min=std::min(Min,P.Pass.Clearance(H,C));
            if(H.Y< -72.)break;
        }
        ++All;if(Struck || H.Y>=-72 || Min<.012){++Bad;std::printf("near bank: rudder %+.2f for %.1fs, closest %.3f, end %.2f %.2f\n",Steering,Wait,Min,H.X,H.Y);}
    }
    std::printf("%d of %d off course\n",Bad,All);return Bad?1:0;
}
