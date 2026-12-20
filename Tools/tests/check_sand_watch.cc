// Portable test; --samples writes world-metre segments for check_sand_veil.py.
#include "SandWatch.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <initializer_list>

using Crab=Lemuria::FSandRunner;
using Watch=Lemuria::FSandWatch;
using Point=Crab::FPoint;
constexpr Point Crouch{-4.27,3.19,1.33};

static void Samples()
{
    // Repeat actual visits around the refuge. Half of the walkers close in
    // after emergence, then give ground again. Sample both lips of a sortie
    // densely, and retain quieter views of the back and the feeding patch.
    for(int J=0;J<=90;++J)
    {
        Crab A;
        const double Angle=J*2.399963;
        const int View=J==90?3:J%3;
        const bool Moving=J%2!=0;
        for(int I=0;I<60*34;++I)
        {
            const double T=I/60.;
            double D=1.1+.19*(J%6);
            if(Moving) D=std::min(D,.31+1.23*std::abs(T-8.));
            const Point Eye=View==3?Crouch:Point{Crab::HomeX+.28+D*std::cos(Angle),
                Crab::HomeY+D*std::sin(Angle),View==0?1.91:View==1?1.33:.86};
            const double X=A.X;
            A.Tick(1./60.,Eye.X,Eye.Y);
            if((X==A.X || A.X>Crab::HomeX+.33) && I%30) continue;
            const Point P=A.Anchor;
            std::printf("%d %d %d %.17g %.17g %.17g %.17g %.17g %.17g %d\n",
                View,int(Moving),(A.X>X)-(A.X<X),Eye.X,Eye.Y,Eye.Z,P.X,P.Y,P.Z,int(Watch::Clear(Eye,P)));
        }
    }
}

static void Shelter()
{
    Crab A;
    assert(!Watch::Clear(Crouch,A.Anchor) && "the den is hidden by the bark");
    assert(!Watch::Clear({A.X,A.Y,1.91},A.Anchor));
    for(int I=0;I<60*4;++I) A.Tick(1./60.,Crouch.X,Crouch.Y);
    const Point P=A.Anchor;
    assert(!A.Covered() && Watch::Clear(Crouch,P));
    assert(Watch::Clear({P.X,P.Y,1.88},P));
    assert(!Watch::Clear({P.X,P.Y,A.Z-.01},P));
    assert(!Watch::Clear({P.X,P.Y,P.Z+.01},P));
    assert(!Watch::Clear({P.X,P.Y,8.},P));
    assert(!Watch::Clear({P.X,P.Y+9.,1.62},P));
    assert(!Watch::Clear({P.X,P.Y+3.,.61},P));
    assert(!Watch::Clear(Crouch,{P.X,P.Y,A.Z}));
    assert(!Watch::Clear(Crouch,{P.X,P.Y,1.}));
    assert(!Watch::Clear(Crouch,{P.X+2.,P.Y,P.Z}));
    assert(!Watch::Clear({P.X,NAN,1.3},P));
    assert(!Watch::Clear(Crouch,{NAN,P.Y,P.Z}));
    assert(!Watch::Clear({P.X,P.Y,INFINITY},P));
}

static void DropMemory(Watch W,Crab A,double Dt)
{
    auto Check=[&](const Crab& Sample,double Seconds,double Dist,double Dot,double Speed,bool Seen)
    {
        auto Copy=W;
        Copy.Tick(Seconds,Sample,Dist,Dot,Speed,Seen);
        assert(!Copy.Ready() && !Copy.Sifted());
    };
    Check(A,Dt,1.8,1.,0.,true); // stale
    A.Tick(Dt,Crouch.X,Crouch.Y);
    auto Valid=W;
    Valid.Tick(Dt,A,1.8,1.,0.,true);
    assert(Valid.Ready() && Valid.Sifted());
    Check(A,Dt,1.8,1.,0.,false);
    for(double Bad:{-1.,double(NAN),double(INFINITY)})
    {
        Check(A,Bad,1.8,1.,0.,true);
        Check(A,Dt,Bad,1.,0.,true);
        Check(A,Dt,1.8,Bad,0.,true);
        Check(A,Dt,1.8,1.,Bad,true);
        for(auto Field:{&Crab::Age,&Crab::Rake,&Crab::Grip,&Crab::Alert})
        {
            auto Broken=A;
            Broken.*Field=Bad;
            Check(Broken,Dt,1.8,1.,0.,true);
        }
    }
    Check(A,0.,1.8,1.,0.,true);
    Check(A,.25,1.8,1.,0.,true);
    Check(A,Dt,1.8,1.1,0.,true);
    A.Anchor.Z=NAN;
    Check(A,Dt,1.8,1.,0.,true);
}

