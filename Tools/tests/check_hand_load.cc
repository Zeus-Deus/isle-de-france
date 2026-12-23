// Survey-space support on both landings and in every orientation on the way down.
#include "Portage.h"
#if __has_include("LoadRig.h")
#include "LoadRig.h"
#endif
#include <cassert>
#include <cstdio>
#include <cmath>
using namespace Lemuria;

int main()
{
#ifndef LEMURIA_LOAD_RIG
    assert(false && "the hand load has no mounted wrists or bearing measurements");
#else
    using P=FPortage;using F=FLoadRig;
    int Samples=0;double Short=1.,Long=0.,Tight=3.,MaxStep=0.;
    const auto Length=[](P::FPoint V){return std::hypot(V.X,V.Y,V.Z);};
    const auto Sub=[](P::FPoint A,P::FPoint B){return P::FPoint{A.X-B.X,A.Y-B.Y,A.Z-B.Z};};
    for(bool Below:{false,true})
    {
        const auto Seat=Below?P::Hearth:P::Shelf;
        for(double Back:{.50,.525,.55,.57,.59})for(double Side:{-.09,0.,.09})for(double Yaw:{-14.,0.,14.})
        {
            const P::FPoint Body{Seat.X-Back,Seat.Y+Side,Seat.Z+.60};
            F::FFrame Last{};
            for(int I=0;I<=480;++I)
            {
                const double T=P::Contact+(P::End-P::Contact)*I/480.;
                const auto Pose=F::Sample(T);
                auto At=F::Place(Body,Yaw,Pose,Below,0.,0.);
                if(I==0)assert(Length(Sub(At.At,Seat))<1.e-10 && At.Yaw==0.);
                if(T<=P::Clear)assert(At.At.X==Seat.X && At.At.Y==Seat.Y && At.Yaw==0.);
                else assert(At.At.Z-Seat.Z>.135);
                if(I)MaxStep=std::max(MaxStep,Length(Sub(At.At,Last.At)));
                Last=At;
                for(int Hand:{0,1})
                {
                    const double S=Hand?1.:-1.;
                    const auto Wrist=At.Apply(F::Wrist(S,Pose.Hand[Hand]));
                    const auto Start=F::FFrame{Body,Yaw}.Apply({.029,.1967*S,-.23});
                    const auto Delta=Sub(Wrist,Start);const auto Span=Length(Delta);
                    Short=std::min(Short,Span);Long=std::max(Long,Span);
                    // A long diagonal reach can borrow a small, bounded
                    // shoulder roll. The elbow itself never stretches.
                    if(F::Reachable(Body,Yaw,Below))
                    {
                        assert(Span>.26 && Span<.617);
                        const auto Along=F::FFrame{{},Yaw}.Apply({0.,S,0.});
                        assert((Wrist.X-Body.X)*Along.X+(Wrist.Y-Body.Y)*Along.Y>.067);
                        ++Samples;
                    }
                }
            }
            if(Back>=.52 && Back<=.55 && std::abs(Side)<.01)assert(F::Reachable(Body,Yaw,Below));
        }
        const auto Stowed=F::Sample(P::End);
        for(int I=-180;I<=180;++I)for(int J=0;J<19;++J)
        {
            const P::FPoint A{Seat.X-.525,Seat.Y,Seat.Z+.6};
            const auto Handle=F::Place(A,I,Stowed,Below,1.,J*.79);
            Tight=std::min(Tight,Handle.At.Z-Seat.Z);
            assert(Handle.At.Z-Seat.Z>.10);
            assert(std::abs(std::remainder(Handle.Yaw-I,360.))<1.6);
            assert(std::hypot(Handle.At.X-A.X,Handle.At.Y-A.Y)<.436);
        }
    }
    for(int I=0;I<=1000;++I)
    {
        const double t=I*.002;const auto X=F::Sample(t);
        assert(X.Reach>=0. && X.Reach<=1. && X.Lift>=0. && X.Lift<=1. && X.Travel>=0. && X.Travel<=1.);
        if(t<P::Contact)assert(!X.Travel && !X.Lift);
        if(t>P::Contact)assert(X.Hand[0].Shape==4 && X.Hand[1].Shape==4);
        if(t<P::Clear)assert(!X.Travel);
    }
    const P::FPoint A{105.155,.12,1.94};
    assert(!F::Reachable({NAN,.12,1.94},0.,false) && !F::Reachable(A,INFINITY,false));
    assert(!F::Reachable(A,40.,false) && !F::Reachable(A,0.,true));
    assert(Samples>30000 && MaxStep<.0019);
    std::printf("%d admitted wrists; attempted spans %.5f..%.5f; tight lift %.5f; motion increment %.6f\n",Samples,Short,Long,Tight,MaxStep);
#endif
}
