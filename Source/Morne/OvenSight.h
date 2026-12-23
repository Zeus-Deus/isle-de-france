#pragma once
#include "Glance.h"
#include "IriTask.h"

namespace Lemuria
{
// In hall metres. An invitation is addressed to Iri, not to the board.
// A visitor can also come across her already weighing a household's round.
struct FOvenSight
{
    using V=FWorkSight::V;
    static constexpr V Imprint[]={{-.039,.015,.00959},{.021,-.004,.00660},
                                  {.024,-.016,.00354},{.029,-.023,.00291},{.036,-.032,.00241}};
    static double Dot(V A,V B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static double Length(V A){return std::hypot(A.X,A.Y,A.Z);}
    static bool Near(V Eye)
    {
        return Eye.X>=97.24 && Eye.X<=98.09 && Eye.Z>=1.84 && Eye.Z<=2.04 &&
               Eye.Y>=-14.86 && Eye.Y<=-13.32;
    }
    static bool Address(V Eye,V Aim,V Face)
    {
        const auto D=FWorkSight::Minus(Face,Eye);
        return Near(Eye) && Eye.Y< -13.74 && D.X>.26 && D.Y>.13 && D.Z>-.56 && D.Z<.26 &&
               Dot(Aim,D)>.982*Length(Aim)*Length(D);
    }
    static bool Reading(V Eye,V Aim,V At,V Normal,double Phase)
    {
        const double T=Phase*FIriTask::Duration;
        if(!(T>=FIriTask::ReadStart && T<=FIriTask::ReadEnd && Near(Eye) &&
             Eye.Y>=-14.35 && Eye.Y<=-13.36 && At.Z>1.55 && At.Z<1.62))return false;
        // Both pits and the trailing scratch must be exposed together.
        // The middle of the disc alone can be seen almost edge-on.
        const auto D=FWorkSight::Minus(At,Eye);
        const double L=Length(D);
        return L>.54 && L<1.64 && Dot(Aim,D)>.986*L*Length(Aim) &&
               -Dot(Normal,D)>.79*L*Length(Normal);
    }
};

class FBakerLook
{
    using S=FWorkSight;
    using V=S::V;
public:
    static V Focus(double Phase,const FWorkerPose& P)
    {
        const double T=Phase*FIriTask::Duration;
        const auto& L=P.Prop[0];
        V Mark={-.012,.019,.094};
        const auto Move=[&](double A,double B,V Target)
        {
            const double X=std::clamp((T-A)/(B-A),0.,1.);
            Mark=S::Add(Mark,S::Scale(S::Minus(Target,Mark),X*X*(3.-2.*X)));
        };
        Move(2.82,3.54,{-.070,.062,.047});
        Move(3.75,4.05,{-.039,.015,0.});
        Move(4.35,4.60,{.021,-.004,0.});
        Move(4.86,5.08,{.036,-.032,0.});
        Move(5.44,5.72,{.021,-.004,0.});
        Move(5.77,6.11,{-.062,.072,.044});
        Move(6.11,6.52,{-.012,.019,.094});
        return S::Add(L.At,S::Rotate(L.Turn,Mark));
    }
    bool Attending() const {return Look.Attending();}
    void Tick(const FOvenTurn& Work,double Dt,S::FCues C,FWorkerPose& P)
    {
        // Notice an invitation once. Even an insistent visitor must let
        // the round come to rest before taking her eyes off it again.
        const bool Nod=Work.Invited() && Work.Phase()==0.;
        C.Tap=Nod && !Greeting;Greeting=Nod;
        C.Occupied=FIriTask::Occupied(Work.Phase());
        Look.Tick(Dt,C,Nod);Look.Pose(P);
    }
private:
    FGlance Look;
    bool Greeting=false;
};
}
