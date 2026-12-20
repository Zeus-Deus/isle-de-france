// Portable checks. Same Tick inputs as play: elapsed seconds and actual walker XY.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <initializer_list>
#if __has_include("SandRunner.h")
#include "SandRunner.h"
#endif

int main()
{
#if !__has_include("SandRunner.h")
    assert(false && "No strand animal emerges, feeds or makes for cover on the existing beach");
#else
    using Crab = Lemuria::FSandRunner;
#if !__has_include("SandFooting.h")
    assert(false && "Feet lack world support while translating and yawing");
#else
    {
        Crab A;
        int Moving=0,Pivots=0;double Reach=0.;
        for(int I=0;I<240*100;++I)
        {
            auto B=A;
            A.Tick(Crab::Step,-4.,I%7800<330?1.26:7.);
            int Locked=0;
            for(int J=0;J<8;++J)
            {
                auto P=A.Contact[J],Q=B.Contact[J];
                assert(P.Z+1.e-7>=Crab::Height(P.X,P.Y));
                if(P.X==Q.X && P.Y==Q.Y && P.Z==Q.Z) ++Locked;
                Reach=std::max(Reach,std::hypot(A.Toe[J].X,A.Toe[J].Y));
            }
            assert(Locked>=4);
            Moving+=A.X!=B.X;
            Pivots+=A.Yaw!=B.Yaw;
            assert(std::abs(A.Z-Crab::Height(A.X,A.Y))<1.e-6);
            assert(std::isfinite(A.Pitch+A.Roll) && std::abs(A.Pitch)+std::abs(A.Roll)<.31);
        }
        std::printf("%d moving steps, %d pivots; peak toe excursion %.3fmm\n",Moving,Pivots,Reach);
        assert(Moving>1000 && Pivots>300 && Reach<25.);
    }
#endif
    // Approach from across the escape line, not just from the open side.
    // The projected footpath can block a straight return. Keep both the
    // walker capsule radius and the actual forked strand debris clear.
    {
        Crab Scout;
        Scout.Tick(.02,NAN,0.);Scout.Tick(.02,0.,INFINITY);
        assert(Scout.Age==0.);
        Scout.Tick(1.e20,9.,8.);
        assert(Scout.Age>.14 && Scout.Age<.151);
        double Closest=10.;
        for(int I=0;I<16;++I)
        {
            for(int T=0;T<83;++T) Scout.Tick(1./60.,-6.,7.);
            for(int J=0;J<19;++J)
            {
                auto A=Scout;
                double Angle=J*2.399963,Velocity=J%3==0?.65:J%3==1?1.33:2.11;
                for(int T=0;T<60*15;++T)
                {
                    const double D=3.21-Velocity*T/60.;
                    const double Px=Scout.X+D*std::cos(Angle),Py=Scout.Y+D*std::sin(Angle);
                    A.Tick(1./60.,Px,Py);
                    if(!A.Covered()) Closest=std::min(Closest,std::hypot(A.X-Px,A.Y-Py));
                    const double Gap=std::hypot(std::max(0.,A.X-A.HomeX-.267),std::max(0.,A.HomeY+.122-A.Y));
                    assert(Gap>.085);
                    for(auto Toe:A.Toe) assert(std::hypot(Toe.X,Toe.Y)<31.);
                    if(A.Covered() && T>60) break;
                }
                assert(A.Covered());
            }
        }
        std::printf("closest walker axis out of cover %.3fm\n",Closest);
        assert(Closest>.24);
    }
    for(int Rate : {15,30,60,120,165})
    {
        double H=1./Rate;
        Crab A,Off,Chunks;
        for(double Dt : {-1.,0.,NAN+0.,INFINITY+0.}) A.Tick(Dt,0.,0.);
        assert(A.Age==0. && A.Covered());
        double Peak=0.,Stalk=0.,RakeTime=0.,Halt=0.,Trip=0.;
        int Trips=0;
        for(int I=0;I<Rate*180;++I)
        {
            auto Prev=A;
            A.Tick(H,-5.85,11.55);Off.Tick(H,300.,-20.);
            Chunks.Tick(.31*H,-5.85,11.55);Chunks.Tick(.69*H,-5.85,11.55);
            assert(A.X==Chunks.X && A.Y==Chunks.Y && A.Yaw==Chunks.Yaw);
            assert(A.X==Off.X && A.Y==Off.Y && A.Alert==Off.Alert);
            assert(A.X>=A.HomeX-.001 && A.X<-3.36 && A.Y>1.47 && A.Y<2.17);
            assert(std::hypot(A.X-Prev.X,A.Y-Prev.Y)<.8*(H+A.Step));
            assert(std::abs(A.Yaw-Prev.Yaw)<4.5*(H+A.Step));
            assert(A.Alert>=0 && A.Alert<=1 && A.Rake>=0 && A.Rake<=1);
            if(!A.Covered())
            {
                Peak=std::max(Peak,A.X-A.HomeX);
                Stalk+=H*(A.X==Prev.X && A.Y==Prev.Y && A.Breath!=Prev.Breath);
                RakeTime+=H*(A.Rake>.78 && A.Grip>.5);
                Halt+=H*(A.X==Prev.X && A.Rake==0.);
                Trip+=H;
            }
            else if(!Prev.Covered() && Trip>3.) { ++Trips;Trip=0.; }
        }
        assert(Peak>1. && Stalk>20. && RakeTime>1. && Halt>4. && Trips>=3);
        std::printf("%d Hz: %.3fm span, %.2fs paused, %.2fs collecting, %d returns\n",Rate,Peak,Stalk,RakeTime,Trips);
        Crab Scout;
        for(int I=0;I<Rate*45 && !(Scout.X>Scout.HomeX+.64 && Scout.Rake>.75);++I)
            Scout.Tick(H,20.,20.);
        assert(Scout.Rake>.75);
        // Same initial distance; faster closing speed alarms earlier. Stationary
        // at a respectful range is not a perpetual lock on the animal.
        Crab Fast=Scout,Slow=Scout,Still=Scout;
        double Ax=Scout.X,Ay=Scout.Y;
        for(int I=0;I<Rate*.36;++I)
        {
            Fast.Tick(H,Ax,Ay+2.55-I*H*2.11);
            Slow.Tick(H,Ax,Ay+2.55-I*H*.65);
            Still.Tick(H,Ax,Ay+2.55);
        }
        assert(Fast.Alert>.66 && Slow.Alert<.4 && Still.Alert==0.);
        assert(Fast.Rake==0.);
        double Dash=0.,Cycles=0.,Running=0.;
        for(int I=0;I<Rate*6;++I)
        {
            auto Before=Fast;
            Fast.Tick(H,Ax,Ay+std::max(.37,2.55-(.36+I*H)*2.11));
            const double Velocity=std::hypot(Before.X-Fast.X,Before.Y-Fast.Y)/H;
            Dash=std::max(Dash,Velocity);
            // The fixed solver sometimes advances once, sometimes twice at
            // 165 Hz. Measure cadence over the same ticks as the phase delta.
            const double Advanced=Fast.Age-Before.Age;
            if(Advanced>0. && Velocity*H>.46*Advanced)
            {
                Running+=Advanced;
                Cycles+=std::fmod(1.+Fast.Cycle-Before.Cycle,1.);
            }
        }
        assert(Fast.Covered() && Dash>.43 && Dash<.8);
        std::printf("dash cycle rate %.3f Hz\n",Cycles/Running);
        assert(Running>.4 && Cycles/Running<7.55);
        for(int I=0;I<Rate*8;++I)
        {
            Fast.Tick(H,Fast.HomeX,Fast.HomeY+.34);
            assert(Fast.Covered());
        }
        bool Seen=false;
        for(int I=0;I<Rate*25;++I)
        {
            Fast.Tick(H,Fast.HomeX,Fast.HomeY+std::min(1.02,.34+I*H));
            Seen|=Fast.X>Fast.HomeX+.49 && Fast.Alert<.15;
        }
        assert(Seen);
        for(int J=0;J<18;++J)
        {
            Crab Animal=Scout;
            double Angle=J*2.399963,Velocity=J%3==0?.65:J%3==1?1.33:2.11;
            bool Startled=false;
            for(int I=0;I<Rate*16;++I)
            {
                double Offset=std::min(4.,.42+std::abs(3.-Velocity*H*I));
                Crab Last=Animal;
                Animal.Tick(H,Ax+Offset*std::cos(Angle),Ay+Offset*std::sin(Angle));
                Startled|=Animal.Alert>.65;
                assert(std::hypot(Animal.X-Last.X,Animal.Y-Last.Y)<.8*(H+Animal.Step));
                assert(Animal.X>=Animal.HomeX-.001 && Animal.X<-3.36 && Animal.Y>1.47 && Animal.Y<2.17);
                if(Startled && Animal.Covered()) break;
            }
            assert(Startled && Animal.Covered());
        }
        std::printf("responses: %.3fm/s frame-sampled peak, stationary recovery, scattered passes OK\n",Dash);
    }
#endif
}
