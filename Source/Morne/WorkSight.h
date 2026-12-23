#pragma once
#include "FilterRun.h"
#include "WorkRig.h"

namespace Lemuria
{
// In chest axes, with the origin at the base of the neck. A near mark
// needs two different rays. Looking straight along the head is not enough
// when the cup is a forearm away and the gaze must stay on its moving rim.
struct FWorkSight
{
    using V=FWorkerPose::V;
    struct FCues
    {
        V Job{1.,0.,-.3},Guest;
        bool Near=false,Occupied=false,Tap=false,Glare=false;
        bool Mounted=false,Track=false;
        V Head,Eye[2];
    };
    static V Add(V A,V B){return {A.X+B.X,A.Y+B.Y,A.Z+B.Z};}
    static V Minus(V A,V B){return {A.X-B.X,A.Y-B.Y,A.Z-B.Z};}
    static V Scale(V A,double T){return {A.X*T,A.Y*T,A.Z*T};}
    static V Cross(V A,V B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    static V Rotate(V A,V B)
    {
        const double L=std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z);
        if(L<1.e-10)return B;
        const double T=L*.017453292519943295;
        const auto Axis=Scale(A,1./L),Side=Cross(Axis,B);
        return Add(B,Add(Scale(Side,std::sin(T)),Scale(Cross(Axis,Side),1.-std::cos(T))));
    }
    static V Inverse(V A,V B){return Rotate(Scale(A,-1.),B);}
    static V Relative(const FWorkerPose& P,const V (&Bind)[FWorkerPose::Count],V Point)
    {
        V Ray=Inverse({0.,0.,P.Yaw},Minus(Point,P.Root));
        for(int I=0;I<=4;++I)Ray=Inverse(P.Turn[I],Minus(Ray,Bind[I]));
        return Minus(Ray,Bind[13]);
    }
    static void Guest(FCues& C,const FWorkerPose& P,const V (&Bind)[FWorkerPose::Count],V Visitor)
    {
        C.Head=Bind[18];C.Eye[0]=Bind[59];C.Eye[1]=Bind[60];C.Mounted=true;
        C.Guest=Relative(P,Bind,Visitor);
    }
    static void Fit(FCues& C,const FFilterRun& Run,const FWorkerPose& P,
                    const V (&Bind)[FWorkerPose::Count],bool Carrier,V Visitor)
    {
        Guest(C,P,Bind,Visitor);
        auto Aim=[&](V Position){C.Job=Relative(P,Bind,Position);C.Track=true;};
        if(!Carrier)
        {
            // Look to the active lip until the measuring cup descends.
            const auto& Meter=Run.Ledger.Meter;
            const auto& Cup=P.Prop[0];
            if(Cup.Show && Meter.Elapsed()>=7.32 && Meter.Elapsed()<10.86)
                Aim(Add(Cup.At,Rotate(Cup.Turn,{-.3502,0.,-.345})));
            else if(Meter.Elapsed()<=10.9 || !Meter.Diverting())
                Aim({105.601,-6.197+.343*Meter.Index(),1.37});
            return;
        }
        using W=FFilterRun::EWork;
        const auto Job=Run.Work();
        if(Job==W::Sort)Aim({105.966,-3.521,1.52});
        else if(Job==W::Release)Aim({106.314,5.98,1.42});
        else if(Job==W::Bind || Job==W::Unload)
        {
            const auto& Top=P.Prop[Run.Manifest()];
            if(Top.Show)Aim(Add(Top.At,Rotate(Top.Turn,{0.,0.,.046})));
        }
        else if(Job==W::Lift)Aim({106.515,-3.12,1.394});
        else if(Run.Age()>=FCarrierStep::Journey-.56)
            Aim({106.515,Job==W::Return?-3.12:5.98,1.394});
    }
};
}