static void Feeding(int Rate)
{
    const double Dt=1./Rate;
    Crab A;
    Watch Follow,Fixed,Late,Cut,Skipped,Stale,Interrupted,Above,Walking,Aside,Far;
    int Contacts=0,Cuts=0;
    double First=0.,FixedFirst=0.;
    for(int I=0;I<Rate*22;++I)
    {
        const Crab Before=A;
        A.Tick(Dt,Crouch.X,Crouch.Y);
        const Point P=A.Anchor;
        const double Dx=P.X-Crouch.X,Dy=P.Y-Crouch.Y,Dz=P.Z-Crouch.Z;
        const double D=std::hypot(Dx,Dy,Dz);
        // Fixed yaw -90, pitch -54; compare with following the crab by eye.
        const double Pitch=.3*3.141592653589793;
        const double Cosine=(-Dy*std::cos(Pitch)-Dz*std::sin(Pitch))/D;
        const bool Seen=Watch::Clear(Crouch,P);
        const bool Was=Follow.Sifted();
        Follow.Tick(Dt,A,D,1.,0.,Seen);
        Fixed.Tick(Dt,A,D,Cosine,0.,Seen);
        if(!Seen) assert(!Follow.Ready() && !Follow.Sifted() && !Fixed.Sifted());
        if(!Was && Follow.Sifted())
        {
            // Full blade closure and full inward stroke at the mouth, not
            // just a pinch on the beach. See sandrunner_joint.hlsl.
            assert(Follow.Ready() && A.Grip==1. && A.Rake==0. && Before.Rake>0.);
            ++Contacts;
            DropMemory(Follow,A,Dt);
            if(!First) First=A.Age;
            auto Copy=Follow;
            Copy.Reset();
            assert(!Copy.Ready() && !Copy.Sifted());
        }
        if(Fixed.Sifted() && !FixedFirst) FixedFirst=A.Age;
        if(First && A.Age>First && A.Age<First+.3) assert(Follow.Sifted());

        // Drop exactly one sample mid-lift, either explicitly, silently,
        // by repeating an old pose, or by stepping off target.
        const bool Miss=A.Grip>.95 && Before.Rake>=.6 && A.Rake<.6;
        Cuts+=Miss;
        Cut.Tick(Dt,A,D,1.,0.,Seen && !Miss);
        if(!Miss) Skipped.Tick(Dt,A,D,1.,0.,Seen);
        Stale.Tick(Dt,Miss?Before:A,D,1.,0.,Seen);
        Interrupted.Tick(Dt,A,D,Miss?.7:1.,0.,Seen);
        Late.Tick(Dt,A,D,1.,0.,Seen && A.Grip>.1);
        Walking.Tick(Dt,A,D,1.,.52,Seen);
        Aside.Tick(Dt,A,D,.91,0.,Seen);
        Far.Tick(Dt,A,4.,1.,0.,Seen);
        assert(!Cut.Sifted() && !Skipped.Sifted() && !Stale.Sifted() && !Interrupted.Sifted());
        assert(!Late.Sifted() && !Walking.Ready() && !Aside.Ready() && !Far.Ready());
        if(Miss) assert(!Cut.Ready() && !Stale.Ready() && !Interrupted.Ready());
    }
    assert(Contacts>=2 && First>0. && First<10. && "watching the full rake and lift should count");
    assert(Cuts>=Contacts && FixedFirst>0. && FixedFirst<14.);
    assert(!Follow.Sifted());
    std::printf("%d Hz: first contact %.3fs, fixed crouch %.3fs, %d lifts interrupted\n",
                Rate,First,FixedFirst,Cuts);
    Crab Hidden;
    for(int I=0;I<Rate*5;++I)
    {
        Hidden.Tick(Dt,Crab::HomeX,Crab::HomeY);
        Above.Tick(Dt,Hidden,1.7,1.,0.,true);
        assert(Hidden.Covered() && !Above.Ready() && !Above.Sifted());
    }
}

