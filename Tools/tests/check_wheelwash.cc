#include <cassert>
#include <cmath>
#include <cstdio>
#include <algorithm>
#if __has_include("Wheelwash.h")
#include "Wheelwash.h"
#endif
int main()
{
#if !__has_include("Wheelwash.h")
    std::fputs("no wave remaining in world space after a turn\n",stderr);return 1;
#else
    for(int Rate:{15,28,60})
    {
        Lemuria::FWheelwash Sea;double Dt=1./Rate,X=34.,Y=-8.84,T=0.;
        for(int i=0;i<Rate*2;++i)Sea.Step(X,Y,0.,0.,0.,0.,Dt);
        assert(!Sea.Alive());double MaxH=0.,Foam=0.,Port=0.,Star=0.,Scar=0.;
        for(int i=0;i<Rate*6;++i)
        {
            T+=Dt;double Yaw=std::max(0.,T-4.)*.52;
            X+=Dt*8.*std::cos(Yaw);Y+=Dt*8.*std::sin(Yaw);
            Sea.Step(X,Y,Yaw,8.,.78,.11,Dt);
            if(i==Rate*3)
            {
                for(int j=-36;j<=36;++j)
                {
                    const auto P=Sea.At(X-6.,Y+.15*j);
                    MaxH=std::max(MaxH,std::abs(double(P.Height)));Foam+=P.Foam;
                    if(j<0)Port+=std::abs(P.Height);
                    if(j>0)Star+=std::abs(P.Height);
                }
            }
        }
        for(int i=0;i<60;++i)Scar+=Sea.At(54.+.2*i,-8.84).Foam;
        std::printf("%dHz peak %.4f, aeration %.3f, port %.3f starboard %.3f scar %.3f\n",Rate,MaxH,Foam,Port,Star,Scar);
        assert(Sea.Alive() && MaxH>.008 && MaxH<.23 && Foam>1. && Star>.04 && Port>.04 && Scar>1.);
        for(int i=0;i<Rate*26;++i)Sea.Step(X,Y,1.04,0.,0.,0.,Dt);
        assert(!Sea.Alive());
        Sea.Step(X,Y,1.,3.,1.,0.,Dt);Sea.Reset();assert(!Sea.Alive());
    }
#endif
}
