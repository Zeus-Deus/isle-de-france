#pragma once
#include <cmath>

namespace Lemuria
{
// Four independent packets. Contacts stay in surveyed metres as the
// swimmer moves on; a head turn, a breath or a pause is not a stroke.
struct FPoolWake
{
    struct FRing {double X=0.,Y=0.,Age=-1.;};
    FRing Rings[4];
    double LastX=0.,LastY=0.,Travel=0.;
    int Next=0;
    bool Joined=false;

    void Tick(double Dt,bool Inside,double X,double Y,double Eye)
    {
        if(!(Dt>0.))return;
        if(!Inside){*this=FPoolWake();return;}
        for(auto& R:Rings)if(R.Age>=0.)
        {
            R.Age+=Dt;
            if(R.Age>=1.63)R.Age=-1.;
        }
        const double DX=X-LastX,DY=Y-LastY,Step=std::hypot(DX,DY);
        LastX=X;LastY=Y;
        const bool Crossing=X>72. && X<85.94 && Eye>-.24 && Eye<1.63;
        if(!Joined || !Crossing || Step>.28 || Dt>.22)
        {
            Joined=Crossing;Travel=0.;return;
        }
        if(Step<.035*Dt)return;
        Travel+=Step;
        // Step across with alternate shoulders, narrowing to the ankle
        // as the swimmer finds the stair. Interpolate the actual contact.
        const double Stride=(Next&1)?.408:.434;
        if(Travel<Stride)return;
        Travel-=Stride;
        const double Side=((Next&1)?1.:-1.)*(Eye>.78?.108:.168);
        Rings[Next]={X-(DX*Travel+DY*Side)/Step,Y+(DX*Side-DY*Travel)/Step,Dt*Travel/Step};
        Next=(Next+1)%4;
    }
};
}
