#pragma once
#include "Overhang.h"
#include "HandRoad.h"
#include "RowPath.h"
#include "Swimmer.h"
#include "Tow.h"
#define LEMURIA_BRANCH_LINE 1

namespace Lemuria
{
// Starts at the second bearing. Same swimmer and launch; only the
// enclosed water has its own pressure head and independent free surface.
struct FRefuge
{
    struct FMark {double X,Y,Z,Yaw,Pitch;bool Pause;};
    struct FSight {double Yaw=0.,Pitch=0.;bool Follow=false;};
    // Locations are stops and bends in a reversible line, not a camera
    // spline. In particular neither handle is operated by following it.
    static constexpr FMark Route[]={
        {-16.50,.10,-1.89,16.,-34.,true}, {-9.6,-.54,-1.38,1.,-9.,false},
        {-4.85,-.44,-1.45,0.,0.,false}, {3.55,-.33,-1.45,-4.,-5.,false},
        {7.56,-.39,-1.45,-9.,-6.,false}, {9.12,-1.65,-1.45,-30.,-7.5,true},
        {9.21,-.12,-1.45,0.,-3.,false}, {12.85,0.,-1.45,0.,-7.,false},
        {17.65,-.26,-1.45,-9.,-3.,false}, {19.12,-1.65,-1.45,-30.,-7.5,true},
        {19.21,-.12,-1.45,0.,-5.,false}, {22.88,0.,-1.45,4.,-6.,false},
        {35.,.80,-1.45,22.,-7.,true}, {48.,-.41,-1.43,-11.,-8.,false},
        {56.,0.,-1.45,21.,-4.,false}, {59.43,2.7,-1.45,0.,-2.,false},
        {63.74,2.7,-1.45,-32.,-4.,false}, {67.46,-2.1,-1.45,0.,-1.,false},
        {73.85,-2.10,-1.45,2.,5.,false}, {76.,-2.10,.154,9.,5.,true},
        {80.,-2.10,.154,0.,-11.,false}, {87.9,-2.10,1.94,68.,-10.,true},
        {88.79,-.08,1.94,72.,-13.,false}, {88.79,5.6,1.94,11.,-2.,false},
        {99.95,5.60,1.94,24.,-12.,true}};
    static constexpr int Last=int(sizeof(Route)/sizeof(FMark))-1;
    // The branch folds back beneath the gallery. X alone cannot tell the
    // dry side of a planter from its flooded side. Build only the current
    // walk, reacquiring the appropriate cross aisle on every interruption.
    // At most one stop for every street portal, the sill and ten more
    // through the existing freight flight and upper return.
    FMark Turns[FRowPath::Count+12]={};
    int TurnCount=0;
    const FMark& Mark() const {return Target>Last?Turns[Target-Last-1]:Route[Target];}
    static constexpr double Degrees=57.29577951308232;
    FSluice Gate;
    bool Inside=false,Reverse=false,Home=false,Rescue=false;
    bool Resealing=false,AtReturn=false,Laden=false;
    int Target=-1,Touch=-1;
    double Steps=0.,Rest=0.,Support=0.;
    bool Hurry=false;   // set by the visitor: run where the floor is level
    double Rush=0.;
    double GripTime=0.;
    bool Following() const {return Target>=0;}
    bool Standing() const {return Support>.5;}
    void Cancel(){Target=-1;TurnCount=0;Reverse=Home=false;Rest=0.;}
    static bool Near(const FSwimmer& S)
    {
        const auto P=FWeir::Local(S.X,S.Y);
        return S.Active && P.X> -49. && P.X<135. && std::abs(P.Y)<34.;
    }
    static double Surface(double X,double Y,double Time)
    {
        // The pool stops at its liner. The only water under the intake
        // is the sump below the stair, not a second open sea surface.
        if(FFreightStair::Separated(X))return FWeir::Level+FFreightStair::Lower-.42;
        return FWeir::Level+.009*std::sin(X*2.2+Time*1.38)+.005*std::sin(3.71*Y-.87*Time)+.003*std::cos(5.3*X-3.1*Y+2.18*Time);
    }
    bool FreightLine(double X,double Y,double Eye,bool Back,const FGardenPlan& Plan)
    {
        using F=FFreightStair;
        using G=FGardenPlan;
        const auto Add=[&](double A,double B,double Z=1.94,bool Stop=false)
        {
            Turns[TurnCount++]={A,B,Z,79.,-8.,Stop};
        };
        // A body at the same X,Y can be under the desk or beside it. Only
        // the exposed run can change levels. Acquire its centreline first.
        const bool Run=X>=108.86;
        const bool Low=!Run && Eye<-.85;
        constexpr double Down=F::Height+F::Lower;
        // At a blind end, come off the wall as we turn onto the line.
        const double Landing=std::clamp(Y,F::Toe,F::Top);
        const double Aisle=std::clamp(Y,F::SouthEnd+.26,F::NorthEnd-.26);
        if(Back)
        {
            if(Low)
            {
                if(X<=105.58){Add(F::Walk,Aisle,Down);Add(F::Walk,F::Toe,Down);}
                else Add(X,F::Toe,Down);
                Add(F::Axis,F::Toe,Down);
            }
            if(Run)Add(F::Axis,Landing,F::WalkEye(F::Axis,Landing,Eye));
            if(Low || Run)Add(F::Axis,F::Top);
            else Add(X,F::Top);
            const double Cross=Plan.LowWater?G::WetCross:G::DryCross;
            Add(G::Walk,F::Top);Add(G::Walk,Cross);Add(G::Gallery,Cross);
            Add(G::Axis,Cross);Add(G::Axis,1.84);Add(G::Axis,G::DoorY);
        }
        else
        {
            if(Low)
            {
                if(std::hypot(X-F::Walk,Y-F::Toe)<.34)return false;
                if(X<=105.58)Add(F::Walk,Aisle,Down);
                else Add(X,F::Toe,Down);
            }
            else
            {
                if(Run)Add(F::Axis,Landing,F::WalkEye(F::Axis,Landing,Eye));
                else
                {
                    if(X>107.53)Add(X,F::Top);
                    else {Add(G::Walk,G::TowpathY(Y));Add(G::Walk,F::Top);}
                    Add(F::Axis,F::Top);
                }
                Add(F::Axis,F::Toe,Down);
            }
            Add(F::Walk,F::Toe,Down,true);
        }
        Target=Last+1;
        return true;
    }
    bool RowLine(double X,double Y,bool Back,const FGardenPlan& Plan)
    {
        using P=FRowPath;
        const auto Destination=Back?P::Sill:P::Entry;
        P::FPlace Here{X,Y};
        if(!Back && (X<100.88 || Here.Distance(Destination)<.10))return false;
        // From the freight landing, first align with the narrower door on
        // the lower walk. No sign-off or household screen is required.
        const bool FromFreight=!Back && Y>=FFreightStair::SouthEnd;
        if(FromFreight)Here=P::Sill;
        P Path;
        if(!Path.Find(Here,Destination))return false;
        // Replace an active line only after finding a way to the same end.
        TurnCount=0;Rest=0.;
        if(FromFreight)Turns[TurnCount++]={Here.X,Here.Y,FGlassRow::EyeAt(Here.X,Here.Y),-90.,-6.,false};
        for(int I=0;I<Path.Size;++I)
        {
            const auto Place=Path.Stops[I];
            Turns[TurnCount++]={Place.X,Place.Y,FGlassRow::EyeAt(Place.X,Place.Y),180.,-8.,!Back && I+1==Path.Size};
        }
        if(Back)return FreightLine(P::Sill.X,P::Sill.Y,FGlassRow::EyeAt(P::Sill.X,P::Sill.Y),true,Plan);
        Target=Last+1;
        return true;
    }
    bool GardenLine(double X,double Y,bool Back,const FGardenPlan& Plan)
    {
        using G=FGardenPlan;
        const auto Add=[&](double A,double B,double Yaw=0.,double Pitch=-12.,bool Stop=false)
        {
            Turns[TurnCount++]={A,B,1.94,Yaw,Pitch,Stop};
        };
        const bool Away=X>99.22 && G::Beyond(X,Y);
        const double Cross=Plan.LowWater && Y>-4.16?G::WetCross:G::DryCross;
        const bool InRoom=Plan.InStreet(X,Y) && X>101.82;
        if(Back)
        {
            if(Away)
            {
                if(InRoom && X>=103.69)
                {
                    Add(G::Walk,G::TowpathY(Y));Add(G::Walk,Cross);
                }
                if(X>=101.)Add(G::Gallery,Cross);
                Add(G::Axis,Cross);
            }
            // Come back to the middle before trying to round either cheek.
            if(Y<2.28)Add(G::Axis,1.84);
            Add(G::Axis,G::DoorY);
        }
        else if(InRoom || (Plan.Street && X>=101. && std::abs(Y-Cross)<.4))
        {
            if(std::hypot(X-G::Walk,Y-G::Register)<.34)return false;
            if(X<103.69)
            {
                if(X<=101.82)Add(G::Gallery,Cross);
                Add(G::Walk,Cross);
            }
            else Add(G::Walk,G::TowpathY(Y));
            Add(G::Walk,G::Register,23.,-27.,true);
        }
        else if(Away)
        {
            if(X>100.94 && std::abs(Y-Cross)<.4)return false;
            Add(G::Gallery,Cross,0.,-13.,true);
        }
        else if(Y>G::Upper+.26)
        {
            if(Y>4.58)Add(G::Axis,G::DoorY);
            Add(G::Axis,G::Upper,157.,-38.,true);
        }
        else if(Y>G::Lower+.26)Add(G::Axis,G::Lower,157.,-38.,true);
        else
        {
            const double End=Plan.LowWater?G::WetCross:G::DryCross;
            Add(G::Axis,End);Add(G::Gallery,End,0.,-13.,true);
        }
        Target=Last+1;
        return true;
    }
    bool Guide(const FSwimmer& S,bool Back,const FGardenPlan& Plan={})
    {
        if(Laden || !Near(S) || !S.Equipped || Following())return false;
        const auto P=FWeir::Local(S.X,S.Y);
        if(!Inside && P.X> -3.)return false;
        if(!Back && (S.Recover || S.Reserve<.30))return false;
        // Every restart acquires the nearest reachable section. A turn
        // beside a jamb must come out of the recess before going through.
        Reverse=Back;Home=false;Rest=0.;TurnCount=0;
        const double Level=S.Z-FWeir::Level;
        if(Inside && Plan.OpenRow() && (FGlassRow::Here(P.X,P.Y,Level) ||
           (!Back && Level<-.85 && P.X>=103.58 && P.X<=105.58 && P.Y<=FFreightStair::Toe+.34)))
            return RowLine(P.X,P.Y,Back,Plan);
        if(Inside && Plan.Available && Plan.Street && Plan.Freight && P.X>=103.58 &&
           (P.X>107.53 || S.Z-FWeir::Level<1. || (!Back && P.X>=103.69 && P.Y>FGardenPlan::Register-.34)))
            return FreightLine(P.X,P.Y,S.Z-FWeir::Level,Back,Plan);
        if(Inside && (FGardenPlan::Beyond(P.X,P.Y) || (!Back && (P.X>99.47 || (AtReturn && P.X>97.5)))))
            return Plan.Available && GardenLine(P.X,P.Y,Back,Plan);
        if(!Inside && P.X< -14. && (Back || std::abs(S.Z-FWeir::Level-Route[0].Z)>.52 || P.X< -16.9))Target=0;
        else if(Back)
        {
            Target=Last;
            while(Target>0 && Route[Target].X>P.X-.23)--Target;
            if(P.X>87.45 && P.X<89.6)Target=P.Y>1.?22:21;
            if(P.X>75.6 && P.X<81.1)Target=19;
            if(P.X>72.9 && P.X<76.6)Target=18;
            if(P.X>9.6 && P.X<11.95)Target=6;
            if(P.X>19.6 && P.X<21.95)Target=10;
        }
        else
        {
            Target=0;
            while(Target<Last && Route[Target].X<P.X+.24)++Target;
            if(P.X>87.44 && P.X<89.82 && P.Y<4.96)Target=P.Y<-.46?22:23;
            for(int J=0;J<2;++J)
            {
                const double Delta=P.X-FSluice::Stop(J);
                if(Delta>=0. || Delta< -3.30)continue;
                const bool Wound=J?Gate.Phase==FSluice::EPhase::SeaToPool || Gate.Phase==FSluice::EPhase::Inner:
                    Gate.Phase==FSluice::EPhase::Outer;
                if(!Wound)Target=J?9:5;
                else if(std::abs(P.Y)>.63 && Delta< -1.39)Target=J?10:6;
            }
        }
        return true;
    }
    bool Use(const FSwimmer& S,double Yaw,double Pitch)
    {
        if(Laden || !Inside || !S.Active || !S.Equipped || GripTime>0.)return false;
        const auto P=FWeir::Local(S.X,S.Y);const int J=P.X>15.?1:0;
        if(!Gate.Pull(J,P.X,P.Y,S.Z-FWeir::Level,Yaw-FWeir::Heading,Pitch,true))return false;
        Cancel();Touch=J;GripTime=FPullHand::End;return true;
    }
    bool OnPull() const {return GripTime>FPullHand::End-FPullHand::Free;}
    double Pressure(const FSwimmer& S) const
    {
        if(!Inside)return std::max(0.,S.Surface-S.Z);
        const auto P=FWeir::Local(S.X,S.Y);
        if(FFreightStair::Separated(P.X))return std::max(0.,Surface(P.X,P.Y,0.)-S.Z);
        return std::max(0.,(P.X<11.?0.:P.X>21.?1.:Gate.Head)*FWeir::Level-S.Z);
    }
    FSight Step(FSwimmer& S,const FOverhang& Map,const FPilotChart& Chart,const FFetch& Wave,const FLaunchHull& Hull,
                double Now,double Dt,double East,double North,bool Down,bool Up,bool Here,bool GlassRaised=false)
    {
        FSight Eye;
        if(!Here || !(Dt>0.) || !S.Active)return Eye;
        auto A=FWeir::Local(S.X,S.Y);
        if(A.X>99.47 && A.Y>4.58)AtReturn=true;
        if(A.X<96.)AtReturn=false;
        if((Laden && Following()) || std::hypot(East,North)>.09 || Up || Down)Cancel();
        if(Inside && S.Reserve<.22 && !Rescue)
        {
            // Do not surface through stone. The return is reserved before
            // entering; a near-empty supply invokes the same exit strokes.
            Rescue=true;Cancel();Guide(S,true,Map.Branch);
        }
        if(Rescue && !Following() && Inside)Guide(S,true,Map.Branch);
        // On the return stroke pull the skirt down while still at the
        // surface. A manual press does the same; releasing never queues a dive.
        Resealing=Inside && !FGlassRow::Beside(A.X,A.Y) && A.X<79.8 && (Down || (Reverse && Following() &&
            (Mark().Z<0. || (Mark().X<=76. && A.X<77.38))));
        Gate.Step(Dt,A.X,true);
        GripTime=std::max(0.,GripTime-Dt);if(GripTime==0.)Touch=-1;
        double Sink=Down?1.:0.,Rise=Up?1.:0.;
        double WantZ=S.Z-FWeir::Level;
        if(Following())
        {
            const FMark& M=Mark();
            const double DX=M.X-A.X,DY=M.Y-A.Y,Span=std::hypot(DX,DY);
            WantZ=M.Z;
            const bool Stop=!Reverse && M.Pause;
            const bool Slow=Stop || Target==0 || (Target>=14 && Target<20) || Target>=21;
            const double Gain=std::min(1./(Slow?.72:.51),1./std::max(.01,Span));
            East=(DX*FWeir::Cos-DY*FWeir::Sin)*Gain;North=(DY*FWeir::Cos+DX*FWeir::Sin)*Gain;
            if(Target==0 && !Reverse && A.X< -20.)
            {
                const auto B=FWeir::World(M.X,M.Y);const auto Stroke=FTow::Line(Hull,S.X,S.Y,false,B.X,B.Y);
                East=Stroke.X;North=Stroke.Y;
            }
            if(Reverse && Target==0)WantZ=std::min(6.6,-1.38+std::max(0.,-A.X-7.4)*.87);
            if(Reverse && Target==18 && A.X<76.8)WantZ=-1.45;
            if(Target==19 && Reverse)WantZ=.154;
            const bool OnRow=FGlassRow::Here(A.X,A.Y,S.Z-FWeir::Level);
            if(OnRow)WantZ=FGlassRow::EyeAt(A.X+std::clamp(DX,-1.6,1.6),A.Y);
            else if(A.X>79. && A.X<86.86)WantZ=FOverhang::WalkEye(A.X,A.Y);
            else if(FFreightStair::Flight(A.X))
                WantZ=FFreightStair::WalkEye(A.X,A.Y+std::clamp(DY,-1.6,1.6),S.Z-FWeir::Level);
            const double DZ=WantZ-(S.Z-FWeir::Level);
            const double Sign=Reverse?-1.:1.;
            const double Facing=Span>.16?std::atan2(DY,DX)*Degrees:(Reverse?180.:0.);
            const double Look=Reverse || (Target>Last && !Stop)?0.:1.-FSwimmer::Ease(.12,Stop?2.16:1.04,Span);
            const double Yaw=Facing+Look*std::remainder(M.Yaw-Facing,360.);
            const double Pitch=std::clamp(std::atan2(DZ,std::max(2.4,Span))*Degrees,-48.,29.);
            Eye={FWeir::Heading+Yaw,Pitch+(M.Pitch-Pitch)*Look,true};
            Sink=DZ<-.046?std::min(1.,-DZ*2.87):0.;Rise=DZ>.086?1.:0.;
            bool Wait=OnPull();
            // Wait upstream of the correct leaf. Holding short of the
            // vestibule on return prevents its mechanical reversal.
            if(!Reverse && Target==7 && !Gate.Through(0))Wait=true;
            if(!Reverse && Target==11 && !Gate.Through(1))Wait=true;
            if(Reverse && Target==6 && !Gate.Through(0))Wait=true;
            if(Reverse && Target==10 && !Gate.Through(1))Wait=true;
            if(Wait)East=North=0.;
            const bool Vertical=std::abs(DZ)<(Stop?.12:.23) || (Target==0 && Reverse) || (A.X>79. && A.X<86.86);
            if(Span<(Stop?.097:OnRow?.072:.26) && Vertical && !Wait)
            {
                if(Stop)
                {
                    Rest+=Dt;
                    if(Rest>.83){Target=-1;Rest=0.;}
                }
                else
                {
                    if(Target>Last)
                    {
                        ++Target;
                        if(Target>Last+TurnCount)Target=Last-1;
                    }
                    else Target+=int(Sign);
                    Rest=0.;
                    if(Target<0){Home=true;Reverse=false;Rescue=false;}
                }
            }
        }
        if(OnPull())East=North=Sink=Rise=0.;
        if(!Inside)
        {
            const auto Outside=[&](double X,double Y,double Z)
            {
                const auto Port=FTow::Local(Hull,X,Y);
                if(!FTow::Free(Port.X,Port.Y))return -1.;
                const auto P=FWeir::Local(X,Y);
                if(P.X>=-3. && A.X< -3. && S.Equipped && FOverhang::Aperture(P.Y,Z-FWeir::Level))
                    return Map.Free(P.X,P.Y,Z-FWeir::Level,true,Gate)?-FWeir::Level-FOverhang::Floor(P.X,P.Y):-1.;
                if(!Map.Free(P.X,P.Y,Z-FWeir::Level,false,Gate))return -1.;
                return std::min(Chart.RadiusDepth(X,Y),-FWeir::Level-Map.Outside(P.X,P.Y)-.13);
            };
            S.ShoreFooting=false;S.Move(Outside,Wave,Now,Dt,East,North,Sink,Rise,true);
            const auto Q=FWeir::Local(S.X,S.Y);
            if(A.X< -3. && Q.X>=-3. && S.Equipped && FOverhang::Aperture(Q.Y,S.Z-FWeir::Level))Inside=true;
            return Eye;
        }
        // In the race a closed roof is a hard limit. Avoid sending the
        // sea-surface recovery controller into the soffit of a passage.
        const auto Start=A;
        const int Count=std::max(1,int(std::ceil(Dt*120.)));const double H=Dt/Count;
        const double Force=std::hypot(East,North),Load=std::min(1.,Force);
        for(int I=1;I<=Count;++I)
        {
            const double T=Now+I*H;S.Time+=H;
            const bool Street=FGlassRow::Beside(A.X,A.Y);
            const bool Pool=!Street && A.X>=72.55;
            const double WetTop=Pool?Surface(A.X,A.Y,T):FWeir::Level*Gate.Head;
            const double Z=S.Z-FWeir::Level;
            const double Weight=Street?1.:FSwimmer::Ease(80.85,83.35,A.X);
            const double Lift=Street || (Pool && A.X>78.55)?FOverhang::WalkEye(A.X,A.Y,Z):WetTop-FWeir::Level+.154;
            double Vertical=0.;
            if(Following())Vertical=std::clamp((WantZ-Z)*3.3,-1.06,.87);
            else if(Sink>.05)Vertical=-1.08;
            else if(Rise>.05 || (Pool && Z>-.24))Vertical=std::clamp((Lift-Z)*3.6,-1.05,.86);
            if(Street || A.X>79.8)Vertical=std::clamp((Lift-Z)*7.,-.91,.91);
            if(Resealing && GlassRaised && Vertical<0.){Vertical=0.;S.Rise=std::max(0.,S.Rise);}
            // Tip the face through the surface before driving down with
            // the fins. Use the actual pool height, not the sea datum or
            // the camera pitch. A released manual stroke still floats up.
            if(Pool && A.X<78.55 && Vertical<0.)
            {
                const double Kick=FSwimmer::Ease(.084,.33,WetTop-S.Z);
                Vertical=std::max(Vertical,-.29-.79*Kick);
            }
            Rush=0.;
            if(Hurry && !Following() && !Laden && Weight>=1. && Force>.5)
            {
                const double Fx=(East*FWeir::Cos+North*FWeir::Sin)/Force,Fy=(North*FWeir::Cos-East*FWeir::Sin)/Force;
                bool Flat=true;
                for(double D:{-.35,.4,.8,1.2})Flat=Flat && std::abs(FOverhang::WalkEye(A.X+D*Fx,A.Y+D*Fy,Z)-Lift)<.012;
                Rush=Flat?1.:0.;
            }
            const double Speed=(1.19-.24*Weight+3.25*Rush)*std::sqrt(std::max(.31,1.-Vertical*Vertical*.42));
            // The tanks can travel lengthwise. Crossing the narrow stone
            // on a diagonal uses shorter strides to get both feet across.
            const double Across=FFreightStair::Flight(A.X) && A.Y> -1.32 && A.Y<8.34?
                std::abs(East*FWeir::Cos+North*FWeir::Sin)/std::max(1.,Force):0.;
            const double Pace=Speed*(Laden?.78:1.)*(1.-.44*FSwimmer::Ease(.04,.61,Across))*
                (1.+.041*std::sin(S.Stroke*2.)*Load)/std::max(1.,Force);
            S.U=FSwimmer::Advance(S.U,East*Pace,5.3+Weight*2.3,H);
            S.V=FSwimmer::Advance(S.V,North*Pace,5.3+Weight*2.3,H);
            if(Laden)
            {
                const double Slow=.79/std::max(.79,std::hypot(S.U,S.V));
                S.U*=Slow;S.V*=Slow;
            }
            S.Rise=FSwimmer::Advance(S.Rise,Vertical,9.,H);
            S.Effort=FSwimmer::Advance(S.Effort,Load,3.8,H);
            const double AX=(S.U*FWeir::Cos+S.V*FWeir::Sin)*H;
            const double AY=(S.V*FWeir::Cos-S.U*FWeir::Sin)*H;
            // Resolve contacts in the frame of the walls, not world axes.
            auto Try=[&](double X,double Y,double Level)
            {
                if(!Map.Free(X,Y,Level,true,Gate) || (Laden && !FHandRoad::Free(X,Y,Level)))return false;
                if(Map.Crowded(A.X,A.Y,X,Y))return false;
                // The next stroke and guide read the stored world position.
                // Rounding at a cheek can put that point on the wrong side.
                const auto P=X==A.X && Y==A.Y?FWeir::FPoint{S.X,S.Y}:FWeir::World(X,Y);
                const auto Q=FWeir::Local(P.X,P.Y);
                const double Height=FWeir::Level+Level;
                if(!Map.Free(Q.X,Q.Y,Height-FWeir::Level,true,Gate) ||
                   (Laden && !FHandRoad::Free(Q.X,Q.Y,Height-FWeir::Level)))return false;
                const double Travel=std::hypot(Q.X-A.X,Q.Y-A.Y);
                S.Distance+=Travel;Steps+=Weight*Travel*(1.-.71*FSwimmer::Ease(1.3,3.2,std::hypot(S.U,S.V)));
                A=Q;S.X=P.X;S.Y=P.Y;S.Z=Height;return true;
            };
            double Next=Z+S.Rise*H;
            if(Pool)Next=std::min(Next,std::max(Z,Lift));
            if(!Try(A.X,A.Y,Next))S.Rise=0.;
            if(!Try(A.X+AX,A.Y+AY,S.Z-FWeir::Level))
            {
                const bool Slid=Try(A.X+AX,A.Y,S.Z-FWeir::Level);
                if(!Try(A.X,A.Y+AY,S.Z-FWeir::Level) && !Slid && Rush>0.)
                {
                    // Brought up short: keep no more push than a walk has.
                    const double Keep=std::min(1.,.95/std::max(.95,std::hypot(S.U,S.V)));
                    S.U*=Keep;S.V*=Keep;
                }
            }
            S.Surface=A.X<10.?Wave(S.X,S.Y,T):A.X>=72.55?Surface(A.X,A.Y,T):FWeir::Level*(A.X>21.?1.:Gate.Head);
            S.Ground=FWeir::Level+FOverhang::Floor(A.X,A.Y,S.Z-FWeir::Level);S.Clear=S.Z-S.Ground;
            if(S.Surface-S.Z>.024)S.Wet=true;
            if(S.Surface-S.Z<-.038)S.Wet=false;
            if(S.Wet)S.Reserve=std::max(0.,S.Reserve-H*(1.+.18*S.Effort)*(1.+Pressure(S)*.071)/1380.);
            S.Stroke+=H*(2.06+S.Effort*2.05+.29*std::abs(S.Rise));S.Trim=1.;
            Support=Weight;
            if(A.X< -3.){Inside=false;break;}
        }
        // Momentum can carry us out of the strip shared with the next door.
        // Reacquire on loss of that sightline, not while rounding a corner
        // where we have yet to enter the outgoing strip.
        if(Target>Last && Map.Branch.OpenRow() && FGlassRow::Here(A.X,A.Y,S.Z-FWeir::Level))
        {
            const unsigned Ahead=FGlassRow::Areas(Mark().X,Mark().Y);
            if(!(Ahead&FGlassRow::Areas(A.X,A.Y)) && (Ahead&FGlassRow::Areas(Start.X,Start.Y)))
                RowLine(A.X,A.Y,Reverse,Map.Branch);
        }
        return Eye;
    }
};
}
