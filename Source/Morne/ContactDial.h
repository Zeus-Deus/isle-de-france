#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
// A contact recorder clipped to the dry return. The first, light pattern
// conducts along its clamp. A heavier response arrives from beyond the bars.
struct FContactDial
{
    static constexpr int Length=437760;
    bool Heard=false;
    double Quiet=0.;
    bool Settle(double Dt,double X,double Y,double Dot,bool Dry,bool Still)
    {
        const double DX=X-101.237129409,DY=Y-6.278723439;
        const double Distance=std::hypot(DX,DY);
        // Project the bezel normal onto the survey plan. The lower walk
        // comes within earshot behind the grate, never in front of it.
        const bool Front=-.908890790*DX-.312956196*DY>0.;
        if(Distance>5. || !Dry)Heard=false;
        if(!Dry || !Still || !Front || Heard || Distance>2.3 || Dot<.82 || !(Dt>0.))
        {
            Quiet=0.;return false;
        }
        Quiet+=std::min(.09,Dt);
        if(Quiet<.74)return false;
        Heard=true;Quiet=0.;return true;
    }
    // All three sounds share a sample clock. A short overlapping tail
    // is part of the room response, not a second copy of the same event.
    static int Frame(int At,int Slot)
    {
        constexpr int Start[]={0,117120,245760};
        const int Offset=At-Start[Slot];
        return Offset>=0 && Offset<192000 ? Slot*192000+Offset : -1;
    }
    static double Angle(int At)
    {
        if(At<0 || At>=Length)return -48.;
        constexpr double Contact[]={.222,.463,1.203,2.601,2.896,3.719};
        constexpr double Throw[]={36.,30.,41.,59.,65.,82.};
        double Rise=0.;
        for(int I=0;I<6;++I)
        {
            const double T=(At/48000.-Contact[I])/(I<3?.041:.053);
            if(T>0.)Rise+=Throw[I]*T*std::exp(1.-T);
        }
        return std::min(48.,Rise-48.);
    }
};
}