static void GiveRoom(int Rate,double EyeZ)
{
    Crab A;
    Watch W;
    const double Dt=1./Rate;
    double Rush=-1.,Y=Crouch.Y;
    bool Fled=false,Hidden=false,Returned=false;
    for(int I=0;I<Rate*45 && !Returned;++I)
    {
        // Break the first stroke, hold for a moment, then back off and wait.
        if(Rush<0. && A.Rake>.95 && A.Grip>.5)
        {
            assert(W.Ready() && !W.Sifted());
            Rush=A.Age;
        }
        const double Prev=Y;
        if(Rush>=0.) Y=Crouch.Y-std::clamp(std::min(2.*(A.Age-Rush),3.-(A.Age-Rush)),0.,1.);
        A.Tick(Dt,Crouch.X,Y);
        const Point P=A.Anchor,Eye{Crouch.X,Y,EyeZ};
        const double D=std::hypot(P.X-Eye.X,P.Y-Eye.Y,P.Z-Eye.Z);
        const bool Seen=Watch::Clear(Eye,P);
        W.Tick(Dt,A,D,1.,std::abs(Prev-Y)/Dt,Seen);
        Fled|=A.Alert>.5;
        Hidden|=Fled && A.Covered() && !Seen;
        if(!Seen) assert(!W.Ready() && !W.Sifted());
        if(W.Sifted())
        {
            assert(Hidden && W.Ready() && A.Rake==0. && A.Grip==1. && A.Alert==0.);
            Returned=true;
        }
    }
    assert(Returned);
}

static void LostFrame()
{
    // At 239 Hz two solver steps can mean either a valid frame or a missing
    // one. Try dropping each sample of the first closed lift in turn.
    constexpr double Dt=1./239.;
    for(int Offset=0;Offset<8;++Offset)
    {
        Crab A;
        A.Tick(Dt*Offset/8.,Crouch.X,Crouch.Y);
        Watch Whole,Gap[64];
        int Count=0;
        for(int I=0;I<239*9;++I)
        {
            A.Tick(Dt,Crouch.X,Crouch.Y);
            const auto P=A.Anchor;
            const double D=std::hypot(P.X-Crouch.X,P.Y-Crouch.Y,P.Z-Crouch.Z);
            const bool Seen=Watch::Clear(Crouch,P);
            for(int J=0;J<Count;++J) Gap[J].Tick(Dt,A,D,1.,0.,Seen);
            if(A.Rake>0. && A.Grip==1.)
            {
                assert(Count<64);
                Gap[Count++]=Whole;
            }
            Whole.Tick(Dt,A,D,1.,0.,Seen);
        }
        assert(Count>40 && Whole.Sifted());
        for(int J=0;J<Count;++J) assert(!Gap[J].Sifted());
    }
}

int main(int Argc,char** Argv)
{
    if(Argc==2 && !std::strcmp(Argv[1],"--samples")) { Samples();return 0; }
    assert(Argc==1);
    Shelter();
    for(int Rate:{15,24,30,60,120,165,240})
    {
        Feeding(Rate);
        GiveRoom(Rate,1.91);
        GiveRoom(Rate,.86);
    }
    LostFrame();
}
